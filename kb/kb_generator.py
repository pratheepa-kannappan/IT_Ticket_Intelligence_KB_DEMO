"""
IT Helpdesk Ticket Intelligence KB
==================================

KB Generator

Purpose:
    Convert historical closed IT helpdesk tickets from MySQL
    into KB-style articles.

Input:
    MySQL tickets table

Output:
    kb/kb_articles.csv

The generated KB articles contain:
    - KB ID
    - Title
    - Problem
    - Symptoms
    - Possible Cause
    - Resolution
    - Process
    - Category
    - Sub-category
    - Issue Type
    - Region
    - Account
    - Project
    - Department
    - Priority
    - Resolution Type
    - Resolution Time
    - SLA Compliance
    - Frequency
    - Related Tickets
"""

# IMPORTS
from pathlib import Path
import os
import sys
import re
import pandas as pd
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

# PROJECT PATH
# Project structure:
#
# IT Helpdesk Ticket Intelligence KB
# │
# ├── src
# │   └── kb
# │       └── kb_generator.py
# │
# ├── kb
# │
# ├── .env
# └── ...

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENV_FILE = PROJECT_ROOT / ".env"

OUTPUT_DIR = PROJECT_ROOT / "kb"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# LOAD ENVIRONMENT VARIABLES
load_dotenv(ENV_FILE)


DB_HOST = os.getenv(
    "DB_HOST",
    "localhost"
)

DB_PORT = int(
    os.getenv(
        "DB_PORT",
        "3306"
    )
)

DB_USER = os.getenv(
    "DB_USER",
    "root"
)

DB_PASSWORD = os.getenv(
    "DB_PASSWORD",
    ""
)

DB_NAME = os.getenv(
    "DB_NAME",
    "rbac_db"
)

# CONFIGURATION
# Minimum number of tickets required to create
# a consolidated KB article.

MIN_TICKETS_FOR_KB = 3

# Maximum number of related tickets stored
# in the KB article.

MAX_RELATED_TICKETS = 20

# DATABASE CONNECTION
def connect_to_mysql():

    print()
    print("=" * 70)
    print("CONNECTING TO MYSQL")
    print("=" * 70)

    print(f"Host     : {DB_HOST}")
    print(f"Port     : {DB_PORT}")
    print(f"User     : {DB_USER}")
    print(f"Database : {DB_NAME}")

    try:

        connection = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )

        if connection.is_connected():

            print()
            print("MySQL connection successful.")

            return connection

    except Error as e:

        print()
        print("MYSQL CONNECTION FAILED")
        print(f"Error: {e}")

        sys.exit(1)

    return None

# LOAD CLOSED TICKETS
def load_closed_tickets(connection):

    print()
    print("=" * 70)
    print("LOADING CLOSED TICKETS")
    print("=" * 70)

    query = """
        SELECT

            Ticket_ID,
            Created_Date,
            Closed_Date,

            Region,
            Country,
            Account,
            Project,
            Department,

            Employee_ID,

            Category,
            Sub_Category,
            Issue_Type,
            Request_Type,

            Priority,

            Assignment_Group,
            Assigned_Engineer,

            Issue_Description,
            Root_Cause,

            Resolution_Type,
            Resolution_Description,

            Closure_Code,

            Resolution_Time_Hours,

            SLA_Status,
            Original_SLA_Status,

            Status,

            Created_Year,
            Created_Month,
            Created_Month_Name,
            Created_Week,
            Created_Year_Month,

            Resolution_Time_Bucket

        FROM tickets

        WHERE
            Status = 'Closed'

        ORDER BY
            Created_Date
    """

    cursor = connection.cursor(
        dictionary=True
    )

    cursor.execute(query)

    rows = cursor.fetchall()

    cursor.close()

    df = pd.DataFrame(rows)

    print()
    print(
        f"Closed tickets loaded: {len(df):,}"
    )

    if df.empty:

        print()
        print("WARNING: No closed tickets found.")

    return df

