"""
IT HELPDESK TICKET INTELLIGENCE
KB PORTAL - LOAD CLEANED DATA TO MYSQL

Run from project root:

    python src/load_kb_portal_to_mysql.py

Required package:

    pip install mysql-connector-python
"""

from pathlib import Path
import os
import sys

import pandas as pd
from dotenv import load_dotenv

try:
    import mysql.connector
    from mysql.connector import Error
except ImportError:
    print("ERROR: mysql-connector-python is not installed.")
    print("Run: pip install mysql-connector-python")
    sys.exit(1)


# ============================================================
# PATH CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

ENV_FILE = ROOT / ".env"

load_dotenv(ENV_FILE)

INPUT_FILE = (
    ROOT
    / "data"
    / "processed"
    / "cleaned_kb_portal_sample.csv"
)


# ============================================================
# MYSQL CONFIGURATION
# ============================================================

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "IT_HELPDESK_DB")

TABLE_NAME = "kb_portal_tickets"


# ============================================================
# EXPECTED COLUMNS
# ============================================================

EXPECTED_COLUMNS = [
    "Ticket_ID",
    "Requester_Name",
    "Location",
    "Program",
    "Ticket_Type",
    "Category",
    "Sub_Category",
    "Additional_Details",
    "Created_Date",
    "Ticket_Summary",
    "Resolution",
    "Resolved_By",
    "Closed_Date",
    "Root_Cause",
    "Resolution_Steps",
    "Challenges_Faced",
    "Attachment_Ref",
    "Engineer_Remarks",
    "Confirmation",
    "Issue_Summary",
    "Detailed_Resolution_Steps",
    "Root_Cause_Analysis",
    "Immediate_Action",
    "Preventive_Action",
    "Updated_At",
    "Status",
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


# ============================================================
# CREATE DATABASE
# ============================================================

CREATE_DATABASE_SQL = f"""
CREATE DATABASE IF NOT EXISTS `{DB_NAME}`
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
"""


# ============================================================
# CREATE TABLE
# ============================================================

CREATE_TABLE_SQL = f"""
CREATE TABLE IF NOT EXISTS `{TABLE_NAME}` (

    Ticket_Type VARCHAR(100),
    Category VARCHAR(255),
    Sub_Category VARCHAR(255),

    Additional_Details TEXT,

    Created_Date DATETIME,

    Ticket_Summary TEXT,
    Resolution TEXT,

    Resolved_By VARCHAR(255),
    Closed_Date DATETIME,

    Root_Cause TEXT,
    Resolution_Steps TEXT,
    Challenges_Faced TEXT,

    Attachment_Ref TEXT,
    Engineer_Remarks TEXT,

    Confirmation TEXT,

    Issue_Summary TEXT,
    Detailed_Resolution_Steps TEXT,
    Root_Cause_Analysis TEXT,
    Immediate_Action TEXT,
    Preventive_Action TEXT,

    Updated_At DATETIME,

    Status VARCHAR(50),

    Resolution_Time_Hours DECIMAL(10,2),

    Resolution_Time_Bucket VARCHAR(50),

    Created_Year INT,
    Created_Month INT,
    Created_Month_Name VARCHAR(20),
    Created_Week INT,
    Created_Year_Month VARCHAR(7),

    KB_Source_Type VARCHAR(50),
    KB_Source_Ticket_ID VARCHAR(50),

    PRIMARY KEY (Ticket_ID),

    INDEX idx_category (Category),
    INDEX idx_sub_category (Sub_Category),
    INDEX idx_location (Location),
    INDEX idx_program (Program),
    INDEX idx_ticket_type (Ticket_Type),
    INDEX idx_status (Status),
    INDEX idx_created_date (Created_Date),
    INDEX idx_closed_date (Closed_Date),
    INDEX idx_resolved_by (Resolved_By)

) ENGINE=InnoDB
DEFAULT CHARACTER SET=utf8mb4
COLLATE=utf8mb4_unicode_ci;
"""


TABLE_MIGRATIONS = {
    "Resolution_Time_Bucket": "VARCHAR(50)",
    "Created_Year": "INT",
    "Created_Month": "INT",
    "Created_Month_Name": "VARCHAR(20)",
    "Created_Week": "INT",
    "Created_Year_Month": "VARCHAR(7)",
    "KB_Source_Type": "VARCHAR(50)",
    "KB_Source_Ticket_ID": "VARCHAR(50)",
}

TABLE_COLUMN_UPDATES = {
    "Confirmation": "TEXT",
}


# ============================================================
# INSERT SQL
# ============================================================

INSERT_SQL = f"""
INSERT INTO `{TABLE_NAME}` (

    Ticket_ID,
    Requester_Name,
    Location,
    Program,
    Ticket_Type,
    Category,
    Sub_Category,
    Additional_Details,
    Created_Date,
    Ticket_Summary,
    Resolution,
    Resolved_By,
    Closed_Date,
    Root_Cause,
    Resolution_Steps,
    Challenges_Faced,
    Attachment_Ref,
    Engineer_Remarks,
    Confirmation,
    Issue_Summary,
    Detailed_Resolution_Steps,
    Root_Cause_Analysis,
    Immediate_Action,
    Preventive_Action,
    Updated_At,
    Status,
    Resolution_Time_Hours,
    Resolution_Time_Bucket,
    Created_Year,
    Created_Month,
    Created_Month_Name,
    Created_Week,
    Created_Year_Month,
    KB_Source_Type,
    KB_Source_Ticket_ID

)
VALUES (

    {", ".join(["%s"] * len(EXPECTED_COLUMNS))}

)

ON DUPLICATE KEY UPDATE

    Requester_Name = VALUES(Requester_Name),
    Location = VALUES(Location),
    Program = VALUES(Program),
    Ticket_Type = VALUES(Ticket_Type),
    Category = VALUES(Category),
    Sub_Category = VALUES(Sub_Category),
    Additional_Details = VALUES(Additional_Details),
    Created_Date = VALUES(Created_Date),
    Ticket_Summary = VALUES(Ticket_Summary),
    Resolution = VALUES(Resolution),
    Resolved_By = VALUES(Resolved_By),
    Closed_Date = VALUES(Closed_Date),
    Root_Cause = VALUES(Root_Cause),
    Resolution_Steps = VALUES(Resolution_Steps),
    Challenges_Faced = VALUES(Challenges_Faced),
    Attachment_Ref = VALUES(Attachment_Ref),
    Engineer_Remarks = VALUES(Engineer_Remarks),
    Confirmation = VALUES(Confirmation),
    Issue_Summary = VALUES(Issue_Summary),
    Detailed_Resolution_Steps = VALUES(Detailed_Resolution_Steps),
    Root_Cause_Analysis = VALUES(Root_Cause_Analysis),
    Immediate_Action = VALUES(Immediate_Action),
    Preventive_Action = VALUES(Preventive_Action),
    Updated_At = VALUES(Updated_At),
    Status = VALUES(Status),
    Resolution_Time_Hours = VALUES(Resolution_Time_Hours),
    Resolution_Time_Bucket = VALUES(Resolution_Time_Bucket),
    Created_Year = VALUES(Created_Year),
    Created_Month = VALUES(Created_Month),
    Created_Month_Name = VALUES(Created_Month_Name),
    Created_Week = VALUES(Created_Week),
    Created_Year_Month = VALUES(Created_Year_Month),
    KB_Source_Type = VALUES(KB_Source_Type),
    KB_Source_Ticket_ID = VALUES(KB_Source_Ticket_ID);
"""


# ============================================================
# PRINT HEADER
# ============================================================

def print_header(title):
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


# ============================================================
# READ CLEANED CSV
# ============================================================

def load_csv():

    print_header("LOADING CLEANED KB PORTAL DATA")

    print(f"Input file:")
    print(INPUT_FILE)

    if not INPUT_FILE.exists():

        raise FileNotFoundError(
            f"\nCleaned CSV not found:\n{INPUT_FILE}\n\n"
            "Run data_cleaning.py first."
        )

    try:

        df = pd.read_csv(
            INPUT_FILE,
            encoding="utf-8-sig",
            low_memory=False
        )

    except UnicodeDecodeError:

        df = pd.read_csv(
            INPUT_FILE,
            encoding="cp1252",
            low_memory=False
        )

    print(
        f"Loaded: {len(df):,} rows x "
        f"{len(df.columns)} columns"
    )

    return df


# ============================================================
# VALIDATE COLUMNS
# ============================================================

def validate_columns(df):

    print_header("VALIDATING COLUMNS")

    missing_columns = [
        column
        for column in EXPECTED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:

        print("ERROR: Missing columns:")

        for column in missing_columns:
            print(f"  - {column}")

        print("\nColumns found:")

        for column in df.columns:
            print(f"  - {column}")

        raise ValueError(
            "Cleaned CSV does not contain all required columns."
        )

    print("Column validation: PASSED")


# ============================================================
# PREPARE DATA
# ============================================================

def prepare_dataframe(df):

    print_header("PREPARING DATA")

    df = df.copy()

    # --------------------------------------------------------
    # Ticket ID
    # --------------------------------------------------------

    df["Ticket_ID"] = (
        df["Ticket_ID"]
        .astype("string")
        .str.strip()
    )

    invalid_ids = (
        df["Ticket_ID"].isna()
        | df["Ticket_ID"].eq("")
        | df["Ticket_ID"].eq("<NA>")
    )

    invalid_count = int(invalid_ids.sum())

    if invalid_count > 0:

        print(
            f"WARNING: Removing {invalid_count} "
            "rows with missing Ticket_ID."
        )

        df = df.loc[~invalid_ids].copy()

    # --------------------------------------------------------
    # Date columns
    # --------------------------------------------------------

    date_columns = [
        "Created_Date",
        "Closed_Date",
        "Updated_At"
    ]

    for column in date_columns:

        df[column] = pd.to_datetime(
            df[column],
            errors="coerce"
        )

    # --------------------------------------------------------
    # Resolution time
    # --------------------------------------------------------

    df["Resolution_Time_Hours"] = pd.to_numeric(
        df["Resolution_Time_Hours"],
        errors="coerce"
    )

    # --------------------------------------------------------
    # Duplicate Ticket IDs
    # --------------------------------------------------------

    duplicate_count = int(
        df["Ticket_ID"]
        .duplicated(keep="last")
        .sum()
    )

    if duplicate_count > 0:

        print(
            f"WARNING: Found {duplicate_count} "
            "duplicate Ticket_ID rows."
        )

        df = df.drop_duplicates(
            subset=["Ticket_ID"],
            keep="last"
        ).copy()

    print(
        f"Rows ready for MySQL: {len(df):,}"
    )

    return df


# ============================================================
# CONVERT PANDAS VALUES TO MYSQL VALUES
# ============================================================

def clean_value(value):

    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    if isinstance(value, str):

        value = value.strip()

        if value == "":
            return None

    return value


# ============================================================
# CONNECT TO MYSQL SERVER
# ============================================================

def connect_to_server():

    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD
    )


# ============================================================
# CONNECT TO DATABASE
# ============================================================

def connect_to_database():

    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )


