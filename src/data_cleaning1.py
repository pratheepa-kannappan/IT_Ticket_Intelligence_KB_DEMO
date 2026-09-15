
"""
data_cleaning.py
IT Helpdesk Ticket Intelligence KB

Purpose:
    Clean and transform KB Portal / company IT helpdesk ticket data.

Source format:
    ticketId
    requesterName
    location
    program
    type
    category
    subCategory
    additionalDetails
    requestedDate
    ticketSummary
    resolution
    resolvedBy
    resolvedOn
    rootCause
    resolutionSteps
    challengesFaced
    attachmentRef
    engineerRemarks
    confirmation
    issue_summary
    detailed_resolution_steps
    root_cause_analysis
    immediate_action
    preventive_action
    updated_at

Important behavior:
    - ticketId is required and is preserved as text.
    - requestedDate is required for a valid ticket.
    - resolvedOn is optional.
    - Missing resolvedOn means the ticket is kept as Open/Pending.
    - Resolution time is calculated only for closed tickets.
    - No Priority or SLA values are invented because they do not exist
      in this source format.
    - Rich knowledge fields are preserved for later KB generation.
"""

from pathlib import Path
import argparse
import re

import numpy as np
import pandas as pd


# ============================================================
# PROJECT PATHS
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_INPUT = (
    ROOT
    / "data"
    / "raw"
    / "kb_portal_sample.csv"
)

DEFAULT_OUTPUT = (
    ROOT
    / "data"
    / "processed"
    / "cleaned_kb_portal_sample.csv"
)

DEFAULT_REPORT = (
    ROOT
    / "data"
    / "processed"
    / "kb_portal_data_quality_report.csv"
)


# ============================================================
# SOURCE COLUMNS
# ============================================================

SOURCE_COLUMNS = [
    "ticketId",
    "requesterName",
    "location",
    "program",
    "type",
    "category",
    "subCategory",
    "additionalDetails",
    "requestedDate",
    "ticketSummary",
    "resolution",
    "resolvedBy",
    "resolvedOn",
    "rootCause",
    "resolutionSteps",
    "challengesFaced",
    "attachmentRef",
    "engineerRemarks",
    "confirmation",
    "issue_summary",
    "detailed_resolution_steps",
    "root_cause_analysis",
    "immediate_action",
    "preventive_action",
    "updated_at",
]


# ============================================================
# STANDARDIZED OUTPUT COLUMNS
# ============================================================

COLUMN_RENAME = {
    "ticketId": "Ticket_ID",
    "requesterName": "Requester_Name",
    "location": "Location",
    "program": "Program",
    "type": "Ticket_Type",
    "category": "Category",
    "subCategory": "Sub_Category",
    "additionalDetails": "Additional_Details",
    "requestedDate": "Created_Date",
    "ticketSummary": "Ticket_Summary",
    "resolution": "Resolution",
    "resolvedBy": "Resolved_By",
    "resolvedOn": "Closed_Date",
    "rootCause": "Root_Cause",
    "resolutionSteps": "Resolution_Steps",
    "challengesFaced": "Challenges_Faced",
    "attachmentRef": "Attachment_Ref",
    "engineerRemarks": "Engineer_Remarks",
    "confirmation": "Confirmation",
    "issue_summary": "Issue_Summary",
    "detailed_resolution_steps": "Detailed_Resolution_Steps",
    "root_cause_analysis": "Root_Cause_Analysis",
    "immediate_action": "Immediate_Action",
    "preventive_action": "Preventive_Action",
    "updated_at": "Updated_At",
}


# ============================================================
# REQUIRED FIELDS
# ============================================================

