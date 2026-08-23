import os
import re
import sys
import hashlib
from pathlib import Path

import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Output KB file
OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "kb"
    / "kb_articles.csv"
)

# ------------------------------------------------------------
# IMPORTANT:
# We no longer hard-code:
#
# data/tickets.csv
#
# The program searches the project for CSV files automatically.
# ------------------------------------------------------------

SEARCH_DIRECTORIES = [
    PROJECT_ROOT / "data",
    PROJECT_ROOT,
]

# Directories that should NOT be searched for input tickets.
EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "models",
    "node_modules",
    "site-packages",
}

# Maximum number of context combinations.
#
# We generate:
#
# GENERAL
#   Category + Sub_Category + Issue_Type
#
# CONTEXT
#   Issue + Region
#   Issue + Account
#   Issue + Project
#   Issue + Department
#   Issue + Region + Department
#   Issue + Account + Project
#   Issue + Project + Department
#
# This prevents an uncontrolled explosion of KB articles.
MAX_CONTEXT_KBS = 10000

MIN_GENERAL_TICKETS = 2
MIN_CONTEXT_TICKETS = 2


# ============================================================
# COLUMN ALIASES
# ============================================================

COLUMN_ALIASES = {
    "Category": [
        "category",
        "Category",
        "category_name",
    ],

    "Sub_Category": [
        "sub_category",
        "Sub_Category",
        "subcategory",
        "SubCategory",
        "sub category",
    ],

    "Issue_Type": [
        "issue_type",
        "Issue_Type",
        "issue type",
        "IssueType",
        "issue",
        "Issue",
    ],

    "Root_Cause": [
        "root_cause",
        "Root_Cause",
        "root cause",
        "Root Cause",
        "cause",
        "Cause",
    ],

    "Resolution": [
        "resolution",
        "Resolution",
        "resolution_description",
        "Resolution Description",
        "solution",
        "Solution",
    ],

    "Resolution_Type": [
        "resolution_type",
        "Resolution_Type",
        "resolution type",
        "Resolution Type",
    ],

    "Region": [
        "region",
        "Region",
        "location",
        "Location",
    ],

    "Account": [
        "account",
        "Account",
        "customer",
        "Customer",
        "client",
        "Client",
    ],

    "Project": [
        "project",
        "Project",
        "project_name",
        "Project Name",
    ],

    "Department": [
        "department",
        "Department",
        "dept",
        "Dept",
    ],

    "Problem": [
        "problem",
        "Problem",
        "description",
        "Description",
        "issue_description",
        "Issue Description",
        "short_description",
        "Short Description",
        "ticket_description",
        "Ticket Description",
    ],

    "Symptoms": [
        "symptoms",
        "Symptoms",
        "symptom",
        "Symptom",
    ],
}


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_column_name(name):
    """
    Normalize a CSV column name for matching.
    """

    return re.sub(
        r"[^a-z0-9]+",
        "_",
        str(name).strip().lower()
    ).strip("_")


def clean_text(value):
    """
    Clean a value while preserving useful text.
    """

    if value is None:
        return ""

    if pd.isna(value):
        return ""

    text = str(value).strip()

    text = re.sub(r"\s+", " ", text)

    return text


def normalize_value(value):
    """
    Normalize values for grouping.
    """

    text = clean_text(value)

    if not text:
        return ""

    return text.lower().strip()


def safe_filename_text(value):
    text = clean_text(value)

    text = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        text
    )

    return text[:100]


# ============================================================
# FIND INPUT CSV
# ============================================================

