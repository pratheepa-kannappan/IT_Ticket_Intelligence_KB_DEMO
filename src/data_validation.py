"""
IT Helpdesk Ticket Intelligence
Data Validation

Purpose:
    Validate the cleaned IT Helpdesk ticket dataset before it is
    loaded into MySQL and used for analytics, Power BI, KB generation,
    and semantic search.

Input:
    data/processed/cleaned_tickets.csv

Output:
    data/processed/data_validation_report.csv
    data/processed/validation_summary.txt
"""

from pathlib import Path
import argparse
import pandas as pd
import numpy as np

# PROJECT PATHS

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "cleaned_tickets.csv"
)

DEFAULT_REPORT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "data_validation_report.csv"
)

DEFAULT_SUMMARY = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "validation_summary.txt"
)


# EXPECTED COLUMNS

EXPECTED_COLUMNS = [
    "Ticket_ID",
    "Created_Date",
    "Closed_Date",
    "Region",
    "Country",
    "Account",
    "Project",
    "Department",
    "Employee_ID",
    "Category",
    "Sub_Category",
    "Priority",
    "Assignment_Group",
    "Assigned_Engineer",
    "Issue_Description",
    "Root_Cause",
    "Resolution_Description",
    "Closure_Code",
    "Resolution_Time_Hours",
    "SLA_Status",
]

# REQUIRED COLUMNS
REQUIRED_COLUMNS = [
    "Ticket_ID",
    "Created_Date",
    "Category",
    "Priority",
    "Issue_Description",
]

# LOAD DATA

def load_data(path):
    """
    Load cleaned CSV file.
    """

    if not path.exists():
        raise FileNotFoundError(
            f"\nInput file not found:\n{path}\n\n"
            "Run data_cleaning.py first."
        )

    print(f"Loading cleaned dataset:")
    print(path)

    df = pd.read_csv(path)

    print(f"Loaded {len(df):,} rows.")
    print(f"Columns: {len(df.columns)}")

    return df


# VALIDATION HELPER

def add_check(
    results,
    check_name,
    status,
    value,
    expected,
    details=""
):
    """
    Add one validation result.
    """

    results.append({
        "Check": check_name,
        "Status": status,
        "Actual_Value": value,
        "Expected": expected,
        "Details": details
    })


# 1. DATASET SIZE

def validate_dataset_size(df, results):

    row_count = len(df)
    column_count = len(df.columns)

    add_check(
        results,
        "Dataset has rows",
        "PASS" if row_count > 0 else "FAIL",
        row_count,
        "> 0",
        "Dataset must contain at least one ticket."
    )

    add_check(
        results,
        "Dataset has columns",
        "PASS" if column_count > 0 else "FAIL",
        column_count,
        "> 0",
        "Dataset must contain columns."
    )

# 2. COLUMN VALIDATION

def validate_columns(df, results):

    actual_columns = set(df.columns)
    expected_columns = set(EXPECTED_COLUMNS)

    missing_columns = sorted(
        expected_columns - actual_columns
    )

    unexpected_columns = sorted(
        actual_columns - expected_columns
    )

    if missing_columns:
        add_check(
            results,
            "Expected columns",
            "FAIL",
            len(missing_columns),
            0,
            f"Missing columns: {missing_columns}"
        )
    else:
        add_check(
            results,
            "Expected columns",
            "PASS",
            0,
            0,
            "All expected columns are present."
        )

    if unexpected_columns:
        add_check(
            results,
            "Unexpected columns",
            "WARNING",
            len(unexpected_columns),
            0,
            f"Additional columns: {unexpected_columns}"
        )
    else:
        add_check(
            results,
            "Unexpected columns",
            "PASS",
            0,
            0,
            "No unexpected columns found."
        )

# 3. REQUIRED COLUMNS

def validate_required_columns(df, results):

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing:

        add_check(
            results,
            "Required columns",
            "FAIL",
            len(missing),
            0,
            f"Missing required columns: {missing}"
        )

    else:

        add_check(
            results,
            "Required columns",
            "PASS",
            0,
            0,
            "All required columns are present."
        )


# 4. TICKET ID VALIDATION