REQUIRED_COLUMNS = [
    "ticketId",
    "requesterName",
    "requestedDate",
    "ticketSummary",
    "category",
]


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def normalize_column_name(name):
    """
    Normalize column names while preserving the known source mapping.

    Examples:
        ticketId -> ticketId
        requesterName -> requesterName
        requestedDate -> requestedDate
    """
    name = str(name).strip()

    # Remove BOM if present.
    name = name.replace("\ufeff", "")

    # Normalize whitespace.
    name = re.sub(r"\s+", " ", name)

    # Remove accidental surrounding quotes.
    name = name.strip('"').strip("'")

    return name


def clean_text_value(value):
    """
    Clean a text value without changing its meaning.

    - Converts HTML <br> variants to line breaks.
    - Removes excessive whitespace.
    - Converts common empty/null representations to pd.NA.
    """
    if pd.isna(value):
        return pd.NA

    value = str(value)

    # Normalize HTML line breaks used by the source.
    value = re.sub(
        r"<br\s*/?>",
        "\n",
        value,
        flags=re.IGNORECASE,
    )

    # Normalize carriage returns.
    value = value.replace("\r\n", "\n").replace("\r", "\n")

    # Normalize whitespace while preserving intentional line breaks.
    lines = []
    for line in value.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        if line:
            lines.append(line)

    value = "\n".join(lines).strip()

    if value == "":
        return pd.NA

    null_values = {
        "n/a",
        "na",
        "null",
        "none",
        "nan",
        "nil",
        "-",
        "--",
    }

    if value.lower() in null_values:
        return pd.NA

    return value


def clean_text_columns(df):
    """Clean all text/object columns."""
    text_columns = df.select_dtypes(
        include=["object", "string"]
    ).columns

    for column in text_columns:
        df[column] = df[column].map(clean_text_value)

    return df


def add_report(report, check, count, details):
    """Add one data-quality record."""
    report.append(
        {
            "Check": check,
            "Issue_Count": int(count),
            "Details": details,
        }
    )


def load_file(path):
    """Load CSV or Excel file."""
    if not path.exists():
        raise FileNotFoundError(
            f"\nInput file not found:\n{path}\n\n"
            "Expected location:\n"
            "data\\raw\\kb_portal_sample.csv"
        )

    suffix = path.suffix.lower()

    if suffix == ".csv":
        # utf-8-sig handles a UTF-8 BOM when present.
        try:
            return pd.read_csv(
                path,
                encoding="utf-8-sig",
            )
        except UnicodeDecodeError:
            return pd.read_csv(
                path,
                encoding="cp1252",
            )

    if suffix in [".xlsx", ".xls"]:
        return pd.read_excel(path)

    raise ValueError(
        f"Unsupported file type: {path.suffix}\n"
        "Use .csv, .xlsx, or .xls."
    )


# ============================================================
# DATE CLEANING
# ============================================================

def clean_dates(df, report):
    """
    Clean requestedDate, resolvedOn and updated_at.

    requestedDate is required.
    resolvedOn is optional.
    """
    # Created/requested date.
    df["Created_Date"] = pd.to_datetime(
        df["Created_Date"],
        errors="coerce",
    )

    invalid_created = int(
        df["Created_Date"].isna().sum()
    )

    if invalid_created > 0:
        df = df.dropna(
            subset=["Created_Date"]
        ).copy()

    add_report(
        report,
        "Missing/invalid Created_Date",
        invalid_created,
        "Removed rows where requestedDate/Created_Date was missing or invalid.",
    )

    # Closed/resolved date is optional.
    df["Closed_Date"] = pd.to_datetime(
        df["Closed_Date"],
        errors="coerce",
    )

    missing_closed = int(
        df["Closed_Date"].isna().sum()
    )

    add_report(
        report,
        "Missing Closed_Date",
        missing_closed,
        "Tickets were retained because resolvedOn/Closed_Date is optional.",
    )

    # Updated timestamp is optional.
    if "Updated_At" in df.columns:
        df["Updated_At"] = pd.to_datetime(
            df["Updated_At"],
            errors="coerce",
        )

    return df


# ============================================================
# MAIN CLEANING FUNCTION
# ============================================================

