import os
import sys
import numpy as np
import pandas as pd
import faiss

from pathlib import Path
from sentence_transformers import SentenceTransformer


# ============================================================
# CONFIGURATION
# ============================================================

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# ============================================================
# PROJECT PATHS
# ============================================================

# embeddings.py is located at:
#
# project/
# └── src/
#     └── kb/
#         └── embeddings.py
#
# Therefore:
#
# parents[0] = src/kb
# parents[1] = src
# parents[2] = project root

PROJECT_ROOT = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------
# CORRECT KB FILE LOCATION
# ------------------------------------------------------------

KB_FILE = (
    PROJECT_ROOT
    / "data"
    / "kb"
    / "kb_articles.csv"
)


# ------------------------------------------------------------
# EMBEDDING MODEL
# ------------------------------------------------------------

EMBEDDING_MODEL_PATH = (
    PROJECT_ROOT
    / "models"
    / "embedding_model"
    / EMBEDDING_MODEL_NAME
)


# ------------------------------------------------------------
# FAISS OUTPUT DIRECTORY
# ------------------------------------------------------------

FAISS_OUTPUT_DIR = (
    PROJECT_ROOT
    / "models"
    / "faiss_index"
)


FAISS_INDEX_FILE = (
    FAISS_OUTPUT_DIR
    / "kb_faiss.index"
)


EMBEDDINGS_FILE = (
    FAISS_OUTPUT_DIR
    / "kb_embeddings.npy"
)


METADATA_FILE = (
    FAISS_OUTPUT_DIR
    / "kb_metadata.csv"
)


# ============================================================
# DISPLAY CONFIGURATION
# ============================================================

print("=" * 70)
print("IT HELPDESK TICKET INTELLIGENCE - EMBEDDING GENERATION")
print("=" * 70)

print(f"Project root       : {PROJECT_ROOT}")
print(f"KB file            : {KB_FILE}")
print(f"Embedding model    : {EMBEDDING_MODEL_PATH}")
print(f"FAISS output       : {FAISS_OUTPUT_DIR}")

print("=" * 70)


# ============================================================
# CHECK REQUIRED FILES
# ============================================================

def check_files():

    print()
    print("Checking required files...")
    print()

    # --------------------------------------------------------
    # KB FILE
    # --------------------------------------------------------

    if KB_FILE.exists():

        print("KB file            : FOUND")

    else:

        print("KB file            : NOT FOUND")

        print()
        print("Expected location:")
        print(KB_FILE)

        print()
        print("Please make sure kb_generator.py was run successfully.")

        raise FileNotFoundError(
            f"\nKB file not found:\n{KB_FILE}"
        )

    # --------------------------------------------------------
    # EMBEDDING MODEL
    # --------------------------------------------------------

    if EMBEDDING_MODEL_PATH.exists():

        print("Embedding model    : FOUND")

    else:

        print("Embedding model    : NOT FOUND")

        raise FileNotFoundError(
            f"\nEmbedding model not found:\n"
            f"{EMBEDDING_MODEL_PATH}"
        )

    # --------------------------------------------------------
    # OUTPUT DIRECTORY
    # --------------------------------------------------------

    FAISS_OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("FAISS output       : READY")


# ============================================================
# LOAD KB
# ============================================================

def load_kb():

    print()
    print("=" * 70)
    print("LOADING KB ARTICLES")
    print("=" * 70)

    print()
    print(f"Reading:")
    print(KB_FILE)

    df = pd.read_csv(
        KB_FILE,
        encoding="utf-8"
    )

    print()
    print(f"KB articles loaded : {len(df)}")
    print(f"Columns            : {len(df.columns)}")

    if len(df) == 0:

        raise ValueError(
            "KB file contains zero articles."
        )

    print()
    print("KB columns:")

    for column in df.columns:

        print(f"  - {column}")

    return df


# ============================================================
# VALIDATE KB
# ============================================================

def validate_kb(df):

    print()
    print("=" * 70)
    print("VALIDATING KB")
    print("=" * 70)

    required_columns = [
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
    ]

    missing_columns = []

    for column in required_columns:

        if column not in df.columns:

            missing_columns.append(column)

    if missing_columns:

        print()
        print("Missing required columns:")

        for column in missing_columns:

            print(f"  - {column}")

        raise ValueError(
            "\nKB metadata is missing required columns."
        )

    print()
    print("Required columns    : VALID")

    # --------------------------------------------------------
    # KB LEVEL CHECK
    # --------------------------------------------------------

    levels = (
        df["KB_Level"]
        .fillna("")
        .astype(str)
        .str.upper()
        .value_counts()
    )

    print()
    print("KB Level distribution:")

    for level, count in levels.items():

        print(
            f"  {level:<10} : {count}"
        )

    print()
    print("KB validation       : PASSED")


# ============================================================
# TEXT CLEANING
# ============================================================

def clean_value(value):

    if pd.isna(value):

        return ""

    return str(value).strip()


# ============================================================
# BUILD EMBEDDING TEXT
# ============================================================

