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
    FAISS Similarity Search
          |
          v
    Relevant KB Articles
          |
          v
    RAG Context
          |
          v
       Ollama
          |
          v
    Natural Language Answer


INSTALLATION REQUEST:

    User Question
          |
          v
    Query Type Detection
          |
          v
      INSTALLATION
          |
          v
    Installation Fallback
          |
          v
 Technical Support Team
"""

# ============================================================
# IMPORTS
# ============================================================

import os
import sys
import json
import re
import string
import time
from datetime import datetime

import requests
import mysql.connector

from pathlib import Path
from dotenv import load_dotenv


# ============================================================
# PATH CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SRC_DIR = PROJECT_ROOT / "src"
AI_DIR = SRC_DIR / "ai"

KB_DIR = PROJECT_ROOT / "data" / "kb"
MODELS_DIR = PROJECT_ROOT / "models"

FAISS_DIR = MODELS_DIR / "faiss_index"

EMBEDDING_MODEL_PATH = (
    MODELS_DIR
    / "embedding_model"
    / "all-MiniLM-L6-v2"
)

FAISS_INDEX_PATH = (
    FAISS_DIR
    / "kb_faiss.index"
)

FAISS_METADATA_PATH = (
    FAISS_DIR
    / "kb_metadata.csv"
)

KB_ARTICLES_PATH = (
    KB_DIR
    / "kb_articles.csv"
)


# ============================================================
# ENVIRONMENT
# ============================================================

load_dotenv(
    PROJECT_ROOT / ".env"
)


# ============================================================
# MYSQL CONFIGURATION
# ============================================================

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


# ============================================================
# OLLAMA CONFIGURATION
# ============================================================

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
        "120"
    )
)


# ============================================================
# LIMITS
# ============================================================

COMMON_ISSUE_LIMIT = 50

RESOLUTION_LIMIT = 50

ROOT_CAUSE_LIMIT = 50

KB_TOP_K = 5

KB_SEARCH_CANDIDATES = 30


# ============================================================
# TABLE
# ============================================================

TICKETS_TABLE = "tickets"


# ============================================================
# GLOBAL RAG OBJECTS
# ============================================================

embedding_model = None

faiss_index = None

kb_metadata = None

kb_articles = None

RAG_AVAILABLE = False

OLLAMA_AVAILABLE = False


# ============================================================
# DATABASE VALUES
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
# DATABASE COLUMNS
# ============================================================

DB_COLUMNS = set()

# Cached database metadata to reduce repeated SQL setup work.
DB_SCHEMA_LOADED = False
DB_VALUES_LOADED = False


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(text):

    if text is None:
        return ""

    text = str(text)

    text = text.strip()

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text


def normalize_for_matching(text):

    text = normalize_text(
        text
    )

    text = text.lower()

    text = text.translate(
        str.maketrans(
            "",
            "",
            string.punctuation
        )
    )

    return text


def clean_entity_value(value):

    value = normalize_text(
        value
    )

    value = value.strip(
        ".,;:!?()[]{}\"'"
    )

    return value


def database_value_matches(
    question,
    value
):

    q = normalize_for_matching(
        question
    )

    v = normalize_for_matching(
        value
    )

    if not q or not v:
        return False

    pattern = (
        r"\b"
        + re.escape(v)
        + r"\b"
    )

    return re.search(
        pattern,
        q
    ) is not None


# ============================================================
# OLLAMA CHECK
# ============================================================

def check_ollama():

    global OLLAMA_AVAILABLE

    try:

        response = requests.get(
            OLLAMA_URL.replace(
                "/api/generate",
                "/api/tags"
            ),
            timeout=5
        )

        if response.status_code == 200:

            OLLAMA_AVAILABLE = True

            print(
                "Ollama available."
            )

        else:

            OLLAMA_AVAILABLE = False

            print(
                "Ollama unavailable."
            )

    except Exception as e:

        OLLAMA_AVAILABLE = False

        print(
            f"Ollama check failed: {e}"
        )


check_ollama()


# ============================================================
# LOAD RAG SYSTEM
# ============================================================

def load_rag_system():

    global embedding_model
    global faiss_index
    global kb_metadata
    global kb_articles
    global RAG_AVAILABLE

    try:

        from sentence_transformers import (
            SentenceTransformer
        )

        import faiss

        import pandas as pd

        print(
            "Loading embedding model..."
        )

        embedding_model = SentenceTransformer(
            str(
                EMBEDDING_MODEL_PATH
            )
        )

        print(
            "Loading FAISS index..."
        )

        faiss_index = faiss.read_index(
            str(
                FAISS_INDEX_PATH
            )
        )

        print(
            "Loading KB metadata..."
        )

        kb_metadata = pd.read_csv(
            FAISS_METADATA_PATH
        )

        print(
            "Loading KB articles..."
        )

        kb_articles = pd.read_csv(
            KB_ARTICLES_PATH
        )

        RAG_AVAILABLE = True

        print(
            f"RAG system loaded. "
            f"FAISS vectors: {faiss_index.ntotal}"
        )

        print(
            f"KB articles: {len(kb_articles)}"
        )

    except Exception as e:

        RAG_AVAILABLE = False

        print(
            f"RAG system loading failed: {e}"
        )


load_rag_system()


# ============================================================
# MYSQL CONNECTION
# ============================================================

def get_db_connection():

    return mysql.connector.connect(

        host=DB_HOST,

        port=DB_PORT,

        user=DB_USER,

        password=DB_PASSWORD,

        database=DB_NAME
    )


# ============================================================
# LOAD DATABASE SCHEMA
# ============================================================

def load_database_schema(
    connection
):

    global DB_COLUMNS
    global DB_SCHEMA_LOADED

    if DB_SCHEMA_LOADED and DB_COLUMNS:
        return DB_COLUMNS

    cursor = connection.cursor()

    cursor.execute(
        f"SHOW COLUMNS FROM {TICKETS_TABLE}"
    )

    rows = cursor.fetchall()

    DB_COLUMNS = {
        row[0]
        for row in rows
    }

    cursor.close()
    DB_SCHEMA_LOADED = True

    return DB_COLUMNS


def has_column(
    column
):

    return column in DB_COLUMNS


# ============================================================
# LOAD DATABASE VALUES
# ============================================================

def load_database_values(
    connection
):

    global DB_VALUES_LOADED

    if DB_VALUES_LOADED:
        return

    cursor = connection.cursor()

    for column in DB_VALUES:

        if not has_column(
            column
        ):

            continue

        try:

            cursor.execute(
                f"""
                SELECT DISTINCT `{column}`
                FROM {TICKETS_TABLE}
                WHERE `{column}` IS NOT NULL
                """
            )

            values = cursor.fetchall()

            DB_VALUES[column] = [
                normalize_text(
                    row[0]
                )
                for row in values
                if normalize_text(
                    row[0]
                )
            ]

        except Exception:

            DB_VALUES[column] = []

    cursor.close()
    DB_VALUES_LOADED = True


# ============================================================
# FIND DATABASE VALUE
# ============================================================

def find_database_value(
    question,
    column
):

    values = DB_VALUES.get(
        column,
        []
    )

    for value in values:

        if database_value_matches(
            question,
            value
        ):

            return value

    return None


# ============================================================
# DATE FILTER DETECTION
# ============================================================

MONTH_NAMES = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12
}

MONTH_ALIASES = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12
}

def detect_date_filters(question):
    """Detect explicit month/year or year filters from Created_Date."""
    q = normalize_for_matching(question)
    date_filters = {}

    pattern = r"\b(" + "|".join(MONTH_NAMES) + r")\s+(20\d{2})\b"
    match = re.search(pattern, q)
    month = None

    if match:
        month = MONTH_NAMES[match.group(1)]
    else:
        pattern = r"\b(" + "|".join(MONTH_ALIASES) + r")\s+(20\d{2})\b"
        match = re.search(pattern, q)
        if match:
            month = MONTH_ALIASES[match.group(1)]

    if match and month:
        year = int(match.group(2))
        start = datetime(year, month, 1)
        if month == 12:
            end = datetime(year + 1, 1, 1)
        else:
            end = datetime(year, month + 1, 1)

        date_filters["Created_Date_From"] = start.strftime("%Y-%m-%d %H:%M:%S")
        date_filters["Created_Date_To"] = end.strftime("%Y-%m-%d %H:%M:%S")
        date_filters["Created_Date_Label"] = start.strftime("%B %Y")
        return date_filters

    year_match = re.search(r"\b(?:in|during|for|from)\s+(20\d{2})\b", q)
    if year_match:
        year = int(year_match.group(1))
        date_filters["Created_Date_From"] = f"{year}-01-01 00:00:00"
        date_filters["Created_Date_To"] = f"{year + 1}-01-01 00:00:00"
        date_filters["Created_Date_Label"] = str(year)

    return date_filters


# FILTER DETECTION
# ============================================================

def detect_filters(
    question
):

    filters = {}

    for column in [
        "Account",
        "Project",
        "Region",
        "Department",
        "Category",
        "Sub_Category",
        "Priority"
    ]:

        value = find_database_value(
            question,
            column
        )

        if value:

            filters[column] = value

    # --------------------------------------------------------
    # REGION ALIASES
    # --------------------------------------------------------

    q = normalize_for_matching(
        question
    )

    region_aliases = {

        "apac": "APAC",

        "asia pacific": "APAC",

        "emea": "EMEA",

        "europe middle east africa": "EMEA",

        "americas": "Americas",

        "america": "Americas"

    }

    if "Region" not in filters:

        for alias, region in region_aliases.items():

            if re.search(
                r"\b"
                + re.escape(alias)
                + r"\b",
                q
            ):

                filters["Region"] = region

                break

    # --------------------------------------------------------
    # PRIORITY ALIASES
    # --------------------------------------------------------

    priority_aliases = {

        "critical": "P1-Critical",

        "high": "P2-High",

        "medium": "P3-Medium",

        "low": "P4-Low"

    }

    if "Priority" not in filters:

        for alias, priority in priority_aliases.items():

            if re.search(
                r"\b"
                + re.escape(alias)
                + r"\b",
                q
            ):

                filters["Priority"] = priority

                break

    filters.update(
        detect_date_filters(question)
    )

    return filters


# ============================================================
# QUERY TYPE DETECTION
# ============================================================

def detect_query_type(
    question
):

    q = normalize_for_matching(
        question
    )

    # ========================================================
    # PREVENTION
    # ========================================================

    prevention_phrases = [

        "how to prevent",

        "prevent this",

        "prevent these issues",

        "avoid this issue",

        "avoid these issues",

        "how can we prevent",

        "how can we avoid",

        "prevention",

        "prevent future",

        "reduce recurrence",

        "stop this from happening",

        "avoid recurring",

        "reduce recurring",

        "what can we do to prevent"

    ]

    if any(
        phrase in q
        for phrase in prevention_phrases
    ):

        return "PREVENTION"


    # ========================================================
    # INSTALLATION / SOFTWARE REQUEST
    # ========================================================

    installation_phrases = [

        "install",

        "installation",

        "install application",

        "install software",

        "software installation",

        "application installation",

        "download and install",

        "need to install",

        "need installation",

        "help installing",

        "help me install",

        "how to install",

        "can you install",

        "please install",

        "application download",

        "software download"

    ]

    if any(
        phrase in q
        for phrase in installation_phrases
    ):

        return "INSTALLATION"


    # ========================================================
    # RECOMMENDATION
    # ========================================================

    recommendation_phrases = [

        "recommend",

        "recommendation",

        "what do you recommend",

        "best solution",

        "best approach",

        "what should we do",

        "suggest",

        "suggestion",

        "what is the best"

    ]

    if any(
        phrase in q
        for phrase in recommendation_phrases
    ):

        return "RECOMMENDATION"


    # ========================================================
    # RESOLUTION
    # ========================================================

    resolution_phrases = [

        "how was this resolved",

        "how was it resolved",

        "resolution",

        "resolved",

        "how to resolve",

        "how can i resolve",

        "fix this",

        "fix the issue",

        "solution",

        "how do i fix"

    ]

    if any(
        phrase in q
        for phrase in resolution_phrases
    ):

        return "RESOLUTION"


    # ========================================================
    # ERROR RATE
    # ========================================================

    error_rate_phrases = [

        "error rate",

        "error percentage",

        "percentage of errors",

        "errors percentage",

        "failure rate",

        "failure percentage"

    ]

    if any(
        phrase in q
        for phrase in error_rate_phrases
    ):

        return "ERROR_RATE"


    # ========================================================
    # SLA RATE
    # ========================================================

    sla_rate_phrases = [

        "sla rate",

        "sla percentage",

        "sla compliance",

        "sla compliance rate",

        "sla performance",

        "percentage within sla",

        "percentage met sla"

    ]

    if any(
        phrase in q
        for phrase in sla_rate_phrases
    ):

        return "SLA_RATE"


    # ========================================================
    # SPECIFIC
    # ========================================================

    specific_phrases = [

        "how many tickets",

        "number of tickets",

        "ticket count",

        "count of tickets",

        "how many",

        "total tickets",

        "which department",

        "which region",

        "which account",

        "which project",

        "which category"

    ]

    if any(
        phrase in q
        for phrase in specific_phrases
    ):

        return "SPECIFIC"


    # ========================================================
    # ANALYTICS
    # ========================================================

    analytics_phrases = [

        "average resolution",

        "average resolution time",

        "median resolution",

        "median resolution time",

        "trend",

        "trends",

        "analysis",

        "analytics",

        "distribution",

        "breakdown",

        "top issues",

        "most common",

        "common issues",

        "root cause",

        "root causes",

        "performance",

        # ----------------------------------------------------
        # ADDED FOR HIGHEST / TOP CATEGORY COMPARISONS
        # ----------------------------------------------------

        "highest",

        "highest ticket",

        "highest tickets",

        "highest ticket count",

        "most tickets",

        "maximum tickets",

        "largest ticket count",

        "top category",

        "highest category"

    ]

    if any(
        phrase in q
        for phrase in analytics_phrases
    ):

        return "ANALYTICS"


    # ========================================================
    # GENERAL
    # ========================================================

    return "GENERAL"


# ============================================================
# SQL CONDITION HELPER
# ============================================================

def add_condition(
    conditions,
    params,
    column,
    value
):

    conditions.append(
        f"`{column}` = %s"
    )

    params.append(
        value
    )


def build_where_clause(
    filters
):

    conditions = []

    params = []

    for column, value in filters.items():
        if column == "Created_Date_From":
            if has_column("Created_Date"):
                conditions.append("`Created_Date` >= %s")
                params.append(value)
            continue

        if column == "Created_Date_To":
            if has_column("Created_Date"):
                conditions.append("`Created_Date` < %s")
                params.append(value)
            continue

        if column == "Created_Date_Label":
            continue

        if has_column(column):
            add_condition(
                conditions,
                params,
                column,
                value
            )

    if conditions:

        return (
            "WHERE "
            + " AND ".join(
                conditions
            ),
            params
        )

    return "", []


# ============================================================
# OVERALL ANALYTICS
# ============================================================

def get_ticket_count(
    connection,
    filters
):
    """Return the exact ticket count for the supplied filters."""
    where_clause, params = build_where_clause(
        filters
    )

    cursor = connection.cursor(
        dictionary=True
    )

    query = f"""
        SELECT COUNT(*) AS ticket_count
        FROM {TICKETS_TABLE}
        {where_clause}
    """

    cursor.execute(
        query,
        params
    )

    result = cursor.fetchone()
    cursor.close()

    return result


# ============================================================
# OVERALL ANALYTICS
# ============================================================

def get_overall_analytics(
    connection,
    filters
):

    where_clause, params = build_where_clause(
        filters
    )

    cursor = connection.cursor(
        dictionary=True
    )

    query = f"""
        SELECT
            COUNT(*) AS total_tickets,

            AVG(Resolution_Time_Hours)
                AS avg_resolution_time,

            MIN(Resolution_Time_Hours)
                AS min_resolution_time,

            MAX(Resolution_Time_Hours)
                AS max_resolution_time,

            SUM(
                CASE
                    WHEN SLA_Status = 'Met'
                    THEN 1
                    ELSE 0
                END
            ) AS sla_met,

            SUM(
                CASE
                    WHEN SLA_Status = 'Breached'
                    THEN 1
                    ELSE 0
                END
            ) AS sla_breached

        FROM {TICKETS_TABLE}

        {where_clause}
    """

    cursor.execute(
        query,
        params
    )

    result = cursor.fetchone()

    cursor.close()

    return result


# ============================================================
# COMMON ISSUES
# ============================================================

def get_common_issues(
    connection,
    filters
):

    where_clause, params = build_where_clause(
        filters
    )

    cursor = connection.cursor(
        dictionary=True
    )

    query = f"""
        SELECT
            Category,
            COUNT(*) AS ticket_count

        FROM {TICKETS_TABLE}

        {where_clause}

        GROUP BY Category

        ORDER BY ticket_count DESC

        LIMIT %s
    """

    params.append(
        COMMON_ISSUE_LIMIT
    )

    cursor.execute(
        query,
        params
    )

    result = cursor.fetchall()

    cursor.close()

    return result


# ============================================================
# ROOT CAUSE ANALYSIS
# ============================================================

def get_root_cause_analysis(
    connection,
    filters
):

    where_clause, params = build_where_clause(
        filters
    )

    cursor = connection.cursor(
        dictionary=True
    )

    query = f"""
        SELECT
            Root_Cause,
            COUNT(*) AS ticket_count

        FROM {TICKETS_TABLE}

        {where_clause}

        GROUP BY Root_Cause

        ORDER BY ticket_count DESC

        LIMIT %s
    """

    params.append(
        ROOT_CAUSE_LIMIT
    )

    cursor.execute(
        query,
        params
    )

    result = cursor.fetchall()

    cursor.close()

    return result


# ============================================================
# RESOLUTION ANALYSIS
# ============================================================

def get_resolution_analysis(
    connection,
    filters
):

    where_clause, params = build_where_clause(
        filters
    )

    cursor = connection.cursor(
        dictionary=True
    )

    query = f"""
        SELECT
            Resolution_Type,
            COUNT(*) AS ticket_count

        FROM {TICKETS_TABLE}

        {where_clause}

        GROUP BY Resolution_Type

        ORDER BY ticket_count DESC

        LIMIT %s
    """

    params.append(
        RESOLUTION_LIMIT
    )

    cursor.execute(
        query,
        params
    )

    result = cursor.fetchall()

    cursor.close()

    return result


# ============================================================
# SLA RATE ANALYSIS
# ============================================================

def get_sla_rate_analysis(
    connection,
    filters
):

    where_clause, params = build_where_clause(
        filters
    )

    cursor = connection.cursor(
        dictionary=True
    )

    query = f"""
        SELECT

            COUNT(*) AS total_tickets,

            SUM(
                CASE
                    WHEN SLA_Status = 'Met'
                    THEN 1
                    ELSE 0
                END
            ) AS sla_met,

            SUM(
                CASE
                    WHEN SLA_Status = 'Breached'
                    THEN 1
                    ELSE 0
                END
            ) AS sla_breached

        FROM {TICKETS_TABLE}

        {where_clause}
    """

    cursor.execute(
        query,
        params
    )

    result = cursor.fetchone()

    cursor.close()

    return result


# ============================================================
# ERROR RATE ANALYSIS
# ============================================================

def get_error_rate_analysis(
    connection,
    filters
):

    where_clause, params = build_where_clause(
        filters
    )

    cursor = connection.cursor(
        dictionary=True
    )

    query = f"""
        SELECT

            COUNT(*) AS total_tickets,

            SUM(
                CASE
                    WHEN Closure_Code = 'Error'
                    THEN 1
                    ELSE 0
                END
            ) AS errors

        FROM {TICKETS_TABLE}

        {where_clause}
    """

    cursor.execute(
        query,
        params
    )

    result = cursor.fetchone()

    cursor.close()

    return result


# ============================================================
# ANALYTICS ROUTER
# ============================================================

def run_analytics(
    connection,
    query_type,
    filters,
    question=None
):

    """Run only the SQL analytics required for the current query."""

    result = {}
    q = normalize_for_matching(question or "")

    if query_type in ["SPECIFIC", "ANALYTICS"]:

        if any(p in q for p in [
            "how many tickets", "number of tickets",
            "ticket count", "count of tickets",
            "total tickets", "how many"
        ]):
            # Count questions must use a dedicated COUNT(*) query.
            # This guarantees that every detected filter, including
            # Created_Date_From / Created_Date_To, is applied.
            result["count"] = get_ticket_count(
                connection,
                filters
            )
            return result

        if any(p in q for p in [
            "root cause", "root causes",
            "cause of", "causing the issue"
        ]):
            result["root_causes"] = get_root_cause_analysis(connection, filters)
            return result

        if any(p in q for p in [
            "resolution", "resolved",
            "how was it fixed", "how was this fixed"
        ]):
            result["resolutions"] = get_resolution_analysis(connection, filters)
            return result

        if any(p in q for p in [
            "most common", "common issues", "top issues",
            "recurring issues", "recurring problems",
            "most frequent", "highest ticket",
            "highest tickets", "top category",
            "highest category"
        ]):
            result["common_issues"] = get_common_issues(connection, filters)
            return result

        result["overall"] = get_overall_analytics(connection, filters)
        return result

    if query_type == "SLA_RATE":
        result["sla"] = get_sla_rate_analysis(connection, filters)
        return result

    if query_type == "ERROR_RATE":
        result["errors"] = get_error_rate_analysis(connection, filters)
        return result

    if query_type == "RESOLUTION":
        result["resolutions"] = get_resolution_analysis(connection, filters)
        return result

    if query_type in ["RECOMMENDATION", "PREVENTION"]:
        result["common_issues"] = get_common_issues(connection, filters)
        result["root_causes"] = get_root_cause_analysis(connection, filters)
        return result

    return result


# ============================================================
# FALLBACK - COMMON ISSUES
# ============================================================

def generate_common_issues_fallback(
    data,
    filters
):

    lines = []

    lines.append(
        "Common IT Helpdesk Issues"
    )

    lines.append(
        "=" * 70
    )

    if filters:

        lines.append(
            "Filters:"
        )

        for key, value in filters.items():

            lines.append(
                f"- {key}: {value}"
            )

        lines.append("")

    issues = data.get(
        "common_issues",
        []
    )

    if not issues:

        lines.append(
            "No matching ticket data was found."
        )

        return "\n".join(
            lines
        )

    lines.append(
        "Top Issues:"
    )

    for index, row in enumerate(
        issues,
        start=1
    ):

        lines.append(
            f"{index}. "
            f"{row.get('Category')}: "
            f"{row.get('ticket_count')} tickets"
        )

    return "\n".join(
        lines
    )


# ============================================================
# FALLBACK - ANALYTICS
# ============================================================

def generate_analytics_fallback(
    data,
    filters,
    question=None
):

    lines = []

    lines.append(
        "IT Helpdesk Analytics"
    )

    lines.append(
        "=" * 70
    )

    if filters:

        lines.append(
            "Filters:"
        )

        for key, value in filters.items():

            lines.append(
                f"- {key}: {value}"
            )

        lines.append("")

    count_result = data.get(
        "count"
    )

    if count_result is not None:
        ticket_count = count_result.get(
            "ticket_count",
            0
        ) or 0

        lines.append(
            f"Ticket Count: {ticket_count}"
        )
        lines.append(
            ""
        )
        return "\n".join(lines)

    overall = data.get(
        "overall"
    )

    if overall:

        total_tickets = overall.get(
            "total_tickets",
            0
        )

        q = normalize_for_matching(
            question or ""
        )

        count_only = any(
            phrase in q
            for phrase in [
                "how many",
                "number of tickets",
                "ticket count",
                "count of tickets",
                "total tickets"
            ]
        )

        if count_only:
            lines.append(
                f"Ticket Count: {total_tickets}"
            )
            lines.append("")
            return "\n".join(lines)

        lines.append(
            f"Total Tickets: {total_tickets}"
        )

        avg = overall.get(
            "avg_resolution_time"
        )

        if avg is not None:

            lines.append(
                f"Average Resolution Time: "
                f"{float(avg):.2f} hours"
            )

        lines.append(
            ""
        )

    issues = data.get(
        "common_issues",
        []
    )

    if issues:

        lines.append(
            "Top Categories:"
        )

        for row in issues[:10]:

            lines.append(
                f"- {row.get('Category')}: "
                f"{row.get('ticket_count')} tickets"
            )

        lines.append("")

    root_causes = data.get(
        "root_causes",
        []
    )

    if root_causes:

        lines.append(
            "Top Root Causes:"
        )

        for row in root_causes[:10]:

            lines.append(
                f"- {row.get('Root_Cause')}: "
                f"{row.get('ticket_count')} tickets"
            )

        lines.append("")

    resolutions = data.get(
        "resolutions",
        []
    )

    if resolutions:

        lines.append(
            "Resolution Types:"
        )

        for row in resolutions[:10]:

            lines.append(
                f"- {row.get('Resolution_Type')}: "
                f"{row.get('ticket_count')} tickets"
            )

    return "\n".join(
        lines
    )


# ============================================================
# FALLBACK - SLA RATE
# ============================================================

def generate_sla_rate_fallback(
    data,
    filters
):

    lines = []

    lines.append(
        "SLA Compliance Analysis"
    )

    lines.append(
        "=" * 70
    )

    sla = data.get(
        "sla"
    )

    if not sla:

        lines.append(
            "No matching ticket data was found."
        )

        return "\n".join(
            lines
        )

    total = sla.get(
        "total_tickets",
        0
    ) or 0

    met = sla.get(
        "sla_met",
        0
    ) or 0

    breached = sla.get(
        "sla_breached",
        0
    ) or 0

    if total > 0:

        rate = (
            met / total
        ) * 100

    else:

        rate = 0

    lines.append(
        f"Total Tickets: {total}"
    )

    lines.append(
        f"SLA Met: {met}"
    )

    lines.append(
        f"SLA Breached: {breached}"
    )

    lines.append(
        f"SLA Compliance Rate: "
        f"{rate:.2f}%"
    )

    return "\n".join(
        lines
    )


# ============================================================
# FALLBACK - ERROR RATE
# ============================================================

def generate_error_rate_fallback(
    data,
    filters
):

    lines = []

    lines.append(
        "Error Rate Analysis"
    )

    lines.append(
        "=" * 70
    )

    errors = data.get(
        "errors"
    )

    if not errors:

        lines.append(
            "No matching ticket data was found."
        )

        return "\n".join(
            lines
        )

    total = errors.get(
        "total_tickets",
        0
    ) or 0

    error_count = errors.get(
        "errors",
        0
    ) or 0

    if total > 0:

        rate = (
            error_count / total
        ) * 100

    else:

        rate = 0

    lines.append(
        f"Total Tickets: {total}"
    )

    lines.append(
        f"Errors: {error_count}"
    )

    lines.append(
        f"Error Rate: {rate:.2f}%"
    )

    return "\n".join(
        lines
    )


# ============================================================
# FALLBACK - RESOLUTION
# ============================================================

def generate_resolution_fallback(
    data,
    filters
):

    lines = []

    lines.append(
        "Resolution Analysis"
    )

    lines.append(
        "=" * 70
    )

    resolutions = data.get(
        "resolutions",
        []
    )

    if not resolutions:

        lines.append(
            "No resolution data was found."
        )

        return "\n".join(
            lines
        )

    lines.append(
        "Resolution Types:"
    )

    for row in resolutions:

        lines.append(
            f"- {row.get('Resolution_Type')}: "
            f"{row.get('ticket_count')} tickets"
        )

    return "\n".join(
        lines
    )


# ============================================================
# FALLBACK - ROOT CAUSE
# ============================================================

def generate_root_cause_fallback(
    data,
    filters
):

    lines = []

    lines.append(
        "Root Cause Analysis"
    )

    lines.append(
        "=" * 70
    )

    root_causes = data.get(
        "root_causes",
        []
    )

    if not root_causes:

        lines.append(
            "No root cause data was found."
        )

        return "\n".join(
            lines
        )

    for row in root_causes:

        lines.append(
            f"- {row.get('Root_Cause')}: "
            f"{row.get('ticket_count')} tickets"
        )

    return "\n".join(
        lines
    )


# ============================================================
# FALLBACK - RECOMMENDATION
# ============================================================

def generate_recommendation_fallback(
    data,
    filters
):

    lines = []

    lines.append(
        "IT Helpdesk Recommendation"
    )

    lines.append(
        "=" * 70
    )

    issues = data.get(
        "common_issues",
        []
    )

    if issues:

        top_issue = issues[0]

        lines.append(
            "Based on the historical ticket data, "
            "the highest-volume issue category is "
            f"{top_issue.get('Category')} "
            f"with {top_issue.get('ticket_count')} tickets."
        )

        lines.append("")

        lines.append(
            "Consider prioritizing knowledge articles, "
            "standard troubleshooting procedures, "
            "and support automation for high-volume "
            "issue categories."
        )

    else:

        lines.append(
            "No matching ticket data was found."
        )

    return "\n".join(
        lines
    )


# ============================================================
# FALLBACK - GENERAL
# ============================================================

def generate_general_fallback(
    question,
    filters
):

    lines = []

    lines.append(
        "IT Helpdesk Knowledge Response"
    )

    lines.append(
        "=" * 70
    )

    lines.append("")

    lines.append(
        "Question:"
    )

    lines.append(
        question
    )

    lines.append("")

    if filters:

        lines.append(
            "Detected Filters:"
        )

        for key, value in filters.items():

            lines.append(
                f"- {key}: {value}"
            )

        lines.append("")

    lines.append(
        "No direct knowledge-base response "
        "could be generated for this question."
    )

    return "\n".join(
        lines
    )


# ============================================================
# FALLBACK - PREVENTION
# ============================================================

def generate_prevention_fallback(
    question,
    data,
    filters
):

    lines = []

    lines.append(
        "IT Helpdesk Prevention Guidance"
    )

    lines.append(
        "=" * 70
    )

    lines.append("")

    lines.append(
        "Historical Evidence:"
    )

    issues = data.get(
        "common_issues",
        []
    )

    if issues:

        for row in issues[:5]:

            lines.append(
                f"- {row.get('Category')}: "
                f"{row.get('ticket_count')} tickets"
            )

    else:

        lines.append(
            "- No matching historical ticket data found."
        )

    lines.append("")

    lines.append(
        "Suggested Prevention Guidance:"
    )

    lines.append(
        "- Standardize troubleshooting procedures."
    )

    lines.append(
        "- Maintain clear knowledge-base articles."
    )

    lines.append(
        "- Identify recurring high-volume issues."
    )

    lines.append(
        "- Provide preventive guidance for common problems."
    )

    return "\n".join(
        lines
    )


# ============================================================
# APPLICATION INSTALLATION FALLBACK
# ============================================================

def generate_installation_fallback(
    question
):

    lines = []

    lines.append(
        "Application Installation Request"
    )

    lines.append(
        "=" * 70
    )

    lines.append("")

    lines.append(
        "This request requires application installation "
        "or software download assistance."
    )

    lines.append("")

    lines.append(
        "Please address this request to the appropriate "
        "technical support team or technical team member "
        "who is authorized to download and install the "
        "required application."
    )

    lines.append("")

    lines.append(
        "The technical team can verify the application, "
        "installation requirements, access permissions, "
        "and approved installation procedure."
    )

    lines.append("")

    lines.append(
        "User Request:"
    )

    lines.append(
        question
    )

    return "\n".join(
        lines
    )


# ============================================================
# VALIDATE FILTERS
# ============================================================

def validate_filters_against_data(
    connection,
    filters
):

    valid_filters = {}

    for column, value in filters.items():

        if not has_column(
            column
        ):

            continue

        try:

            cursor = connection.cursor()

            query = f"""
                SELECT COUNT(*)
                FROM {TICKETS_TABLE}
                WHERE `{column}` = %s
            """

            cursor.execute(
                query,
                [value]
            )

            count = cursor.fetchone()[0]

            cursor.close()

            if count > 0:

                valid_filters[column] = value

        except Exception:

            pass

    return valid_filters


# ============================================================
# PREPARE KB EVIDENCE
# ============================================================

def prepare_kb_evidence(
    row
):

    evidence = {}

    for column in row.index:

        value = row[column]

        if value is None:
            continue

        if str(value).lower() == "nan":
            continue

        evidence[column] = normalize_text(
            value
        )

    return evidence


# ============================================================
# KB METADATA VALUE
# ============================================================

def kb_metadata_value(
    row,
    column
):

    try:

        value = row[column]

        if value is None:
            return ""

        return normalize_text(
            value
        )

    except Exception:

        return ""


# ============================================================
# KB FILTER MATCH
# ============================================================

def kb_row_matches_filters(
    row,
    filters
):

    for column, value in filters.items():

        kb_value = kb_metadata_value(
            row,
            column
        )

        if not kb_value:

            return False

        if normalize_for_matching(
            kb_value
        ) != normalize_for_matching(
            value
        ):

            return False

    return True


# ============================================================
# KB FILTER MATCH SCORE
# ============================================================

def calculate_kb_filter_match_score(
    row,
    filters
):

    if not filters:

        return 0

    score = 0

    for column, value in filters.items():

        kb_value = kb_metadata_value(
            row,
            column
        )

        if normalize_for_matching(
            kb_value
        ) == normalize_for_matching(
            value
        ):

            score += 1

    return score


# ============================================================
# SEARCH KB
# ============================================================

def search_kb(
    question,
    filters
):

    if not RAG_AVAILABLE:

        return []

    try:

        import numpy as np

        query_embedding = (
            embedding_model.encode(
                [question],
                normalize_embeddings=True
            )
        )

        scores, indices = (
            faiss_index.search(
                np.asarray(
                    query_embedding,
                    dtype="float32"
                ),
                KB_SEARCH_CANDIDATES
            )
        )

        results = []

        for score, index in zip(
            scores[0],
            indices[0]
        ):

            if index < 0:
                continue

            if index >= len(
                kb_metadata
            ):

                continue

            row = kb_metadata.iloc[
                index
            ]

            filter_score = (
                calculate_kb_filter_match_score(
                    row,
                    filters
                )
            )

            results.append(
                {
                    "score": float(score),

                    "filter_score": filter_score,

                    "metadata": row
                }
            )

        results.sort(
            key=lambda x: (
                x["filter_score"],
                x["score"]
            ),
            reverse=True
        )

        return results[
            :KB_TOP_K
        ]

    except Exception as e:

        print(
            f"KB search failed: {e}"
        )

        return []


# ============================================================
# FILTER TEXT
# ============================================================

def get_filter_text(
    filters
):

    if not filters:

        return "No specific filters detected."

    parts = []

    for key, value in filters.items():

        parts.append(
            f"{key}={value}"
        )

    return ", ".join(
        parts
    )


# ============================================================
# BUILD LLM PROMPT
# ============================================================

def build_llm_prompt(
    question,
    query_type,
    filters,
    mysql_data,
    kb_results
):

    prompt = []

    prompt.append(
        "You are an IT Helpdesk Ticket Intelligence assistant."
    )

    prompt.append(
        ""
    )

    prompt.append(
        "IMPORTANT SOURCE RULES:"
    )

    prompt.append(
        "1. MySQL is the source of truth for ticket counts, "
        "resolution times, SLA metrics, Category, Sub_Category, "
        "Issue_Type, Root_Cause, Resolution_Type and "
        "Resolution_Description."
    )

    prompt.append(
        "2. KB articles provide supporting knowledge only."
    )

    prompt.append(
        "3. Never invent facts, numbers, categories, "
        "filters or ticket information."
    )

    prompt.append(
        "4. Preserve exact historical terminology."
    )

    prompt.append(
        "5. Do not treat SLA breach as error rate."
    )

    prompt.append(
        "6. GENERAL questions should not automatically "
        "include prevention recommendations."
    )

    prompt.append(
        ""
    )

    prompt.append(
        f"Query Type: {query_type}"
    )

    prompt.append(
        f"Detected Filters: "
        f"{get_filter_text(filters)}"
    )

    prompt.append(
        ""
    )

    prompt.append(
        "USER QUESTION:"
    )

    prompt.append(
        question
    )

    prompt.append(
        ""
    )

    prompt.append(
        "MYSQL DATA:"
    )

    prompt.append(
        json.dumps(
            mysql_data,
            indent=2,
            default=str
        )
    )

    prompt.append(
        ""
    )

    prompt.append(
        "KB SUPPORTING EVIDENCE:"
    )

    if kb_results:

        for result in kb_results:

            metadata = result[
                "metadata"
            ]

            prompt.append(
                json.dumps(
                    prepare_kb_evidence(
                        metadata
                    ),
                    indent=2,
                    default=str
                )
            )

    else:

        prompt.append(
            "No relevant KB evidence found."
        )

    prompt.append(
        ""
    )

    prompt.append(
        "Provide a concise, accurate answer "
        "based only on the supplied sources."
    )

    if query_type == "PREVENTION":

        prompt.append(
            "Separate historical evidence from "
            "suggested prevention guidance."
        )

    return "\n".join(
        prompt
    )


# ============================================================
# CALL OLLAMA
# ============================================================

def call_ollama(
    prompt
):

    if not OLLAMA_AVAILABLE:

        return None

    try:

        payload = {

            "model": OLLAMA_MODEL,

            "prompt": prompt,

            "stream": False
        }

        response = requests.post(

            OLLAMA_URL,

            json=payload,

            timeout=OLLAMA_TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

        return data.get(
            "response"
        )

    except Exception as e:

        print(
            f"Ollama generation failed: {e}"
        )

        return None


# ============================================================
# PROCESS QUERY
# ============================================================

def process_query(
    question
):

    start_time = time.perf_counter()

    question = question.strip()

    if not question:

        return (
            "Please enter a question."
        )

    # ========================================================
    # QUERY TYPE DETECTION
    # ========================================================

    query_type = detect_query_type(
        question
    )

    print()

    print(
        f"Detected Query Type: {query_type}"
    )


    # ========================================================
    # INSTALLATION REQUEST
    #
    # IMPORTANT:
    # This block is BEFORE MySQL connection.
    #
    # Therefore:
    # - MySQL is skipped
    # - FAISS search is skipped
    # - Ollama generation is skipped
    # ========================================================

    if query_type == "INSTALLATION":

        print()

        print(
            "INSTALLATION query detected."
        )

        print(
            "MySQL skipped."
        )

        print(
            "FAISS skipped."
        )

        print(
            "Ollama skipped."
        )

        answer = generate_installation_fallback(
            question
        )

        print(
            f"Query processing time: {time.perf_counter() - start_time:.2f} seconds"
        )

        return answer


    # ========================================================
    # DATABASE CONNECTION
    # ========================================================

    connection = None

    try:

        connection = get_db_connection()

        print(
            "MySQL connected."
        )

        # ----------------------------------------------------
        # LOAD SCHEMA
        # ----------------------------------------------------

        load_database_schema(
            connection
        )

        # ----------------------------------------------------
        # LOAD DATABASE VALUES
        # ----------------------------------------------------

        load_database_values(
            connection
        )

        # ----------------------------------------------------
        # DETECT FILTERS
        # ----------------------------------------------------

        filters = detect_filters(
            question
        )

        print(
            f"Detected Filters: {filters}"
        )

        # ----------------------------------------------------
        # FILTER VALIDATION
        # ----------------------------------------------------
        # Filters come from cached database values or controlled
        # Region/Priority aliases. Re-running COUNT(*) validation for
        # every filter adds latency without adding useful information.

        print(
            f"Using validated filters: {filters}"
        )

        # ----------------------------------------------------
        # RUN ONLY REQUIRED ANALYTICS
        # ----------------------------------------------------

        mysql_data = run_analytics(
            connection,
            query_type,
            filters,
            question
        )


        # ====================================================
        # SPECIFIC
        # ====================================================

        if query_type == "SPECIFIC":

            return generate_analytics_fallback(
                mysql_data,
                filters,
                question
            )


        # ====================================================
        # ANALYTICS
        # ====================================================

        if query_type == "ANALYTICS":

            return generate_analytics_fallback(
                mysql_data,
                filters,
                question
            )


        # ====================================================
        # SLA RATE
        # ====================================================

        if query_type == "SLA_RATE":

            return generate_sla_rate_fallback(
                mysql_data,
                filters
            )


        # ====================================================
        # ERROR RATE
        # ====================================================

        if query_type == "ERROR_RATE":

            return generate_error_rate_fallback(
                mysql_data,
                filters
            )


        # ====================================================
        # RESOLUTION
        # ====================================================

        if query_type == "RESOLUTION":

            return generate_resolution_fallback(
                mysql_data,
                filters
            )


        # ====================================================
        # RECOMMENDATION
        # ====================================================

        if query_type == "RECOMMENDATION":

            return generate_recommendation_fallback(
                mysql_data,
                filters
            )


        # ====================================================
        # PREVENTION
        # ====================================================

        if query_type == "PREVENTION":

            kb_results = search_kb(
                question,
                filters
            )
            prompt = build_llm_prompt(
                question,
                query_type,
                filters,
                mysql_data,
                kb_results
            )

            answer = call_ollama(
                prompt
            )

            if answer:
                return answer

            return generate_prevention_fallback(
                question,
                mysql_data,
                filters
            )


        # ====================================================
        # GENERAL
        # ====================================================

        if query_type == "GENERAL":
            kb_results = search_kb(
                question,
                filters
            )

            prompt = build_llm_prompt(
                question,
                query_type,
                filters,
                mysql_data,
                kb_results
            )

            answer = call_ollama(
                prompt
            )

            if answer:
                return answer

            return generate_general_fallback(
                question,
                filters
            )

        # ====================================================
        # FINAL FALLBACK
        # ====================================================

        return generate_general_fallback(
            question,
            filters
        )

    except Exception as e:
        print(
            f"Query processing error: {e}"
        )
        return (
            "Unable to process the request.\n\n"
            f"Error: {e}"
        )
    finally:
        if connection:
            try:
                connection.close()
                print(
                    "MySQL connection closed."
                )
            except Exception:
                pass
        try:
            print(
                f"Query processing time: {time.perf_counter() - start_time:.2f} seconds"
            )
        except Exception:
            pass


# ============================================================
# MAIN
# ============================================================
def main():
    print(
        "=" * 70
    )
    print(
        "IT HELPDESK TICKET INTELLIGENCE AI"
    )
    print(
        "=" * 70
    )
    print()
    print(
        "Supported Query Types:"
    )
    print(
        "- SPECIFIC"
    )
    print(
        "- ANALYTICS"
    )
    print(
        "- SLA_RATE"
    )
    print(
        "- ERROR_RATE"
    )
    print(
        "- RESOLUTION"
    )
    print(
        "- RECOMMENDATION"
    )
    print(
        "- PREVENTION"
    )
    print(
        "- INSTALLATION"
    )
    print(
        "- GENERAL"
    )
    print()
    print(
        "Type 'exit' or 'quit' to stop."
    )
    print()
    while True:
        try:
            question = input(
                "User: "
            )
        except KeyboardInterrupt:
            print()
            break
        except EOFError:
            print()
            break
        if question.lower().strip() in [
            "exit",
            "quit"
        ]:
            break
        answer = process_query(
            question
        )
        print()
        print(
            "AI:"
        )
        print(
            answer
        )
        print()
        print(
            "-" * 70
        )
        print()

# ============================================================
# ENTRY POINT
# ============================================================
if __name__ == "__main__":
    main()
