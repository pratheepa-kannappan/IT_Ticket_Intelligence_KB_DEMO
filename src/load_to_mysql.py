"""
IT Helpdesk Ticket Intelligence KB
CSV -> MySQL Loader

Input:
    data/processed/cleaned_tickets.csv

Database:
    IT_HELPDESK_DB

Table:
    tickets

Environment variables:
    DB_HOST
    DB_PORT
    DB_USER
    DB_PASSWORD
    DB_NAME
"""

from pathlib import Path
import os
import sys

import pandas as pd
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "cleaned_tickets.csv"
)

ENV_FILE = PROJECT_ROOT / ".env"


# ============================================================
# CONFIGURATION
# ============================================================

load_dotenv(ENV_FILE)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "IT_HELPDESK_DB")

TABLE_NAME = "tickets"

BATCH_SIZE = 500


# ============================================================
# EXPECTED DATABASE COLUMNS
# ============================================================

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

    "Resolution_Time_Bucket",
]


# ============================================================
# PRINT HEADER
# ============================================================

def print_header():

    print()
    print("=" * 70)
    print("IT HELPDESK TICKET INTELLIGENCE")
    print("CSV -> MYSQL DATABASE LOADER")
    print("=" * 70)
    print()


# ============================================================
# CHECK INPUT FILE
# ============================================================

def check_input_file():

    print("Input file:")
    print(INPUT_FILE)

    if not INPUT_FILE.exists():

        raise FileNotFoundError(
            f"\nCSV file not found:\n{INPUT_FILE}\n\n"
            "Make sure data_cleaning.py has created "
            "cleaned_tickets.csv."
        )

    print("Input file found.")


# ============================================================
# LOAD CSV
# ============================================================

def load_csv():

    print()
    print("-" * 70)
    print("LOADING CSV")
    print("-" * 70)

    df = pd.read_csv(INPUT_FILE)

    print(f"Rows    : {len(df):,}")
    print(f"Columns : {len(df.columns)}")

    return df


# ============================================================
# CHECK COLUMNS
# ============================================================

def check_columns(df):

    print()
    print("-" * 70)
    print("CHECKING COLUMNS")
    print("-" * 70)

    csv_columns = set(df.columns)

    missing_columns = [
        column
        for column in EXPECTED_COLUMNS
        if column not in csv_columns
    ]

    extra_columns = [
        column
        for column in df.columns
        if column not in EXPECTED_COLUMNS
    ]

    if missing_columns:

        print("\nWARNING: Columns expected by the loader are missing:")

        for column in missing_columns:
            print(f"  - {column}")

    else:

        print("All expected columns are present.")

    if extra_columns:

        print(
            "\nAdditional CSV columns detected "
            "(these will not be inserted):"
        )

        for column in extra_columns:
            print(f"  - {column}")

    return missing_columns, extra_columns


# ============================================================
# CONNECT TO MYSQL
# ============================================================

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

        print("\nERROR: Could not connect to MySQL.")
        print(f"MySQL error: {e}")

        print("\nCheck:")
        print("1. MySQL Server is running.")
        print("2. Database exists.")
        print("3. Username/password in .env are correct.")
        print("4. DB_NAME matches your database.")

        sys.exit(1)


# ============================================================
# GET DATABASE COLUMNS
# ============================================================

def get_database_columns(connection):

    cursor = connection.cursor()

    query = """
        SELECT COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s
        AND TABLE_NAME = %s
        ORDER BY ORDINAL_POSITION
    """

    cursor.execute(
        query,
        (DB_NAME, TABLE_NAME)
    )

    columns = [
        row[0]
        for row in cursor.fetchall()
    ]

    cursor.close()

    return columns


# ============================================================
# CHECK TABLE
# ============================================================

def check_table(connection):

    print()
    print("-" * 70)
    print("CHECKING DATABASE TABLE")
    print("-" * 70)

    columns = get_database_columns(connection)

    if not columns:

        print(
            f"ERROR: Table '{TABLE_NAME}' "
            f"does not exist."
        )

        print("\nRun your SQL file first:")
        print("sql/create_tables.sql")

        sys.exit(1)

    print(
        f"Table '{TABLE_NAME}' found."
    )

    print(
        f"Database columns: {len(columns)}"
    )

    return columns


