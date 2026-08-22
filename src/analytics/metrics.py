"""
IT Helpdesk Ticket Intelligence KB
==================================

Analytics Metrics Module

Source:
    MySQL -> IT_HELPDESK_DB -> tickets

Purpose:
    Calculate management-level KPIs from historical
    IT Helpdesk tickets.

Outputs:
    data/processed/metrics/
        overall_metrics.csv
        priority_metrics.csv
        category_metrics.csv
        region_metrics.csv
        country_metrics.csv
        account_metrics.csv
        project_metrics.csv
        department_metrics.csv
        assignment_group_metrics.csv
        monthly_metrics.csv
        resolution_type_metrics.csv
        resolution_time_metrics.csv
        sla_metrics.csv
"""

from pathlib import Path
import os
import sys

import pandas as pd
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv


# PATH CONFIGURATION

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENV_FILE = PROJECT_ROOT / ".env"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "metrics"
)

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
    "IT_HELPDESK_DB"
)

# DATABASE CONNECTION

def connect_to_mysql():

    print()
    print("-" * 70)
    print("CONNECTING TO MYSQL")
    print("-" * 70)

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

            print("MySQL connection successful.")

            return connection

    except Error as e:

        print()
        print("ERROR: Could not connect to MySQL.")
        print(f"MySQL error: {e}")

        print()
        print("Check your .env file:")
        print("DB_HOST=localhost")
        print("DB_PORT=3306")
        print("DB_USER=root")
        print("DB_PASSWORD=...")
        print("DB_NAME=IT_HELPDESK_DB")

        sys.exit(1)

# RUN QUERY AND RETURN DATAFRAME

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

# SAVE DATAFRAME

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

    print(
        f"Saved: {output_file}"
    )

# 1. OVERALL METRICS

def calculate_overall_metrics(connection):

    print()
    print("=" * 70)
    print("1. OVERALL METRICS")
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

            MIN(Resolution_Time_Hours)
                AS Minimum_Resolution_Hours,

            MAX(Resolution_Time_Hours)
                AS Maximum_Resolution_Hours

        FROM tickets;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "overall_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 2. RESOLUTION TIME METRICS

def calculate_resolution_metrics(connection):

    print()
    print("=" * 70)
    print("2. RESOLUTION TIME METRICS")
    print("=" * 70)

    query = """
        SELECT
            Resolution_Time_Hours
        FROM tickets
        WHERE Resolution_Time_Hours IS NOT NULL
        ORDER BY Resolution_Time_Hours;
    """

    df = run_query(
        connection,
        query
    )

    if df.empty:

        print(
            "No resolution time data found."
        )

        return pd.DataFrame()

    values = df[
        "Resolution_Time_Hours"
    ].astype(float)

    metrics = pd.DataFrame([
        {
            "Metric": "Minimum",
            "Hours": values.min()
        },
        {
            "Metric": "25th Percentile",
            "Hours": values.quantile(0.25)
        },
        {
            "Metric": "Median",
            "Hours": values.median()
        },
        {
            "Metric": "Average",
            "Hours": values.mean()
        },
        {
            "Metric": "75th Percentile",
            "Hours": values.quantile(0.75)
        },
        {
            "Metric": "P90",
            "Hours": values.quantile(0.90)
        },
        {
            "Metric": "P95",
            "Hours": values.quantile(0.95)
        },
        {
            "Metric": "P99",
            "Hours": values.quantile(0.99)
        },
        {
            "Metric": "Maximum",
            "Hours": values.max()
        }
    ])

    metrics["Hours"] = metrics[
        "Hours"
    ].round(2)

    save_report(
        metrics,
        "resolution_time_metrics.csv"
    )

    print(
        metrics.to_string(index=False)
    )

    return metrics

# 3. SLA METRICS

def calculate_sla_metrics(connection):

    print()
    print("=" * 70)
    print("3. SLA METRICS")
    print("=" * 70)

    query = """
        SELECT

            COUNT(*) AS Total_Tickets,

            SUM(
                CASE
                    WHEN SLA_Status = 'Met'
                    THEN 1
                    ELSE 0
                END
            ) AS SLA_Met,

            SUM(
                CASE
                    WHEN SLA_Status = 'Breached'
                    THEN 1
                    ELSE 0
                END
            ) AS SLA_Breached,

            ROUND(
                100 *
                AVG(
                    CASE
                        WHEN SLA_Status = 'Met'
                        THEN 1
                        ELSE 0
                    END
                ),
                2
            ) AS SLA_Compliance_Percentage

        FROM tickets;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "sla_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 4. PRIORITY METRICS

def calculate_priority_metrics(connection):

    print()
    print("=" * 70)
    print("4. PRIORITY METRICS")
    print("=" * 70)

    query = """
        SELECT

            Priority,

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

        GROUP BY Priority

        ORDER BY Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "priority_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 5. CATEGORY METRICS