# CLEAN TEXT
def clean_text(value):

    if pd.isna(value):

        return ""

    text = str(value)

    # Remove multiple spaces
    text = re.sub(
        r"\s+",
        " ",
        text
    )

    # Remove leading/trailing spaces
    text = text.strip()

    return text

# FIRST NON-EMPTY VALUE
def first_valid_value(series):

    for value in series:

        value = clean_text(value)

        if value:

            return value

    return ""

# MOST COMMON VALUE
def most_common_value(series):

    values = []

    for value in series:

        value = clean_text(value)

        if value:

            values.append(value)

    if not values:

        return ""

    return (
        pd.Series(values)
        .value_counts()
        .index[0]
    )

# CREATE KB TITLE
def create_title(group):

    category = most_common_value(
        group["Category"]
    )

    sub_category = most_common_value(
        group["Sub_Category"]
    )

    issue_type = most_common_value(
        group["Issue_Type"]
    )

    if category and sub_category:

        return (
            f"{category} - "
            f"{sub_category} Issue Resolution"
        )

    if category and issue_type:

        return (
            f"{category} - "
            f"{issue_type} Resolution"
        )

    if category:

        return (
            f"{category} - "
            f"Common IT Issue Resolution"
        )

    return "Common IT Helpdesk Issue Resolution"

# CREATE PROBLEM DESCRIPTION
def create_problem(group):

    descriptions = []

    for value in group["Issue_Description"]:

        value = clean_text(value)

        if value:

            descriptions.append(value)

    if not descriptions:

        return "Historical IT helpdesk issue."

    # Use the most common description.
    return (
        pd.Series(descriptions)
        .value_counts()
        .index[0]
    )

# CREATE SYMPTOMS
def create_symptoms(group):

    issue_types = []

    for value in group["Issue_Type"]:

        value = clean_text(value)

        if value and value not in issue_types:

            issue_types.append(value)

    if issue_types:

        return (
            "Common issue type: "
            + ", ".join(
                issue_types[:5]
            )
        )

    return "Symptoms are based on historical ticket descriptions."

# CREATE ROOT CAUSE
def create_root_cause(group):

    root_causes = []

    for value in group["Root_Cause"]:

        value = clean_text(value)

        if value:

            root_causes.append(value)

    if not root_causes:

        return (
            "Root cause was not explicitly "
            "recorded in the historical tickets."
        )

    return (
        pd.Series(root_causes)
        .value_counts()
        .index[0]
    )


# CREATE RESOLUTION
def create_resolution(group):

    resolution_descriptions = []

    for value in group["Resolution_Description"]:

        value = clean_text(value)

        if value:

            resolution_descriptions.append(
                value
            )

    if resolution_descriptions:

        return (
            pd.Series(
                resolution_descriptions
            )
            .value_counts()
            .index[0]
        )

    resolution_type = most_common_value(
        group["Resolution_Type"]
    )

    if resolution_type:

        return (
            f"Resolution was completed using "
            f"the standard {resolution_type} process."
        )

    return (
        "Refer to the historical ticket resolution "
        "for the completed resolution."
    )

# CREATE PROCESS
def create_process(group):

    resolution_type = most_common_value(
        group["Resolution_Type"]
    )

    assignment_group = most_common_value(
        group["Assignment_Group"]
    )

    if resolution_type and assignment_group:

        return (
            f"Process: {resolution_type}. "
            f"Handled by {assignment_group}."
        )

    if resolution_type:

        return (
            f"Process: {resolution_type}."
        )

    if assignment_group:

        return (
            f"Handled by {assignment_group}."
        )

    return (
        "Follow the standard IT Helpdesk "
        "resolution process."
    )

# CALCULATE SLA COMPLIANCE
def calculate_sla_percentage(group):

    if len(group) == 0:

        return 0.0

    met_count = (
        group["SLA_Status"]
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("met")
        .sum()
    )

    percentage = (
        met_count
        / len(group)
        * 100
    )

    return round(
        percentage,
        2
    )

