"""
IT Helpdesk Ticket Intelligence
STRICT RAG KNOWLEDGE BASE SEARCH

Purpose
-------
Search the FAISS knowledge base using:

    1. Query intent / metadata detection
    2. Semantic similarity
    3. Exact metadata matching
    4. Context specificity
    5. Minimum score validation

IMPORTANT
---------
The selected KB row is the source of truth.

Ollama is NOT allowed to invent, reconstruct, or modify:
    - KB ID
    - Title
    - Problem
    - Root Cause
    - Resolution
    - Category
    - Resolution Type
    - Context

The LLM is only used to format the final answer from the
already-selected KB evidence.
"""

from pathlib import Path
import re
import sys
import json
import requests

import numpy as np
import pandas as pd
import faiss

from sentence_transformers import SentenceTransformer


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EMBEDDING_MODEL_DIR = (
    PROJECT_ROOT
    / "models"
    / "embedding_model"
    / "all-MiniLM-L6-v2"
)

FAISS_INDEX_PATH = (
    PROJECT_ROOT
    / "models"
    / "faiss_index"
    / "kb_faiss.index"
)

METADATA_PATH = (
    PROJECT_ROOT
    / "models"
    / "faiss_index"
    / "kb_metadata.csv"
)

KB_PATH = (
    PROJECT_ROOT
    / "data"
    / "kb"
    / "kb_articles.csv"
)

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.1"

TOP_K = 5

# Minimum final retrieval score.
MIN_SCORE = 0.45

# Semantic / metadata weighting.
SEMANTIC_WEIGHT = 0.70
METADATA_WEIGHT = 0.30


# ============================================================
# DISPLAY
# ============================================================

LINE = "=" * 70
SHORT_LINE = "-" * 70


# ============================================================
# COMMON METADATA VALUES
# ============================================================

REGIONS = [
    "EMEA",
    "APAC",
    "Americas",
]

DEPARTMENTS = [
    "Finance",
    "Engineering",
    "IT",
    "HR",
    "Sales",
    "Marketing",
    "Operations",
    "Procurement",
]

ACCOUNTS = [
    "ABC Corp",
    "CloudWorks",
    "GlobalTech",
    "HealthPlus",
    "ManufacturingCo",
    "MediaGroup",
    "RetailOne",
    "FinServe",
]

PROJECTS = [
    "Project A",
    "Project B",
    "Project C",
    "Project X",
    "CRM Rollout",
    "Data Platform",
    "Cloud Migration",
    "ERP Modernization",
]

SUB_CATEGORIES = [
    "Application Access",
    "Account Provisioning",
    "Password",
    "VPN",
    "Connectivity",
    "Mailbox",
    "Laptop",
    "Installation",
    "Application Error",
    "Printer",
    "MFA",
    "Teams",
]


# ============================================================
# HELPDESK INTENT WORDS
# ============================================================

HELPDESK_TERMS = {
    "access",
    "account",
    "application",
    "app",
    "password",
    "reset",
    "vpn",
    "network",
    "connectivity",
    "connection",
    "mailbox",
    "email",
    "laptop",
    "printer",
    "software",
    "installation",
    "install",
    "mfa",
    "teams",
    "provisioning",
    "provision",
    "login",
    "authentication",
    "authenticate",
    "permission",
    "permissions",
    "error",
    "issue",
    "problem",
    "unable",
    "failure",
    "failed",
    "not",
    "working",
    "request",
    "requesting",
}


# ============================================================
# COLUMN NORMALIZATION
# ============================================================

COLUMN_ALIASES = {
    "KB ID": "KB_ID",
    "KB_ID": "KB_ID",

    "KB Level": "KB_Level",
    "KB_Level": "KB_Level",

    "Issue Description": "Issue_Description",
    "Issue_Description": "Issue_Description",

    "Resolution Description": "Resolution_Description",
    "Resolution_Description": "Resolution_Description",

    "Root Cause": "Root_Cause",
    "Root_Cause": "Root_Cause",

    "Resolution Type": "Resolution_Type",
    "Resolution_Type": "Resolution_Type",

    "Sub Category": "Sub_Category",
    "Sub_Category": "Sub_Category",

    "Category": "Category",

    "Region": "Region",
    "Account": "Account",
    "Project": "Project",
    "Department": "Department",

    "Title": "Title",
}