def validate_ticket_ids(df, results):

    if "Ticket_ID" not in df.columns:
        return

    missing_ids = int(
        df["Ticket_ID"]
        .isna()
        .sum()
    )

    duplicate_ids = int(
        df["Ticket_ID"]
        .duplicated()
        .sum()
    )

    unique_ids = int(
        df["Ticket_ID"]
        .nunique()
    )

    add_check(
        results,
        "Missing Ticket_ID",
        "PASS" if missing_ids == 0 else "FAIL",
        missing_ids,
        0,
        "Every ticket should have a Ticket_ID."
    )

    add_check(
        results,
        "Duplicate Ticket_ID",
        "PASS" if duplicate_ids == 0 else "FAIL",
        duplicate_ids,
        0,
        "Ticket_ID should be unique."
    )

    add_check(
        results,
        "Unique Ticket_ID count",
        "PASS",
        unique_ids,
        len(df),
        "Number of unique ticket IDs."
    )

# 5. DATE VALIDATION

def validate_dates(df, results):

    if "Created_Date" not in df.columns:
        return

    created = pd.to_datetime(
        df["Created_Date"],
        errors="coerce"
    )

    invalid_created = int(
        created.isna().sum()
    )

    add_check(
        results,
        "Invalid Created_Date",
        "PASS" if invalid_created == 0 else "FAIL",
        invalid_created,
        0,
        "Created_Date must contain valid dates."
    )

    if "Closed_Date" not in df.columns:
        return

    closed = pd.to_datetime(
        df["Closed_Date"],
        errors="coerce"
    )

    invalid_closed = int(
        (
            df["Closed_Date"].notna()
            & closed.isna()
        ).sum()
    )

    add_check(
        results,
        "Invalid Closed_Date",
        "PASS" if invalid_closed == 0 else "FAIL",
        invalid_closed,
        0,
        "Non-empty Closed_Date values must be valid dates."
    )

    open_tickets = int(
        closed.isna().sum()
    )

    closed_tickets = int(
        closed.notna().sum()
    )

    add_check(
        results,
        "Open tickets",
        "PASS",
        open_tickets,
        ">= 0",
        "Tickets without Closed_Date are treated as open."
    )

    add_check(
        results,
        "Closed tickets",
        "PASS",
        closed_tickets,
        ">= 0",
        "Tickets with Closed_Date are treated as closed."
    )

    # Created date must not be after Closed date
    valid_dates = (
        created.notna()
        & closed.notna()
    )

    invalid_order = int(
        (
            valid_dates
            & (closed < created)
        ).sum()
    )

    add_check(
        results,
        "Date chronology",
        "PASS" if invalid_order == 0 else "FAIL",
        invalid_order,
        0,
        "Closed_Date must not be earlier than Created_Date."
    )

# 6. OPEN / CLOSED STATUS VALIDATION

def validate_status(df, results):

    if "Closed_Date" not in df.columns:
        return

    closed_date = pd.to_datetime(
        df["Closed_Date"],
        errors="coerce"
    )

    expected_closed = closed_date.notna()
    expected_open = closed_date.isna()

    closed_count = int(expected_closed.sum())
    open_count = int(expected_open.sum())

    add_check(
        results,
        "Closed ticket count",
        "PASS",
        closed_count,
        "Closed_Date is present",
        "Closed tickets have a closure date."
    )

    add_check(
        results,
        "Open ticket count",
        "PASS",
        open_count,
        "Closed_Date is missing",
        "Open tickets do not have a closure date."
    )

# 7. RESOLUTION TIME VALIDATION