def find_input_csv():
    """
    Automatically find the most likely ticket CSV.

    The previous version expected:

        data/tickets.csv

    This version searches recursively and chooses the
    largest CSV file that is not the generated KB file.
    """

    print()
    print("=" * 70)
    print("SEARCHING FOR TICKET CSV")
    print("=" * 70)

    candidates = []

    already_seen = set()

    for search_directory in SEARCH_DIRECTORIES:

        if not search_directory.exists():
            continue

        try:
            files = search_directory.rglob("*.csv")
        except Exception:
            continue

        for file_path in files:

            try:
                resolved = file_path.resolve()
            except Exception:
                continue

            if resolved in already_seen:
                continue

            already_seen.add(resolved)

            # Ignore generated KB.
            if resolved == OUTPUT_FILE.resolve():
                continue

            # Ignore files inside excluded directories.
            excluded = False

            for part in resolved.parts:

                if part.lower() in {
                    directory.lower()
                    for directory in EXCLUDED_DIRECTORIES
                }:
                    excluded = True
                    break

            if excluded:
                continue

            candidates.append(resolved)

    if not candidates:

        raise FileNotFoundError(
            "\nNo CSV files were found inside the project.\n\n"
            f"Project root:\n{PROJECT_ROOT}\n\n"
            "Put your 10,000-ticket CSV somewhere inside the "
            "project and run this script again."
        )

    # --------------------------------------------------------
    # Score files.
    # --------------------------------------------------------

    scored = []

    for file_path in candidates:

        try:
            size = file_path.stat().st_size
        except Exception:
            size = 0

        name = file_path.name.lower()

        score = size

        # Strong preference for likely ticket files.
        keywords = [
            "ticket",
            "tickets",
            "incident",
            "incidents",
            "helpdesk",
            "service",
            "data",
        ]

        for keyword in keywords:

            if keyword in name:
                score += 10_000_000

        scored.append(
            (
                score,
                size,
                file_path
            )
        )

    scored.sort(
        key=lambda x: x[0],
        reverse=True
    )

    print()
    print("CSV files found:")

    for rank, (_, size, path) in enumerate(
        scored[:10],
        start=1
    ):

        print(
            f"  {rank}. {path} "
            f"({size:,} bytes)"
        )

    selected = scored[0][2]

    print()
    print("Selected input CSV:")
    print(selected)

    return selected


# ============================================================
# LOAD CSV
# ============================================================

def load_tickets():
    """
    Load the ticket CSV.
    """

    input_file = find_input_csv()

    print()
    print("=" * 70)
    print("LOADING TICKETS")
    print("=" * 70)

    print()
    print(f"Input file : {input_file}")

    try:

        df = pd.read_csv(
            input_file,
            low_memory=False
        )

    except UnicodeDecodeError:

        df = pd.read_csv(
            input_file,
            encoding="latin1",
            low_memory=False
        )

    except Exception as error:

        raise RuntimeError(
            f"Could not read CSV:\n{error}"
        )

    print(
        f"Rows       : {len(df):,}"
    )

    print(
        f"Columns    : {len(df.columns)}"
    )

    print()
    print("Input columns:")

    for column in df.columns:

        print(
            f"  - {column}"
        )

    if len(df) == 0:

        raise ValueError(
            "The input CSV contains zero rows."
        )

    return df


# ============================================================
# MAP COLUMNS
# ============================================================

def map_columns(df):
    """
    Map real CSV column names to our standard names.
    """

    print()
    print("=" * 70)
    print("MAPPING TICKET COLUMNS")
    print("=" * 70)

    normalized_columns = {}

    for column in df.columns:

        normalized_columns[
            normalize_column_name(column)
        ] = column

    mapping = {}

    for standard_name, aliases in COLUMN_ALIASES.items():

        found = None

        # Exact normalized matching first.
        for alias in aliases:

            normalized_alias = normalize_column_name(
                alias
            )

            if normalized_alias in normalized_columns:

                found = normalized_columns[
                    normalized_alias
                ]

                break

        if found:

            mapping[standard_name] = found

            print(
                f"  {standard_name:<20} <- {found}"
            )

    # --------------------------------------------------------
    # Required fields
    # --------------------------------------------------------

    required = [
        "Category",
        "Sub_Category",
        "Issue_Type",
        "Resolution",
    ]

    missing = [
        field
        for field in required
        if field not in mapping
    ]

    if missing:

        raise ValueError(
            "\nRequired ticket columns are missing:\n"
            + "\n".join(
                f"  - {field}"
                for field in missing
            )
            + "\n\nAvailable columns:\n"
            + "\n".join(
                f"  - {column}"
                for column in df.columns
            )
        )

    return mapping