def build_embedding_text(row):
    """
    Build the searchable text used for embeddings.

    Important:
    GENERAL KBs contain reusable knowledge.

    CONTEXT KBs contain the reusable knowledge plus
    specific business context such as:

        Region
        Account
        Project
        Department

    KB_Level is included so the retrieval system can
    distinguish GENERAL and CONTEXT knowledge.
    """

    kb_level = clean_value(
        row.get("KB_Level", "")
    )

    title = clean_value(
        row.get("Title", "")
    )

    problem = clean_value(
        row.get("Problem", "")
    )

    symptoms = clean_value(
        row.get("Symptoms", "")
    )

    root_cause = clean_value(
        row.get("Root_Cause", "")
    )

    resolution = clean_value(
        row.get("Resolution", "")
    )

    resolution_type = clean_value(
        row.get("Resolution_Type", "")
    )

    category = clean_value(
        row.get("Category", "")
    )

    sub_category = clean_value(
        row.get("Sub_Category", "")
    )

    issue_type = clean_value(
        row.get("Issue_Type", "")
    )

    region = clean_value(
        row.get("Region", "")
    )

    account = clean_value(
        row.get("Account", "")
    )

    project = clean_value(
        row.get("Project", "")
    )

    department = clean_value(
        row.get("Department", "")
    )

    # --------------------------------------------------------
    # GENERAL KB
    # --------------------------------------------------------

    if kb_level.upper() == "GENERAL":

        text_parts = [
            f"KB Level: GENERAL",
            f"Title: {title}",
            f"Problem: {problem}",
            f"Symptoms: {symptoms}",
            f"Root Cause: {root_cause}",
            f"Resolution: {resolution}",
            f"Resolution Type: {resolution_type}",
            f"Category: {category}",
            f"Sub Category: {sub_category}",
            f"Issue Type: {issue_type}",
        ]

    # --------------------------------------------------------
    # CONTEXT KB
    # --------------------------------------------------------

    else:

        text_parts = [
            f"KB Level: CONTEXT",
            f"Title: {title}",
            f"Problem: {problem}",
            f"Symptoms: {symptoms}",
            f"Root Cause: {root_cause}",
            f"Resolution: {resolution}",
            f"Resolution Type: {resolution_type}",
            f"Category: {category}",
            f"Sub Category: {sub_category}",
            f"Issue Type: {issue_type}",
            f"Region: {region}",
            f"Account: {account}",
            f"Project: {project}",
            f"Department: {department}",
        ]

    return " | ".join(
        part
        for part in text_parts
        if part.split(":", 1)[-1].strip()
    )


# ============================================================
# BUILD ALL EMBEDDING TEXT
# ============================================================

def build_embedding_texts(df):

    print()
    print("=" * 70)
    print("BUILDING EMBEDDING TEXT")
    print("=" * 70)

    texts = []

    for _, row in df.iterrows():

        text = build_embedding_text(row)

        texts.append(text)

    print()
    print(f"Embedding texts     : {len(texts)}")

    if texts:

        print()
        print("Example embedding text:")
        print("-" * 70)
        print(texts[0])
        print("-" * 70)

    return texts


# ============================================================
# LOAD EMBEDDING MODEL
# ============================================================

def load_embedding_model():

    print()
    print("=" * 70)
    print("LOADING EMBEDDING MODEL")
    print("=" * 70)

    print()
    print(
        f"Model path:\n{EMBEDDING_MODEL_PATH}"
    )

    model = SentenceTransformer(
        str(EMBEDDING_MODEL_PATH)
    )

    dimension = model.get_embedding_dimension()

    print()
    print("Embedding model    : LOADED")
    print(f"Embedding dimension: {dimension}")

    return model


# ============================================================
# GENERATE EMBEDDINGS
# ============================================================

def generate_embeddings(model, texts):

    print()
    print("=" * 70)
    print("GENERATING EMBEDDINGS")
    print("=" * 70)

    print()
    print(
        f"Documents to embed : {len(texts)}"
    )

    print()
    print("Generating embeddings...")

    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    embeddings = embeddings.astype(
        np.float32
    )

    print()
    print("Embedding generation completed.")

    print(
        f"Embedding shape    : {embeddings.shape}"
    )

    return embeddings


# ============================================================
# BUILD FAISS INDEX
# ============================================================

def build_faiss_index(embeddings):

    print()
    print("=" * 70)
    print("BUILDING FAISS INDEX")
    print("=" * 70)

    if embeddings.ndim != 2:

        raise ValueError(
            "Embeddings must be a 2-dimensional array."
        )

    number_of_vectors = embeddings.shape[0]
    dimension = embeddings.shape[1]

    print()
    print(
        f"Vectors            : {number_of_vectors}"
    )

    print(
        f"Dimension          : {dimension}"
    )

    # --------------------------------------------------------
    # Inner Product
    #
    # Because embeddings are normalized,
    # inner product = cosine similarity.
    # --------------------------------------------------------

    index = faiss.IndexFlatIP(
        dimension
    )

    index.add(
        embeddings
    )

    print()
    print(
        f"FAISS vectors      : {index.ntotal}"
    )

    if index.ntotal != number_of_vectors:

        raise ValueError(
            "FAISS vector count does not match embeddings."
        )

    return index


