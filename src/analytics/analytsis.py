"""
IT Helpdesk Ticket Intelligence KB
==================================

Business Analysis

Reads data from MySQL table:
    tickets

Uses the actual 31-column schema of the project.

Main analysis:
    1. Overall ticket summary
    2. Top ticket categories
    3. Top sub-categories
    4. Recurring issues
    5. Slow resolution issues
    6. SLA risk areas
    7. Most common resolutions
    8. Resolution effectiveness
    9. Region insights
    10. Account insights
    11. Project insights
    12. Department insights
    13. Issue type insights
    14. Request type insights
    15. Automation candidates
    16. KB article candidates
    17. High priority SLA breaches
    18. Root cause analysis
    19. Assignment group insights
    20. Monthly ticket trends
"""

# IMPORTS
from pathlib import Path
import os
import sys
import pandas as pd
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
#  
# PROJECT PATH
# analysis.py:
#
# IT Helpdesk Ticket Intelligence KB
# │
# └── src
#     └── analytics
#         └── analysis.py
#
# parents[0] = analytics
# parents[1] = src
# parents[2] = project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"
OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "analysis"
)
OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)
# LOAD .ENV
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

# EXPECTED DATABASE COLUMNS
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
    "Issue_Type",
    "Request_Type",
    "Priority",
    "Assignment_Group",
    "Assigned_Engineer",
    "Issue_Description",
    "Root_Cause",
    "Resolution_Type",
    "Resolution_Description",
    "Closure_Code",
    "Resolution_Time_Hours",
    "SLA_Status",
    "Original_SLA_Status",
    "Status",
    "Created_Year",
    "Created_Month",
    "Created_Month_Name",
    "Created_Week",
    "Created_Year_Month",
    "Resolution_Time_Bucket"
]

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
  
# CHECK DATABASE SCHEMA
def check_database_schema(connection):
    print()
    print("=" * 70)
    print("CHECKING DATABASE SCHEMA")
    print("=" * 70)
    query = """
        SELECT COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s
          AND TABLE_NAME = 'tickets'
        ORDER BY ORDINAL_POSITION
    """
    cursor = connection.cursor()
    cursor.execute(
        query,
        (DB_NAME,)
    )
    rows = cursor.fetchall()
    cursor.close()
    actual_columns = [
        row[0]
        for row in rows
    ]
    print(
        f"Columns found in tickets table: {len(actual_columns)}"
    )
    missing_columns = [
        column
        for column in EXPECTED_COLUMNS
        if column not in actual_columns
    ]
    if missing_columns:
        print()
        print("WARNING - Missing columns:")
        for column in missing_columns:
            print(
                f"  - {column}"
            )
        print()
        print(
            "The analysis may fail if a missing column is required."
        )
    else:
        print()
        print(
            "Database schema check PASSED."
        )
    return actual_columns
# RUN QUERY
def run_query(
    connection,
    query
):
    cursor = connection.cursor(
        dictionary=True
    )
    cursor.execute(query)
    rows = cursor.fetchall()
    cursor.close()
    return pd.DataFrame(rows)

# SAVE REPORT
def save_report(
    dataframe,
    filename
):
    output_file = (
        OUTPUT_DIR
        / filename
    )
    dataframe.to_csv(
        output_file,
        index=False
    )
    print()
    print(
        f"Saved: {output_file}"
    )