# ============================================================
# CREATE STANDARD DATAFRAME
# ============================================================

def prepare_dataframe(df, mapping):
    """
    Create a standardized dataframe.

    Missing optional fields are created as empty strings.
    """

    output = pd.DataFrame()

    for standard_name in COLUMN_ALIASES.keys():

        if standard_name in mapping:

            output[standard_name] = (
                df[mapping[standard_name]]
                .apply(clean_text)
            )

        else:

            output[standard_name] = ""

    # Remove completely empty rows.
    output = output[
        output["Issue_Type"].str.strip() != ""
    ].copy()

    # Reset index.
    output.reset_index(
        drop=True,
        inplace=True
    )

    return output


# ============================================================
# MAJORITY VALUE
# ============================================================

def majority_value(series):
    """
    Return the most common non-empty value.
    """

    values = [
        clean_text(value)
        for value in series
        if clean_text(value)
    ]

    if not values:
        return ""

    counts = pd.Series(
        values
    ).value_counts()

    return str(
        counts.index[0]
    )


# ============================================================
# RESOLUTION SUMMARY
# ============================================================

def most_common_resolution(df):
    """
    Select the most frequently observed resolution.
    """

    return majority_value(
        df["Resolution"]
    )


def most_common_root_cause(df):
    """
    Select the most frequently observed root cause.
    """

    return majority_value(
        df["Root_Cause"]
    )


def most_common_resolution_type(df):
    """
    Select the most frequently observed resolution type.
    """

    return majority_value(
        df["Resolution_Type"]
    )


# ============================================================
# BUSINESS CONTEXT
# ============================================================

def build_business_context(df):
    """
    Create a compact context summary.

    Example:

        Region=APAC; Account=ABC Corp;
        Project=Project X; Department=Finance
    """

    fields = [
        "Region",
        "Account",
        "Project",
        "Department",
    ]

    parts = []

    for field in fields:

        value = majority_value(
            df[field]
        )

        if value:

            parts.append(
                f"{field}={value}"
            )

    return "; ".join(parts)


# ============================================================
# CONTEXT DESCRIPTION
# ============================================================

def build_context_description(
    df,
    context_fields
):
    """
    Build a description of the context represented
    by a context KB.
    """

    parts = []

    for field in context_fields:

        value = majority_value(
            df[field]
        )

        if value:

            parts.append(
                f"{field}={value}"
            )

    return "; ".join(parts)


# ============================================================
# PROBLEM DESCRIPTION
# ============================================================

def build_problem(
    df,
    category,
    sub_category,
    issue_type,
    context_fields=None
):
    """
    Build a grounded problem description.

    No artificial resolution is created here.
    """

    context_fields = context_fields or []

    text = (
        f"{issue_type} reported in the "
        f"{category} category "
        f"({sub_category})."
    )

    context_parts = []

    for field in context_fields:

        value = majority_value(
            df[field]
        )

        if value:

            context_parts.append(
                f"{field}={value}"
            )

    if context_parts:

        text += (
            " Context: "
            + "; ".join(context_parts)
            + "."
        )

    return text


# ============================================================
# SYMPTOMS
# ============================================================

def build_symptoms(
    df,
    issue_type,
    sub_category
):
    """
    Build a conservative symptom description.
    """

    existing = majority_value(
        df["Symptoms"]
    )

    if existing:

        return existing

    return (
        f"Common issue type: {issue_type}. "
        f"Related sub-category: {sub_category}."
    )


# ============================================================
# KB ID GENERATOR
# ============================================================

class KBIDGenerator:

    def __init__(self):

        self.counter = 1

    def next_id(self):

        kb_id = (
            f"KB{self.counter:05d}"
        )

        self.counter += 1

        return kb_id


