"""
IT Helpdesk Ticket Intelligence
Exploratory Data Analysis (EDA)

Input:
    data/processed/cleaned_tickets.csv

Output:
    data/processed/eda/
        dataset_summary.csv
        missing_values.csv
        category_analysis.csv
        sub_category_analysis.csv
        priority_analysis.csv
        region_analysis.csv
        country_analysis.csv
        account_analysis.csv
        project_analysis.csv
        department_analysis.csv
        assignment_group_analysis.csv
        monthly_analysis.csv
        resolution_analysis.csv
        sla_analysis.csv
        category_resolution_analysis.csv
        recurring_issues.csv
        top_resolutions.csv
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

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "eda"
)

# LOAD DATA

def load_data(path):
    """Load cleaned ticket data."""

    if not path.exists():
        raise FileNotFoundError(
            f"\nInput file not found:\n{path}\n\n"
            "Run data_cleaning.py first."
        )

    print(f"Loading dataset:")
    print(path)

    df = pd.read_csv(path)

    print(f"Loaded {len(df):,} rows.")
    print(f"Columns: {len(df.columns)}")

    return df

# PREPARE DATA

def prepare_data(df):
    """Prepare dates and numeric fields for analysis."""

    # Dates
    if "Created_Date" in df.columns:
        df["Created_Date"] = pd.to_datetime(
            df["Created_Date"],
            errors="coerce"
        )

    if "Closed_Date" in df.columns:
        df["Closed_Date"] = pd.to_datetime(
            df["Closed_Date"],
            errors="coerce"
        )

    # Resolution time
    if "Resolution_Time_Hours" in df.columns:
        df["Resolution_Time_Hours"] = pd.to_numeric(
            df["Resolution_Time_Hours"],
            errors="coerce"
        )

    # Clean string columns
    string_columns = [
        "Region",
        "Country",
        "Account",
        "Project",
        "Department",
        "Category",
        "Sub_Category",
        "Priority",
        "Assignment_Group",
        "Assigned_Engineer",
        "Closure_Code",
        "SLA_Status",
    ]

    for column in string_columns:

        if column in df.columns:

            df[column] = (
                df[column]
                .fillna("Unknown")
                .astype(str)
                .str.strip()
            )

    return df

# SAVE CSV

def save_csv(df, output_dir, filename):
    """Save dataframe as CSV."""

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    path = output_dir / filename

    df.to_csv(
        path,
        index=False
    )

    print(f"Created: {path}")

    return path

# DATASET SUMMARY

def dataset_summary(df):

    total_tickets = len(df)
    total_columns = len(df.columns)

    unique_tickets = (
        df["Ticket_ID"].nunique()
        if "Ticket_ID" in df.columns
        else np.nan
    )

    if "Closed_Date" in df.columns:
        closed_tickets = int(
            df["Closed_Date"].notna().sum()
        )
        open_tickets = int(
            df["Closed_Date"].isna().sum()
        )
    else:
        closed_tickets = np.nan
        open_tickets = np.nan

    if "Resolution_Time_Hours" in df.columns:

        resolution = (
            df["Resolution_Time_Hours"]
            .dropna()
        )

        average_resolution = (
            resolution.mean()
            if len(resolution) > 0
            else np.nan
        )

        median_resolution = (
            resolution.median()
            if len(resolution) > 0
            else np.nan
        )

        min_resolution = (
            resolution.min()
            if len(resolution) > 0
            else np.nan
        )

        max_resolution = (
            resolution.max()
            if len(resolution) > 0
            else np.nan
        )

    else:

        average_resolution = np.nan
        median_resolution = np.nan
        min_resolution = np.nan
        max_resolution = np.nan

    # SLA
    if "SLA_Status" in df.columns:

        sla = (
            df["SLA_Status"]
            .astype(str)
            .str.lower()
        )

        met = int(
            sla.isin(["met", "within sla", "passed"]).sum()
        )

        total_sla = int(
            sla.notna().sum()
        )

        sla_compliance = (
            met / total_sla * 100
            if total_sla > 0
            else np.nan
        )

    else:

        met = np.nan
        sla_compliance = np.nan

    summary = pd.DataFrame([
        {
            "Metric": "Total Tickets",
            "Value": total_tickets
        },
        {
            "Metric": "Total Columns",
            "Value": total_columns
        },
        {
            "Metric": "Unique Ticket IDs",
            "Value": unique_tickets
        },
        {
            "Metric": "Closed Tickets",
            "Value": closed_tickets
        },
        {
            "Metric": "Open Tickets",
            "Value": open_tickets
        },
        {
            "Metric": "Average Resolution Time Hours",
            "Value": round(average_resolution, 2)
            if pd.notna(average_resolution)
            else np.nan
        },
        {
            "Metric": "Median Resolution Time Hours",
            "Value": round(median_resolution, 2)
            if pd.notna(median_resolution)
            else np.nan
        },
        {
            "Metric": "Minimum Resolution Time Hours",
            "Value": round(min_resolution, 2)
            if pd.notna(min_resolution)
            else np.nan
        },
        {
            "Metric": "Maximum Resolution Time Hours",
            "Value": round(max_resolution, 2)
            if pd.notna(max_resolution)
            else np.nan
        },
        {
            "Metric": "SLA Met Tickets",
            "Value": met
        },
        {
            "Metric": "SLA Compliance Percentage",
            "Value": round(sla_compliance, 2)
            if pd.notna(sla_compliance)
            else np.nan
        },
    ])

    return summary

# MISSING VALUES

def missing_value_analysis(df):

    result = pd.DataFrame({
        "Column": df.columns,
        "Missing_Count": [
            df[column].isna().sum()
            for column in df.columns
        ]
    })

    result["Missing_Percentage"] = (
        result["Missing_Count"]
        / len(df)
        * 100
    )

    result = result.sort_values(
        "Missing_Count",
        ascending=False
    )

    return result


# GENERIC CATEGORY ANALYSIS

def categorical_analysis(df, column):

    if column not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby(column, dropna=False)
        .agg(
            Ticket_Count=(
                "Ticket_ID",
                "count"
            )
        )
        .reset_index()
    )

    result["Percentage"] = (
        result["Ticket_Count"]
        / len(df)
        * 100
    )

    result = result.sort_values(
        "Ticket_Count",
        ascending=False
    )

    return result


# PRIORITY ANALYSIS

def priority_analysis(df):

    if "Priority" not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby("Priority")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            )
        )
        .reset_index()
    )

    result["Percentage"] = (
        result["Ticket_Count"]
        / len(df)
        * 100
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )

# REGION ANALYSIS

def region_analysis(df):

    if "Region" not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby("Region")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            )
        )
        .reset_index()
    )

    # SLA
    if "SLA_Status" in df.columns:

        sla = (
            df.assign(
                SLA_Met=df["SLA_Status"]
                .astype(str)
                .str.lower()
                .isin([
                    "met",
                    "within sla",
                    "passed"
                ])
            )
            .groupby("Region")
            .agg(
                SLA_Met_Count=("SLA_Met", "sum"),
                SLA_Total=("SLA_Met", "count")
            )
            .reset_index()
        )

        result = result.merge(
            sla,
            on="Region",
            how="left"
        )

        result["SLA_Compliance_Percentage"] = (
            result["SLA_Met_Count"]
            / result["SLA_Total"]
            * 100
        )

    result["Percentage"] = (
        result["Ticket_Count"]
        / len(df)
        * 100
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )

# COUNTRY ANALYSIS

def country_analysis(df):

    if "Country" not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby("Country")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            )
        )
        .reset_index()
    )

    result["Percentage"] = (
        result["Ticket_Count"]
        / len(df)
        * 100
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )

# ACCOUNT ANALYSIS

def account_analysis(df):

    if "Account" not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby("Account")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            )
        )
        .reset_index()
    )

    result["Percentage"] = (
        result["Ticket_Count"]
        / len(df)
        * 100
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )

# PROJECT ANALYSIS

def project_analysis(df):

    if "Project" not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby("Project")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            )
        )
        .reset_index()
    )

    result["Percentage"] = (
        result["Ticket_Count"]
        / len(df)
        * 100
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )

# DEPARTMENT ANALYSIS

def department_analysis(df):

    if "Department" not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby("Department")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            )
        )
        .reset_index()
    )

    result["Percentage"] = (
        result["Ticket_Count"]
        / len(df)
        * 100
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )

# ASSIGNMENT GROUP ANALYSIS

def assignment_group_analysis(df):

    if "Assignment_Group" not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby("Assignment_Group")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            )
        )
        .reset_index()
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )

# MONTHLY ANALYSIS

def monthly_analysis(df):

    if "Created_Date" not in df.columns:
        return pd.DataFrame()

    temp = df[
        df["Created_Date"].notna()
    ].copy()

    temp["Month"] = (
        temp["Created_Date"]
        .dt.to_period("M")
        .astype(str)
    )

    result = (
        temp.groupby("Month")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            )
        )
        .reset_index()
    )

    return result.sort_values("Month")

# RESOLUTION ANALYSIS

def resolution_analysis(df):

    if "Resolution_Time_Hours" not in df.columns:
        return pd.DataFrame()

    resolution = (
        df["Resolution_Time_Hours"]
        .dropna()
    )

    if resolution.empty:
        return pd.DataFrame()

    statistics = [
        {
            "Metric": "Count",
            "Value": resolution.count()
        },
        {
            "Metric": "Mean",
            "Value": resolution.mean()
        },
        {
            "Metric": "Median",
            "Value": resolution.median()
        },
        {
            "Metric": "Minimum",
            "Value": resolution.min()
        },
        {
            "Metric": "Maximum",
            "Value": resolution.max()
        },
        {
            "Metric": "25th Percentile",
            "Value": resolution.quantile(0.25)
        },
        {
            "Metric": "75th Percentile",
            "Value": resolution.quantile(0.75)
        },
        {
            "Metric": "90th Percentile",
            "Value": resolution.quantile(0.90)
        },
        {
            "Metric": "95th Percentile",
            "Value": resolution.quantile(0.95)
        },
        {
            "Metric": "99th Percentile",
            "Value": resolution.quantile(0.99)
        },
    ]

    result = pd.DataFrame(statistics)

    result["Value"] = result["Value"].round(2)

    return result

# SLA ANALYSIS

def sla_analysis(df):

    if "SLA_Status" not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby("SLA_Status")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            )
        )
        .reset_index()
    )

    result["Percentage"] = (
        result["Ticket_Count"]
        / len(df)
        * 100
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )

# CATEGORY + RESOLUTION ANALYSIS

def category_resolution_analysis(df):

    if (
        "Category" not in df.columns
        or "Resolution_Time_Hours" not in df.columns
    ):
        return pd.DataFrame()

    result = (
        df.groupby("Category")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            ),
            Median_Resolution_Hours=(
                "Resolution_Time_Hours",
                "median"
            ),
            Minimum_Resolution_Hours=(
                "Resolution_Time_Hours",
                "min"
            ),
            Maximum_Resolution_Hours=(
                "Resolution_Time_Hours",
                "max"
            )
        )
        .reset_index()
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )

# TOP RESOLUTIONS
def top_resolutions(df):

    if "Resolution_Description" not in df.columns:
        return pd.DataFrame()

    temp = df[
        df["Resolution_Description"].notna()
    ].copy()

    temp["Resolution_Description"] = (
        temp["Resolution_Description"]
        .astype(str)
        .str.strip()
    )

    temp = temp[
        temp["Resolution_Description"] != ""
    ]

    result = (
        temp.groupby("Resolution_Description")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            )
        )
        .reset_index()
    )

    result = result.sort_values(
        "Ticket_Count",
        ascending=False
    )

    return result.head(100)

# RECURRING ISSUES

def recurring_issues(df):

    if "Issue_Description" not in df.columns:
        return pd.DataFrame()

    temp = df[
        df["Issue_Description"].notna()
    ].copy()

    temp["Issue_Description"] = (
        temp["Issue_Description"]
        .astype(str)
        .str.strip()
    )

    temp = temp[
        temp["Issue_Description"] != ""
    ]

    result = (
        temp.groupby("Issue_Description")
        .agg(
            Frequency=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            )
        )
        .reset_index()
    )

    result = result.sort_values(
        "Frequency",
        ascending=False
    )

    # Only recurring issues
    result = result[
        result["Frequency"] > 1
    ]

    return result.head(100)

# TOP SUB-CATEGORIES

def sub_category_analysis(df):

    if "Sub_Category" not in df.columns:
        return pd.DataFrame()

    result = (
        df.groupby("Sub_Category")
        .agg(
            Ticket_Count=("Ticket_ID", "count"),
            Average_Resolution_Hours=(
                "Resolution_Time_Hours",
                "mean"
            )
        )
        .reset_index()
    )

    result["Percentage"] = (
        result["Ticket_Count"]
        / len(df)
        * 100
    )

    return result.sort_values(
        "Ticket_Count",
        ascending=False
    )


# CONSOLE REPORT

def print_console_report(df):

    print("\n")
    print("=" * 70)
    print("IT HELPDESK TICKET INTELLIGENCE - EDA")
    print("=" * 70)

    print("\nDATASET")
    print("-" * 70)

    print(f"Total tickets : {len(df):,}")
    print(f"Columns       : {len(df.columns):,}")

    if "Ticket_ID" in df.columns:
        print(
            f"Unique tickets: "
            f"{df['Ticket_ID'].nunique():,}"
        )

    # Categories

    if "Category" in df.columns:

        print("\nTOP CATEGORIES")
        print("-" * 70)

        category_counts = (
            df["Category"]
            .value_counts()
            .head(10)
        )

        for category, count in category_counts.items():

            percentage = (
                count / len(df) * 100
            )

            print(
                f"{str(category):30} "
                f"{count:6,} "
                f"({percentage:5.2f}%)"
            )

    # Regions

    if "Region" in df.columns:

        print("\nREGION ANALYSIS")
        print("-" * 70)

        regions = (
            df.groupby("Region")
            .size()
            .sort_values(ascending=False)
        )

        for region, count in regions.items():

            print(
                f"{str(region):20} "
                f"{count:6,}"
            )

    # Departments

    if "Department" in df.columns:

        print("\nDEPARTMENT ANALYSIS")
        print("-" * 70)

        departments = (
            df["Department"]
            .value_counts()
        )

        for department, count in departments.items():

            print(
                f"{str(department):20} "
                f"{count:6,}"
            )

    # Resolution

    if "Resolution_Time_Hours" in df.columns:

        resolution = (
            df["Resolution_Time_Hours"]
            .dropna()
        )

        if not resolution.empty:

            print("\nRESOLUTION TIME")
            print("-" * 70)

            print(
                f"Average : {resolution.mean():.2f} hours"
            )

            print(
                f"Median  : {resolution.median():.2f} hours"
            )

            print(
                f"P90     : {resolution.quantile(0.90):.2f} hours"
            )

            print(
                f"P95     : {resolution.quantile(0.95):.2f} hours"
            )

            print(
                f"Maximum : {resolution.max():.2f} hours"
            )

    # SLA

    if "SLA_Status" in df.columns:

        print("\nSLA ANALYSIS")
        print("-" * 70)

        sla = (
            df["SLA_Status"]
            .value_counts()
        )

        for status, count in sla.items():

            percentage = (
                count / len(df) * 100
            )

            print(
                f"{str(status):20} "
                f"{count:6,} "
                f"({percentage:5.2f}%)"
            )

    # Priority

    if "Priority" in df.columns:

        print("\nPRIORITY ANALYSIS")
        print("-" * 70)

        priorities = (
            df["Priority"]
            .value_counts()
        )

        for priority, count in priorities.items():

            percentage = (
                count / len(df) * 100
            )

            print(
                f"{str(priority):20} "
                f"{count:6,} "
                f"({percentage:5.2f}%)"
            )

    print("\n")
    print("=" * 70)


# MAIN

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Perform EDA on cleaned IT Helpdesk ticket data."
        )
    )

    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
        help="Path to cleaned ticket CSV."
    )

    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="Output directory for EDA results."
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output)

    # Load

    df = load_data(input_path)

    # Prepare

    df = prepare_data(df)

    # Console report

    print_console_report(df)

    # Generate analyses

    print("\nGenerating EDA reports...")
    print("-" * 70)

    analyses = {
        "dataset_summary.csv":
            dataset_summary(df),

        "missing_values.csv":
            missing_value_analysis(df),

        "category_analysis.csv":
            categorical_analysis(
                df,
                "Category"
            ),

        "sub_category_analysis.csv":
            sub_category_analysis(df),

        "priority_analysis.csv":
            priority_analysis(df),

        "region_analysis.csv":
            region_analysis(df),

        "country_analysis.csv":
            country_analysis(df),

        "account_analysis.csv":
            account_analysis(df),

        "project_analysis.csv":
            project_analysis(df),

        "department_analysis.csv":
            department_analysis(df),

        "assignment_group_analysis.csv":
            assignment_group_analysis(df),

        "monthly_analysis.csv":
            monthly_analysis(df),

        "resolution_analysis.csv":
            resolution_analysis(df),

        "sla_analysis.csv":
            sla_analysis(df),

        "category_resolution_analysis.csv":
            category_resolution_analysis(df),

        "top_resolutions.csv":
            top_resolutions(df),

        "recurring_issues.csv":
            recurring_issues(df),
    }

    # Save results

    created = 0

    for filename, result in analyses.items():

        if result is not None and not result.empty:

            save_csv(
                result,
                output_dir,
                filename
            )

            created += 1

    # Final message
    print("\n")
    print("=" * 70)
    print("EDA COMPLETED")
    print("=" * 70)

    print(
        f"Reports created: {created}"
    )

    print(
        f"Output directory:\n{output_dir}"
    )

    print("\nNext step:")
    print(
        "Use the EDA results to design the MySQL database "
        "schema and analytics queries."
    )

    print("=" * 70)

# ENTRY POINT

if __name__ == "__main__":
    main()