def normalize_column_name(name):
    """
    Normalize a CSV column name.
    """

    name = str(name).strip()

    name = re.sub(
        r"([a-z0-9])([A-Z])",
        r"\1_\2",
        name
    )

    name = re.sub(
        r"[^A-Za-z0-9]+",
        "_",
        name
    )

    name = re.sub(
        r"_+",
        "_",
        name
    ).strip("_")

    return COLUMN_ALIASES.get(
        name,
        name
    )


# ============================================================
# SAFE VALUE
# ============================================================

def safe_value(value, default=""):
    """
    Convert pandas/NumPy values into safe strings.
    """

    if value is None:
        return default

    try:
        if pd.isna(value):
            return default
    except Exception:
        pass

    text = str(value).strip()

    if text.lower() in {
        "",
        "nan",
        "none",
        "null",
        "<na>",
        "n/a",
    }:
        return default

    return text


# ============================================================
# NORMALIZED COMPARISON
# ============================================================

def normalize_text(value):
    """
    Normalize text for comparison.
    """

    text = safe_value(value).lower()

    text = re.sub(
        r"[^a-z0-9]+",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    return text


def canonical(value):
    """
    Canonical comparison form.
    """

    return normalize_text(value)


# ============================================================
# QUERY METADATA DETECTION
# ============================================================

def detect_query_metadata(query):
    """
    Detect metadata explicitly mentioned by the user.

    Only metadata explicitly present in the query is returned.
    """

    query_norm = normalize_text(query)

    metadata = {}

    # --------------------------------------------------------
    # Region
    # --------------------------------------------------------

    for region in REGIONS:

        if canonical(region) in query_norm:

            metadata["Region"] = region

            break

    # --------------------------------------------------------
    # Department
    # --------------------------------------------------------

    for department in DEPARTMENTS:

        if canonical(department) in query_norm:

            metadata["Department"] = department

            break

    # --------------------------------------------------------
    # Account
    # --------------------------------------------------------

    for account in ACCOUNTS:

        if canonical(account) in query_norm:

            metadata["Account"] = account

            break

    # --------------------------------------------------------
    # Project
    # --------------------------------------------------------

    for project in PROJECTS:

        if canonical(project) in query_norm:

            metadata["Project"] = project

            break

    # --------------------------------------------------------
    # Sub-category
    # --------------------------------------------------------

    for sub_category in sorted(
        SUB_CATEGORIES,
        key=len,
        reverse=True
    ):

        if canonical(sub_category) in query_norm:

            metadata["Sub_Category"] = sub_category

            break

    # Special natural-language patterns.

    if (
        "password reset" in query_norm
        or "reset password" in query_norm
    ):

        metadata["Sub_Category"] = "Password"

    elif "vpn" in query_norm:

        metadata["Sub_Category"] = "VPN"

    elif (
        "application access" in query_norm
        or "app access" in query_norm
    ):

        metadata["Sub_Category"] = "Application Access"

    elif (
        "account provisioning" in query_norm
        or "new account" in query_norm
        or "new user" in query_norm
    ):

        metadata["Sub_Category"] = "Account Provisioning"

    return metadata


# ============================================================
# QUERY TYPE
# ============================================================

def classify_query(query, metadata):
    """
    Determine whether the query is:

        GENERIC
        SPECIFIC

    Sub_Category alone does not make the query specific.
    """

    context_fields = {
        "Region",
        "Account",
        "Project",
        "Department",
    }

    if any(
        field in metadata
        for field in context_fields
    ):

        return "SPECIFIC"

    return "GENERIC"


# ============================================================
# HELP DESK INTENT VALIDATION
# ============================================================

def has_helpdesk_intent(query, metadata):
    """
    Reject meaningless/general conversational queries.
    """

    if metadata:
        return True

    query_norm = normalize_text(query)

    words = set(query_norm.split())

    if words.intersection(HELPDESK_TERMS):
        return True

    if len(query_norm) < 4:
        return False

    return False


# ============================================================
# LOAD FILE
# ============================================================

def check_required_files():

    print("Checking files...")

    files = {
        "Embedding model": EMBEDDING_MODEL_DIR,
        "FAISS index": FAISS_INDEX_PATH,
        "Metadata": METADATA_PATH,
        "KB articles": KB_PATH,
    }

    missing = []

    for label, path in files.items():

        exists = path.exists()

        print(
            f"{label:<17}: "
            f"{'FOUND' if exists else 'MISSING'}"
        )

        if not exists:

            missing.append(
                f"{label}: {path}"
            )

    if missing:

        print("\nMissing required files:")

        for item in missing:

            print(
                f"  - {item}"
            )

        raise FileNotFoundError(
            "\nRAG knowledge base is incomplete."
        )


# ============================================================
# LOAD KB
# ============================================================

def load_kb():

    metadata = pd.read_csv(
        METADATA_PATH
    )

    kb = pd.read_csv(
        KB_PATH
    )

    metadata.columns = [
        normalize_column_name(c)
        for c in metadata.columns
    ]

    kb.columns = [
        normalize_column_name(c)
        for c in kb.columns
    ]

    if "KB_ID" in metadata.columns:

        metadata["KB_ID"] = (
            metadata["KB_ID"]
            .astype(str)
            .str.strip()
        )

    if "KB_ID" in kb.columns:

        kb["KB_ID"] = (
            kb["KB_ID"]
            .astype(str)
            .str.strip()
        )

    return metadata, kb


# ============================================================
# OLLAMA CHECK
# ============================================================

def check_ollama():

    print("\nChecking Ollama...")

    try:

        response = requests.get(
            "http://localhost:11434/api/tags",
            timeout=5
        )

        response.raise_for_status()

        print("Ollama : RUNNING")

        data = response.json()

        models = data.get(
            "models",
            []
        )

        print("\nAvailable Ollama models:")

        model_names = []

        for model in models:

            name = safe_value(
                model.get("name")
            )

            if name:

                model_names.append(name)

                print(
                    f"  - {name}"
                )

        found = any(
            name == OLLAMA_MODEL
            or name.startswith(
                OLLAMA_MODEL + ":"
            )
            for name in model_names
        )

        print(
            f"\nModel '{OLLAMA_MODEL}' : "
            f"{'FOUND' if found else 'NOT FOUND'}"
        )

        if not found:

            print(
                f"\nWARNING: Ollama model "
                f"'{OLLAMA_MODEL}' was not found."
            )

        return found

    except Exception as exc:

        print(
            "Ollama : NOT RUNNING"
        )

        print(
            f"Reason : {exc}"
        )

        return False


# ============================================================
# BUILD EMBEDDING MODEL
# ============================================================

def load_embedding_model():

    print("\nLoading embedding model...")

    model = SentenceTransformer(
        str(EMBEDDING_MODEL_DIR)
    )

    print(
        "Embedding model loaded."
    )

    print(
        f"Embedding dimension : "
        f"{model.get_sentence_embedding_dimension()}"
    )

    return model


# ============================================================
# LOAD FAISS
# ============================================================

def load_faiss():

    print("\nLoading FAISS index...")

    index = faiss.read_index(
        str(FAISS_INDEX_PATH)
    )

    print(
        f"FAISS vectors : {index.ntotal}"
    )

    return index


# ============================================================
# BUILD DOCUMENT TEXT
# ============================================================

def build_document_text(row):

    parts = []

    fields = [
        "Category",
        "Sub_Category",
        "Issue_Description",
        "Root_Cause",
        "Resolution_Type",
        "Resolution_Description",
        "Region",
        "Account",
        "Project",
        "Department",
    ]

    for field in fields:

        value = safe_value(
            row.get(field)
        )

        if value:

            parts.append(
                f"{field}: {value}"
            )

    return "\n".join(parts)


# ============================================================
# GET KB ROW
# ============================================================

def get_kb_row(kb_df, kb_id):

    if "KB_ID" not in kb_df.columns:

        return None

    matches = kb_df[
        kb_df["KB_ID"].astype(str).str.strip()
        == str(kb_id).strip()
    ]

    if matches.empty:

        return None

    return matches.iloc[0]


# ============================================================
# METADATA MATCH
# ============================================================

def metadata_match_score(
    row,
    query_metadata
):

    if not query_metadata:

        return 0.0, [], 0

    matched = []

    mismatched = []

    extra_context = 0

    # --------------------------------------------------------
    # Required metadata
    # --------------------------------------------------------

    for field, query_value in query_metadata.items():

        row_value = safe_value(
            row.get(field)
        )

        if (
            canonical(row_value)
            == canonical(query_value)
        ):

            matched.append(field)

        else:

            mismatched.append(field)

    # --------------------------------------------------------
    # Count unsupported context
    # --------------------------------------------------------

    context_fields = [
        "Region",
        "Account",
        "Project",
        "Department",
    ]

    for field in context_fields:

        row_value = safe_value(
            row.get(field)
        )

        if not row_value:

            continue

        if (
            canonical(row_value)
            in {
                "not specified",
                "general",
                "none",
            }
        ):

            continue

        if field not in query_metadata:

            extra_context += 1

    # --------------------------------------------------------
    # Metadata score
    # --------------------------------------------------------

    required_count = len(
        query_metadata
    )

    matched_count = len(
        matched
    )

    if required_count == 0:

        score = 0.0

    else:

        score = (
            matched_count
            / required_count
        )

    return (
        score,
        matched,
        extra_context
    )


# ============================================================
# VALID KB LEVEL
# ============================================================

def valid_kb_level(
    row,
    query_type
):

    kb_level = safe_value(
        row.get("KB_Level")
    ).upper()

    if query_type == "GENERIC":

        return kb_level == "GENERAL"

    if query_type == "SPECIFIC":

        return kb_level == "CONTEXT"

    return False


# ============================================================
# SEARCH
# ============================================================

def search_kb(
    query,
    model,
    index,
    metadata_df,
    kb_df
):

    print("\nSearching historical KB...")

    # --------------------------------------------------------
    # Detect query metadata
    # --------------------------------------------------------

    query_metadata = detect_query_metadata(
        query
    )

    query_type = classify_query(
        query,
        query_metadata
    )

    # --------------------------------------------------------
    # Intent validation
    # --------------------------------------------------------

    if not has_helpdesk_intent(
        query,
        query_metadata
    ):

        print("\n" + LINE)

        print(
            "RETRIEVED KB ARTICLES"
        )

        print(LINE)

        print(
            f"\nQuery:\n{query}"
        )

        print(
            "\nQuery Type:\n"
            f"  {query_type}"
        )

        print(
            "\nDetected Query Metadata:"
        )

        print(
            "  None"
        )

        print(
            "\nRetrieval Architecture : "
            f"{'CONTEXT KB' if query_type == 'SPECIFIC' else 'GENERAL KB'}"
        )

        print(
            "\n" + SHORT_LINE
        )

        print(
            "\nNo valid KB results found."
        )

        return None, query_type, query_metadata

    # --------------------------------------------------------
    # Display query metadata
    # --------------------------------------------------------

    print("\n" + LINE)

    print(
        "RETRIEVED KB ARTICLES"
    )

    print(LINE)

    print(
        f"\nQuery:\n{query}"
    )

    print(
        "\nQuery Type:\n"
        f"  {query_type}"
    )

    print(
        "\nDetected Query Metadata:"
    )

    if query_metadata:

        for field, value in query_metadata.items():

            print(
                f"  {field:<15}: {value}"
            )

    else:

        print(
            "  None"
        )

    architecture = (
        "CONTEXT KB"
        if query_type == "SPECIFIC"
        else "GENERAL KB"
    )

    print(
        "\nRetrieval Architecture : "
        f"{architecture}"
    )

    # --------------------------------------------------------
    # Embed query
    # --------------------------------------------------------

    query_vector = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True
    ).astype("float32")

    # --------------------------------------------------------
    # FAISS search
    #
    # IMPORTANT CHANGE:
    #
    # Search ALL FAISS vectors instead of only
    # TOP_K * 10 vectors.
    #
    # This ensures GENERAL KB articles are checked
    # even when their vectors are not inside the first
    # 50 semantic results.
    # --------------------------------------------------------

    distances, indices = index.search(
        query_vector,
        index.ntotal
    )

    candidates = []

    # --------------------------------------------------------
    # Process FAISS results
    # --------------------------------------------------------

    for semantic_distance, index_position in zip(
        distances[0],
        indices[0]
    ):

        if index_position < 0:

            continue

        if index_position >= len(
            metadata_df
        ):

            continue

        metadata_row = metadata_df.iloc[
            index_position
        ]

        kb_id = safe_value(
            metadata_row.get("KB_ID")
        )

        if not kb_id:

            continue

        kb_row = get_kb_row(
            kb_df,
            kb_id
        )

        if kb_row is None:

            continue

        # ----------------------------------------------------
        # KB level filtering
        # ----------------------------------------------------

        if not valid_kb_level(
            kb_row,
            query_type
        ):

            continue

        # ----------------------------------------------------
        # Semantic score
        # ----------------------------------------------------

        semantic_score = float(
            semantic_distance
        )

        semantic_score = max(
            -1.0,
            min(
                1.0,
                semantic_score
            )
        )

        # ----------------------------------------------------
        # Metadata matching
        # ----------------------------------------------------

        (
            metadata_score,
            matched_metadata,
            extra_context
        ) = metadata_match_score(
            kb_row,
            query_metadata
        )

        # ----------------------------------------------------
        # STRICT METADATA VALIDATION
        # ----------------------------------------------------

        if query_metadata:

            if metadata_score < 1.0:

                continue

        # ----------------------------------------------------
        # Final score
        # ----------------------------------------------------

        final_score = (
            SEMANTIC_WEIGHT
            * semantic_score
            +
            METADATA_WEIGHT
            * metadata_score
        )

        candidates.append(
            {
                "kb_id": kb_id,
                "kb_row": kb_row,
                "semantic_score": semantic_score,
                "metadata_score": metadata_score,
                "final_score": final_score,
                "matched_metadata": matched_metadata,
                "extra_context": extra_context,
            }
        )

    # --------------------------------------------------------
    # No candidates
    # --------------------------------------------------------

    if not candidates:

        print(
            "\n" + SHORT_LINE
        )

        print(
            "\nNo valid KB results found."
        )

        return None, query_type, query_metadata

    # --------------------------------------------------------
    # SORT
    #
    # Priority:
    #
    # 1. Exact metadata match
    # 2. Fewest unsupported context
    # 3. Highest final score
    # --------------------------------------------------------

    candidates.sort(
        key=lambda item: (
            item["metadata_score"],
            -item["extra_context"],
            item["final_score"],
        ),
        reverse=True
    )

    # --------------------------------------------------------
    # Keep top K after strict filtering
    # --------------------------------------------------------

    candidates = candidates[
        :TOP_K
    ]

    # --------------------------------------------------------
    # DISPLAY RETRIEVED RESULTS
    # --------------------------------------------------------

    for rank, item in enumerate(
        candidates,
        start=1
    ):

        row = item["kb_row"]

        print(
            "\n" + SHORT_LINE
        )

        print(
            f"\n#{rank}"
        )

        print(
            SHORT_LINE
        )

        print(
            f"KB ID             : "
            f"{item['kb_id']}"
        )

        print(
            f"KB Level          : "
            f"{safe_value(row.get('KB_Level'))}"
        )

        print(
            f"Semantic Score    : "
            f"{item['semantic_score']:.4f}"
        )

        print(
            f"Metadata Score    : "
            f"{item['metadata_score']:.4f}"
        )

        print(
            f"Final Score       : "
            f"{item['final_score']:.4f}"
        )

        matched = (
            ", ".join(
                item["matched_metadata"]
            )
            if item["matched_metadata"]
            else "None"
        )

        print(
            f"Matched Metadata  : "
            f"{matched}"
        )

        print(
            f"Extra Context     : "
            f"{item['extra_context']}"
        )

        title = safe_value(
            row.get("Title")
        )

        if not title:

            category = safe_value(
                row.get("Category")
            )

            sub_category = safe_value(
                row.get("Sub_Category")
            )

            issue = safe_value(
                row.get("Issue_Description")
            )

            title_parts = []

            if category:

                title_parts.append(
                    category
                )

            if sub_category:

                title_parts.append(
                    sub_category
                )

            if issue:

                title_parts.append(
                    issue
                )

            title = " - ".join(
                title_parts
            )

        print(
            f"Title             : "
            f"{title}"
        )

    # --------------------------------------------------------
    # SELECT BEST CANDIDATE
    # --------------------------------------------------------

    selected = candidates[0]

    # --------------------------------------------------------
    # MINIMUM SCORE
    # --------------------------------------------------------

    if selected["final_score"] < MIN_SCORE:

        print(
            "\n" + LINE
        )

        print(
            "RESULT BELOW MINIMUM SCORE"
        )

        print(
            LINE
        )

        print(
            f"\nBest KB Final Score : "
            f"{selected['final_score']:.4f}"
        )

        print(
            f"Required Minimum    : "
            f"{MIN_SCORE:.4f}"
        )

        print(
            "\nNo KB answer will be generated."
        )

        return None, query_type, query_metadata

    return (
        selected,
        query_type,
        query_metadata
    )