# ============================================================
# GENERAL KB GENERATION
# ============================================================

def generate_general_kbs(
    df,
    id_generator
):
    """
    Generate GENERAL KBs.

    One GENERAL KB represents a reusable issue pattern:

        Category
        Sub_Category
        Issue_Type
        Root_Cause
        Resolution_Type

    Context such as Project, Region, Department and Account
    is NOT used to create the general KB.
    """

    print()
    print("=" * 70)
    print("GENERATING GENERAL KBs")
    print("=" * 70)

    grouping_columns = [
        "Category",
        "Sub_Category",
        "Issue_Type",
    ]

    grouped = df.groupby(
        grouping_columns,
        dropna=False
    )

    records = []

    for (
        category,
        sub_category,
        issue_type
    ), group in grouped:

        if len(group) < MIN_GENERAL_TICKETS:

            continue

        category = clean_text(category)
        sub_category = clean_text(sub_category)
        issue_type = clean_text(issue_type)

        if not issue_type:

            continue

        root_cause = most_common_root_cause(
            group
        )

        resolution = most_common_resolution(
            group
        )

        resolution_type = (
            most_common_resolution_type(
                group
            )
        )

        # If resolution information is absent,
        # DO NOT invent one.
        if not resolution:

            resolution = (
                "No documented resolution "
                "available in historical tickets."
            )

        if not root_cause:

            root_cause = (
                "No documented root cause "
                "available in historical tickets."
            )

        if not resolution_type:

            resolution_type = (
                "Not specified"
            )

        title = (
            f"{category} - "
            f"{sub_category} - "
            f"{issue_type}"
        )

        record = {
            "KB_ID": id_generator.next_id(),
            "KB_Level": "GENERAL",

            "Title": title,

            "Problem": build_problem(
                group,
                category,
                sub_category,
                issue_type
            ),

            "Symptoms": build_symptoms(
                group,
                issue_type,
                sub_category
            ),

            "Root_Cause": root_cause,

            "Resolution": resolution,

            "Resolution_Type": resolution_type,

            "Category": category,
            "Sub_Category": sub_category,
            "Issue_Type": issue_type,

            # General KBs intentionally have no
            # specific contextual restriction.
            "Region": "",
            "Account": "",
            "Project": "",
            "Department": "",

            "Frequency": len(group),

            "Business_Context": (
                "GENERAL issue pattern; "
                "not restricted to a specific "
                "Region, Account, Project, "
                "or Department."
            ),
        }

        records.append(record)

    print(
        f"GENERAL KBs generated : "
        f"{len(records):,}"
    )

    return records


# ============================================================
# CONTEXT KB GENERATION
# ============================================================