# ============================================================
# PREPARE DATA
# ============================================================

def prepare_data(df, database_columns):

    print()
    print("-" * 70)
    print("PREPARING DATA")
    print("-" * 70)

    # --------------------------------------------------------
    # Only use columns that exist in BOTH:
    #
    # CSV
    # DATABASE
    # --------------------------------------------------------

    columns = [
        column
        for column in EXPECTED_COLUMNS
        if column in df.columns
        and column in database_columns
    ]

    if "Ticket_ID" not in columns:

        raise ValueError(
            "Ticket_ID is missing from the CSV or database table."
        )

    print(
        f"Columns to insert: {len(columns)}"
    )

    # --------------------------------------------------------
    # Keep only database columns
    # --------------------------------------------------------

    df = df[columns].copy()

    # --------------------------------------------------------
    # Date columns
    # --------------------------------------------------------

    date_columns = [
        "Created_Date",
        "Closed_Date"
    ]

    for column in date_columns:

        if column in df.columns:

            df[column] = pd.to_datetime(
                df[column],
                errors="coerce"
            )

    # --------------------------------------------------------
    # Numeric columns
    # --------------------------------------------------------

    numeric_columns = [
        "Resolution_Time_Hours",
        "Created_Year",
        "Created_Month",
        "Created_Week"
    ]

    for column in numeric_columns:

        if column in df.columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    # --------------------------------------------------------
    # Replace NaN with None
    # --------------------------------------------------------

    df = df.where(
        pd.notnull(df),
        None
    )

    return df, columns


# ============================================================
# CONVERT ROW FOR MYSQL
# ============================================================

def convert_value(value):

    # Pandas NaT / NaN
    if pd.isna(value):

        return None

    # Pandas timestamp
    if isinstance(value, pd.Timestamp):

        return value.to_pydatetime()

    # Numpy integer / float
    if hasattr(value, "item"):

        try:
            return value.item()

        except (ValueError, AttributeError):

            pass

    return value


# ============================================================
# INSERT DATA
# ============================================================

def insert_data(connection, df, columns):

    print()
    print("-" * 70)
    print("INSERTING DATA")
    print("-" * 70)

    cursor = connection.cursor()

    column_names = ", ".join(
        f"`{column}`"
        for column in columns
    )

    placeholders = ", ".join(
        ["%s"] * len(columns)
    )

    query = f"""
        INSERT INTO `{TABLE_NAME}`
        ({column_names})
        VALUES ({placeholders})
    """

    total_rows = len(df)

    inserted = 0

    try:

        for start in range(
            0,
            total_rows,
            BATCH_SIZE
        ):

            end = min(
                start + BATCH_SIZE,
                total_rows
            )

            batch = df.iloc[
                start:end
            ]

            rows = []

            for _, row in batch.iterrows():

                values = [
                    convert_value(row[column])
                    for column in columns
                ]

                rows.append(values)

            cursor.executemany(
                query,
                rows
            )

            connection.commit()

            inserted += len(rows)

            percentage = (
                inserted
                / total_rows
                * 100
            )

            print(
                f"Inserted "
                f"{inserted:,}/{total_rows:,} "
                f"({percentage:.1f}%)"
            )

        print()
        print(
            f"Successfully inserted "
            f"{inserted:,} rows."
        )

    except Error as e:

        connection.rollback()

        print()
        print("ERROR while inserting data.")
        print(f"MySQL error: {e}")

        raise

    finally:

        cursor.close()


# ============================================================
# VERIFY DATA
# ============================================================