# ============================================================
# BUILD EXACT EVIDENCE
# ============================================================

def build_evidence(
    selected,
    query_metadata
):

    row = selected["kb_row"]

    evidence = {
        "KB_ID": safe_value(
            selected["kb_id"]
        ),

        "KB_Level": safe_value(
            row.get("KB_Level")
        ),

        "Title": safe_value(
            row.get("Title")
        ),

        "Category": safe_value(
            row.get("Category")
        ),

        "Sub_Category": safe_value(
            row.get("Sub_Category")
        ),

        "Issue_Description": safe_value(
            row.get("Issue_Description")
        ),

        "Root_Cause": safe_value(
            row.get("Root_Cause")
        ),

        "Resolution_Type": safe_value(
            row.get("Resolution_Type")
        ),

        "Resolution_Description": safe_value(
            row.get("Resolution_Description")
        ),

        "Region": safe_value(
            row.get("Region")
        ),

        "Account": safe_value(
            row.get("Account")
        ),

        "Project": safe_value(
            row.get("Project")
        ),

        "Department": safe_value(
            row.get("Department")
        ),
    }

    evidence = {
        key: value
        for key, value in evidence.items()
        if value
    }

    return evidence


# ============================================================
# FORMAT CONTEXT
# ============================================================

def format_context(
    row,
    kb_level
):

    context_fields = [
        "Region",
        "Account",
        "Project",
        "Department",
    ]

    values = []

    for field in context_fields:

        value = safe_value(
            row.get(field)
        )

        if not value:

            continue

        values.append(
            f"{field}={value}"
        )

    if values:

        return "; ".join(
            values
        )

    if kb_level == "GENERAL":

        return (
            "GENERAL issue pattern; "
            "not restricted to a specific "
            "Region, Account, Project, "
            "or Department."
        )

    return "No additional context specified."