def generate_context_kbs(
    df,
    id_generator
):
    """
    Generate CONTEXT KBs.

    Context combinations:

        Issue + Region
        Issue + Account
        Issue + Project
        Issue + Department

        Issue + Region + Department
        Issue + Account + Project
        Issue + Project + Department

    This allows a query such as:

        VPN issue

    to use a GENERAL VPN KB.

    While:

        VPN issue in EMEA

    can use an EMEA-specific CONTEXT KB.
    """

    print()
    print("=" * 70)
    print("GENERATING CONTEXT KBs")
    print("=" * 70)

    context_combinations = [

        # Single context dimensions
        [
            "Region"
        ],

        [
            "Account"
        ],

        [
            "Project"
        ],

        [
            "Department"
        ],

        # Two-dimensional context
        [
            "Region",
            "Department"
        ],

        [
            "Account",
            "Project"
        ],

        [
            "Project",
            "Department"
        ],
    ]

    records = []

    seen_signatures = set()

    for context_fields in context_combinations:

        grouping_columns = [
            "Category",
            "Sub_Category",
            "Issue_Type",
        ] + context_fields

        grouped = df.groupby(
            grouping_columns,
            dropna=False
        )

        for group_key, group in grouped:

            if len(group) < MIN_CONTEXT_TICKETS:

                continue

            if not isinstance(
                group_key,
                tuple
            ):

                group_key = (
                    group_key,
                )

            # ------------------------------------------------
            # Avoid empty context.
            # ------------------------------------------------

            valid_context = True

            for field in context_fields:

                field_position = (
                    grouping_columns.index(
                        field
                    )
                )

                value = clean_text(
                    group_key[field_position]
                )

                if not value:

                    valid_context = False

            if not valid_context:

                continue

            # ------------------------------------------------
            # Prevent duplicate context KBs.
            # ------------------------------------------------

            signature_parts = []

            for field in grouping_columns:

                position = (
                    grouping_columns.index(
                        field
                    )
                )

                value = clean_text(
                    group_key[position]
                )

                signature_parts.append(
                    f"{field}={normalize_value(value)}"
                )

            signature = (
                "CONTEXT|"
                + "|".join(signature_parts)
            )

            if signature in seen_signatures:

                continue

            seen_signatures.add(
                signature
            )

            # ------------------------------------------------
            # Extract main issue fields.
            # ------------------------------------------------

            category = clean_text(
                group_key[
                    grouping_columns.index(
                        "Category"
                    )
                ]
            )

            sub_category = clean_text(
                group_key[
                    grouping_columns.index(
                        "Sub_Category"
                    )
                ]
            )

            issue_type = clean_text(
                group_key[
                    grouping_columns.index(
                        "Issue_Type"
                    )
                ]
            )

            if not issue_type:

                continue

            # ------------------------------------------------
            # Context values.
            # ------------------------------------------------

            context_values = {}

            for field in context_fields:

                position = (
                    grouping_columns.index(
                        field
                    )
                )

                context_values[field] = (
                    clean_text(
                        group_key[position]
                    )
                )

            # ------------------------------------------------
            # Historical evidence.
            # ------------------------------------------------

            root_cause = most_common_root_cause(
                group
            )

            resolution = most_common_resolution(
                group
            )

            resolution_type = (
                most_common_resolution_type(
                    group
                )
            )

            if not root_cause:

                root_cause = (
                    "No documented root cause "
                    "available in historical tickets."
                )

            if not resolution:

                resolution = (
                    "No documented resolution "
                    "available in historical tickets."
                )

            if not resolution_type:

                resolution_type = (
                    "Not specified"
                )

            # ------------------------------------------------
            # Title
            # ------------------------------------------------

            context_title_parts = []

            for field in context_fields:

                value = context_values[field]

                context_title_parts.append(
                    f"{field}={value}"
                )

            title = (
                f"{category} - "
                f"{sub_category} - "
                f"{issue_type} "
                f"["
                + ", ".join(
                    context_title_parts
                )
                + "]"
            )

            # ------------------------------------------------
            # Business context
            # ------------------------------------------------

            business_context = (
                build_context_description(
                    group,
                    context_fields
                )
            )

            # ------------------------------------------------
            # Record
            # ------------------------------------------------

            record = {
                "KB_ID": id_generator.next_id(),

                "KB_Level": "CONTEXT",

                "Title": title,

                "Problem": build_problem(
                    group,
                    category,
                    sub_category,
                    issue_type,
                    context_fields
                ),

                "Symptoms": build_symptoms(
                    group,
                    issue_type,
                    sub_category
                ),

                "Root_Cause": root_cause,

                "Resolution": resolution,

                "Resolution_Type": resolution_type,

                "Category": category,

                "Sub_Category": sub_category,

                "Issue_Type": issue_type,

                "Region": context_values.get(
                    "Region",
                    ""
                ),

                "Account": context_values.get(
                    "Account",
                    ""
                ),

                "Project": context_values.get(
                    "Project",
                    ""
                ),

                "Department": context_values.get(
                    "Department",
                    ""
                ),

                "Frequency": len(group),

                "Business_Context": business_context,
            }

            records.append(record)

            if len(records) >= MAX_CONTEXT_KBS:

                print(
                    f"Context KB limit reached: "
                    f"{MAX_CONTEXT_KBS:,}"
                )

                return records

    print(
        f"CONTEXT KBs generated : "
        f"{len(records):,}"
    )

    return records