# CREATE RELATED TICKETS
def create_related_tickets(group):
    ticket_ids = (
        group["Ticket_ID"]
        .dropna()
        .astype(str)
        .tolist()
    )
    ticket_ids = ticket_ids[
        :MAX_RELATED_TICKETS
    ]
    return ", ".join(
        ticket_ids
    )

# CREATE KB ARTICLE
def create_kb_article(
    group,
    kb_number
):

    title = create_title(
        group
    )

    problem = create_problem(
        group
    )

    symptoms = create_symptoms(
        group
    )

    root_cause = create_root_cause(
        group
    )

    resolution = create_resolution(
        group
    )

    process = create_process(
        group
    )

    category = most_common_value(
        group["Category"]
    )

    sub_category = most_common_value(
        group["Sub_Category"]
    )

    issue_type = most_common_value(
        group["Issue_Type"]
    )

    request_type = most_common_value(
        group["Request_Type"]
    )

    region = most_common_value(
        group["Region"]
    )

    country = most_common_value(
        group["Country"]
    )

    account = most_common_value(
        group["Account"]
    )

    project = most_common_value(
        group["Project"]
    )

    department = most_common_value(
        group["Department"]
    )

    priority = most_common_value(
        group["Priority"]
    )

    resolution_type = most_common_value(
        group["Resolution_Type"]
    )

    assignment_group = most_common_value(
        group["Assignment_Group"]
    )

    closure_code = most_common_value(
        group["Closure_Code"]
    )

    resolution_bucket = most_common_value(
        group["Resolution_Time_Bucket"]
    )

    resolution_time = group[
        "Resolution_Time_Hours"
    ].dropna()

    if len(resolution_time) > 0:

        average_resolution = round(
            resolution_time.mean(),
            2
        )

        median_resolution = round(
            resolution_time.median(),
            2
        )

    else:

        average_resolution = 0

        median_resolution = 0

    sla_percentage = (
        calculate_sla_percentage(
            group
        )
    )

    related_tickets = (
        create_related_tickets(
            group
        )
    )

    frequency = len(group)

    article = {

        "KB_ID":
            f"KB{kb_number:05d}",

        "Title":
            title,

        "Problem":
            problem,

        "Symptoms":
            symptoms,

        "Possible_Cause":
            root_cause,

        "Resolution":
            resolution,

        "Process_Followed":
            process,

        "Category":
            category,

        "Sub_Category":
            sub_category,

        "Issue_Type":
            issue_type,

        "Request_Type":
            request_type,

        "Region":
            region,

        "Country":
            country,

        "Account":
            account,

        "Project":
            project,

        "Department":
            department,

        "Priority":
            priority,

        "Assignment_Group":
            assignment_group,

        "Resolution_Type":
            resolution_type,

        "Closure_Code":
            closure_code,

        "Resolution_Time_Bucket":
            resolution_bucket,

        "Average_Resolution_Time_Hours":
            average_resolution,

        "Median_Resolution_Time_Hours":
            median_resolution,

        "SLA_Compliance_Percentage":
            sla_percentage,

        "Frequency":
            frequency,

        "Related_Tickets":
            related_tickets,

        "Related_Ticket_Count":
            frequency,

        "KB_Candidate":
            "Yes",

        "Generated_From":
            "Historical Closed Tickets"

    }

    return article