# ============================================================
# FALLBACK ANSWER
# ============================================================

def build_fallback_answer(
    selected
):

    row = selected["kb_row"]

    kb_id = safe_value(
        selected["kb_id"]
    )

    kb_level = safe_value(
        row.get("KB_Level")
    ).upper()

    title = safe_value(
        row.get("Title")
    )

    category = safe_value(
        row.get("Category")
    )

    sub_category = safe_value(
        row.get("Sub_Category")
    )

    issue = safe_value(
        row.get("Issue_Description")
    )

    root_cause = safe_value(
        row.get("Root_Cause")
    )

    resolution_type = safe_value(
        row.get("Resolution_Type")
    )

    resolution = safe_value(
        row.get("Resolution_Description")
    )

    context = format_context(
        row,
        kb_level
    )

    if not title:

        title_parts = []

        if category:

            title_parts.append(
                category
            )

        if sub_category:

            title_parts.append(
                sub_category
            )

        if issue:

            title_parts.append(
                issue
            )

        title = " - ".join(
            title_parts
        )

    return (
        f"Recommended KB: {kb_id}\n\n"
        f"Title: {title}\n\n"
        f"Problem: {issue}\n\n"
        f"Likely Cause: {root_cause}\n\n"
        f"Recommended Resolution: {resolution}\n\n"
        f"Category: {category}\n\n"
        f"Resolution Type: {resolution_type}\n\n"
        f"Context: {context}\n\n"
        f"Evidence Source: Knowledge Base Evidence ({kb_id})"
    )