def validate_resolution_time(df, results):

    if "Resolution_Time_Hours" not in df.columns:
        add_check(
            results,
            "Resolution_Time_Hours column",
            "WARNING",
            0,
            "Column should exist",
            "Resolution time column is missing."
        )
        return

    resolution = pd.to_numeric(
        df["Resolution_Time_Hours"],
        errors="coerce"
    )

    negative_resolution = int(
        (resolution < 0).sum()
    )

    add_check(
        results,
        "Negative resolution times",
        "PASS" if negative_resolution == 0 else "FAIL",
        negative_resolution,
        0,
        "Resolution time cannot be negative."
    )

    # Extremely high resolution times
    extreme_resolution = int(
        (resolution > 720).sum()
    )

    add_check(
        results,
        "Extreme resolution times",
        "PASS" if extreme_resolution == 0 else "WARNING",
        extreme_resolution,
        0,
        "Resolution time greater than 30 days should be reviewed."
    )

    missing_resolution = int(
        resolution.isna().sum()
    )

    add_check(
        results,
        "Missing resolution time",
        "PASS",
        missing_resolution,
        "Allowed for open tickets",
        "Open tickets normally do not have final resolution time."
    )

    if "Closed_Date" in df.columns:

        closed_date = pd.to_datetime(
            df["Closed_Date"],
            errors="coerce"
        )

        open_mask = closed_date.isna()

        open_with_resolution = int(
            (
                open_mask
                & resolution.notna()
            ).sum()
        )

        add_check(
            results,
            "Open tickets with resolution time",
            "WARNING" if open_with_resolution > 0 else "PASS",
            open_with_resolution,
            0,
            "Open tickets normally should not have final resolution time."
        )

# 8. SLA VALIDATION