def verify_data(connection, expected_count):

    print()
    print("-" * 70)
    print("VERIFYING DATABASE")
    print("-" * 70)

    cursor = connection.cursor()

    # --------------------------------------------------------
    # Count rows
    # --------------------------------------------------------

    cursor.execute(
        f"SELECT COUNT(*) FROM `{TABLE_NAME}`"
    )

    database_count = cursor.fetchone()[0]

    print(
        f"CSV rows      : {expected_count:,}"
    )

    print(
        f"MySQL rows    : {database_count:,}"
    )

    # --------------------------------------------------------
    # Unique ticket IDs
    # --------------------------------------------------------

    cursor.execute(
        f"""
        SELECT COUNT(DISTINCT Ticket_ID)
        FROM `{TABLE_NAME}`
        """
    )

    unique_ids = cursor.fetchone()[0]

    print(
        f"Unique Ticket IDs: {unique_ids:,}"
    )

    # --------------------------------------------------------
    # First and last tickets
    # --------------------------------------------------------

    cursor.execute(
        f"""
        SELECT
            MIN(Created_Date),
            MAX(Created_Date)
        FROM `{TABLE_NAME}`
        """
    )

    min_date, max_date = cursor.fetchone()

    print(
        f"First Created Date: {min_date}"
    )

    print(
        f"Last Created Date : {max_date}"
    )

    # --------------------------------------------------------
    # Categories
    # --------------------------------------------------------

    cursor.execute(
        f"""
        SELECT
            Category,
            COUNT(*) AS Ticket_Count
        FROM `{TABLE_NAME}`
        GROUP BY Category
        ORDER BY Ticket_Count DESC
        LIMIT 10
        """
    )

    categories = cursor.fetchall()

    print()
    print("Top Categories:")

    for category, count in categories:

        print(
            f"  {str(category):30} "
            f"{count:,}"
        )

    cursor.close()

    # --------------------------------------------------------
    # Final verification
    # --------------------------------------------------------

    if database_count == expected_count:

        print()
        print(
            "DATABASE VERIFICATION: PASSED"
        )

        return True

    else:

        print()
        print(
            "DATABASE VERIFICATION: WARNING"
        )

        print(
            "The CSV row count and MySQL row count "
            "do not match."
        )

        return False


# ============================================================
# MAIN
# ============================================================

def main():

    print_header()

    try:

        # ----------------------------------------------------
        # 1. Check CSV
        # ----------------------------------------------------

        check_input_file()

        # ----------------------------------------------------
        # 2. Load CSV
        # ----------------------------------------------------

        df = load_csv()

        # ----------------------------------------------------
        # 3. Check CSV columns
        # ----------------------------------------------------

        check_columns(df)

        # ----------------------------------------------------
        # 4. Connect MySQL
        # ----------------------------------------------------

        connection = connect_to_mysql()

        # ----------------------------------------------------
        # 5. Check table
        # ----------------------------------------------------

        database_columns = check_table(
            connection
        )

        # ----------------------------------------------------
        # 6. Prepare data
        # ----------------------------------------------------

        df, columns = prepare_data(
            df,
            database_columns
        )

        # ----------------------------------------------------
        # 7. Insert
        # ----------------------------------------------------

        insert_data(
            connection,
            df,
            columns
        )

        # ----------------------------------------------------
        # 8. Verify
        # ----------------------------------------------------

        verify_data(
            connection,
            len(df)
        )

        # ----------------------------------------------------
        # Close connection
        # ----------------------------------------------------

        if connection.is_connected():

            connection.close()

            print()
            print(
                "MySQL connection closed."
            )

        # ----------------------------------------------------
        # Complete
        # ----------------------------------------------------

        print()
        print("=" * 70)
        print("MYSQL DATA LOAD COMPLETED")
        print("=" * 70)

        print(
            f"Database : {DB_NAME}"
        )

        print(
            f"Table    : {TABLE_NAME}"
        )

        print(
            f"Records  : {len(df):,}"
        )

        print("=" * 70)

    except FileNotFoundError as e:

        print()
        print("ERROR:")
        print(e)

        sys.exit(1)

    except Exception as e:

        print()
        print("=" * 70)
        print("DATA LOAD FAILED")
        print("=" * 70)

        print(
            f"Error: {e}"
        )

        sys.exit(1)


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