# ============================================================
# CREATE DATABASE AND TABLE
# ============================================================

def create_database_and_table():

    print_header("CREATING MYSQL DATABASE AND TABLE")

    connection = None
    cursor = None

    try:

        connection = connect_to_server()
        cursor = connection.cursor()

        cursor.execute(CREATE_DATABASE_SQL)

        connection.commit()

        print(
            f"Database ready: {DB_NAME}"
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    connection = None
    cursor = None

    try:

        connection = connect_to_database()
        cursor = connection.cursor()

        cursor.execute(CREATE_TABLE_SQL)

        cursor.execute(
            f"SHOW COLUMNS FROM `{TABLE_NAME}`"
        )

        existing_columns = {
            row[0]
            for row in cursor.fetchall()
        }

        for column, definition in TABLE_MIGRATIONS.items():
            if column not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE `{TABLE_NAME}` "
                    f"ADD COLUMN `{column}` {definition}"
                )
                print(
                    f"Added missing column: {column}"
                )

        for column, definition in TABLE_COLUMN_UPDATES.items():
            cursor.execute(
                f"ALTER TABLE `{TABLE_NAME}` "
                f"MODIFY COLUMN `{column}` {definition}"
            )

        connection.commit()

        print(
            f"Table ready: "
            f"{DB_NAME}.{TABLE_NAME}"
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ============================================================
# CONVERT DATAFRAME TO MYSQL RECORDS
# ============================================================

def dataframe_to_records(df):

    records = []

    for _, row in df.iterrows():

        record = tuple(
            clean_value(row[column])
            for column in EXPECTED_COLUMNS
        )

        records.append(record)

    return records


# ============================================================
# LOAD DATA
# ============================================================

def load_data(df):

    print_header("LOADING DATA INTO MYSQL")

    records = dataframe_to_records(df)

    if not records:

        print("No records found.")
        return

    connection = None
    cursor = None

    try:

        connection = connect_to_database()
        cursor = connection.cursor()

        print(
            f"Records to load: "
            f"{len(records):,}"
        )

        print("Loading...")

        cursor.executemany(
            INSERT_SQL,
            records
        )

        connection.commit()

        print()
        print("Database load: COMPLETED")
        print(
            f"MySQL affected rows: "
            f"{cursor.rowcount:,}"
        )

    except Error:

        if connection:
            connection.rollback()

        raise

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ============================================================
# VERIFY DATA
# ============================================================

def verify_data(expected_count):

    print_header("VERIFYING MYSQL DATA")

    connection = None
    cursor = None

    try:

        connection = connect_to_database()
        cursor = connection.cursor()

        # ----------------------------------------------------
        # Total rows
        # ----------------------------------------------------

        cursor.execute(
            f"""
            SELECT COUNT(*)
            FROM `{TABLE_NAME}`;
            """
        )

        result = cursor.fetchone()

        actual_count = (
            int(result[0])
            if result
            else 0
        )

        print(
            f"Rows in MySQL : {actual_count:,}"
        )

        print(
            f"Rows from CSV : {expected_count:,}"
        )

        # ----------------------------------------------------
        # Unique tickets
        # ----------------------------------------------------

        cursor.execute(
            f"""
            SELECT COUNT(DISTINCT Ticket_ID)
            FROM `{TABLE_NAME}`;
            """
        )

        unique_count = int(
            cursor.fetchone()[0]
        )

        print(
            f"Unique Ticket IDs : "
            f"{unique_count:,}"
        )

        # ----------------------------------------------------
        # Status distribution
        # ----------------------------------------------------

        print()
        print("Status distribution:")

        cursor.execute(
            f"""
            SELECT
                Status,
                COUNT(*) AS Ticket_Count
            FROM `{TABLE_NAME}`
            GROUP BY Status
            ORDER BY Ticket_Count DESC;
            """
        )

        for status, count in cursor.fetchall():

            print(
                f"  {status}: {count:,}"
            )

        # ----------------------------------------------------
        # Category distribution
        # ----------------------------------------------------

        print()
        print("Top categories:")

        cursor.execute(
            f"""
            SELECT
                Category,
                COUNT(*) AS Ticket_Count
            FROM `{TABLE_NAME}`
            WHERE Category IS NOT NULL
            GROUP BY Category
            ORDER BY Ticket_Count DESC
            LIMIT 10;
            """
        )

        for category, count in cursor.fetchall():

            print(
                f"  {category}: {count:,}"
            )

        # ----------------------------------------------------
        # Sample records
        # ----------------------------------------------------

        print()
        print("Sample records:")
        print("-" * 70)

        cursor.execute(
            f"""
            SELECT
                Ticket_ID,
                Requester_Name,
                Location,
                Ticket_Type,
                Category,
                Sub_Category,
                Status
            FROM `{TABLE_NAME}`
            ORDER BY Ticket_ID
            LIMIT 5;
            """
        )

        for row in cursor.fetchall():

            print(
                f"Ticket_ID={row[0]} | "
                f"Requester={row[1]} | "
                f"Location={row[2]} | "
                f"Type={row[3]} | "
                f"Category={row[4]} | "
                f"Sub_Category={row[5]} | "
                f"Status={row[6]}"
            )

        # ----------------------------------------------------
        # Final verification
        # ----------------------------------------------------

        print()

        if actual_count >= expected_count:

            print("Verification: PASSED")

        else:

            print(
                "Verification: WARNING"
            )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ============================================================
# MAIN
# ============================================================

def main():

    print_header(
        "IT HELPDESK TICKET INTELLIGENCE"
    )

    print(
        "KB PORTAL - MYSQL DATA LOAD"
    )

    print()
    print("Configuration:")
    print(f"  Host     : {DB_HOST}")
    print(f"  Port     : {DB_PORT}")
    print(f"  User     : {DB_USER}")
    print(f"  Database : {DB_NAME}")
    print(f"  Table    : {TABLE_NAME}")

    try:

        # 1. Load cleaned CSV
        df = load_csv()

        # 2. Validate schema
        validate_columns(df)

        # 3. Prepare data
        df = prepare_dataframe(df)

        # 4. Create database/table
        create_database_and_table()

        # 5. Load records
        load_data(df)

        # 6. Verify
        verify_data(len(df))

        print_header(
            "MYSQL LOAD COMPLETED SUCCESSFULLY"
        )

        print(
            f"Database : {DB_NAME}"
        )

        print(
            f"Table    : {TABLE_NAME}"
        )

        print()
        print("You can now run:")

        print(
            f"  USE {DB_NAME};"
        )

        print(
            f"  SELECT COUNT(*) "
            f"FROM {TABLE_NAME};"
        )

        print(
            f"  SELECT * "
            f"FROM {TABLE_NAME} "
            f"LIMIT 5;"
        )

    except FileNotFoundError as error:

        print()
        print("ERROR:")
        print(error)
        sys.exit(1)

    except ValueError as error:

        print()
        print("ERROR:")
        print(error)
        sys.exit(1)

    except Error as error:

        print()
        print("MYSQL ERROR:")
        print("-" * 70)
        print(error)

        print()
        print("Check:")
        print("1. MySQL Server is running.")
        print("2. Username/password are correct.")
        print("3. DB_HOST and DB_PORT are correct.")
        print("4. The MySQL user has database permissions.")

        sys.exit(1)

    except Exception as error:

        print()
        print("UNEXPECTED ERROR:")
        print("-" * 70)
        print(
            f"{type(error).__name__}: {error}"
        )

        sys.exit(1)


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