def validate_sla(df, results):

    if "SLA_Status" not in df.columns:
        add_check(
            results,
            "SLA_Status column",
            "WARNING",
            0,
            "Column should exist",
            "SLA_Status column is missing."
        )
        return

    valid_sla_values = {
        "Met",
        "Breached",
        "Pending"
    }

    actual_values = set(
        df["SLA_Status"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    unexpected = sorted(
        actual_values - valid_sla_values
    )

    if unexpected:

        add_check(
            results,
            "SLA status values",
            "WARNING",
            len(unexpected),
            0,
            f"Unexpected SLA values: {unexpected}"
        )

    else:

        add_check(
            results,
            "SLA status values",
            "PASS",
            len(actual_values),
            "Met / Breached / Pending",
            "SLA values are standardized."
        )

# 9. CATEGORY VALIDATION

def validate_categories(df, results):

    if "Category" not in df.columns:
        return

    missing = int(
        df["Category"]
        .isna()
        .sum()
    )

    unique_categories = int(
        df["Category"]
        .nunique()
    )

    add_check(
        results,
        "Missing Category",
        "PASS" if missing == 0 else "WARNING",
        missing,
        0,
        "Category should normally be populated."
    )

    add_check(
        results,
        "Unique Categories",
        "PASS",
        unique_categories,
        "> 0",
        "Number of ticket categories."
    )

# 10. PRIORITY VALIDATION

def validate_priority(df, results):

    if "Priority" not in df.columns:
        return

    missing = int(
        df["Priority"]
        .isna()
        .sum()
    )

    expected_priorities = {
        "P1-Critical",
        "P2-High",
        "P3-Medium",
        "P4-Low"
    }

    actual_priorities = set(
        df["Priority"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    unexpected = sorted(
        actual_priorities - expected_priorities
    )

    add_check(
        results,
        "Missing Priority",
        "PASS" if missing == 0 else "WARNING",
        missing,
        0,
        "Priority should normally be populated."
    )

    if unexpected:

        add_check(
            results,
            "Priority values",
            "WARNING",
            len(unexpected),
            0,
            f"Unexpected priorities: {unexpected}"
        )

    else:

        add_check(
            results,
            "Priority values",
            "PASS",
            len(actual_priorities),
            "P1-Critical / P2-High / P3-Medium / P4-Low",
            "Priority values are standardized."
        )

# 11. ISSUE DESCRIPTION VALIDATION

def validate_issue_description(df, results):

    if "Issue_Description" not in df.columns:
        return

    missing = int(
        df["Issue_Description"]
        .isna()
        .sum()
    )

    empty = int(
        (
            df["Issue_Description"]
            .fillna("")
            .astype(str)
            .str.strip()
            .eq("")
        ).sum()
    )

    add_check(
        results,
        "Missing Issue_Description",
        "PASS" if missing == 0 else "WARNING",
        missing,
        0,
        "Every ticket should ideally have an issue description."
    )

    add_check(
        results,
        "Empty Issue_Description",
        "PASS" if empty == 0 else "WARNING",
        empty,
        0,
        "Issue description should not be empty."
    )

# 12. CLOSED TICKET RESOLUTION VALIDATION

def validate_closed_ticket_resolution(df, results):

    if (
        "Closed_Date" not in df.columns
        or "Resolution_Description" not in df.columns
    ):
        return

    closed_date = pd.to_datetime(
        df["Closed_Date"],
        errors="coerce"
    )

    closed_mask = closed_date.notna()

    closed_without_resolution = int(
        (
            closed_mask
            & (
                df["Resolution_Description"]
                .isna()
            )
        ).sum()
    )

    add_check(
        results,
        "Closed tickets without resolution",
        "WARNING" if closed_without_resolution > 0 else "PASS",
        closed_without_resolution,
        0,
        "Closed tickets should ideally contain a resolution description."
    )

# 13. MISSING VALUE SUMMARY

def validate_missing_values(df, results):

    missing_total = int(
        df.isna().sum().sum()
    )

    columns_with_missing = int(
        (
            df.isna().sum() > 0
        ).sum()
    )

    add_check(
        results,
        "Total missing values",
        "PASS",
        missing_total,
        "Review",
        "Total NaN values across the dataset."
    )

    add_check(
        results,
        "Columns containing missing values",
        "PASS",
        columns_with_missing,
        "Review",
        "Number of columns containing at least one missing value."
    )

# 14. EXACT DUPLICATE ROWS

def validate_duplicate_rows(df, results):

    duplicates = int(
        df.duplicated()
        .sum()
    )

    add_check(
        results,
        "Exact duplicate rows",
        "PASS" if duplicates == 0 else "WARNING",
        duplicates,
        0,
        "Exact duplicate records should normally be removed."
    )

# 15. CATEGORICAL SUMMARY

def print_dataset_summary(df):

    print("\n")
    print("=" * 65)
    print("DATASET SUMMARY")
    print("=" * 65)

    print(f"Total tickets       : {len(df):,}")
    print(f"Total columns       : {len(df.columns):,}")

    if "Ticket_ID" in df.columns:
        print(
            f"Unique Ticket IDs   : "
            f"{df['Ticket_ID'].nunique():,}"
        )

    if "Closed_Date" in df.columns:

        closed_date = pd.to_datetime(
            df["Closed_Date"],
            errors="coerce"
        )

        closed = int(closed_date.notna().sum())
        open_count = int(closed_date.isna().sum())

        print(f"Closed tickets      : {closed:,}")
        print(f"Open tickets        : {open_count:,}")

    if "Resolution_Time_Hours" in df.columns:

        resolution = pd.to_numeric(
            df["Resolution_Time_Hours"],
            errors="coerce"
        )

        valid_resolution = resolution.dropna()

        if len(valid_resolution) > 0:

            print(
                f"Average resolution : "
                f"{valid_resolution.mean():.2f} hours"
            )

            print(
                f"Median resolution  : "
                f"{valid_resolution.median():.2f} hours"
            )

    if "SLA_Status" in df.columns:

        print("\nSLA Distribution")
        print("-" * 65)

        sla_counts = (
            df["SLA_Status"]
            .value_counts(dropna=False)
        )

        for status, count in sla_counts.items():

            percentage = (
                count / len(df)
            ) * 100

            print(
                f"{str(status):15} "
                f"{count:6,} "
                f"({percentage:.2f}%)"
            )

    if "Priority" in df.columns:

        print("\nPriority Distribution")
        print("-" * 65)

        for priority, count in (
            df["Priority"]
            .value_counts(dropna=False)
            .items()
        ):

            print(
                f"{str(priority):20} "
                f"{count:6,}"
            )

    if "Category" in df.columns:

        print("\nTop Categories")
        print("-" * 65)

        for category, count in (
            df["Category"]
            .value_counts()
            .head(10)
            .items()
        ):

            print(
                f"{str(category):30} "
                f"{count:6,}"
            )

# 16. OVERALL VALIDATION RESULT

def determine_overall_status(results):

    statuses = [
        result["Status"]
        for result in results
    ]

    if "FAIL" in statuses:
        return "FAILED"

    if "WARNING" in statuses:
        return "PASSED WITH WARNINGS"

    return "PASSED"

# 17. SAVE REPORT

def save_report(results, report_path):

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    report_df = pd.DataFrame(results)

    report_df.to_csv(
        report_path,
        index=False
    )

    return report_df



# 18. SAVE SUMMARY

def save_summary(
    df,
    results,
    overall_status,
    summary_path
):

    summary_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fail_count = sum(
        r["Status"] == "FAIL"
        for r in results
    )

    warning_count = sum(
        r["Status"] == "WARNING"
        for r in results
    )

    pass_count = sum(
        r["Status"] == "PASS"
        for r in results
    )

    lines = []

    lines.append(
        "IT HELPDESK TICKET INTELLIGENCE - DATA VALIDATION"
    )

    lines.append("=" * 60)

    lines.append(
        f"Overall Status: {overall_status}"
    )

    lines.append("")

    lines.append(
        f"Total Rows: {len(df):,}"
    )

    lines.append(
        f"Total Columns: {len(df.columns):,}"
    )

    lines.append("")

    lines.append(
        f"PASS checks: {pass_count}"
    )

    lines.append(
        f"WARNING checks: {warning_count}"
    )

    lines.append(
        f"FAIL checks: {fail_count}"
    )

    lines.append("")

    lines.append("=" * 60)

    lines.append("CHECK RESULTS")

    lines.append("=" * 60)

    for result in results:

        lines.append(
            f"{result['Status']:8} | "
            f"{result['Check']}"
        )

        if result["Details"]:

            lines.append(
                f"         {result['Details']}"
            )

    summary_path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

# MAIN VALIDATION FUNCTION

def validate_data(df):

    results = []

    print("\n")
    print("=" * 65)
    print("IT HELPDESK TICKET INTELLIGENCE - DATA VALIDATION")
    print("=" * 65)

    # Basic validation
    validate_dataset_size(
        df,
        results
    )

    validate_columns(
        df,
        results
    )

    validate_required_columns(
        df,
        results
    )

    # Ticket validation
    validate_ticket_ids(
        df,
        results
    )

    # Date validation
    validate_dates(
        df,
        results
    )

    validate_status(
        df,
        results
    )

    # Resolution validation
    validate_resolution_time(
        df,
        results
    )

    # SLA validation
    validate_sla(
        df,
        results
    )

    # Category / priority
    validate_categories(
        df,
        results
    )

    validate_priority(
        df,
        results
    )

    # Description validation
    validate_issue_description(
        df,
        results
    )

    # Closed ticket resolution
    validate_closed_ticket_resolution(
        df,
        results
    )

    # Missing values
    validate_missing_values(
        df,
        results
    )

    # Duplicate rows
    validate_duplicate_rows(
        df,
        results
    )

    return results

# MAIN

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Validate cleaned IT Helpdesk ticket data."
        )
    )

    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
        help="Path to cleaned CSV file."
    )

    parser.add_argument(
        "--report",
        default=str(DEFAULT_REPORT),
        help="Path to validation report."
    )

    parser.add_argument(
        "--summary",
        default=str(DEFAULT_SUMMARY),
        help="Path to validation summary."
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    report_path = Path(args.report)
    summary_path = Path(args.summary)

    # Load

    df = load_data(
        input_path
    )

    # Validate

    results = validate_data(
        df
    )

    # Overall result

    overall_status = determine_overall_status(
        results
    )

    # Save report

    report_df = save_report(
        results,
        report_path
    )

    # Save summary

    save_summary(
        df,
        results,
        overall_status,
        summary_path
    )

    
    # Print summary
    

    print_dataset_summary(
        df
    )

    print("\n")
    print("=" * 65)
    print("VALIDATION RESULT")
    print("=" * 65)

    print(
        f"Overall Status : {overall_status}"
    )

    print(
        f"PASS           : "
        f"{sum(r['Status'] == 'PASS' for r in results)}"
    )

    print(
        f"WARNING        : "
        f"{sum(r['Status'] == 'WARNING' for r in results)}"
    )

    print(
        f"FAIL           : "
        f"{sum(r['Status'] == 'FAIL' for r in results)}"
    )

    print("\nReports created:")

    print(
        f"Validation report : {report_path}"
    )

    print(
        f"Validation summary: {summary_path}"
    )

    print("=" * 65)


    # Exit with error if validation failed

    if overall_status == "FAILED":

        print(
            "\nWARNING: Data validation failed."
        )

        print(
            "Fix the failed checks before loading "
            "the data into MySQL."
        )

    else:

        print(
            "\nData validation completed successfully."
        )

        print(
            "The dataset is ready for the next stage."
        )

# ENTRY POINT

if __name__ == "__main__":
    main()