# ============================================================
# REMOVE DUPLICATES
# ============================================================

def remove_duplicate_kbs(records):
    """
    Remove exact duplicate KB content.
    """

    if not records:

        return records

    df = pd.DataFrame(records)

    duplicate_columns = [
        "KB_Level",
        "Category",
        "Sub_Category",
        "Issue_Type",
        "Region",
        "Account",
        "Project",
        "Department",
        "Root_Cause",
        "Resolution",
    ]

    duplicate_columns = [
        column
        for column in duplicate_columns
        if column in df.columns
    ]

    before = len(df)

    df = df.drop_duplicates(
        subset=duplicate_columns,
        keep="first"
    )

    after = len(df)

    print()
    print(
        f"Duplicate KBs removed : "
        f"{before - after:,}"
    )

    return df.to_dict(
        orient="records"
    )


# ============================================================
# REASSIGN KB IDs
# ============================================================

def reassign_kb_ids(records):
    """
    Make KB IDs sequential after deduplication.
    """

    for index, record in enumerate(
        records,
        start=1
    ):

        record["KB_ID"] = (
            f"KB{index:05d}"
        )

    return records


# ============================================================
# SAVE KB
# ============================================================

def save_kbs(records):
    """
    Save generated KBs.
    """

    if not records:

        raise ValueError(
            "No KB articles were generated."
        )

    output_df = pd.DataFrame(
        records
    )

    # --------------------------------------------------------
    # Ensure required output order.
    # --------------------------------------------------------

    columns = [
        "KB_ID",
        "KB_Level",
        "Title",
        "Problem",
        "Symptoms",
        "Root_Cause",
        "Resolution",
        "Resolution_Type",
        "Category",
        "Sub_Category",
        "Issue_Type",
        "Region",
        "Account",
        "Project",
        "Department",
        "Frequency",
        "Business_Context",
    ]

    for column in columns:

        if column not in output_df.columns:

            output_df[column] = ""

    output_df = output_df[
        columns
    ]

    # Create output directory.
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    output_df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print()
    print("=" * 70)
    print("KB FILE SAVED")
    print("=" * 70)

    print()
    print(
        f"Output file : {OUTPUT_FILE}"
    )

    print(
        f"Total KBs   : {len(output_df):,}"
    )

    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    if "KB_Level" in output_df.columns:

        level_counts = (
            output_df["KB_Level"]
            .value_counts()
        )

        print()
        print("KB distribution:")

        for level, count in level_counts.items():

            print(
                f"  {level:<10} : "
                f"{count:,}"
            )

    print()
    print("KB columns:")

    for column in output_df.columns:

        print(
            f"  - {column}"
        )

    return output_df


# ============================================================
# SAMPLE OUTPUT
# ============================================================