# 1. OVERALL SUMMARY
def analyze_overall_summary(connection):
    print()
    print("=" * 70)
    print("1. OVERALL TICKET SUMMARY")
    print("=" * 70)

    query = """
        SELECT
            COUNT(*) AS Total_Tickets,
            SUM(
                CASE
                    WHEN Status = 'Closed'
                    THEN 1
                    ELSE 0
                END
            ) AS Closed_Tickets,
            SUM(
                CASE
                    WHEN Status <> 'Closed'
                    OR Status IS NULL
                    THEN 1
                    ELSE 0
                END
            ) AS Open_Tickets,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Average_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            SUM(
                CASE
                    WHEN SLA_Status = 'Breached'
                    THEN 1
                    ELSE 0
                END
            ) AS SLA_Breached_Tickets
        FROM tickets
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "overall_summary.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 2. TOP CATEGORIES
def analyze_categories(connection):
    print()
    print("=" * 70)
    print("2. TOP TICKET CATEGORIES")
    print("=" * 70)

    query = """
        SELECT
            Category,
            COUNT(*) AS Ticket_Count,
            ROUND(
                100 * COUNT(*) /
                (SELECT COUNT(*) FROM tickets),
                2
            ) AS Ticket_Percentage,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage
        FROM tickets
        WHERE
            Category IS NOT NULL
            AND TRIM(Category) <> ''
        GROUP BY Category
        ORDER BY Ticket_Count DESC
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "top_categories.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 3. TOP SUB-CATEGORIES
def analyze_subcategories(connection):
    print()
    print("=" * 70)
    print("3. TOP SUB-CATEGORIES")
    print("=" * 70)

    query = """
        SELECT
            Category,
            Sub_Category,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage
        FROM tickets
        WHERE
            Sub_Category IS NOT NULL
            AND TRIM(Sub_Category) <> ''
        GROUP BY
            Category,
            Sub_Category
        ORDER BY
            Ticket_Count DESC
        LIMIT 100
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "top_subcategories.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 4. RECURRING ISSUES
def analyze_recurring_issues(connection):
    print()
    print("=" * 70)
    print("4. RECURRING ISSUES")
    print("=" * 70)

    query = """
        SELECT
            Issue_Description,
            COUNT(*) AS Frequency,
            COUNT(DISTINCT Category)
                AS Category_Count,
            COUNT(DISTINCT Account)
                AS Account_Count,
            COUNT(DISTINCT Region)
                AS Region_Count,
            COUNT(DISTINCT Department)
                AS Department_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage
        FROM tickets
        WHERE
            Issue_Description IS NOT NULL
            AND TRIM(Issue_Description) <> ''
        GROUP BY
            Issue_Description
        HAVING COUNT(*) >= 3
        ORDER BY
            Frequency DESC
        LIMIT 100
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "recurring_issues.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 5. SLOW RESOLUTION ISSUES
def analyze_slow_resolution(connection):
    print()
    print("=" * 70)
    print("5. SLOW RESOLUTION ISSUES")
    print("=" * 70)

    query = """
        SELECT
            Category,
            Sub_Category,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                MIN(Resolution_Time_Hours),
                2
            ) AS Min_Resolution_Hours,
            ROUND(
                MAX(Resolution_Time_Hours),
                2
            ) AS Max_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Breached'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Breach_Percentage
        FROM tickets
        WHERE
            Resolution_Time_Hours IS NOT NULL
        GROUP BY
            Category,
            Sub_Category
        HAVING COUNT(*) >= 5
        ORDER BY
            Avg_Resolution_Hours DESC
        LIMIT 100
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "slow_resolution_issues.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 6. SLA RISK AREAS
def analyze_sla_risk(connection):
    print()
    print("=" * 70)
    print("6. SLA RISK AREAS")
    print("=" * 70)

    query = """
        SELECT
            Category,
            COUNT(*) AS Ticket_Count,
            SUM(
                CASE
                    WHEN SLA_Status = 'Breached'
                    THEN 1
                    ELSE 0
                END
            ) AS SLA_Breached,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Breached'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Breach_Percentage,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours
        FROM tickets
        WHERE
            Category IS NOT NULL
        GROUP BY
            Category
        HAVING COUNT(*) >= 5
        ORDER BY
            SLA_Breach_Percentage DESC
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "sla_risk_areas.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df
  
# 7. MOST COMMON RESOLUTIONS