# ============================================================
# OLLAMA ANSWER
# ============================================================

def generate_llm_answer(
    query,
    selected,
    query_metadata
):

    row = selected["kb_row"]

    evidence = build_evidence(
        selected,
        query_metadata
    )

    evidence_json = json.dumps(
        evidence,
        indent=2,
        ensure_ascii=False
    )

    prompt = f"""
You are an IT Helpdesk Knowledge Base answer formatter.

The user asked:

{query}

You MUST answer ONLY from the KB evidence below.

KB EVIDENCE:
{evidence_json}

STRICT RULES:

1. The KB_ID MUST remain exactly:
   {selected["kb_id"]}

2. Do not invent any information.

3. Do not change the KB title.

4. Do not change the root cause.

5. Do not change the resolution.

6. Do not infer missing Region, Account, Project,
   or Department.

7. Never output:
   nan
   NaN
   None
   null
   <NA>

8. Context must contain ONLY actual non-empty
   context fields from the KB evidence.

9. If KB_Level is GENERAL, say:
   "GENERAL issue pattern; not restricted to a specific
   Region, Account, Project, or Department."
   ONLY if there are no context fields.

10. If KB_Level is CONTEXT, list only the actual
    context fields present in the evidence.

11. Do not create a different KB ID.

12. Do not combine fields from another KB.

13. Do not mention retrieval scores unless asked.

14. Keep the answer concise.

Return EXACTLY this structure:

Recommended KB: <KB_ID>

Title: <Title>

Problem: <Issue_Description>

Likely Cause: <Root_Cause>

Recommended Resolution: <Resolution_Description>

Category: <Category>

Resolution Type: <Resolution_Type>

Context: <actual KB context>

Evidence Source: Knowledge Base Evidence (<KB_ID>)
"""

    try:

        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0
                }
            },
            timeout=120
        )

        response.raise_for_status()

        data = response.json()

        answer = safe_value(
            data.get("response")
        )

        if not answer:

            return build_fallback_answer(
                selected
            )

        expected_kb = selected["kb_id"]

        if expected_kb not in answer:

            return build_fallback_answer(
                selected
            )

        if re.search(
            r"\bnan\b|\bnone\b|\bnull\b|<NA>",
            answer,
            flags=re.IGNORECASE
        ):

            return build_fallback_answer(
                selected
            )

        return answer.strip()

    except Exception:

        return build_fallback_answer(
            selected
        )