def calculate_category_metrics(connection):

    print()
    print("=" * 70)
    print("5. CATEGORY METRICS")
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

        GROUP BY Category

        ORDER BY Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "category_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 6. REGION METRICS

def calculate_region_metrics(connection):

    print()
    print("=" * 70)
    print("6. REGION METRICS")
    print("=" * 70)

    query = """
        SELECT

            Region,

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

        GROUP BY Region

        ORDER BY Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "region_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 7. COUNTRY METRICS

def calculate_country_metrics(connection):

    print()
    print("=" * 70)
    print("7. COUNTRY METRICS")
    print("=" * 70)

    query = """
        SELECT

            Country,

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

        GROUP BY Country

        ORDER BY Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "country_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 8. ACCOUNT METRICS

def calculate_account_metrics(connection):

    print()
    print("=" * 70)
    print("8. ACCOUNT METRICS")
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
            ) AS SLA_Compliance_Percentage

        FROM tickets

        GROUP BY Account

        ORDER BY Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "account_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 9. PROJECT METRICS

def calculate_project_metrics(connection):

    print()
    print("=" * 70)
    print("9. PROJECT METRICS")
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
            ) AS SLA_Compliance_Percentage

        FROM tickets

        GROUP BY Project

        ORDER BY Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "project_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 10. DEPARTMENT METRICS

def calculate_department_metrics(connection):

    print()
    print("=" * 70)
    print("10. DEPARTMENT METRICS")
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
            ) AS SLA_Compliance_Percentage

        FROM tickets

        GROUP BY Department

        ORDER BY Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "department_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 11. ASSIGNMENT GROUP METRICS

def calculate_assignment_group_metrics(connection):

    print()
    print("=" * 70)
    print("11. ASSIGNMENT GROUP METRICS")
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
            ) AS SLA_Compliance_Percentage

        FROM tickets

        GROUP BY Assignment_Group

        ORDER BY Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "assignment_group_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 12. MONTHLY METRICS

def calculate_monthly_metrics(connection):

    print()
    print("=" * 70)
    print("12. MONTHLY METRICS")
    print("=" * 70)

    query = """
        SELECT

            Created_Year,
            Created_Month,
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

        GROUP BY
            Created_Year,
            Created_Month,
            Created_Year_Month

        ORDER BY
            Created_Year,
            Created_Month;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "monthly_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 13. RESOLUTION TYPE METRICS

def calculate_resolution_type_metrics(connection):

    print()
    print("=" * 70)
    print("13. RESOLUTION TYPE METRICS")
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

        GROUP BY Resolution_Type

        ORDER BY Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "resolution_type_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# 14. CATEGORY + PRIORITY METRICS

def calculate_category_priority_metrics(connection):

    print()
    print("=" * 70)
    print("14. CATEGORY + PRIORITY METRICS")
    print("=" * 70)

    query = """
        SELECT

            Category,
            Priority,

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

        GROUP BY
            Category,
            Priority

        ORDER BY
            Category,
            Ticket_Count DESC;
    """

    df = run_query(
        connection,
        query
    )

    save_report(
        df,
        "category_priority_metrics.csv"
    )

    print(df.to_string(index=False))

    return df

# MAIN

def main():

    print()
    print("=" * 70)
    print("IT HELPDESK TICKET INTELLIGENCE")
    print("ANALYTICS METRICS")
    print("=" * 70)

    connection = None

    try:

        # Connect to database

        connection = connect_to_mysql()

        # Calculate all metrics

        calculate_overall_metrics(
            connection
        )

        calculate_resolution_metrics(
            connection
        )

        calculate_sla_metrics(
            connection
        )

        calculate_priority_metrics(
            connection
        )

        calculate_category_metrics(
            connection
        )

        calculate_region_metrics(
            connection
        )

        calculate_country_metrics(
            connection
        )

        calculate_account_metrics(
            connection
        )

        calculate_project_metrics(
            connection
        )

        calculate_department_metrics(
            connection
        )

        calculate_assignment_group_metrics(
            connection
        )

        calculate_monthly_metrics(
            connection
        )

        calculate_resolution_type_metrics(
            connection
        )

        calculate_category_priority_metrics(
            connection
        )

        # Complete

        print()
        print("=" * 70)
        print("METRICS GENERATION COMPLETED")
        print("=" * 70)

        print()
        print(
            f"Reports saved to:"
        )

        print(
            OUTPUT_DIR
        )

        print("=" * 70)

    except Exception as e:

        print()
        print("=" * 70)
        print("METRICS GENERATION FAILED")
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