# ============================================================
# SAVE FILES
# ============================================================

def save_outputs(df, embeddings, index):

    print()
    print("=" * 70)
    print("SAVING EMBEDDINGS AND FAISS INDEX")
    print("=" * 70)

    # --------------------------------------------------------
    # Save embeddings
    # --------------------------------------------------------

    np.save(
        EMBEDDINGS_FILE,
        embeddings
    )

    print()
    print(
        f"Embeddings saved   : {EMBEDDINGS_FILE}"
    )

    # --------------------------------------------------------
    # Save FAISS index
    # --------------------------------------------------------

    faiss.write_index(
        index,
        str(FAISS_INDEX_FILE)
    )

    print(
        f"FAISS index saved  : {FAISS_INDEX_FILE}"
    )

    # --------------------------------------------------------
    # Save metadata
    #
    # VERY IMPORTANT:
    #
    # The row order must remain exactly the same as the
    # embedding/FAISS vector order.
    # --------------------------------------------------------

    df.to_csv(
        METADATA_FILE,
        index=False,
        encoding="utf-8"
    )

    print(
        f"Metadata saved     : {METADATA_FILE}"
    )


# ============================================================
# VERIFY OUTPUTS
# ============================================================

def verify_outputs(df, embeddings, index):

    print()
    print("=" * 70)
    print("VERIFYING OUTPUTS")
    print("=" * 70)

    # --------------------------------------------------------
    # Check embedding count
    # --------------------------------------------------------

    if len(embeddings) != len(df):

        raise ValueError(
            "Embedding count does not match KB article count."
        )

    # --------------------------------------------------------
    # Check FAISS count
    # --------------------------------------------------------

    if index.ntotal != len(df):

        raise ValueError(
            "FAISS vector count does not match KB article count."
        )

    # --------------------------------------------------------
    # Check metadata
    # --------------------------------------------------------

    saved_metadata = pd.read_csv(
        METADATA_FILE
    )

    if len(saved_metadata) != index.ntotal:

        raise ValueError(
            "Saved metadata count does not match FAISS index."
        )

    # --------------------------------------------------------
    # Check KB IDs
    # --------------------------------------------------------

    original_ids = (
        df["KB_ID"]
        .astype(str)
        .tolist()
    )

    saved_ids = (
        saved_metadata["KB_ID"]
        .astype(str)
        .tolist()
    )

    if original_ids != saved_ids:

        raise ValueError(
            "KB_ID ordering mismatch between KB and metadata."
        )

    print()
    print("Embedding count     : OK")
    print("FAISS vector count  : OK")
    print("Metadata count      : OK")
    print("KB_ID ordering      : OK")

    print()
    print("Output verification  : PASSED")


# ============================================================
# MAIN
# ============================================================

def main():

    try:

        # ----------------------------------------------------
        # Step 1
        # ----------------------------------------------------

        check_files()

        # ----------------------------------------------------
        # Step 2
        # ----------------------------------------------------

        df = load_kb()

        # ----------------------------------------------------
        # Step 3
        # ----------------------------------------------------

        validate_kb(df)

        # ----------------------------------------------------
        # Step 4
        # ----------------------------------------------------

        texts = build_embedding_texts(
            df
        )

        # ----------------------------------------------------
        # Step 5
        # ----------------------------------------------------

        model = load_embedding_model()

        # ----------------------------------------------------
        # Step 6
        # ----------------------------------------------------

        embeddings = generate_embeddings(
            model,
            texts
        )

        # ----------------------------------------------------
        # Step 7
        # ----------------------------------------------------

        index = build_faiss_index(
            embeddings
        )

        # ----------------------------------------------------
        # Step 8
        # ----------------------------------------------------

        save_outputs(
            df,
            embeddings,
            index
        )

        # ----------------------------------------------------
        # Step 9
        # ----------------------------------------------------

        verify_outputs(
            df,
            embeddings,
            index
        )

        # ----------------------------------------------------
        # FINAL
        # ----------------------------------------------------

        print()
        print("=" * 70)
        print("EMBEDDING GENERATION COMPLETED SUCCESSFULLY")
        print("=" * 70)

        print()
        print(
            f"KB articles         : {len(df)}"
        )

        print(
            f"FAISS vectors       : {index.ntotal}"
        )

        print(
            f"Embedding dimension : {embeddings.shape[1]}"
        )

        print()
        print("Generated files:")

        print(
            f"  1. {EMBEDDINGS_FILE}"
        )

        print(
            f"  2. {FAISS_INDEX_FILE}"
        )

        print(
            f"  3. {METADATA_FILE}"
        )

        print()
        print("Next step:")
        print(
            "Run similarity_search.py / kb_search.py"
        )

        print()

    except Exception as error:

        print()
        print("=" * 70)
        print("EMBEDDING GENERATION FAILED")
        print("=" * 70)

        print()
        print("Error:")
        print(error)

        print()

        sys.exit(1)


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    main()