def analyze_common_resolutions(connection):
    print()
    print("=" * 70)
    print("7. MOST COMMON RESOLUTIONS")
    print("=" * 70)

    query = """
        SELECT
            Resolution_Type,
            COUNT(*) AS Ticket_Count,
            ROUND(
                100 * COUNT(*) /
                (SELECT COUNT(*) FROM tickets),
                2
            ) AS Ticket_Percentage,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage
        FROM tickets
        WHERE
            Resolution_Type IS NOT NULL
            AND TRIM(Resolution_Type) <> ''
        GROUP BY
            Resolution_Type
        ORDER BY
            Ticket_Count DESC
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "common_resolutions.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 8. RESOLUTION EFFECTIVENESS
def analyze_resolution_effectiveness(connection):
    print()
    print("=" * 70)
    print("8. RESOLUTION EFFECTIVENESS")
    print("=" * 70)

    query = """
        SELECT
            Resolution_Type,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                MIN(Resolution_Time_Hours),
                2
            ) AS Min_Resolution_Hours,
            ROUND(
                MAX(Resolution_Time_Hours),
                2
            ) AS Max_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Breached'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Breach_Percentage
        FROM tickets
        WHERE
            Resolution_Type IS NOT NULL
            AND TRIM(Resolution_Type) <> ''
        GROUP BY
            Resolution_Type
        HAVING COUNT(*) >= 5
        ORDER BY
            SLA_Compliance_Percentage DESC,
            Avg_Resolution_Hours ASC
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "resolution_effectiveness.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df
  
# 9. REGION INSIGHTS
def analyze_regions(connection):
    print()
    print("=" * 70)
    print("9. REGION INSIGHTS")
    print("=" * 70)
    query = """
        SELECT
            Region,
            COUNT(*) AS Ticket_Count,
            SUM(
                CASE
                    WHEN Status = 'Closed'
                    THEN 1
                    ELSE 0
                END
            ) AS Closed_Tickets,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            COUNT(DISTINCT Category)
                AS Category_Count,
            COUNT(DISTINCT Account)
                AS Account_Count
        FROM tickets
        WHERE
            Region IS NOT NULL
        GROUP BY
            Region
        ORDER BY
            Ticket_Count DESC
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "region_insights.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df
  
# 10. ACCOUNT INSIGHTS
def analyze_accounts(connection):
    print()
    print("=" * 70)
    print("10. ACCOUNT INSIGHTS")
    print("=" * 70)

    query = """
        SELECT
            Account,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            COUNT(DISTINCT Category)
                AS Category_Count,
            COUNT(DISTINCT Issue_Type)
                AS Issue_Type_Count
        FROM tickets
        WHERE
            Account IS NOT NULL
        GROUP BY
            Account
        ORDER BY
            Ticket_Count DESC
        LIMIT 100
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "account_insights.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df
  
# 11. PROJECT INSIGHTS
def analyze_projects(connection):
    print()
    print("=" * 70)
    print("11. PROJECT INSIGHTS")
    print("=" * 70)

    query = """
        SELECT
            Project,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            COUNT(DISTINCT Category)
                AS Category_Count,
            COUNT(DISTINCT Issue_Description)
                AS Issue_Count,
            COUNT(DISTINCT Resolution_Type)
                AS Resolution_Type_Count
        FROM tickets
        WHERE
            Project IS NOT NULL
        GROUP BY
            Project
        ORDER BY
            Ticket_Count DESC
        LIMIT 100
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "project_insights.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 12. DEPARTMENT INSIGHTS
def analyze_departments(connection):
    print()
    print("=" * 70)
    print("12. DEPARTMENT INSIGHTS")
    print("=" * 70)
    query = """
        SELECT
            Department,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            COUNT(DISTINCT Category)
                AS Category_Count,
            COUNT(DISTINCT Issue_Type)
                AS Issue_Type_Count,
            COUNT(DISTINCT Resolution_Type)
                AS Resolution_Type_Count
        FROM tickets
        WHERE
            Department IS NOT NULL
        GROUP BY
            Department
        ORDER BY
            Ticket_Count DESC
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "department_insights.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df  
# 13. ISSUE TYPE INSIGHTS

def analyze_issue_types(connection):
    print()
    print("=" * 70)
    print("13. ISSUE TYPE INSIGHTS")
    print("=" * 70)

    query = """
        SELECT
            Issue_Type,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            COUNT(DISTINCT Category)
                AS Category_Count
        FROM tickets
        WHERE
            Issue_Type IS NOT NULL
        GROUP BY
            Issue_Type
        ORDER BY
            Ticket_Count DESC
        LIMIT 100
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "issue_type_insights.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 14. REQUEST TYPE INSIGHTS
def analyze_request_types(connection):
    print()
    print("=" * 70)
    print("14. REQUEST TYPE INSIGHTS")
    print("=" * 70)

    query = """
        SELECT
            Request_Type,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage
        FROM tickets
        WHERE
            Request_Type IS NOT NULL
        GROUP BY
            Request_Type
        ORDER BY
            Ticket_Count DESC
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "request_type_insights.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df