# ============================================================
# DISPLAY SELECTED KB
# ============================================================

def display_selected(
    selected
):

    row = selected["kb_row"]

    print(
        "\n" + LINE
    )

    print(
        "SELECTED KB"
    )

    print(
        LINE
    )

    print(
        f"\nKB_ID            : "
        f"{selected['kb_id']}"
    )

    print(
        f"KB_Level         : "
        f"{safe_value(row.get('KB_Level'))}"
    )

    print(
        f"Semantic Score   : "
        f"{selected['semantic_score']:.4f}"
    )

    print(
        f"Metadata Score   : "
        f"{selected['metadata_score']:.4f}"
    )

    print(
        f"Final Score      : "
        f"{selected['final_score']:.4f}"
    )

    matched = (
        ", ".join(
            selected["matched_metadata"]
        )
        if selected["matched_metadata"]
        else "None"
    )

    print(
        f"Matched Metadata : "
        f"{matched}"
    )

    print(
        "\nSelection Rule   : "
        "Exact required context, "
        "fewest unsupported extra context, "
        "then highest final score"
    )


# ============================================================
# DISPLAY RESULT
# ============================================================

def display_result(
    selected,
    query_type,
    query_metadata,
    answer
):

    print(
        "\n" + LINE
    )

    print(
        "RAG RESULT"
    )

    print(
        LINE
    )

    if selected is None:

        print(
            "\nNo valid KB result found."
        )

        print(
            f"\nQuery Type: "
            f"{query_type}"
        )

        print(
            "\nThe retrieval system could not find "
            "a KB article that satisfied the required "
            "KB level, context requirements, and "
            f"minimum final score of {MIN_SCORE:.2f}."
        )

        return

    row = selected["kb_row"]

    print(
        f"\nSelected KB       : "
        f"{selected['kb_id']}"
    )

    print(
        f"KB Level          : "
        f"{safe_value(row.get('KB_Level'))}"
    )

    print(
        f"Final Score       : "
        f"{selected['final_score']:.4f}"
    )

    print(
        "\nLLM Answer:\n"
    )

    print(
        answer
    )