# GENERATE KB ARTICLES
def generate_kb_articles(df):

    print()
    print("=" * 70)
    print("GENERATING KB ARTICLES")
    print("=" * 70)

    if df.empty:

        return pd.DataFrame()

    # Remove records without useful classification
    df["Category"] = (
        df["Category"]
        .apply(clean_text)
    )

    df["Sub_Category"] = (
        df["Sub_Category"]
        .apply(clean_text)
    )

    df["Issue_Type"] = (
        df["Issue_Type"]
        .apply(clean_text)
    )

    # Fill empty classification fields
    df["Category"] = df[
        "Category"
    ].replace(
        "",
        "Uncategorized"
    )

    df["Sub_Category"] = df[
        "Sub_Category"
    ].replace(
        "",
        "General"
    )

    # GROUP SIMILAR TICKETS
    # For the initial POC we group using:
    #
    # Category
    # Sub_Category
    # Issue_Type
    #
    # Later, embeddings will perform
    # more intelligent semantic grouping.
    #

    grouped = df.groupby(
        [
            "Category",
            "Sub_Category",
            "Issue_Type"
        ],
        dropna=False
    )

    articles = []

    kb_number = 1

    total_groups = 0

    skipped_groups = 0

    for group_key, group in grouped:

        total_groups += 1
        # Require minimum historical frequency
        if len(group) < MIN_TICKETS_FOR_KB:
            skipped_groups += 1
            continue

        # Generate article

        article = create_kb_article(
            group,
            kb_number
        )

        articles.append(
            article
        )

        kb_number += 1

    kb_df = pd.DataFrame(
        articles
    )

    print()
    print(
        f"Total ticket groups : {total_groups:,}"
    )

    print(
        f"Groups skipped      : {skipped_groups:,}"
    )

    print(
        f"KB articles created : {len(kb_df):,}"
    )

    return kb_df

# SAVE KB ARTICLES
def save_kb_articles(kb_df):

    output_file = (
        OUTPUT_DIR
        / "kb_articles.csv"
    )

    kb_df.to_csv(
        output_file,
        index=False,
        encoding="utf-8-sig"
    )

    print()
    print("=" * 70)
    print("KB FILE CREATED")
    print("=" * 70)

    print()
    print(
        f"File: {output_file}"
    )

    print(
        f"Articles: {len(kb_df):,}"
    )

    print(
        f"Columns: {len(kb_df.columns):,}"
    )

    return output_file

# DISPLAY SAMPLE
def display_sample(kb_df):

    if kb_df.empty:

        return

    print()
    print("=" * 70)
    print("SAMPLE KB ARTICLES")
    print("=" * 70)

    columns = [

        "KB_ID",

        "Title",

        "Category",

        "Sub_Category",

        "Problem",

        "Possible_Cause",

        "Resolution",

        "Resolution_Type",

        "Frequency",

        "Average_Resolution_Time_Hours",

        "SLA_Compliance_Percentage"

    ]

    available_columns = [
        column
        for column in columns
        if column in kb_df.columns
    ]

    sample = kb_df[
        available_columns
    ].head(5)

    print()

    print(
        sample.to_string(
            index=False
        )
    )

# MAIN
def main():

    print()
    print("=" * 70)
    print("IT HELPDESK TICKET INTELLIGENCE")
    print("KNOWLEDGE BASE GENERATOR")
    print("=" * 70)

    print()
    print(
        f"Project Root : {PROJECT_ROOT}"
    )

    print(
        f"Output       : {OUTPUT_DIR}"
    )

    connection = None

    try:

        # CONNECT

        connection = connect_to_mysql()
        # LOAD DATA

        df = load_closed_tickets(
            connection
        )

        if df.empty:

            print()
            print(
                "No closed tickets available."
            )

            return

        # GENERATE ARTICLES
        kb_df = generate_kb_articles(
            df
        )

        if kb_df.empty:

            print()
            print(
                "No KB articles were generated."
            )

            print(
                "Check the grouping fields and "
                "minimum ticket threshold."
            )

            return

        # SAVE
        save_kb_articles(
            kb_df
        )

        # SAMPLE
        display_sample(
            kb_df
        )

        # SUCCESS
        print()
        print("=" * 70)
        print("KB GENERATION COMPLETED SUCCESSFULLY")
        print("=" * 70)

        print()
        print(
            "Next step:"
        )

        print(
            "Generate embeddings from kb_articles.csv"
        )

    except Exception as e:

        print()
        print("=" * 70)
        print("KB GENERATION FAILED")
        print("=" * 70)

        print(
            f"Error: {e}"
        )

        sys.exit(1)

    finally:

        if connection is not None:

            if connection.is_connected():

                connection.close()

                print()
                print(
                    "MySQL connection closed."
                )

# ENTRY POINT
if __name__ == "__main__":
    main()
