"""
data_cleaning.py
IT Helpdesk Ticket Intelligence KB

Purpose:
    Clean and transform historical IT helpdesk ticket data.

Important behavior:
    - Created_Date is required.
    - Closed_Date is NOT required.
    - Missing Closed_Date means the ticket may still be Open/Pending.
    - Open tickets are kept.
    - Resolution time is calculated only for closed tickets.
    - SLA is calculated only for closed tickets.
    - Open tickets receive SLA_Status = "Pending".

"""

from pathlib import Path
import argparse
import re
import numpy as np
import pandas as pd

# PROJECT PATHS

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_INPUT = (
    ROOT
    / "data"
    / "raw"
    / "synthetic_it_helpdesk_tickets_10000.csv"
)

DEFAULT_OUTPUT = (
    ROOT
    / "data"
    / "processed"
    / "cleaned_tickets.csv"
)

DEFAULT_REPORT = (
    ROOT
    / "data"
    / "processed"
    / "data_quality_report.csv"
)

# REQUIRED COLUMNS

REQUIRED_COLUMNS = [
    "Ticket_ID",
    "Created_Date",
    "Category",
    "Priority",
    "Issue_Description",
    "Status",
]

# PRIORITY VALUES

PRIORITIES = [
    "P1-Critical",
    "P2-High",
    "P3-Medium",
    "P4-Low",
]


# COLUMN ALIASES

COLUMN_ALIASES = {
    "Ticket ID": "Ticket_ID",
    "TicketID": "Ticket_ID",

    "Created Date": "Created_Date",
    "Closed Date": "Closed_Date",

    "Issue Description": "Issue_Description",
    "Resolution Description": "Resolution_Description",

    "Resolution Time Hours": "Resolution_Time_Hours",

    "Root Cause": "Root_Cause",

    "Request Type": "Request_Type",

    "Sub Category": "Sub_Category",

    "Issue Type": "Issue_Type",

    "Assignment Group": "Assignment_Group",

    "Assigned Engineer": "Assigned_Engineer",

    "Employee ID": "Employee_ID",

    "Closure Code": "Closure_Code",
}

# HELPER FUNCTIONS

def normalize_column_name(name):
    """
    Convert column names into a consistent format.

    Example:
        "Ticket ID" -> "Ticket_ID"
        "Created Date" -> "Created_Date"
    """

    name = str(name).strip()

    # Convert CamelCase to Camel_Case
    name = re.sub(
        r"([a-z0-9])([A-Z])",
        r"\1_\2",
        name
    )

    # Replace spaces and special characters
    name = re.sub(
        r"[^A-Za-z0-9]+",
        "_",
        name
    )

    # Remove duplicate underscores
    name = re.sub(
        r"_+",
        "_",
        name
    ).strip("_")

    return COLUMN_ALIASES.get(
        name,
        name
    )


def load_file(path):
    """
    Load CSV or Excel file.
    """

    if not path.exists():

        raise FileNotFoundError(
            f"\nInput file not found:\n{path}\n\n"
            "Expected location:\n"
            "data\\raw\\synthetic_it_helpdesk_tickets_10000.csv"
        )

    if path.suffix.lower() == ".csv":

        return pd.read_csv(path)

    if path.suffix.lower() in [".xlsx", ".xls"]:

        return pd.read_excel(path)

    raise ValueError(
        f"Unsupported file type: {path.suffix}\n"
        "Use .csv, .xlsx, or .xls."
    )


def add_report(
    report,
    check,
    count,
    details
):
    """
    Add one record to the data-quality report.
    """

    report.append(
        {
            "Check": check,
            "Issue_Count": int(count),
            "Details": details,
        }
    )

# MAIN CLEANING FUNCTION