def show_samples(df):
    """
    Display examples so you can verify the generated KBs.
    """

    print()
    print("=" * 70)
    print("SAMPLE GENERAL KBs")
    print("=" * 70)

    general = df[
        df["KB_Level"] == "GENERAL"
    ]

    if len(general) > 0:

        sample = general.head(5)

        for _, row in sample.iterrows():

            print()
            print(
                f"KB_ID      : {row['KB_ID']}"
            )

            print(
                f"KB_Level   : {row['KB_Level']}"
            )

            print(
                f"Title      : {row['Title']}"
            )

            print(
                f"Frequency  : {row['Frequency']}"
            )

            print(
                f"Resolution : {row['Resolution']}"
            )

    print()
    print("=" * 70)
    print("SAMPLE CONTEXT KBs")
    print("=" * 70)

    context = df[
        df["KB_Level"] == "CONTEXT"
    ]

    if len(context) > 0:

        sample = context.head(10)

        for _, row in sample.iterrows():

            print()
            print(
                f"KB_ID       : {row['KB_ID']}"
            )

            print(
                f"KB_Level    : {row['KB_Level']}"
            )

            print(
                f"Title       : {row['Title']}"
            )

            print(
                f"Region      : {row['Region']}"
            )

            print(
                f"Account     : {row['Account']}"
            )

            print(
                f"Project     : {row['Project']}"
            )

            print(
                f"Department  : {row['Department']}"
            )

            print(
                f"Frequency   : {row['Frequency']}"
            )


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 70)
    print("IT HELPDESK TICKET INTELLIGENCE")
    print("MULTI-LEVEL KB GENERATOR")
    print("=" * 70)

    print()
    print(
        f"Project root : {PROJECT_ROOT}"
    )

    print(
        f"Output file  : {OUTPUT_FILE}"
    )

    print()
    print(
        "KB strategy:"
    )

    print(
        "  GENERAL  -> reusable issue knowledge"
    )

    print(
        "  CONTEXT  -> issue knowledge + business context"
    )

    print()

    # --------------------------------------------------------
    # Load tickets
    # --------------------------------------------------------

    tickets_df = load_tickets()

    # --------------------------------------------------------
    # Map columns
    # --------------------------------------------------------

    mapping = map_columns(
        tickets_df
    )

    # --------------------------------------------------------
    # Prepare standardized dataframe
    # --------------------------------------------------------

    df = prepare_dataframe(
        tickets_df,
        mapping
    )

    print()
    print(
        f"Usable tickets : {len(df):,}"
    )

    if len(df) == 0:

        raise ValueError(
            "No usable tickets remain after preprocessing."
        )

    # --------------------------------------------------------
    # ID generator
    # --------------------------------------------------------

    id_generator = KBIDGenerator()

    # --------------------------------------------------------
    # Generate GENERAL KBs
    # --------------------------------------------------------

    general_records = (
        generate_general_kbs(
            df,
            id_generator
        )
    )

    # --------------------------------------------------------
    # Generate CONTEXT KBs
    # --------------------------------------------------------

    context_records = (
        generate_context_kbs(
            df,
            id_generator
        )
    )

    # --------------------------------------------------------
    # Combine
    # --------------------------------------------------------

    all_records = (
        general_records
        +
        context_records
    )

    print()
    print("=" * 70)
    print("COMBINING KBs")
    print("=" * 70)

    print()
    print(
        f"GENERAL KBs : "
        f"{len(general_records):,}"
    )

    print(
        f"CONTEXT KBs : "
        f"{len(context_records):,}"
    )

    print(
        f"TOTAL       : "
        f"{len(all_records):,}"
    )

    # --------------------------------------------------------
    # Deduplicate
    # --------------------------------------------------------

    all_records = (
        remove_duplicate_kbs(
            all_records
        )
    )

    # --------------------------------------------------------
    # Reassign IDs
    # --------------------------------------------------------

    all_records = (
        reassign_kb_ids(
            all_records
        )
    )

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

    output_df = save_kbs(
        all_records
    )

    # --------------------------------------------------------
    # Samples
    # --------------------------------------------------------

    show_samples(
        output_df
    )

    # --------------------------------------------------------
    # Final
    # --------------------------------------------------------

    print()
    print("=" * 70)
    print("KB GENERATION COMPLETED SUCCESSFULLY")
    print("=" * 70)

    print()
    print(
        f"Generated KBs : "
        f"{len(output_df):,}"
    )

    print(
        f"Saved to      : "
        f"{OUTPUT_FILE}"
    )

    print()
    print(
        "Next step:"
    )

    print(
        "Run embeddings.py to rebuild the FAISS "
        "embeddings using the new KB file."
    )

    print()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print()
        print(
            "KB generation cancelled."
        )

        sys.exit(1)

    except Exception as error:

        print()
        print("=" * 70)
        print("KB GENERATION FAILED")
        print("=" * 70)

        print()
        print(
            f"Error:\n{error}"
        )

        print()

        sys.exit(1)