# ============================================================
# INITIALIZE RAG
# ============================================================

def initialize_rag():

    print(
        "\n" + LINE
    )

    print(
        "IT HELPDESK KB - "
        "GENERAL + CONTEXT SIMILARITY SEARCH"
    )

    print(
        LINE
    )

    print(
        f"Project root : "
        f"{PROJECT_ROOT}"
    )

    print(
        f"Model        : "
        f"{EMBEDDING_MODEL_DIR}"
    )

    print(
        f"FAISS index  : "
        f"{FAISS_INDEX_PATH}"
    )

    print(
        f"Metadata     : "
        f"{METADATA_PATH}"
    )

    print(
        f"KB file      : "
        f"{KB_PATH}"
    )

    print()

    check_required_files()

    model = load_embedding_model()

    index = load_faiss()

    print(
        "\nLoading KB metadata..."
    )

    metadata_df, kb_df = load_kb()

    print(
        f"KB articles : "
        f"{len(kb_df)}"
    )

    if "KB_Level" in kb_df.columns:

        distribution = (
            kb_df["KB_Level"]
            .fillna("")
            .astype(str)
            .str.upper()
            .value_counts()
        )

        print(
            "\nKB level distribution:"
        )

        for level, count in distribution.items():

            print(
                f"  {level:<10}: {count}"
            )

    print(
        "\nRAG retrieval engine initialized."
    )

    return (
        model,
        index,
        metadata_df,
        kb_df
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print(
        LINE
    )

    print(
        "IT HELPDESK TICKET INTELLIGENCE "
        "- STRICT RAG SEARCH"
    )

    print(
        LINE
    )

    print(
        f"Project root : {PROJECT_ROOT}"
    )

    print(
        f"Ollama URL   : {OLLAMA_URL}"
    )

    print(
        f"Ollama model : {OLLAMA_MODEL}"
    )

    print(
        f"Top K        : {TOP_K}"
    )

    print(
        f"Min score    : {MIN_SCORE}"
    )

    print(
        LINE
    )

    # --------------------------------------------------------
    # Ollama
    # --------------------------------------------------------

    check_ollama()

    # --------------------------------------------------------
    # RAG
    # --------------------------------------------------------

    print(
        "\n" + LINE
    )

    print(
        "Initializing RAG Knowledge Base..."
    )

    (
        model,
        index,
        metadata_df,
        kb_df
    ) = initialize_rag()

    print(
        "\n" + LINE
    )

    print(
        "STRICT GENERAL + CONTEXT "
        "RAG SYSTEM READY"
    )

    print(
        LINE
    )

    print(
        "\nExample questions:"
    )

    print(
        "  1. Password reset problem"
    )

    print(
        "  2. Finance users cannot access Project X"
    )

    print(
        "  3. VPN access issue"
    )

    print(
        "  4. VPN issue in EMEA"
    )

    print(
        "  5. Application access for Finance users "
        "in Project X"
    )

    print(
        "\nType 'exit' to stop."
    )

    # --------------------------------------------------------
    # Interactive loop
    # --------------------------------------------------------

    while True:

        print(
            "\n" + SHORT_LINE
        )

        try:

            query = input(
                "Enter your question: "
            ).strip()

        except (
            KeyboardInterrupt,
            EOFError
        ):

            print(
                "\n\nSearch ended."
            )

            break

        # ----------------------------------------------------
        # EXIT
        # ----------------------------------------------------

        if query.lower() in {
            "exit",
            "quit",
            "q",
        }:

            print(
                "\nSearch ended."
            )

            break

        # ----------------------------------------------------
        # EMPTY
        # ----------------------------------------------------

        if not query:

            print(
                "Please enter a question."
            )

            continue

        # ----------------------------------------------------
        # SEARCH
        # ----------------------------------------------------

        (
            selected,
            query_type,
            query_metadata
        ) = search_kb(
            query,
            model,
            index,
            metadata_df,
            kb_df
        )

        # ----------------------------------------------------
        # No result
        # ----------------------------------------------------

        if selected is None:

            print(
                "\n" + LINE
            )

            print(
                "RAG RESULT"
            )

            print(
                LINE
            )

            print(
                "\nNo valid KB result found."
            )

            print(
                f"\nQuery Type: "
                f"{query_type}"
            )

            print(
                "\nThe retrieval system could not find "
                "a KB article that satisfied the required "
                "KB level, context requirements, and "
                f"minimum final score of {MIN_SCORE:.2f}."
            )

            continue

        # ----------------------------------------------------
        # Selected KB
        # ----------------------------------------------------

        display_selected(
            selected
        )

        # ----------------------------------------------------
        # Generate answer
        # ----------------------------------------------------

        answer = generate_llm_answer(
            query,
            selected,
            query_metadata
        )

        # ----------------------------------------------------
        # Display result
        # ----------------------------------------------------

        display_result(
            selected,
            query_type,
            query_metadata,
            answer
        )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print(
            "\n\nSearch ended."
        )

    except Exception as exc:

        print(
            "\n" + LINE
        )

        print(
            "RAG SEARCH FAILED"
        )

        print(
            LINE
        )

        print(
            f"\nError: {exc}"
        )

        sys.exit(1)