def clean_data(df):

    report = []

    input_rows = len(df)

    print(
        f"Loaded: {input_rows:,} rows "
        f"x {len(df.columns)} columns"
    )


    # 1. NORMALIZE COLUMN NAMES

    df.columns = [
        normalize_column_name(column)
        for column in df.columns
    ]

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
        )

    # 2. CLEAN TEXT

    text_columns = df.select_dtypes(
        include=[
            "object",
            "string"
        ]
    ).columns

    for column in text_columns:

        df[column] = (
            df[column]
            .astype("string")
            .str.replace(
                r"\s+",
                " ",
                regex=True
            )
            .str.strip()
        )

        df[column] = df[column].replace(
            {
                "": pd.NA,
                "N/A": pd.NA,
                "NA": pd.NA,
                "null": pd.NA,
                "None": pd.NA,
                "nan": pd.NA,
            }
        )

    # 3. DUPLICATE TICKET IDs

    duplicate_count = int(
        df["Ticket_ID"]
        .duplicated()
        .sum()
    )

    df = df.drop_duplicates(
        subset="Ticket_ID",
        keep="first"
    ).copy()

    add_report(
        report,
        "Duplicate Ticket_ID",
        duplicate_count,
        "Duplicate ticket IDs removed. First occurrence kept."
    )
    # 4. DATE CLEANING
    #
    # Created_Date = REQUIRED
    # Closed_Date  = OPTIONAL
    #
    # Missing Closed_Date can mean:
    #     - Open ticket
    #     - Pending ticket
    #     - Ticket not yet closed
    #
    # Therefore we DO NOT remove those records.
    df["Created_Date"] = pd.to_datetime(
        df["Created_Date"],
        errors="coerce"
    )

    df["Closed_Date"] = pd.to_datetime(
        df["Closed_Date"],
        errors="coerce"
    )

    # Created date is required.
    invalid_created = int(
        df["Created_Date"]
        .isna()
        .sum()
    )

    df = df.dropna(
        subset=["Created_Date"]
    ).copy()

    add_report(
        report,
        "Missing/invalid Created_Date",
        invalid_created,
        "Removed rows where Created_Date was missing."
    )

    # Closed date is OPTIONAL.
    missing_closed = int(
        df["Closed_Date"]
        .isna()
        .sum()
    )

    add_report(
        report,
        "Missing Closed_Date",
        missing_closed,
        "Tickets were kept because missing Closed_Date may indicate an open/pending ticket."
    )

    # 5. DETERMINE STATUS

    # If Closed_Date exists -> Closed
    df.loc[
        df["Closed_Date"].notna(),
        "Status"
    ] = "Closed"

    # If Closed_Date does not exist -> Open
    df.loc[
        df["Closed_Date"].isna(),
        "Status"
    ] = "Open"

    # 6. VALIDATE CREATED/CLOSED TIMELINE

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
        "Removed closed tickets with impossible timelines."
    )

    # Recalculate mask after removing invalid rows.
    closed_mask = (
        df["Closed_Date"].notna()
    )

    # 7. STANDARDIZE PRIORITY

    priority_map = {

        "P1":
            "P1-Critical",

        "Critical":
            "P1-Critical",

        "P1 Critical":
            "P1-Critical",

        "P2":
            "P2-High",

        "High":
            "P2-High",

        "P2 High":
            "P2-High",

        "P3":
            "P3-Medium",

        "Medium":
            "P3-Medium",

        "P3 Medium":
            "P3-Medium",

        "P4":
            "P4-Low",

        "Low":
            "P4-Low",

        "P4 Low":
            "P4-Low",
    }

    df["Priority"] = df["Priority"].map(

        lambda value:

        priority_map.get(
            str(value).strip(),
            str(value).strip()
        )

        if pd.notna(value)

        else value
    )

    # 8. STANDARDIZE REGION

    if "Region" in df.columns:

        region_map = {

            "Asia Pacific":
                "APAC",

            "Asia-Pacific":
                "APAC",

            "Europe Middle East Africa":
                "EMEA",

            "America":
                "Americas",

            "North America":
                "Americas",
        }

        df["Region"] = df["Region"].map(

            lambda value:

            region_map.get(
                str(value).strip(),
                str(value).strip()
            )

            if pd.notna(value)

            else value
        )

    # 9. STANDARDIZE REQUEST TYPE

    if "Request_Type" in df.columns:

        request_map = {

            "service request":
                "Service Request",

            "Service request":
                "Service Request",

            "incident":
                "Incident",

            "Incident":
                "Incident",
        }

        df["Request_Type"] = df["Request_Type"].map(

            lambda value:

            request_map.get(
                str(value).strip(),
                str(value).strip()
            )

            if pd.notna(value)

            else value
        )

    # 10. RESOLUTION TIME
    #
    # CLOSED TICKET:
    #     Calculate resolution time.
    #
    # OPEN TICKET:
    #     Keep ticket.
    #     Resolution time = NaN.

    if "Resolution_Time_Hours" in df.columns:

        df["Resolution_Time_Hours"] = pd.to_numeric(
            df["Resolution_Time_Hours"],
            errors="coerce"
        )

    else:

        df["Resolution_Time_Hours"] = np.nan

    # Calculate resolution time from dates.
    calculated_resolution = (

        df["Closed_Date"]
        - df["Created_Date"]

    ).dt.total_seconds() / 3600

    # Find invalid/missing resolution time.
    invalid_resolution = (

        df["Resolution_Time_Hours"].isna()

        |

        (
            df["Resolution_Time_Hours"]
            <= 0
        )
    )

    # Recalculate only for CLOSED tickets.
    recalculate_mask = (
        invalid_resolution
        & closed_mask
    )

    recalculated_count = int(
        recalculate_mask.sum()
    )

    df.loc[
        recalculate_mask,
        "Resolution_Time_Hours"
    ] = calculated_resolution[
        recalculate_mask
    ]

    # OPEN tickets don't have final resolution time.
    df.loc[
        ~closed_mask,
        "Resolution_Time_Hours"
    ] = np.nan

    # Check remaining invalid CLOSED tickets.
    invalid_closed_resolution = (

        closed_mask

        & (

            df["Resolution_Time_Hours"].isna()

            |

            (
                df["Resolution_Time_Hours"]
                <= 0
            )

            |

            (
                df["Resolution_Time_Hours"]
                > 8760
            )
        )
    )

    invalid_closed_resolution_count = int(
        invalid_closed_resolution.sum()
    )

    df = df.loc[
        ~invalid_closed_resolution
    ].copy()

    add_report(
        report,
        "Resolution_Time_Hours recalculation",
        recalculated_count,
        "Recalculated missing/invalid resolution time for closed tickets. Open tickets were kept."
    )

    add_report(
        report,
        "Invalid closed-ticket resolution time",
        invalid_closed_resolution_count,
        "Removed closed tickets whose resolution time could not be recovered."
    )

    # Recalculate closed mask.
    closed_mask = (
        df["Closed_Date"].notna()
    )

    # 11. SLA
    #
    # CLOSED:
    #     Met / Breached
    #
    # OPEN:
    #     Pending


    if "SLA_Status" not in df.columns:

        df["SLA_Status"] = pd.NA

    # Keep original SLA for comparison.
    df["Original_SLA_Status"] = (
        df["SLA_Status"]
    )

    sla_map = {

        "Passed":
            "Met",

        "Compliant":
            "Met",

        "Failed":
            "Breached",

        "Non-Compliant":
            "Breached",
    }

    df["SLA_Status"] = df["SLA_Status"].map(

        lambda value:

        sla_map.get(
            str(value).strip(),
            str(value).strip()
        )

        if pd.notna(value)

        else value
    )

    # SLA thresholds in hours.
    sla_thresholds = {

        "P1-Critical":
            4,

        "P2-High":
            8,

        "P3-Medium":
            24,

        "P4-Low":
            48,
    }

    threshold = df["Priority"].map(
        sla_thresholds
    )

    sla_calculation_mask = (

        closed_mask

        & threshold.notna()

        & df["Resolution_Time_Hours"].notna()
    )

    # Calculate SLA only for CLOSED tickets.
    df.loc[
        sla_calculation_mask,
        "SLA_Status"
    ] = np.where(

        df.loc[
            sla_calculation_mask,
            "Resolution_Time_Hours"
        ]

        <=

        threshold[
            sla_calculation_mask
        ],

        "Met",

        "Breached"
    )

    # OPEN tickets don't have final SLA status.
    df.loc[
        ~closed_mask,
        "SLA_Status"
    ] = "Pending"

    # 12. SAFE MISSING VALUES

    defaults = {

        "Root_Cause":
            "Not Available",

        "Resolution_Type":
            "Not Specified",

        "Closure_Code":
            "Not Specified",

        "Assignment_Group":
            "Unassigned",

        "Assigned_Engineer":
            "Unassigned",

        "Account":
            "Not Specified",

        "Project":
            "Not Specified",
    }

    for column, default in defaults.items():

        if column in df.columns:

            df[column] = (
                df[column]
                .fillna(default)
            )
    # 13. ESSENTIAL KNOWLEDGE FIELDS
    #
    # Resolution_Description is required only for CLOSED
    # tickets because those are used for KB generation.

    essential_columns = [

        "Ticket_ID",

        "Category",

        "Issue_Description",
    ]

    missing_essential = (
        df[essential_columns]
        .isna()
        .any(axis=1)
    )

    missing_closed_resolution = (

        closed_mask

        & df["Resolution_Description"].isna()
    )

    remove_mask = (

        missing_essential

        |

        missing_closed_resolution
    )

    essential_count = int(
        remove_mask.sum()
    )

    df = df.loc[
        ~remove_mask
    ].copy()

    add_report(
        report,
        "Missing essential ticket information",
        essential_count,
        "Removed records missing essential fields. Resolution description is required only for closed tickets."
    )

    # 14. REMOVE EXACT DUPLICATE ROWS

    exact_duplicates = int(
        df.duplicated().sum()
    )

    df = df.drop_duplicates().copy()

    add_report(
        report,
        "Exact duplicate rows",
        exact_duplicates,
        "Removed exact duplicate records."
    )

    # 15. ANALYTICS FIELDS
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
        .astype(int)
    )

    df["Created_Year_Month"] = (
        created.dt.strftime("%Y-%m")
    )

    # Resolution time buckets.
    # Open tickets will remain NaN.
    df["Resolution_Time_Bucket"] = pd.cut(

        df["Resolution_Time_Hours"],

        bins=[
            0,
            2,
            4,
            8,
            24,
            48,
            np.inf
        ],

        labels=[
            "0-2 hrs",
            "2-4 hrs",
            "4-8 hrs",
            "8-24 hrs",
            "24-48 hrs",
            "48+ hrs"
        ],

        include_lowest=True
    ).astype("string")

    # 16. OUTPUT FORMATTING

    df["Created_Date"] = (

        pd.to_datetime(
            df["Created_Date"]
        )

        .dt.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )

    df["Closed_Date"] = (

        pd.to_datetime(
            df["Closed_Date"]
        )

        .dt.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )

    df["Resolution_Time_Hours"] = (

        df["Resolution_Time_Hours"]
        .round(2)
    )

    # Sort by creation date.
    df = df.sort_values(
        "Created_Date"
    ).reset_index(
        drop=True
    )
    # 17. QUALITY SUMMARY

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

        closed_sla = df.loc[
            df["Status"].eq("Closed"),
            "SLA_Status"
        ]

        sla_compliance = (
            closed_sla.eq("Met")
            .mean()
            * 100
        )

        avg_resolution = (
            df.loc[
                df["Status"].eq("Closed"),
                "Resolution_Time_Hours"
            ]
            .mean()
        )

        median_resolution = (
            df.loc[
                df["Status"].eq("Closed"),
                "Resolution_Time_Hours"
            ]
            .median()
        )

    else:

        sla_compliance = 0

        avg_resolution = 0

        median_resolution = 0

    # Add summary at beginning.
    report.insert(
        0,
        {
            "Check":
                "Input rows",

            "Issue_Count":
                input_rows,

            "Details":
                "Rows before cleaning."
        }
    )

    report.insert(
        1,
        {
            "Check":
                "Output rows",

            "Issue_Count":
                output_rows,

            "Details":
                "Rows after cleaning."
        }
    )

    report.insert(
        2,
        {
            "Check":
                "Rows removed",

            "Issue_Count":
                input_rows - output_rows,

            "Details":
                "Rows removed during cleaning."
        }
    )

    report.insert(
        3,
        {
            "Check":
                "Closed tickets",

            "Issue_Count":
                closed_count,

            "Details":
                "Tickets with Closed_Date."
        }
    )

    report.insert(
        4,
        {
            "Check":
                "Open tickets",

            "Issue_Count":
                open_count,

            "Details":
                "Tickets without Closed_Date. These were retained."
        }
    )

    report.insert(
        5,
        {
            "Check":
                "SLA compliance",

            "Issue_Count":
                0,

            "Details":
                f"{sla_compliance:.2f}% of closed tickets met SLA."
        }
    )

    report.insert(
        6,
        {
            "Check":
                "Average resolution time",

            "Issue_Count":
                0,

            "Details":
                f"{avg_resolution:.2f} hours for closed tickets."
        }
    )

    report.insert(
        7,
        {
            "Check":
                "Median resolution time",

            "Issue_Count":
                0,

            "Details":
                f"{median_resolution:.2f} hours for closed tickets."
        }
    )

    quality_report = pd.DataFrame(
        report,

        columns=[
            "Check",
            "Issue_Count",
            "Details"
        ]
    )

    return df, quality_report


# MAIN

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Clean IT Helpdesk ticket data."
        )
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Input CSV/XLSX file."
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output cleaned CSV."
    )

    parser.add_argument(
        "--report",
        type=Path,
        default=DEFAULT_REPORT,
        help="Output data quality report."
    )

    args = parser.parse_args()

    print("=" * 65)

    print(
        "IT HELPDESK TICKET INTELLIGENCE "
        "- DATA CLEANING"
    )

    print("=" * 65)

    print(
        f"Input: {args.input}"
    )
    # Load

    raw_df = load_file(
        args.input
    )
    # Clean

    cleaned_df, report_df = clean_data(
        raw_df
    )

    # Create output directories

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    args.report.parent.mkdir(
        parents=True,
        exist_ok=True
    )

 
    # Save


    cleaned_df.to_csv(
        args.output,
        index=False
    )

    report_df.to_csv(
        args.report,
        index=False
    )

    # Print summary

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

    print("=" * 65)

    print(
        "DATA CLEANING COMPLETED SUCCESSFULLY"
    )

    print("=" * 65)


if __name__ == "__main__":
    main()
