"""
IT Helpdesk Ticket Intelligence KB
===================================

QUERY AI / AGENT

ARCHITECTURE
------------

For factual / analytical questions:

    User Question
          |
          v
    Query Type Detection
          |
          v
        MySQL
     Source of Truth
          |
          v
    Deterministic Answer


For knowledge / explanatory questions:

    User Question
          |
          v
    Query Type Detection
          |
          v
        MySQL
          |
          +------------------+
          |                  |
          v                  v
      Historical          FAISS / KB
       Evidence             |
          |                 |
          +--------+--------+
                   |
                   v
                Ollama
                   |
                   v
             Natural Answer


IMPORTANT
---------

MySQL is the source of truth for:

    ANALYTICS
    SPECIFIC
    SLA_RATE
    ERROR_RATE
    RESOLUTION
    RECOMMENDATION

Ollama may be used for:

    PREVENTION
    GENERAL

Prevention and general answers must use only:

    1. Historical MySQL evidence
    2. Relevant KB evidence

The system must:

    - Preserve exact historical terminology.
    - Never invent ticket facts.
    - Never change numerical values.
    - Never treat SLA breach rate as error rate.
    - Never add an unwanted database filter.
    - Never return unrelated KB articles when relevant
      filtered KB articles are available.
"""


# ============================================================
# IMPORTS
# ============================================================

import os
import sys
import json
import re
import string
import requests
import mysql.connector

from pathlib import Path
from dotenv import load_dotenv


# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SRC_DIR = PROJECT_ROOT / "src"
AI_DIR = SRC_DIR / "ai"
KB_DIR = SRC_DIR / "kb"

MODELS_DIR = PROJECT_ROOT / "models"

FAISS_DIR = MODELS_DIR / "faiss_index"

EMBEDDING_MODEL_DIR = (
    MODELS_DIR
    / "embedding_model"
    / "all-MiniLM-L6-v2"
)

KB_ARTICLES_PATH = (
    PROJECT_ROOT
    / "data"
    / "kb"
    / "kb_articles.csv"
)

FAISS_INDEX_PATH = (
    FAISS_DIR
    / "kb_faiss.index"
)

KB_METADATA_PATH = (
    FAISS_DIR
    / "kb_metadata.csv"
)


# ============================================================
# PYTHON PATH
# ============================================================

if str(PROJECT_ROOT) not in sys.path:

    sys.path.insert(
        0,
        str(PROJECT_ROOT)
    )


# ============================================================
# ENVIRONMENT
# ============================================================

ENV_PATH = PROJECT_ROOT / ".env"

load_dotenv(
    ENV_PATH
)


# ============================================================
# CONFIGURATION
# ============================================================

MYSQL_HOST = os.getenv(
    "DB_HOST",
    "localhost"
)

MYSQL_PORT = int(
    os.getenv(
        "DB_PORT",
        "3306"
    )
)

MYSQL_USER = os.getenv(
    "DB_USER",
    "root"
)

MYSQL_PASSWORD = os.getenv(
    "DB_PASSWORD",
    ""
)

MYSQL_DATABASE = os.getenv(
    "DB_NAME",
    "IT_HELPDESK_DB"
)

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/generate"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "llama3.1"
)

OLLAMA_TIMEOUT = int(
    os.getenv(
        "OLLAMA_TIMEOUT",
        "240"
    )
)


# ============================================================
# RESULT LIMITS
# ============================================================

COMMON_ISSUE_LIMIT = 50

RESOLUTION_LIMIT = 50

ROOT_CAUSE_LIMIT = 50

KB_TOP_K = 5

# Retrieve more FAISS candidates before applying filters.
KB_SEARCH_CANDIDATES = 30


# ============================================================
# DATABASE TABLE
# ============================================================

TICKETS_TABLE = "tickets"


# ============================================================
# GLOBAL RAG OBJECTS
# ============================================================

embedding_model = None
faiss_index = None
kb_metadata = None
kb_articles = None


# ============================================================
# GLOBAL DATABASE VALUES
# ============================================================

DB_VALUES = {

    "Region": [],
    "Account": [],
    "Project": [],
    "Department": [],
    "Category": [],
    "Sub_Category": [],
    "Priority": []

}


# ============================================================
# DATABASE SCHEMA
# ============================================================

DB_COLUMNS = set()


# ============================================================
# DISPLAY
# ============================================================

print("=" * 70)
print("IT HELPDESK QUERY AI")
print("=" * 70)

print()
print("Project root:")
print(PROJECT_ROOT)

print()
print("Embedding model:")
print(EMBEDDING_MODEL_DIR)

print()
print("FAISS index:")
print(FAISS_INDEX_PATH)

print()
print("KB metadata:")
print(KB_METADATA_PATH)

print()
print("KB articles:")
print(KB_ARTICLES_PATH)


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(value):

    if value is None:

        return ""

    return str(value).strip()