def clean_data(df):
    report = []

    input_rows = len(df)

    print(
        f"Loaded: {input_rows:,} rows "
        f"x {len(df.columns)} columns"
    )

    # --------------------------------------------------------
    # 1. NORMALIZE SOURCE COLUMN NAMES
    # --------------------------------------------------------

    df.columns = [
        normalize_column_name(column)
        for column in df.columns
    ]

    # Detect completely empty accidental columns.
    empty_columns = [
        column
        for column in df.columns
        if str(column).startswith("Unnamed:")
    ]

    if empty_columns:
        df = df.drop(
            columns=empty_columns
        )

    add_report(
        report,
        "Accidental empty columns",
        len(empty_columns),
        "Removed unnamed columns created by empty CSV fields.",
    )

    # --------------------------------------------------------
    # 2. CHECK REQUIRED SOURCE COLUMNS
    # --------------------------------------------------------

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "\nMissing required columns:\n"
            + "\n".join(
                f"  - {column}"
                for column in missing_columns
            )
            + "\n\nExpected KB Portal source columns include:\n"
            + "\n".join(
                f"  - {column}"
                for column in SOURCE_COLUMNS
            )
        )

    # --------------------------------------------------------
    # 3. CLEAN TEXT
    # --------------------------------------------------------

    df = clean_text_columns(df)

    # Rename source fields once before validating derived fields.
    # This prevents ticketId and Ticket_ID from becoming duplicate columns.
    df = df.rename(
        columns=COLUMN_RENAME
    )

    # --------------------------------------------------------
    # 4. TICKET ID CLEANING
    # --------------------------------------------------------

    df["Ticket_ID"] = (
        df["Ticket_ID"]
        .astype("string")
        .str.strip()
    )

    missing_ticket_id = int(
        df["Ticket_ID"].isna().sum()
    )

    # Empty ticket IDs are invalid.
    empty_ticket_id_mask = (
        df["Ticket_ID"].fillna("").str.strip() == ""
    )

    missing_ticket_id = int(
        empty_ticket_id_mask.sum()
    )

    df = df.loc[
        ~empty_ticket_id_mask
    ].copy()

    add_report(
        report,
        "Missing Ticket_ID",
        missing_ticket_id,
        "Removed records without a usable ticketId.",
    )

    # --------------------------------------------------------
    # 5. DUPLICATE TICKET IDs
    # --------------------------------------------------------

    duplicate_ticket_ids = int(
        df["Ticket_ID"]
        .duplicated()
        .sum()
    )

    df = df.drop_duplicates(
        subset="Ticket_ID",
        keep="first",
    ).copy()

    add_report(
        report,
        "Duplicate Ticket_ID",
        duplicate_ticket_ids,
        "Duplicate ticket IDs removed. First occurrence kept.",
    )

    # --------------------------------------------------------
    # 6. DATE CLEANING
    # --------------------------------------------------------

    df = clean_dates(
        df,
        report,
    )

    # --------------------------------------------------------
    # 7. DETERMINE STATUS
    # --------------------------------------------------------

    df["Status"] = np.where(
        df["Closed_Date"].notna(),
        "Closed",
        "Open",
    )

    # --------------------------------------------------------
    # 9. VALIDATE CREATED/CLOSED TIMELINE
    # --------------------------------------------------------

    closed_mask = (
        df["Closed_Date"].notna()
    )

    invalid_timeline = (
        closed_mask
        & (
            df["Closed_Date"]
            < df["Created_Date"]
        )
    )

    invalid_timeline_count = int(
        invalid_timeline.sum()
    )

    df = df.loc[
        ~invalid_timeline
    ].copy()

    add_report(
        report,
        "Closed_Date before Created_Date",
        invalid_timeline_count,
        "Removed records where resolvedOn occurred before requestedDate.",
    )

    closed_mask = (
        df["Closed_Date"].notna()
    )

    # --------------------------------------------------------
    # 10. STANDARDIZE BASIC CATEGORIES
    # --------------------------------------------------------

    categorical_columns = [
        "Location",
        "Program",
        "Ticket_Type",
        "Category",
        "Sub_Category",
    ]

    for column in categorical_columns:
        if column in df.columns:
            df[column] = df[column].map(
                lambda value: (
                    value.strip()
                    if pd.notna(value)
                    else value
                )
            )

    # Ticket type.
    if "Ticket_Type" in df.columns:
        type_map = {
            "incident": "Incident",
            "Incident": "Incident",
            "service request": "Service Request",
            "Service Request": "Service Request",
            "service_request": "Service Request",
        }

        df["Ticket_Type"] = df["Ticket_Type"].map(
            lambda value: (
                type_map.get(
                    str(value).strip(),
                    str(value).strip(),
                )
                if pd.notna(value)
                else value
            )
        )

    # --------------------------------------------------------
    # 11. CONFIRMATION CLEANING
    # --------------------------------------------------------

    if "Confirmation" in df.columns:
        df["Confirmation"] = (
            df["Confirmation"]
            .astype("string")
            .str.strip()
        )

    # --------------------------------------------------------
    # 12. RESOLUTION TIME
    # --------------------------------------------------------

    calculated_resolution = (
        df["Closed_Date"]
        - df["Created_Date"]
    ).dt.total_seconds() / 3600

    df["Resolution_Time_Hours"] = np.nan

    # Only closed tickets receive a final resolution time.
    df.loc[
        closed_mask,
        "Resolution_Time_Hours"
    ] = calculated_resolution[
        closed_mask
    ]

    invalid_closed_resolution = (
        closed_mask
        & (
            df["Resolution_Time_Hours"].isna()
            |
            (
                df["Resolution_Time_Hours"]
                <= 0
            )
        )
    )

    invalid_closed_resolution_count = int(
        invalid_closed_resolution.sum()
    )

    # Keep the ticket, but leave invalid resolution time as NaN.
    # We do NOT remove the ticket because its knowledge fields
    # may still be useful for KB generation.
    df.loc[
        invalid_closed_resolution,
        "Resolution_Time_Hours"
    ] = np.nan

    add_report(
        report,
        "Invalid closed-ticket resolution time",
        invalid_closed_resolution_count,
        "Resolution time could not be calculated as a positive value. "
        "Ticket records were retained.",
    )

    # Open tickets have no final resolution time.
    df.loc[
        ~closed_mask,
        "Resolution_Time_Hours"
    ] = np.nan

    # --------------------------------------------------------
    # 13. MISSING VALUES
    # --------------------------------------------------------

    # These defaults are only used where a value is genuinely
    # optional and a stable categorical representation is useful.
    defaults = {
        "Resolved_By": "Not Specified",
        "Root_Cause": "Not Available",
        "Resolution": "Not Available",
        "Resolution_Steps": "Not Available",
        "Challenges_Faced": "Not Available",
        "Engineer_Remarks": "Not Available",
        "Immediate_Action": "Not Available",
        "Preventive_Action": "Not Available",
        "Additional_Details": "Not Available",
    }

    for column, default in defaults.items():
        if column in df.columns:
            df[column] = df[column].fillna(default)

    # --------------------------------------------------------
    # 14. KNOWLEDGE FIELD QUALITY CHECK
    # --------------------------------------------------------

    # These fields are useful for KB generation, but they should
    # not cause an otherwise valid ticket to be deleted.
    knowledge_columns = [
        "Ticket_Summary",
        "Issue_Summary",
        "Resolution",
        "Resolution_Steps",
        "Detailed_Resolution_Steps",
        "Root_Cause",
        "Root_Cause_Analysis",
        "Immediate_Action",
        "Preventive_Action",
    ]

    available_knowledge_columns = [
        column
        for column in knowledge_columns
        if column in df.columns
    ]

    if available_knowledge_columns:
        no_knowledge_mask = (
            df[available_knowledge_columns]
            .isna()
            .all(axis=1)
        )

        no_knowledge_count = int(
            no_knowledge_mask.sum()
        )

        add_report(
            report,
            "Tickets without knowledge content",
            no_knowledge_count,
            "Valid ticket records retained, but no usable KB text was found.",
        )

    # --------------------------------------------------------
    # 15. ANALYTICS FIELDS
    # --------------------------------------------------------

    created = pd.to_datetime(
        df["Created_Date"]
    )

    df["Created_Year"] = (
        created.dt.year
    )

    df["Created_Month"] = (
        created.dt.month
    )

    df["Created_Month_Name"] = (
        created.dt.strftime("%B")
    )

    df["Created_Week"] = (
        created.dt.isocalendar()
        .week
        .astype("Int64")
    )

    df["Created_Year_Month"] = (
        created.dt.strftime("%Y-%m")
    )

    # Resolution time bucket.
    df["Resolution_Time_Bucket"] = pd.cut(
        df["Resolution_Time_Hours"],
        bins=[
            0,
            2,
            4,
            8,
            24,
            48,
            np.inf,
        ],
        labels=[
            "0-2 hrs",
            "2-4 hrs",
            "4-8 hrs",
            "8-24 hrs",
            "24-48 hrs",
            "48+ hrs",
        ],
        include_lowest=True,
    ).astype("string")

    # --------------------------------------------------------
    # 16. KB SOURCE METADATA
    # --------------------------------------------------------

    # These fields make it easy for the next KB-generation step
    # to trace KB knowledge back to the original ticket.
    df["KB_Source_Type"] = "company_ticket"

    df["KB_Source_Ticket_ID"] = (
        df["Ticket_ID"]
    )

    # --------------------------------------------------------
    # 17. OUTPUT FORMATTING
    # --------------------------------------------------------

    date_columns = [
        "Created_Date",
        "Closed_Date",
        "Updated_At",
    ]

    for column in date_columns:
        if column in df.columns:
            df[column] = (
                pd.to_datetime(
                    df[column],
                    errors="coerce",
                )
                .dt.strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            )

    df["Resolution_Time_Hours"] = (
        pd.to_numeric(
            df["Resolution_Time_Hours"],
            errors="coerce",
        )
        .round(2)
    )

    # --------------------------------------------------------
    # 18. FINAL COLUMN ORDER
    # --------------------------------------------------------

    preferred_columns = [
        "Ticket_ID",
        "Requester_Name",
        "Location",
        "Program",
        "Ticket_Type",
        "Category",
        "Sub_Category",
        "Additional_Details",
        "Created_Date",
        "Closed_Date",
        "Status",
        "Ticket_Summary",
        "Issue_Summary",
        "Resolution",
        "Resolution_Steps",
        "Detailed_Resolution_Steps",
        "Root_Cause",
        "Root_Cause_Analysis",
        "Immediate_Action",
        "Preventive_Action",
        "Resolved_By",
        "Challenges_Faced",
        "Engineer_Remarks",
        "Confirmation",
        "Attachment_Ref",
        "Updated_At",
        "Resolution_Time_Hours",
        "Resolution_Time_Bucket",
        "Created_Year",
        "Created_Month",
        "Created_Month_Name",
        "Created_Week",
        "Created_Year_Month",
        "KB_Source_Type",
        "KB_Source_Ticket_ID",
    ]

    existing_preferred = [
        column
        for column in preferred_columns
        if column in df.columns
    ]

    remaining_columns = [
        column
        for column in df.columns
        if column not in existing_preferred
    ]

    df = df[
        existing_preferred
        + remaining_columns
    ]

    # Sort by creation date.
    df = df.sort_values(
        "Created_Date"
    ).reset_index(
        drop=True
    )

    # --------------------------------------------------------
    # 19. QUALITY SUMMARY
    # --------------------------------------------------------

    output_rows = len(df)

    closed_count = int(
        df["Status"]
        .eq("Closed")
        .sum()
    )

    open_count = int(
        df["Status"]
        .eq("Open")
        .sum()
    )

    if closed_count > 0:
        avg_resolution = (
            df.loc[
                df["Status"].eq("Closed"),
                "Resolution_Time_Hours",
            ]
            .mean()
        )

        median_resolution = (
            df.loc[
                df["Status"].eq("Closed"),
                "Resolution_Time_Hours",
            ]
            .median()
        )
    else:
        avg_resolution = 0
        median_resolution = 0

    report.insert(
        0,
        {
            "Check": "Input rows",
            "Issue_Count": input_rows,
            "Details": "Rows before cleaning.",
        },
    )

    report.insert(
        1,
        {
            "Check": "Output rows",
            "Issue_Count": output_rows,
            "Details": "Rows after cleaning.",
        },
    )

    report.insert(
        2,
        {
            "Check": "Rows removed",
            "Issue_Count": input_rows - output_rows,
            "Details": "Rows removed during cleaning.",
        },
    )

    report.insert(
        3,
        {
            "Check": "Closed tickets",
            "Issue_Count": closed_count,
            "Details": "Tickets with a valid Closed_Date.",
        },
    )

    report.insert(
        4,
        {
            "Check": "Open tickets",
            "Issue_Count": open_count,
            "Details": "Tickets without Closed_Date. These were retained.",
        },
    )

    report.insert(
        5,
        {
            "Check": "Average resolution time",
            "Issue_Count": 0,
            "Details": (
                f"{avg_resolution:.2f} hours for closed tickets."
            ),
        },
    )

    report.insert(
        6,
        {
            "Check": "Median resolution time",
            "Issue_Count": 0,
            "Details": (
                f"{median_resolution:.2f} hours for closed tickets."
            ),
        },
    )

    quality_report = pd.DataFrame(
        report,
        columns=[
            "Check",
            "Issue_Count",
            "Details",
        ],
    )

    return df, quality_report