# 15. AUTOMATION CANDIDATES
def analyze_automation_candidates(connection):
    print()
    print("=" * 70)
    print("15. AUTOMATION CANDIDATES")
    print("=" * 70)

    query = """
        SELECT
            Category,
            Sub_Category,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            COUNT(DISTINCT Resolution_Type)
                AS Resolution_Type_Count
        FROM tickets
        WHERE
            Category IS NOT NULL
            AND Sub_Category IS NOT NULL
        GROUP BY
            Category,
            Sub_Category
        HAVING COUNT(*) >= 20
        ORDER BY
            Ticket_Count DESC
    """
    df = run_query(
        connection,
        query
    )
    if not df.empty:
        df["Automation_Candidate"] = "Potential"
        df["Reason"] = (
            "High recurring ticket volume. "
            "Evaluate for self-service, "
            "workflow automation, or process improvement."
        )
    save_report(
        df,
        "automation_candidates.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df


# 16. KB ARTICLE CANDIDATES
def analyze_kb_candidates(connection):
    print()
    print("=" * 70)
    print("16. KB ARTICLE CANDIDATES")
    print("=" * 70)
  
    query = """
        SELECT
            Category,
            Sub_Category,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            COUNT(DISTINCT Root_Cause)
                AS Root_Cause_Count,
            COUNT(DISTINCT Resolution_Type)
                AS Resolution_Type_Count,
            COUNT(DISTINCT Issue_Description)
                AS Issue_Count
        FROM tickets
        WHERE
            Category IS NOT NULL
            AND Sub_Category IS NOT NULL
        GROUP BY
            Category,
            Sub_Category
        HAVING COUNT(*) >= 10
        ORDER BY
            Ticket_Count DESC
    """
    df = run_query(
        connection,
        query
    )
    if not df.empty:
        df["KB_Candidate"] = "Yes"
        df["Reason"] = (
            "Recurring issue with sufficient "
            "historical ticket volume for "
            "knowledge-base generation."
        )
    save_report(
        df,
        "kb_candidates.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 17. HIGH PRIORITY SLA BREACHES

def analyze_high_priority_breaches(connection):
    print()
    print("=" * 70)
    print("17. HIGH PRIORITY SLA BREACHES")
    print("=" * 70)

    query = """
        SELECT
            Priority,
            Category,
            Sub_Category,
            COUNT(*) AS Breached_Tickets,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                MAX(Resolution_Time_Hours),
                2
            ) AS Max_Resolution_Hours
        FROM tickets
        WHERE
            SLA_Status = 'Breached'
            AND Priority IN (
                'P1-Critical',
                'P2-High'
            )
        GROUP BY
            Priority,
            Category,
            Sub_Category
        ORDER BY
            Breached_Tickets DESC
        LIMIT 100
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "high_priority_sla_breaches.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 18. ROOT CAUSE ANALYSIS
def analyze_root_causes(connection):
    print()
    print("=" * 70)
    print("18. ROOT CAUSE ANALYSIS")
    print("=" * 70)
    query = """
        SELECT
            Root_Cause,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            COUNT(DISTINCT Category)
                AS Category_Count,
            COUNT(DISTINCT Resolution_Type)
                AS Resolution_Type_Count
        FROM tickets
        WHERE
            Root_Cause IS NOT NULL
            AND TRIM(Root_Cause) <> ''
        GROUP BY
            Root_Cause
        HAVING COUNT(*) >= 3
        ORDER BY
            Ticket_Count DESC
        LIMIT 100
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "root_cause_analysis.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df
  
# 19. ASSIGNMENT GROUP INSIGHTS
def analyze_assignment_groups(connection):

    print()
    print("=" * 70)
    print("19. ASSIGNMENT GROUP INSIGHTS")
    print("=" * 70)

    query = """
        SELECT
            Assignment_Group,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage,
            COUNT(DISTINCT Category)
                AS Category_Count,
            COUNT(DISTINCT Assigned_Engineer)
                AS Engineer_Count
        FROM tickets
        WHERE
            Assignment_Group IS NOT NULL
        GROUP BY
            Assignment_Group
        ORDER BY
            Ticket_Count DESC
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "assignment_group_insights.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df

# 20. MONTHLY TICKET TREND

def analyze_monthly_trends(connection):
    print()
    print("=" * 70)
    print("20. MONTHLY TICKET TRENDS")
    print("=" * 70)
    query = """
        SELECT
            Created_Year_Month,
            COUNT(*) AS Ticket_Count,
            ROUND(
                AVG(Resolution_Time_Hours),
                2
            ) AS Avg_Resolution_Hours,
            ROUND(
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ) * 100,
                2
            ) AS SLA_Compliance_Percentage
        FROM tickets
        WHERE
            Created_Year_Month IS NOT NULL
        GROUP BY
            Created_Year_Month
        ORDER BY
            Created_Year_Month
    """
    df = run_query(
        connection,
        query
    )
    save_report(
        df,
        "monthly_ticket_trends.csv"
    )
    print(
        df.to_string(index=False)
    )
    return df
# MAIN
def main():
    print()
    print("=" * 70)
    print("IT HELPDESK TICKET INTELLIGENCE")
    print("BUSINESS ANALYSIS")
    print("=" * 70)
    print()
    print(
        f"Project Root: {PROJECT_ROOT}"
    )
    print(
        f"Output Directory: {OUTPUT_DIR}"
    )
    connection = None
    try:
        # DATABASE
        connection = connect_to_mysql()

        # SCHEMA
        check_database_schema(
            connection
        )
        # ANALYSIS
        analyze_overall_summary(
            connection
        )
        analyze_categories(
            connection
        )
        analyze_subcategories(
            connection
        )
        analyze_recurring_issues(
            connection
        )
        analyze_slow_resolution(
            connection
        )
        analyze_sla_risk(
            connection
        )
        analyze_common_resolutions(
            connection
        )
        analyze_resolution_effectiveness(
            connection
        )
        analyze_regions(
            connection
        )
        analyze_accounts(
            connection
        )
        analyze_projects(
            connection
        )
        analyze_departments(
            connection
        )
        analyze_issue_types(
            connection
        )
        analyze_request_types(
            connection
        )
        analyze_automation_candidates(
            connection
        )
        analyze_kb_candidates(
            connection
        )
        analyze_high_priority_breaches(
            connection
        )
        analyze_root_causes(
            connection
        )
        analyze_assignment_groups(
            connection
        )
        analyze_monthly_trends(
            connection
        )
        # SUCCESS
        print()
        print("=" * 70)
        print("BUSINESS ANALYSIS COMPLETED SUCCESSFULLY")
        print("=" * 70)
        print()
        print(
            "Analysis reports saved to:"
        )
        print(
            OUTPUT_DIR
        )
        print()
        print(
            "Generated reports:"
        )
        reports = [
            "overall_summary.csv",
            "top_categories.csv",
            "top_subcategories.csv",
            "recurring_issues.csv",
            "slow_resolution_issues.csv",
            "sla_risk_areas.csv",
            "common_resolutions.csv",
            "resolution_effectiveness.csv",
            "region_insights.csv",
            "account_insights.csv",
            "project_insights.csv",
            "department_insights.csv",
            "issue_type_insights.csv",
            "request_type_insights.csv",
            "automation_candidates.csv",
            "kb_candidates.csv",
            "high_priority_sla_breaches.csv",
            "root_cause_analysis.csv",
            "assignment_group_insights.csv",
            "monthly_ticket_trends.csv"
        ]
        for report in reports:
            print(
                f"  [OK] {report}"
            )
        print()
        print(
            "Next stage:"
        )
        print(
            "KB generation -> embeddings -> semantic search"
        )
    except Exception as e:
        print()
        print("=" * 70)
        print("BUSINESS ANALYSIS FAILED")
        print("=" * 70)
        print(
            f"Error: {e}"
        )
        print()
        print(
            "Check the MySQL connection and database schema."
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