def normalize_for_matching(value):

    if value is None:

        return ""

    value = str(value)

    value = value.strip()

    value = value.strip(
        string.punctuation + " "
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value.lower().strip()


def clean_entity_value(value):

    if value is None:

        return ""

    value = str(value).strip()

    value = value.rstrip(
        string.punctuation + " "
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value.strip()


# ============================================================
# EXACT / SAFE DATABASE VALUE MATCHING
#
# IMPORTANT FIX:
#
# Old logic:
#
#     if normalized_value in question_normalized
#
# caused:
#
#     IT -> critical
#
# because "it" exists inside "critical".
#
# New logic uses word boundaries for normal values.
# ============================================================

def database_value_matches(
    question,
    value
):

    question_normalized = normalize_for_matching(
        question
    )

    value_normalized = normalize_for_matching(
        value
    )

    if not question_normalized or not value_normalized:

        return False

    # --------------------------------------------------------
    # Multi-word values
    #
    # Example:
    # Project B
    # P1-Critical
    # Application Access
    # --------------------------------------------------------

    if " " in value_normalized:

        pattern = (
            r"(?<!\w)"
            + re.escape(value_normalized)
            + r"(?!\w)"
        )

        return bool(
            re.search(
                pattern,
                question_normalized
            )
        )

    # --------------------------------------------------------
    # Single-word values
    #
    # Example:
    # IT
    # APAC
    # Finance
    # Network
    # --------------------------------------------------------

    pattern = (
        r"(?<!\w)"
        + re.escape(value_normalized)
        + r"(?!\w)"
    )

    return bool(
        re.search(
            pattern,
            question_normalized
        )
    )


# ============================================================
# CHECK OLLAMA
# ============================================================

def check_ollama():

    print()
    print("Checking Ollama...")

    try:

        response = requests.get(
            "http://localhost:11434/api/tags",
            timeout=5
        )

        if response.status_code == 200:

            print(
                "Ollama: RUNNING"
            )

            return True

    except Exception as error:

        print(
            "Ollama: NOT AVAILABLE"
        )

        print(
            "Reason:",
            error
        )

    return False


OLLAMA_AVAILABLE = check_ollama()


# ============================================================
# LOAD RAG SYSTEM
# ============================================================

def load_rag_system():

    global embedding_model
    global faiss_index
    global kb_metadata
    global kb_articles

    print()
    print("-" * 70)
    print("LOADING KB / RAG")
    print("-" * 70)

    print(
        "Embedding model :",
        "FOUND"
        if EMBEDDING_MODEL_DIR.exists()
        else "NOT FOUND"
    )

    print(
        "FAISS index     :",
        "FOUND"
        if FAISS_INDEX_PATH.exists()
        else "NOT FOUND"
    )

    print(
        "KB metadata     :",
        "FOUND"
        if KB_METADATA_PATH.exists()
        else "NOT FOUND"
    )

    print(
        "KB articles     :",
        "FOUND"
        if KB_ARTICLES_PATH.exists()
        else "NOT FOUND"
    )

    try:

        from sentence_transformers import (
            SentenceTransformer
        )

        import faiss
        import pandas as pd

    except Exception as error:

        print()
        print(
            "RAG package warning:",
            error
        )

        return False

    # --------------------------------------------------------
    # EMBEDDING MODEL
    # --------------------------------------------------------

    try:

        if EMBEDDING_MODEL_DIR.exists():

            print()
            print(
                "Loading embedding model..."
            )

            embedding_model = SentenceTransformer(
                str(
                    EMBEDDING_MODEL_DIR
                )
            )

            print(
                "Embedding model loaded."
            )

            print(
                "Embedding dimension:",
                embedding_model.get_embedding_dimension()
            )

    except Exception as error:

        print(
            "Embedding model warning:",
            error
        )

        embedding_model = None

    # --------------------------------------------------------
    # FAISS
    # --------------------------------------------------------

    try:

        if FAISS_INDEX_PATH.exists():

            print()
            print(
                "Loading FAISS index..."
            )

            faiss_index = faiss.read_index(
                str(
                    FAISS_INDEX_PATH
                )
            )

            print(
                "FAISS vectors:",
                faiss_index.ntotal
            )

    except Exception as error:

        print(
            "FAISS warning:",
            error
        )

        faiss_index = None

    # --------------------------------------------------------
    # METADATA
    # --------------------------------------------------------

    try:

        if KB_METADATA_PATH.exists():

            kb_metadata = pd.read_csv(
                KB_METADATA_PATH
            )

            print(
                "KB metadata rows:",
                len(kb_metadata)
            )

    except Exception as error:

        print(
            "KB metadata warning:",
            error
        )

        kb_metadata = None

    # --------------------------------------------------------
    # KB ARTICLES
    # --------------------------------------------------------

    try:

        if KB_ARTICLES_PATH.exists():

            kb_articles = pd.read_csv(
                KB_ARTICLES_PATH
            )

            print(
                "KB article rows:",
                len(kb_articles)
            )

    except Exception as error:

        print(
            "KB articles warning:",
            error
        )

        kb_articles = None

    if (
        embedding_model is not None
        and faiss_index is not None
        and kb_metadata is not None
    ):

        print()
        print(
            "KB / RAG system loaded."
        )

        return True

    print()
    print(
        "KB / RAG system partially loaded."
    )

    return False


RAG_AVAILABLE = load_rag_system()


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_db_connection():

    print()
    print("-" * 70)
    print("CONNECTING TO MYSQL")
    print("-" * 70)

    print(
        "Host     :",
        MYSQL_HOST
    )

    print(
        "Port     :",
        MYSQL_PORT
    )

    print(
        "Database :",
        MYSQL_DATABASE
    )

    connection = mysql.connector.connect(

        host=MYSQL_HOST,

        port=MYSQL_PORT,

        user=MYSQL_USER,

        password=MYSQL_PASSWORD,

        database=MYSQL_DATABASE

    )

    print(
        "MySQL connection successful."
    )

    return connection


# ============================================================
# LOAD DATABASE SCHEMA
# ============================================================

def load_database_schema(connection):

    global DB_COLUMNS

    cursor = connection.cursor()

    cursor.execute(
        f"""
        SHOW COLUMNS
        FROM `{TICKETS_TABLE}`
        """
    )

    rows = cursor.fetchall()

    cursor.close()

    DB_COLUMNS = {

        row[0]
        for row in rows

    }

    print()
    print(
        "Detected database columns:",
        len(DB_COLUMNS)
    )


# ============================================================
# CHECK COLUMN
# ============================================================

def has_column(column_name):

    return column_name in DB_COLUMNS


# ============================================================
# LOAD DISTINCT DATABASE VALUES
# ============================================================

def load_database_values(connection):

    global DB_VALUES

    columns = [

        "Region",
        "Account",
        "Project",
        "Department",
        "Category",
        "Sub_Category",
        "Priority"

    ]

    cursor = connection.cursor()

    for column in columns:

        if not has_column(column):

            DB_VALUES[column] = []

            continue

        try:

            query = f"""
                SELECT DISTINCT `{column}`
                FROM `{TICKETS_TABLE}`
                WHERE `{column}` IS NOT NULL
                  AND TRIM(`{column}`) <> ''
            """

            cursor.execute(
                query
            )

            values = []

            for row in cursor.fetchall():

                value = normalize_text(
                    row[0]
                )

                if value:

                    values.append(
                        value
                    )

            DB_VALUES[column] = values

        except Exception as error:

            print(
                f"Warning loading {column}:",
                error
            )

            DB_VALUES[column] = []

    cursor.close()


# ============================================================
# FIND DATABASE VALUE
# ============================================================

def find_database_value(
    question,
    column
):

    candidates = DB_VALUES.get(
        column,
        []
    )

    matches = []

    for value in candidates:

        if database_value_matches(
            question,
            value
        ):

            matches.append(
                value
            )

    if not matches:

        return None

    # Prefer the longest matching value.
    matches.sort(
        key=lambda x: len(
            normalize_for_matching(x)
        ),
        reverse=True
    )

    return matches[0]


# ============================================================
# FILTER DETECTION
# ============================================================

def detect_filters(question):

    filters = {}

    # --------------------------------------------------------
    # ACCOUNT
    # --------------------------------------------------------

    account = find_database_value(
        question,
        "Account"
    )

    if account:

        filters["Account"] = account

    # --------------------------------------------------------
    # PROJECT
    # --------------------------------------------------------

    project = find_database_value(
        question,
        "Project"
    )

    if project:

        filters["Project"] = project

    # --------------------------------------------------------
    # REGION
    # --------------------------------------------------------

    region = find_database_value(
        question,
        "Region"
    )

    if region:

        filters["Region"] = region

    # --------------------------------------------------------
    # DEPARTMENT
    # --------------------------------------------------------

    department = find_database_value(
        question,
        "Department"
    )

    if department:

        filters["Department"] = department

    # --------------------------------------------------------
    # CATEGORY
    # --------------------------------------------------------

    category = find_database_value(
        question,
        "Category"
    )

    if category:

        filters["Category"] = category

    # --------------------------------------------------------
    # SUB-CATEGORY
    # --------------------------------------------------------

    sub_category = find_database_value(
        question,
        "Sub_Category"
    )

    if sub_category:

        filters["Sub_Category"] = sub_category

    # --------------------------------------------------------
    # PRIORITY
    # --------------------------------------------------------

    priority = find_database_value(
        question,
        "Priority"
    )

    if priority:

        filters["Priority"] = priority

    # --------------------------------------------------------
    # REGION ALIAS
    # --------------------------------------------------------

    if "Region" not in filters:

        region_map = {

            "apac": "APAC",
            "emea": "EMEA",
            "americas": "Americas",
            "america": "Americas"

        }

        q = normalize_for_matching(
            question
        )

        for keyword, value in region_map.items():

            if re.search(
                rf"(?<!\w){re.escape(keyword)}(?!\w)",
                q
            ):

                filters["Region"] = value

                break

    # --------------------------------------------------------
    # PRIORITY ALIAS
    # --------------------------------------------------------

    if "Priority" not in filters:

        q = normalize_for_matching(
            question
        )

        priority_map = {

            "critical": "P1-Critical",
            "high": "P2-High",
            "medium": "P3-Medium",
            "low": "P4-Low"

        }

        for keyword, value in priority_map.items():

            if re.search(
                rf"(?<!\w){re.escape(keyword)}(?!\w)",
                q
            ):

                filters["Priority"] = value

                break

    return filters


# ============================================================
# QUERY TYPE DETECTION
# ============================================================

def detect_query_type(question):

    q = normalize_for_matching(
        question
    )

    # --------------------------------------------------------
    # PREVENTION
    # --------------------------------------------------------

    prevention_phrases = [

        "how can we prevent",
        "how can i prevent",
        "how do we prevent",
        "how do i prevent",
        "how to prevent",
        "prevent this issue",
        "prevent the issue",
        "prevent issues",
        "avoid this issue",
        "avoid the issue",
        "reduce recurring",
        "reduce recurrence",
        "stop this from happening",
        "stop this issue",
        "prevent future"

    ]

    if any(
        phrase in q
        for phrase in prevention_phrases
    ):

        return "PREVENTION"

    # --------------------------------------------------------
    # RECOMMENDATION
    # --------------------------------------------------------

    recommendation_phrases = [

        "recommend",
        "recommendation",
        "recommended",
        "what should i do",
        "what should we do",
        "how should i resolve",
        "how should we resolve",
        "how can i resolve",
        "how can we resolve",
        "what is the recommended resolution",
        "best way to resolve",
        "what action should we take"

    ]

    if any(
        phrase in q
        for phrase in recommendation_phrases
    ):

        return "RECOMMENDATION"

    # --------------------------------------------------------
    # RESOLUTION
    # --------------------------------------------------------

    resolution_phrases = [

        "historical resolution",
        "historical resolutions",
        "what resolution",
        "what resolutions",
        "resolution used",
        "resolutions used",
        "how was it resolved",
        "how were they resolved",
        "how was the issue resolved",
        "how were the issues resolved",
        "how did we resolve",
        "how did we fix",
        "fix used",
        "solution used",
        "solutions used",
        "past resolution",
        "previous resolution",
        "how were network issues resolved"

    ]

    if any(
        phrase in q
        for phrase in resolution_phrases
    ):

        return "RESOLUTION"

    # --------------------------------------------------------
    # ERROR RATE
    # --------------------------------------------------------

    error_rate_phrases = [

        "error rate",
        "error percentage",
        "failure rate",
        "failure percentage",
        "incident failure rate"

    ]

    if any(
        phrase in q
        for phrase in error_rate_phrases
    ):

        return "ERROR_RATE"

    # --------------------------------------------------------
    # SLA RATE
    # --------------------------------------------------------

    sla_rate_phrases = [

        "sla breach",
        "sla breach rate",
        "sla compliance",
        "sla compliance rate",
        "compliance rate",
        "breach rate",
        "sla percentage",
        "sla %"

    ]

    if any(
        phrase in q
        for phrase in sla_rate_phrases
    ):

        return "SLA_RATE"

    # --------------------------------------------------------
    # SPECIFIC / COMMON ISSUES
    # --------------------------------------------------------

    specific_phrases = [

        "common issues",
        "common issue",
        "recurring issues",
        "recurring issue",
        "most common",
        "most frequent",
        "frequent issues",
        "frequent issue",
        "top issues",
        "top issue",
        "top problems",
        "common problems",
        "recurring problems",
        "frequency of issues"

    ]

    if any(
        phrase in q
        for phrase in specific_phrases
    ):

        return "SPECIFIC"

    # --------------------------------------------------------
    # ANALYTICS
    # --------------------------------------------------------

    analytics_phrases = [

        "how many",
        "number of",
        "total tickets",
        "ticket count",
        "count of tickets",
        "average",
        "avg",
        "mean",
        "median",
        "total",
        "how much time",
        "resolution time",
        "tickets do we have"

    ]

    if any(
        phrase in q
        for phrase in analytics_phrases
    ):

        return "ANALYTICS"

    return "GENERAL"


# ============================================================
# SQL CONDITION
# ============================================================

def add_condition(
    where_clause,
    condition
):

    if not where_clause:

        return (
            "WHERE "
            + condition
        )

    return (
        where_clause
        + " AND "
        + condition
    )


# ============================================================
# BUILD WHERE CLAUSE
# ============================================================

def build_where_clause(filters):

    where_clause = ""

    values = []

    allowed_columns = {

        "Region": "Region",
        "Account": "Account",
        "Project": "Project",
        "Department": "Department",
        "Category": "Category",
        "Sub_Category": "Sub_Category",
        "Priority": "Priority"

    }

    for key, value in filters.items():

        if key not in allowed_columns:

            continue

        column = allowed_columns[key]

        if not has_column(column):

            continue

        where_clause = add_condition(

            where_clause,

            f"`{column}` = %s"

        )

        values.append(
            value
        )

    return (
        where_clause,
        values
    )


# ============================================================
# OVERALL ANALYTICS
# ============================================================

def get_overall_analytics(
    connection,
    where_clause,
    values
):

    query = f"""

        SELECT

            COUNT(*) AS Total_Tickets,

            SUM(
                CASE
                    WHEN Closed_Date IS NOT NULL
                    THEN 1
                    ELSE 0
                END
            ) AS Closed_Tickets,

            SUM(
                CASE
                    WHEN Closed_Date IS NULL
                    THEN 1
                    ELSE 0
                END
            ) AS Open_Tickets,

            ROUND(
                AVG(
                    Resolution_Time_Hours
                ),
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

        FROM `{TICKETS_TABLE}`

        {where_clause}

    """

    cursor = connection.cursor(
        dictionary=True
    )

    cursor.execute(
        query,
        values
    )

    result = cursor.fetchone()

    cursor.close()

    return result


# ============================================================
# COMMON / RECURRING ISSUES
# ============================================================

def get_common_issues(
    connection,
    where_clause,
    values,
    limit=COMMON_ISSUE_LIMIT
):

    query = f"""

        SELECT

            Category,

            Sub_Category,

            Issue_Type,

            COUNT(*) AS Ticket_Count,

            ROUND(
                AVG(
                    Resolution_Time_Hours
                ),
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

        FROM `{TICKETS_TABLE}`

        {where_clause}

        GROUP BY

            Category,
            Sub_Category,
            Issue_Type

        ORDER BY

            Ticket_Count DESC

        LIMIT %s

    """

    cursor = connection.cursor(
        dictionary=True
    )

    cursor.execute(
        query,
        values + [limit]
    )

    results = cursor.fetchall()

    cursor.close()

    return results


# ============================================================
# ROOT CAUSE ANALYSIS
# ============================================================

def get_root_cause_analysis(
    connection,
    where_clause,
    values,
    limit=ROOT_CAUSE_LIMIT
):

    if not has_column("Root_Cause"):

        return []

    root_where = where_clause

    root_where = add_condition(
        root_where,
        "Root_Cause IS NOT NULL"
    )

    root_where = add_condition(
        root_where,
        "TRIM(Root_Cause) <> ''"
    )

    query = f"""

        SELECT

            Root_Cause,

            COUNT(*) AS Ticket_Count,

            ROUND(
                AVG(
                    Resolution_Time_Hours
                ),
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

        FROM `{TICKETS_TABLE}`

        {root_where}

        GROUP BY

            Root_Cause

        ORDER BY

            Ticket_Count DESC

        LIMIT %s

    """

    cursor = connection.cursor(
        dictionary=True
    )

    cursor.execute(
        query,
        values + [limit]
    )

    results = cursor.fetchall()

    cursor.close()

    return results


# ============================================================
# HISTORICAL RESOLUTION ANALYSIS
# ============================================================

def get_resolution_analysis(
    connection,
    where_clause,
    values,
    limit=RESOLUTION_LIMIT
):

    if (
        not has_column("Resolution_Description")
        or not has_column("Resolution_Type")
    ):

        return []

    resolution_where = where_clause

    resolution_where = add_condition(
        resolution_where,
        "Resolution_Description IS NOT NULL"
    )

    resolution_where = add_condition(
        resolution_where,
        "TRIM(Resolution_Description) <> ''"
    )

    resolution_where = add_condition(
        resolution_where,
        "Resolution_Type IS NOT NULL"
    )

    resolution_where = add_condition(
        resolution_where,
        "TRIM(Resolution_Type) <> ''"
    )

    query = f"""

        SELECT

            Resolution_Type,

            Resolution_Description,

            COUNT(*) AS Ticket_Count,

            ROUND(
                AVG(
                    Resolution_Time_Hours
                ),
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

        FROM `{TICKETS_TABLE}`

        {resolution_where}

        GROUP BY

            Resolution_Type,
            Resolution_Description

        ORDER BY

            Ticket_Count DESC

        LIMIT %s

    """

    cursor = connection.cursor(
        dictionary=True
    )

    cursor.execute(
        query,
        values + [limit]
    )

    results = cursor.fetchall()

    cursor.close()

    return results


# ============================================================
# SLA RATE ANALYSIS
# ============================================================

def get_sla_rate_analysis(
    connection,
    where_clause,
    values
):

    query = f"""

        SELECT

            COUNT(*) AS Total_Tickets,

            SUM(
                CASE
                    WHEN SLA_Status = 'Met'
                    THEN 1
                    ELSE 0
                END
            ) AS SLA_Met_Tickets,

            SUM(
                CASE
                    WHEN SLA_Status = 'Breached'
                    THEN 1
                    ELSE 0
                END
            ) AS SLA_Breached_Tickets,

            ROUND(

                (
                    SUM(
                        CASE
                            WHEN SLA_Status = 'Breached'
                            THEN 1
                            ELSE 0
                        END
                    )
                    /
                    NULLIF(
                        COUNT(*),
                        0
                    )
                ) * 100,

                2

            ) AS SLA_Breach_Rate,

            ROUND(

                (
                    SUM(
                        CASE
                            WHEN SLA_Status = 'Met'
                            THEN 1
                            ELSE 0
                        END
                    )
                    /
                    NULLIF(
                        COUNT(*),
                        0
                    )
                ) * 100,

                2

            ) AS SLA_Compliance_Rate

        FROM `{TICKETS_TABLE}`

        {where_clause}

    """

    cursor = connection.cursor(
        dictionary=True
    )

    cursor.execute(
        query,
        values
    )

    result = cursor.fetchone()

    cursor.close()

    return result


# ============================================================
# ERROR RATE ANALYSIS
# ============================================================

def get_error_rate_analysis(
    connection,
    where_clause,
    values
):

    error_columns = [

        "Error_Status",
        "Error_Flag",
        "Failure_Status",
        "Failure_Flag",
        "Incident_Status"

    ]

    detected_column = None

    for column in error_columns:

        if has_column(column):

            detected_column = column

            break

    if detected_column is None:

        return {

            "Available": False,

            "Reason":
                "No explicit error or failure indicator "
                "exists in the ticket dataset."

        }

    query = f"""

        SELECT

            COUNT(*) AS Total_Tickets,

            SUM(
                CASE
                    WHEN LOWER(
                        TRIM(`{detected_column}`)
                    )
                    IN (
                        'error',
                        'failed',
                        'failure',
                        'yes',
                        'true',
                        '1'
                    )
                    THEN 1
                    ELSE 0
                END
            ) AS Error_Tickets

        FROM `{TICKETS_TABLE}`

        {where_clause}

    """

    cursor = connection.cursor(
        dictionary=True
    )

    cursor.execute(
        query,
        values
    )

    result = cursor.fetchone()

    cursor.close()

    total = result.get(
        "Total_Tickets",
        0
    )

    error_tickets = result.get(
        "Error_Tickets",
        0
    )

    if total:

        error_rate = round(
            (
                error_tickets
                / total
            ) * 100,
            2
        )

    else:

        error_rate = 0

    return {

        "Available": True,

        "Error_Column":
            detected_column,

        "Total_Tickets":
            total,

        "Error_Tickets":
            error_tickets,

        "Error_Rate":
            error_rate

    }


# ============================================================
# RUN MYSQL ANALYTICS
# ============================================================

def run_analytics(
    connection,
    filters
):

    where_clause, values = (
        build_where_clause(
            filters
        )
    )

    overall = get_overall_analytics(
        connection,
        where_clause,
        values
    )

    common_issues = get_common_issues(
        connection,
        where_clause,
        values
    )

    root_causes = get_root_cause_analysis(
        connection,
        where_clause,
        values
    )

    resolutions = get_resolution_analysis(
        connection,
        where_clause,
        values
    )

    sla_rates = get_sla_rate_analysis(
        connection,
        where_clause,
        values
    )

    error_rates = get_error_rate_analysis(
        connection,
        where_clause,
        values
    )

    return {

        "overall":
            overall,

        "common_issues":
            common_issues,

        "root_causes":
            root_causes,

        "resolutions":
            resolutions,

        "sla_rates":
            sla_rates,

        "error_rates":
            error_rates

    }


# ============================================================
# KB FILTER MATCHING
# ============================================================

def kb_metadata_value(
    row,
    possible_columns
):

    for column in possible_columns:

        if column in row.index:

            value = normalize_text(
                row.get(column)
            )

            if value:

                return value

    return ""


def kb_row_matches_filters(
    row,
    filters
):

    if not filters:

        return True

    column_mapping = {

        "Region": [
            "Region"
        ],

        "Account": [
            "Account"
        ],

        "Project": [
            "Project"
        ],

        "Department": [
            "Department"
        ],

        "Category": [
            "Category"
        ],

        "Sub_Category": [
            "Sub_Category",
            "Sub-Category"
        ]

    }

    for filter_key, filter_value in filters.items():

        possible_columns = column_mapping.get(
            filter_key
        )

        if not possible_columns:

            continue

        kb_value = kb_metadata_value(
            row,
            possible_columns
        )

        # If KB has this field and it contains a value,
        # require an exact normalized match.
        if kb_value:

            if (
                normalize_for_matching(kb_value)
                !=
                normalize_for_matching(filter_value)
            ):

                return False

    return True


# ============================================================
# KB RELEVANCE SCORE
#
# FAISS gives semantic similarity.
#
# This additional score gives preference to KB records
# matching explicit user filters.
# ============================================================

def calculate_kb_filter_match_score(
    row,
    filters
):

    if not filters:

        return 0

    score = 0

    column_mapping = {

        "Region": [
            "Region"
        ],

        "Account": [
            "Account"
        ],

        "Project": [
            "Project"
        ],

        "Department": [
            "Department"
        ],

        "Category": [
            "Category"
        ],

        "Sub_Category": [
            "Sub_Category",
            "Sub-Category"
        ]

    }

    for filter_key, filter_value in filters.items():

        possible_columns = column_mapping.get(
            filter_key,
            []
        )

        kb_value = kb_metadata_value(
            row,
            possible_columns
        )

        if kb_value:

            if (
                normalize_for_matching(kb_value)
                ==
                normalize_for_matching(filter_value)
            ):

                score += 1

    return score


# ============================================================
# KB SEARCH
#
# IMPORTANT CHANGE:
#
# Search more FAISS candidates first.
# Then use the detected database filters to rank relevant
# KB articles higher.
#
# This prevents examples such as:
#
# User:
#   Project B
#
# KB:
#   unrelated Hardware article
#
# from being blindly sent to Ollama.
# ============================================================

def search_kb(
    question,
    filters=None,
    top_k=KB_TOP_K
):

    if not RAG_AVAILABLE:

        return []

    if (
        embedding_model is None
        or faiss_index is None
        or kb_metadata is None
    ):

        return []

    try:

        import numpy as np

        candidate_k = min(
            KB_SEARCH_CANDIDATES,
            faiss_index.ntotal
        )

        if candidate_k <= 0:

            return []

        query_embedding = embedding_model.encode(

            [question],

            normalize_embeddings=True

        )

        query_embedding = np.asarray(
            query_embedding,
            dtype="float32"
        )

        scores, indexes = (
            faiss_index.search(
                query_embedding,
                candidate_k
            )
        )

        candidates = []

        for score, index in zip(
            scores[0],
            indexes[0]
        ):

            if index < 0:

                continue

            if index >= len(kb_metadata):

                continue

            row = (
                kb_metadata.iloc[index]
            )

            filter_score = (
                calculate_kb_filter_match_score(
                    row,
                    filters or {}
                )
            )

            exact_filter_match = (
                kb_row_matches_filters(
                    row,
                    filters or {}
                )
            )

            candidates.append({

                "similarity":
                    round(
                        float(score),
                        4
                    ),

                "filter_match_score":
                    filter_score,

                "exact_filter_match":
                    exact_filter_match,

                "metadata":
                    row.to_dict()

            })

        if not candidates:

            return []

        # ----------------------------------------------------
        # First preference:
        #
        # 1. Exact filter match
        # 2. Number of matched filters
        # 3. Semantic similarity
        # ----------------------------------------------------

        candidates.sort(

            key=lambda item: (

                item["exact_filter_match"],

                item["filter_match_score"],

                item["similarity"]

            ),

            reverse=True

        )

        # ----------------------------------------------------
        # If explicit filters exist and matching KB records
        # are available, return only matching records.
        # ----------------------------------------------------

        if filters:

            matching_candidates = [

                item

                for item in candidates

                if item["exact_filter_match"]

            ]

            if matching_candidates:

                candidates = matching_candidates

        return candidates[:top_k]

    except Exception as error:

        print(
            "KB search warning:",
            error
        )

        return []


# ============================================================
# FILTER TEXT
# ============================================================

def get_filter_text(
    filters
):

    if not filters:

        return "No filters applied"

    return ", ".join(

        f"{key} = {value}"

        for key, value in filters.items()

    )


# ============================================================
# FORMAT COMMON ISSUES
# ============================================================

def generate_common_issues_fallback(
    analytics,
    filters
):

    common_issues = analytics.get(
        "common_issues",
        []
    )

    filter_text = get_filter_text(
        filters
    )

    if not common_issues:

        return (
            "No historical issue data was found.\n\n"
            f"Filters: {filter_text}"
        )

    lines = []

    lines.append(
        "Common / Recurring Issues"
    )

    lines.append("=" * 70)

    lines.append(
        f"Filters: {filter_text}"
    )

    lines.append("")

    lines.append(
        f"Total issue groups returned: "
        f"{len(common_issues)}"
    )

    lines.append("")

    for index, row in enumerate(
        common_issues,
        start=1
    ):

        category = normalize_text(
            row.get("Category")
        )

        sub_category = normalize_text(
            row.get("Sub_Category")
        )

        issue_type = normalize_text(
            row.get("Issue_Type")
        )

        ticket_count = row.get(
            "Ticket_Count"
        )

        avg_hours = row.get(
            "Avg_Resolution_Hours"
        )

        sla = row.get(
            "SLA_Compliance_Percentage"
        )

        lines.append(
            f"{index}. "
            f"Category: {category} | "
            f"Sub-Category: {sub_category} | "
            f"Issue Type: {issue_type}"
        )

        lines.append(
            f"   Ticket Count: {ticket_count}"
        )

        lines.append(
            f"   Average Resolution Time: "
            f"{avg_hours} hours"
        )

        lines.append(
            f"   SLA Compliance: {sla}%"
        )

        lines.append("")

    lines.append(
        "Ranking and metrics are calculated "
        "directly from historical MySQL ticket data."
    )

    return "\n".join(
        lines
    )


# ============================================================
# FORMAT ANALYTICS
# ============================================================

def generate_analytics_fallback(
    analytics,
    filters
):

    overall = analytics.get(
        "overall",
        {}
    )

    filter_text = get_filter_text(
        filters
    )

    total = overall.get(
        "Total_Tickets",
        0
    )

    if total is None:

        total = 0

    if total == 0:

        return (
            "No historical tickets were found.\n\n"
            f"Filters: {filter_text}"
        )

    lines = []

    lines.append(
        "Historical Analytics"
    )

    lines.append("=" * 70)

    lines.append(
        f"Filters: {filter_text}"
    )

    lines.append("")

    lines.append(
        f"Total tickets: "
        f"{overall.get('Total_Tickets')}"
    )

    lines.append(
        f"Closed tickets: "
        f"{overall.get('Closed_Tickets')}"
    )

    lines.append(
        f"Open tickets: "
        f"{overall.get('Open_Tickets')}"
    )

    lines.append(
        f"Average resolution time: "
        f"{overall.get('Average_Resolution_Hours')} hours"
    )

    lines.append(
        f"SLA compliance: "
        f"{overall.get('SLA_Compliance_Percentage')}%"
    )

    lines.append(
        f"SLA breached tickets: "
        f"{overall.get('SLA_Breached_Tickets')}"
    )

    lines.append("")

    lines.append(
        "All values are calculated directly "
        "from historical MySQL ticket data."
    )

    return "\n".join(
        lines
    )


# ============================================================
# FORMAT SLA RATE
# ============================================================

def generate_sla_rate_fallback(
    analytics,
    filters
):

    rates = analytics.get(
        "sla_rates",
        {}
    )

    filter_text = get_filter_text(
        filters
    )

    total = rates.get(
        "Total_Tickets"
    )

    if not total:

        return (
            "No historical tickets were found "
            "for the selected filters.\n\n"
            f"Filters: {filter_text}"
        )

    lines = []

    lines.append(
        "Historical SLA Analytics"
    )

    lines.append("=" * 70)

    lines.append(
        f"Filters: {filter_text}"
    )

    lines.append("")

    lines.append(
        f"Total tickets: {total}"
    )

    lines.append(
        f"SLA met: "
        f"{rates.get('SLA_Met_Tickets')}"
    )

    lines.append(
        f"SLA breached: "
        f"{rates.get('SLA_Breached_Tickets')}"
    )

    lines.append(
        f"SLA breach rate: "
        f"{rates.get('SLA_Breach_Rate')}%"
    )

    lines.append(
        f"SLA compliance rate: "
        f"{rates.get('SLA_Compliance_Rate')}%"
    )

    lines.append("")

    lines.append(
        "SLA values are calculated directly "
        "from historical MySQL ticket data."
    )

    return "\n".join(
        lines
    )


# ============================================================
# FORMAT ERROR RATE
# ============================================================

def generate_error_rate_fallback(
    analytics,
    filters
):

    error_data = analytics.get(
        "error_rates",
        {}
    )

    filter_text = get_filter_text(
        filters
    )

    if not error_data.get(
        "Available"
    ):

        return (
            "Error rate cannot be calculated from "
            "the current ticket dataset because there "
            "is no explicit error or failure indicator.\n\n"
            f"Filters: {filter_text}\n\n"
            "Note: SLA breach rate is not automatically "
            "treated as error rate."
        )

    total = error_data.get(
        "Total_Tickets",
        0
    )

    if not total:

        return (
            "No historical tickets were found.\n\n"
            f"Filters: {filter_text}"
        )

    lines = []

    lines.append(
        "Historical Error Rate Analytics"
    )

    lines.append("=" * 70)

    lines.append(
        f"Filters: {filter_text}"
    )

    lines.append("")

    lines.append(
        f"Error indicator used: "
        f"{error_data.get('Error_Column')}"
    )

    lines.append(
        f"Total tickets: "
        f"{error_data.get('Total_Tickets')}"
    )

    lines.append(
        f"Error tickets: "
        f"{error_data.get('Error_Tickets')}"
    )

    lines.append(
        f"Error rate: "
        f"{error_data.get('Error_Rate')}%"
    )

    lines.append("")

    lines.append(
        "Error rate is calculated using the explicit "
        "error/failure field in MySQL."
    )

    return "\n".join(
        lines
    )


# ============================================================
# FORMAT RESOLUTIONS
# ============================================================

def generate_resolution_fallback(
    analytics,
    filters
):

    resolutions = analytics.get(
        "resolutions",
        []
    )

    filter_text = get_filter_text(
        filters
    )

    if not resolutions:

        return (
            "There is insufficient historical "
            "resolution evidence for the "
            "selected filters.\n\n"
            f"Filters: {filter_text}"
        )

    lines = []

    lines.append(
        "Historical Resolutions"
    )

    lines.append("=" * 70)

    lines.append(
        f"Filters: {filter_text}"
    )

    lines.append("")

    lines.append(
        f"Total resolution groups returned: "
        f"{len(resolutions)}"
    )

    lines.append("")

    for index, row in enumerate(
        resolutions,
        start=1
    ):

        resolution_type = normalize_text(
            row.get(
                "Resolution_Type"
            )
        )

        description = normalize_text(
            row.get(
                "Resolution_Description"
            )
        )

        count = row.get(
            "Ticket_Count"
        )

        avg = row.get(
            "Avg_Resolution_Hours"
        )

        sla = row.get(
            "SLA_Compliance_Percentage"
        )

        lines.append(
            f"{index}. Resolution Type: "
            f"{resolution_type}"
        )

        lines.append(
            f"   Resolution: {description}"
        )

        lines.append(
            f"   Historical Ticket Count: {count}"
        )

        lines.append(
            f"   Average Resolution Time: "
            f"{avg} hours"
        )

        lines.append(
            f"   SLA Compliance: {sla}%"
        )

        lines.append("")

    lines.append(
        "The above resolutions are historical "
        "records from MySQL."
    )

    lines.append(
        "They do not guarantee that the same "
        "resolution will work for a future ticket."
    )

    return "\n".join(
        lines
    )


# ============================================================
# FORMAT ROOT CAUSES
# ============================================================

def generate_root_cause_fallback(
    analytics,
    filters
):

    root_causes = analytics.get(
        "root_causes",
        []
    )

    filter_text = get_filter_text(
        filters
    )

    if not root_causes:

        return (
            "No historical root-cause evidence "
            "was found.\n\n"
            f"Filters: {filter_text}"
        )

    lines = []

    lines.append(
        "Historical Root Causes"
    )

    lines.append("=" * 70)

    lines.append(
        f"Filters: {filter_text}"
    )

    lines.append("")

    for index, row in enumerate(
        root_causes,
        start=1
    ):

        root_cause = normalize_text(
            row.get(
                "Root_Cause"
            )
        )

        count = row.get(
            "Ticket_Count"
        )

        avg = row.get(
            "Avg_Resolution_Hours"
        )

        sla = row.get(
            "SLA_Compliance_Percentage"
        )

        lines.append(
            f"{index}. Root Cause: "
            f"{root_cause}"
        )

        lines.append(
            f"   Ticket Count: {count}"
        )

        lines.append(
            f"   Average Resolution Time: "
            f"{avg} hours"
        )

        lines.append(
            f"   SLA Compliance: {sla}%"
        )

        lines.append("")

    return "\n".join(
        lines
    )


# ============================================================
# RECOMMENDATION
# ============================================================

def generate_recommendation_fallback(
    analytics,
    filters
):

    resolutions = analytics.get(
        "resolutions",
        []
    )

    filter_text = get_filter_text(
        filters
    )

    if not resolutions:

        return (
            "There is insufficient historical "
            "evidence to make a reliable recommendation.\n\n"
            f"Filters: {filter_text}"
        )

    best = resolutions[0]

    resolution_type = normalize_text(
        best.get(
            "Resolution_Type"
        )
    )

    description = normalize_text(
        best.get(
            "Resolution_Description"
        )
    )

    ticket_count = best.get(
        "Ticket_Count"
    )

    avg_hours = best.get(
        "Avg_Resolution_Hours"
    )

    sla = best.get(
        "SLA_Compliance_Percentage"
    )

    lines = []

    lines.append(
        "Historical Recommendation"
    )

    lines.append("=" * 70)

    lines.append(
        f"Filters: {filter_text}"
    )

    lines.append("")

    lines.append(
        "Recommended starting point:"
    )

    lines.append(
        f"{resolution_type} - {description}"
    )

    lines.append("")

    lines.append(
        "Historical evidence:"
    )

    lines.append(
        f"- Ticket count: {ticket_count}"
    )

    lines.append(
        f"- Average resolution time: "
        f"{avg_hours} hours"
    )

    lines.append(
        f"- SLA compliance: {sla}%"
    )

    lines.append("")

    lines.append(
        "Complete historical resolution evidence:"
    )

    lines.append("")

    for index, row in enumerate(
        resolutions,
        start=1
    ):

        rtype = normalize_text(
            row.get(
                "Resolution_Type"
            )
        )

        desc = normalize_text(
            row.get(
                "Resolution_Description"
            )
        )

        count = row.get(
            "Ticket_Count"
        )

        avg = row.get(
            "Avg_Resolution_Hours"
        )

        sla_value = row.get(
            "SLA_Compliance_Percentage"
        )

        lines.append(
            f"{index}. {rtype} - {desc}"
        )

        lines.append(
            f"   Tickets: {count}"
        )

        lines.append(
            f"   Avg resolution: {avg} hours"
        )

        lines.append(
            f"   SLA compliance: {sla_value}%"
        )

        lines.append("")

    lines.append(
        "Recommendation is based on historical "
        "MySQL evidence and does not guarantee "
        "the same result for a future ticket."
    )

    return "\n".join(
        lines
    )


# ============================================================
# GENERAL FALLBACK
# ============================================================

def generate_general_fallback(
    analytics,
    filters
):

    overall = analytics.get(
        "overall",
        {}
    )

    common_issues = analytics.get(
        "common_issues",
        []
    )

    filter_text = get_filter_text(
        filters
    )

    lines = []

    lines.append(
        "IT Helpdesk Historical Overview"
    )

    lines.append("")

    lines.append(
        f"Filters: {filter_text}"
    )

    lines.append("")

    lines.append(
        f"Total tickets: "
        f"{overall.get('Total_Tickets', 0)}"
    )

    lines.append(
        f"Closed tickets: "
        f"{overall.get('Closed_Tickets', 0)}"
    )

    lines.append(
        f"Open tickets: "
        f"{overall.get('Open_Tickets', 0)}"
    )

    lines.append(
        f"Average resolution time: "
        f"{overall.get('Average_Resolution_Hours')} hours"
    )

    lines.append(
        f"SLA compliance: "
        f"{overall.get('SLA_Compliance_Percentage')}%"
    )

    if common_issues:

        lines.append("")

        lines.append(
            "Top issues:"
        )

        for index, row in enumerate(
            common_issues[:10],
            start=1
        ):

            lines.append(

                f"{index}. "
                f"{row.get('Category')} - "
                f"{row.get('Sub_Category')} - "
                f"{row.get('Issue_Type')} "
                f"({row.get('Ticket_Count')} tickets)"

            )

    return "\n".join(
        lines
    )


# ============================================================
# PREVENTION FALLBACK
# ============================================================

def generate_prevention_fallback(
    analytics,
    filters
):

    root_causes = analytics.get(
        "root_causes",
        []
    )

    resolutions = analytics.get(
        "resolutions",
        []
    )

    filter_text = get_filter_text(
        filters
    )

    lines = []

    lines.append(
        "Historical Prevention Guidance"
    )

    lines.append("=" * 70)

    lines.append(
        f"Filters: {filter_text}"
    )

    lines.append("")

    if root_causes:

        lines.append(
            "Historical root-cause evidence:"
        )

        lines.append("")

        for index, row in enumerate(
            root_causes[:10],
            start=1
        ):

            lines.append(
                f"{index}. {row.get('Root_Cause')}"
            )

            lines.append(
                f"   Historical tickets: "
                f"{row.get('Ticket_Count')}"
            )

        lines.append("")

    if resolutions:

        lines.append(
            "Historical actions/resolutions used:"
        )

        lines.append("")

        for index, row in enumerate(
            resolutions[:10],
            start=1
        ):

            lines.append(
                f"{index}. "
                f"{row.get('Resolution_Type')} - "
                f"{row.get('Resolution_Description')}"
            )

            lines.append(
                f"   Historical tickets: "
                f"{row.get('Ticket_Count')}"
            )

            lines.append(
                f"   SLA compliance: "
                f"{row.get('SLA_Compliance_Percentage')}%"
            )

        lines.append("")

    if not root_causes and not resolutions:

        return (
            "There is insufficient historical evidence "
            "to provide prevention guidance.\n\n"
            f"Filters: {filter_text}"
        )

    lines.append(
        "Prevention guidance should be based on "
        "addressing the historical root causes and "
        "standardizing the actions that were used "
        "successfully in similar historical tickets."
    )

    lines.append("")

    lines.append(
        "This is based on historical ticket evidence "
        "and should be validated before operational use."
    )

    return "\n".join(
        lines
    )


# ============================================================
# FILTER VALIDATION
# ============================================================

def validate_filters_against_data(
    analytics,
    filters
):

    overall = analytics.get(
        "overall",
        {}
    )

    total = overall.get(
        "Total_Tickets"
    )

    if total is None:

        return False

    if total == 0:

        return False

    return True


# ============================================================
# BUILD KB EVIDENCE
#
# This converts KB records into a compact JSON structure
# for Ollama.
# ============================================================

def prepare_kb_evidence(
    kb_results
):

    evidence = []

    for item in kb_results:

        metadata = item.get(
            "metadata",
            {}
        )

        evidence.append({

            "similarity":
                item.get(
                    "similarity"
                ),

            "filter_match_score":
                item.get(
                    "filter_match_score"
                ),

            "KB_ID":
                metadata.get(
                    "KB_ID",
                    metadata.get(
                        "KB_Id",
                        ""
                    )
                ),

            "Title":
                metadata.get(
                    "Title",
                    ""
                ),

            "Problem":
                metadata.get(
                    "Problem",
                    ""
                ),

            "Symptoms":
                metadata.get(
                    "Symptoms",
                    ""
                ),

            "Resolution":
                metadata.get(
                    "Resolution",
                    metadata.get(
                        "Resolution_Description",
                        ""
                    )
                ),

            "Resolution_Type":
                metadata.get(
                    "Resolution_Type",
                    ""
                ),

            "Category":
                metadata.get(
                    "Category",
                    ""
                ),

            "Sub_Category":
                metadata.get(
                    "Sub_Category",
                    metadata.get(
                        "Sub-Category",
                        ""
                    )
                ),

            "Issue_Type":
                metadata.get(
                    "Issue_Type",
                    ""
                ),

            "Region":
                metadata.get(
                    "Region",
                    ""
                ),

            "Account":
                metadata.get(
                    "Account",
                    ""
                ),

            "Project":
                metadata.get(
                    "Project",
                    ""
                ),

            "Department":
                metadata.get(
                    "Department",
                    ""
                )

        })

    return evidence


# ============================================================
# BUILD LLM PROMPT
# ============================================================

def build_llm_prompt(
    question,
    filters,
    query_type,
    analytics,
    kb_results
):

    source_data = {

        "filters":
            filters,

        "overall":
            analytics.get(
                "overall",
                {}
            ),

        "common_issues":
            analytics.get(
                "common_issues",
                []
            ),

        "root_causes":
            analytics.get(
                "root_causes",
                []
            ),

        "resolutions":
            analytics.get(
                "resolutions",
                []
            ),

        "sla_rates":
            analytics.get(
                "sla_rates",
                {}
            ),

        "error_rates":
            analytics.get(
                "error_rates",
                {}
            ),

        "kb_results":
            prepare_kb_evidence(
                kb_results
            )

    }

    source_json = json.dumps(
        source_data,
        indent=2,
        default=str
    )

    prompt = f"""

You are an IT Helpdesk Ticket Intelligence AI.

USER QUESTION:
{question}

QUERY TYPE:
{query_type}

SOURCE DATA:
{source_json}


STRICT RULES
===========

1. Use ONLY the supplied source data.

2. MySQL is the source of truth for:

   - ticket counts
   - resolution times
   - SLA metrics
   - Category
   - Sub_Category
   - Issue_Type
   - Root_Cause
   - Resolution_Type
   - Resolution_Description

3. KB results are supporting knowledge only.

4. Do NOT invent facts.

5. Do NOT change numerical values.

6. Do NOT estimate numbers.

7. Do NOT infer missing values.

8. Do NOT use general IT knowledge as if it came
   from the historical ticket data.

9. Do NOT claim a resolution guarantees prevention
   or future success.

10. Answer the user's actual question directly.

11. Do NOT explain the system architecture.

12. Do NOT mention the query-processing implementation.

13. Do NOT introduce filters that are not present
    in the supplied "filters" object.

14. The "filters" object represents the filters
    explicitly detected from the user's question.

15. If the filters object says:

       "Region": "APAC"
       "Priority": "P1-Critical"

    do NOT add:

       "Department": "IT"

    unless Department is explicitly present in the
    filters object.

16. NEVER infer Department = IT merely because the
    question contains the word "IT".

17. Preserve exact historical terminology.

18. When reporting historical data, keep the exact
    values supplied by MySQL for:

       Category
       Sub_Category
       Issue_Type
       Root_Cause
       Resolution_Type
       Resolution_Description

19. Do NOT paraphrase historical issue names when
    presenting historical evidence.

20. Do NOT rename:

       "Unable to connect to VPN"

    into another issue name.

21. Do NOT rename:

       "VPN client configuration issue"

    into another root-cause name.

22. Do NOT rename:

       "VPN configuration"

    into another resolution name.

23. Numerical values must remain exactly as supplied.

24. If MySQL says:

       Ticket_Count = 66

    report 66, not an estimate or rounded value.

25. If a KB article is not relevant to the explicit
    filters, do not use it as evidence.

26. Prefer KB results whose metadata matches the
    explicit filters.

27. If relevant KB evidence is unavailable, say so.

28. For GENERAL queries:

    Answer the question using the historical MySQL
    evidence and relevant KB evidence.

    Do NOT automatically add prevention guidance.

    Only provide prevention guidance when the user
    actually asks how to prevent, reduce, avoid, or
    stop an issue.

29. For PREVENTION queries:

    Clearly separate:

       Historical Evidence
       Suggested Prevention Guidance

    Historical Evidence must contain only facts
    from MySQL / relevant KB evidence.

    Suggested Prevention Guidance must be clearly
    presented as guidance derived from that evidence.

30. For RESOLUTION queries:

    Report the historical Resolution_Type and
    Resolution_Description exactly as supplied.

31. For RECOMMENDATION queries:

    Base the recommendation on historical evidence.
    Clearly state that it is a historical recommendation
    and not a guaranteed future result.

32. For SLA_RATE:

    Use SLA metrics only.

    Do NOT call SLA breach rate an error rate.

33. For ERROR_RATE:

    Only calculate or report an error rate if an
    explicit error/failure field exists.

34. Do NOT treat SLA breach rate as error rate unless
    the supplied source data explicitly defines them
    as the same metric.

35. If the historical data is insufficient, clearly
    say that there is insufficient evidence.

36. Do not mention information that is absent from
    the supplied source data.


ANSWER FORMAT
=============

Answer naturally.

For historical evidence, preserve the exact
terminology from the source data.

For PREVENTION:

Historical Evidence:
- Exact historical issue names
- Exact root causes
- Exact historical resolutions
- Relevant counts/metrics

Suggested Prevention Guidance:
- Guidance derived from the historical evidence

For GENERAL:

Directly answer the user's question.

Do not automatically add a prevention section.

For specific analytical information, prioritize
MySQL evidence over KB text.

Provide a concise, accurate answer based strictly
on the supplied evidence.
"""

    return prompt


# ============================================================
# CALL OLLAMA
# ============================================================

def call_ollama(
    prompt
):

    if not OLLAMA_AVAILABLE:

        return None

    payload = {

        "model":
            OLLAMA_MODEL,
        "prompt":
            prompt,
        "stream":
            False,
        "options": {
            "temperature": 0.0,
            "num_predict": 500
        }

    }

    try:

        response = requests.post(

            OLLAMA_URL,

            json=payload,

            timeout=OLLAMA_TIMEOUT

        )

        response.raise_for_status()

        data = response.json()

        answer = data.get(
            "response",
            ""
        ).strip()

        return answer

    except Exception as error:

        print()
        print(
            "Ollama generation error:",
            error
        )

        return None


# ============================================================
# PROCESS QUERY
# ============================================================

def process_query(
    question
):

    print()
    print("=" * 70)
    print("PROCESSING QUERY")
    print("=" * 70)

    question = question.strip()

    query_type = detect_query_type(
        question
    )

    print()
    print(
        "Query type:",
        query_type
    )

    connection = None

    try:

        # ====================================================
        # MYSQL
        # ====================================================

        connection = get_db_connection()

        # ====================================================
        # DATABASE SCHEMA
        # ====================================================

        load_database_schema(
            connection
        )

        # ====================================================
        # DATABASE VALUES
        # ====================================================

        print()
        print(
            "Loading database filter values..."
        )

        load_database_values(
            connection
        )

        # ====================================================
        # FILTERS
        # ====================================================

        filters = detect_filters(
            question
        )

        print()
        print(
            "Detected filters:"
        )

        if filters:

            for key, value in filters.items():

                print(
                    f"  {key}: {value}"
                )

        else:

            print(
                "  None"
            )

        # ====================================================
        # MYSQL ANALYTICS
        # ====================================================

        analytics = run_analytics(
            connection,
            filters
        )

        # ====================================================
        # VALIDATE
        # ====================================================

        has_data = validate_filters_against_data(
            analytics,
            filters
        )

        if not has_data:

            filter_text = get_filter_text(
                filters
            )

            return (
                "No historical ticket data was found "
                "for the selected filters.\n\n"
                f"Filters: {filter_text}"
            )

        # ====================================================
        # SPECIFIC
        # ====================================================

        if query_type == "SPECIFIC":

            print()
            print(
                "SPECIFIC query detected."
            )

            print(
                "Ollama skipped."
            )

            return generate_common_issues_fallback(
                analytics,
                filters
            )

        # ====================================================
        # ANALYTICS
        # ====================================================

        if query_type == "ANALYTICS":

            print()
            print(
                "ANALYTICS query detected."
            )

            print(
                "Ollama skipped."
            )

            return generate_analytics_fallback(
                analytics,
                filters
            )

        # ====================================================
        # SLA RATE
        # ====================================================

        if query_type == "SLA_RATE":

            print()
            print(
                "SLA_RATE query detected."
            )

            print(
                "Ollama skipped."
            )

            return generate_sla_rate_fallback(
                analytics,
                filters
            )

        # ====================================================
        # ERROR RATE
        # ====================================================

        if query_type == "ERROR_RATE":

            print()
            print(
                "ERROR_RATE query detected."
            )

            print(
                "Ollama skipped."
            )

            return generate_error_rate_fallback(
                analytics,
                filters
            )

        # ====================================================
        # RESOLUTION
        # ====================================================

        if query_type == "RESOLUTION":

            print()
            print(
                "RESOLUTION query detected."
            )

            print(
                "Ollama skipped."
            )

            return generate_resolution_fallback(
                analytics,
                filters
            )

        # ====================================================
        # RECOMMENDATION
        # ====================================================

        if query_type == "RECOMMENDATION":

            print()
            print(
                "RECOMMENDATION query detected."
            )

            print(
                "Ollama skipped."
            )

            return generate_recommendation_fallback(
                analytics,
                filters
            )

        # ====================================================
        # PREVENTION
        #
        # MYSQL + FILTERED KB + OLLAMA
        # ====================================================

        if query_type == "PREVENTION":

            print()
            print(
                "PREVENTION query detected."
            )

            kb_results = search_kb(

                question,

                filters=filters,

                top_k=KB_TOP_K

            )

            print()
            print(
                f"KB results: {len(kb_results)}"
            )

            prompt = build_llm_prompt(

                question,

                filters,

                query_type,

                analytics,

                kb_results

            )

            print()
            print(
                "Sending prevention evidence to Ollama..."
            )

            answer = call_ollama(
                prompt
            )

            if answer:

                return answer

            return generate_prevention_fallback(
                analytics,
                filters
            )

        # ====================================================
        # GENERAL
        #
        # MYSQL + FILTERED KB + OLLAMA
        # ====================================================

        if query_type == "GENERAL":

            print()
            print(
                "GENERAL query detected."
            )

            kb_results = search_kb(

                question,

                filters=filters,

                top_k=KB_TOP_K

            )

            print()
            print(
                f"KB results: {len(kb_results)}"
            )

            prompt = build_llm_prompt(

                question,

                filters,

                query_type,

                analytics,

                kb_results

            )

            print()
            print(
                "Sending GENERAL query to Ollama..."
            )

            answer = call_ollama(
                prompt
            )

            if answer:

                return answer

            return generate_general_fallback(
                analytics,
                filters
            )

        # ====================================================
        # FINAL FALLBACK
        # ====================================================

        return generate_general_fallback(
            analytics,
            filters
        )

    except Exception as error:

        print()
        print(
            "QUERY ERROR:"
        )

        print(
            error
        )

        return (
            "Unable to process the query because "
            f"of an internal error: {error}"
        )

    finally:

        if connection:

            try:

                connection.close()

                print()
                print(
                    "MySQL connection closed."
                )

            except Exception:

                pass


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 70)
    print("QUERY AI READY")
    print("=" * 70)

    print()
    print(
        "Supported query types:"
    )

    print(
        "  ANALYTICS"
    )

    print(
        "  SPECIFIC"
    )

    print(
        "  SLA_RATE"
    )

    print(
        "  ERROR_RATE"
    )

    print(
        "  RESOLUTION"
    )

    print(
        "  RECOMMENDATION"
    )

    print(
        "  PREVENTION"
    )

    print(
        "  GENERAL"
    )

    print()

    print(
        "Important:"
    )

    print(
        "Historical metrics are returned "
        "directly from MySQL."
    )

    print(
        "Database filters use exact/boundary matching "
        "to prevent false matches such as IT -> critical."
    )

    print(
        "KB results are filtered/ranked using explicit "
        "question filters."
    )

    print(
        "Historical terminology is preserved exactly."
    )

    print(
        "Error rate is not automatically "
        "treated as SLA breach rate."
    )

    print(
        "Ollama is used for PREVENTION and "
        "GENERAL knowledge-based responses."
    )

    while True:

        print()

        question = input(
            "Enter your question: "
        ).strip()

        if not question:

            print(
                "Please enter a question."
            )

            continue

        if question.lower() in [

            "exit",
            "quit",
            "q"

        ]:

            print(
                "Exiting Query AI."
            )

            break

        answer = process_query(
            question
        )

        print()
        print("=" * 70)
        print("ANSWER")
        print("=" * 70)

        print()
        print(
            answer
        )

        print()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()