# ============================================================
# MAIN
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Clean KB Portal / company IT helpdesk ticket data."
        )
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Input CSV/XLSX file.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output cleaned CSV.",
    )

    parser.add_argument(
        "--report",
        type=Path,
        default=DEFAULT_REPORT,
        help="Output data quality report.",
    )

    args = parser.parse_args()

    print("=" * 70)
    print(
        "IT HELPDESK TICKET INTELLIGENCE"
        " - KB PORTAL DATA CLEANING"
    )
    print("=" * 70)

    print(f"Input: {args.input}")

    # Load.
    raw_df = load_file(
        args.input
    )

    # Clean.
    cleaned_df, report_df = clean_data(
        raw_df
    )

    # Create output directories.
    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    args.report.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Save cleaned data.
    cleaned_df.to_csv(
        args.output,
        index=False,
        encoding="utf-8-sig",
    )

    # Save quality report.
    report_df.to_csv(
        args.report,
        index=False,
        encoding="utf-8-sig",
    )

    # Print summary.
    print()
    print(
        f"Cleaned: "
        f"{len(cleaned_df):,} rows "
        f"x {len(cleaned_df.columns)} columns"
    )

    print(
        f"Closed tickets: "
        f"{cleaned_df['Status'].eq('Closed').sum():,}"
    )

    print(
        f"Open tickets: "
        f"{cleaned_df['Status'].eq('Open').sum():,}"
    )

    print()
    print(
        f"Saved cleaned data:\n"
        f"{args.output}"
    )

    print()
    print(
        f"Saved quality report:\n"
        f"{args.report}"
    )

    print()
    print("=" * 70)
    print(
        "KB PORTAL DATA CLEANING COMPLETED SUCCESSFULLY"
    )
    print("=" * 70)


if __name__ == "__main__":
    main()
