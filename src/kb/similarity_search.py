import os
import re
import sys
import numpy as np
import pandas as pd
import faiss

from pathlib import Path
from sentence_transformers import SentenceTransformer


# ============================================================
# CONFIGURATION
# ============================================================

TOP_K = 5

# Retrieve a larger candidate pool from FAISS.
CANDIDATE_K = 100

# Minimum semantic similarity.
MIN_SEMANTIC_SCORE = 0.20

# Final score weights.
SEMANTIC_WEIGHT = 0.70
METADATA_WEIGHT = 0.30


# ============================================================
# METADATA FIELDS
# ============================================================

METADATA_FIELDS = [
    "Category",
    "Sub_Category",
    "Issue_Type",
    "Region",
    "Account",
    "Project",
    "Department",
]


# ============================================================
# METADATA WEIGHTS
# ============================================================

METADATA_WEIGHTS = {
    "Category": 0.10,
    "Sub_Category": 0.15,
    "Issue_Type": 0.15,
    "Region": 0.10,
    "Account": 0.10,
    "Project": 0.20,
    "Department": 0.20,
}


# ============================================================
# PATH CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = (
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

KB_FILE_PATH = (
    PROJECT_ROOT
    / "data"
    / "kb"
    / "kb_articles.csv"
)


# ============================================================
# GLOBAL OBJECTS
# ============================================================

model = None
index = None
metadata = None


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(value):

    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except Exception:
        pass

    text = str(value).strip().lower()

    text = re.sub(
        r"[^a-z0-9]+",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ============================================================
# TOKENIZATION
# ============================================================

def tokenize(text):

    normalized = normalize_text(text)

    if not normalized:
        return set()

    return set(
        normalized.split()
    )


# ============================================================
# SCORE NORMALIZATION
# ============================================================

def normalize_score(score):

    try:
        score = float(score)
    except (
        TypeError,
        ValueError
    ):
        return 0.0

    if not np.isfinite(score):
        return 0.0

    return max(
        0.0,
        min(score, 1.0)
    )


# ============================================================
# LOAD SYSTEM
# ============================================================

def load_system():

    global model
    global index
    global metadata

    print("=" * 70)
    print(
        "IT HELPDESK KB - "
        "GENERAL + CONTEXT SIMILARITY SEARCH"
    )
    print("=" * 70)

    print(
        f"Project root : {PROJECT_ROOT}"
    )

    print(
        f"Model        : {MODEL_PATH}"
    )

    print(
        f"FAISS index  : {FAISS_INDEX_PATH}"
    )

    print(
        f"Metadata     : {METADATA_PATH}"
    )

    print(
        f"KB file      : {KB_FILE_PATH}"
    )

    # --------------------------------------------------------
    # CHECK FILES
    # --------------------------------------------------------

    print()
    print("Checking files...")

    if MODEL_PATH.exists():
        print(
            "Embedding model : FOUND"
        )
    else:
        raise FileNotFoundError(
            f"Embedding model not found:\n"
            f"{MODEL_PATH}"
        )

    if FAISS_INDEX_PATH.exists():
        print(
            "FAISS index     : FOUND"
        )
    else:
        raise FileNotFoundError(
            f"FAISS index not found:\n"
            f"{FAISS_INDEX_PATH}"
        )

    if METADATA_PATH.exists():
        print(
            "Metadata        : FOUND"
        )
    else:
        raise FileNotFoundError(
            f"Metadata file not found:\n"
            f"{METADATA_PATH}"
        )

    if KB_FILE_PATH.exists():
        print(
            "KB articles     : FOUND"
        )
    else:
        raise FileNotFoundError(
            f"KB articles file not found:\n"
            f"{KB_FILE_PATH}"
        )

    # --------------------------------------------------------
    # LOAD EMBEDDING MODEL
    # --------------------------------------------------------

    print()
    print(
        "Loading embedding model..."
    )

    model = SentenceTransformer(
        str(MODEL_PATH)
    )

    dimension = (
        model.get_embedding_dimension()
    )

    print(
        "Embedding model loaded."
    )

    print(
        f"Embedding dimension : "
        f"{dimension}"
    )

    # --------------------------------------------------------
    # LOAD FAISS
    # --------------------------------------------------------

    print()
    print(
        "Loading FAISS index..."
    )

    index = faiss.read_index(
        str(FAISS_INDEX_PATH)
    )

    print(
        f"FAISS vectors : "
        f"{index.ntotal}"
    )

    if index.ntotal == 0:
        raise ValueError(
            "FAISS index contains zero vectors."
        )

    if index.d != dimension:

        raise ValueError(
            f"FAISS dimension ({index.d}) "
            f"does not match embedding model "
            f"dimension ({dimension})."
        )

    # --------------------------------------------------------
    # LOAD METADATA
    # --------------------------------------------------------

    print()
    print(
        "Loading KB metadata..."
    )

    metadata = pd.read_csv(
        METADATA_PATH
    )

    print(
        f"KB articles : "
        f"{len(metadata)}"
    )

    # --------------------------------------------------------
    # VALIDATE COUNTS
    # --------------------------------------------------------

    if len(metadata) != index.ntotal:

        raise ValueError(
            "\nMismatch between FAISS "
            "and metadata!\n"
            f"FAISS vectors : {index.ntotal}\n"
            f"KB metadata   : {len(metadata)}\n"
        )

    # --------------------------------------------------------
    # REQUIRED COLUMNS
    # --------------------------------------------------------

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

    missing_columns = [
        column
        for column in required_columns
        if column not in metadata.columns
    ]

    if missing_columns:

        raise ValueError(
            "Required KB columns missing:\n"
            + "\n".join(
                f"  - {column}"
                for column in missing_columns
            )
        )

    # --------------------------------------------------------
    # NORMALIZE KB LEVEL
    # --------------------------------------------------------

    metadata["KB_Level"] = (
        metadata["KB_Level"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    invalid_levels = metadata[
        ~metadata["KB_Level"].isin(
            [
                "GENERAL",
                "CONTEXT",
            ]
        )
    ]

    if len(invalid_levels) > 0:

        raise ValueError(
            "Invalid KB_Level values found. "
            "Only GENERAL and CONTEXT are allowed."
        )

    # --------------------------------------------------------
    # KB DISTRIBUTION
    # --------------------------------------------------------

    print()
    print(
        "KB level distribution:"
    )

    level_counts = (
        metadata["KB_Level"]
        .value_counts()
    )

    print(
        f"  CONTEXT   : "
        f"{level_counts.get('CONTEXT', 0)}"
    )

    print(
        f"  GENERAL   : "
        f"{level_counts.get('GENERAL', 0)}"
    )

    print()
    print(
        "RAG retrieval engine initialized."
    )

    print("=" * 70)


# ============================================================
# FIND QUERY METADATA
# ============================================================

def find_query_metadata(query):

    query_normalized = normalize_text(
        query
    )

    query_tokens = tokenize(
        query
    )

    detected = {}

    if not query_normalized:
        return detected

    for field in METADATA_FIELDS:

        if field not in metadata.columns:
            continue

        values = (
            metadata[field]
            .dropna()
            .astype(str)
            .str.strip()
            .unique()
        )

        matches = []

        for value in values:

            value_normalized = (
                normalize_text(value)
            )

            if not value_normalized:
                continue

            value_tokens = tokenize(
                value
            )

            if not value_tokens:
                continue

            # ------------------------------------------------
            # Exact phrase
            # ------------------------------------------------

            if (
                value_normalized
                in query_normalized
            ):

                matches.append(value)

                continue

            # ------------------------------------------------
            # Multi-token metadata
            # ------------------------------------------------

            if len(value_tokens) >= 2:

                if value_tokens.issubset(
                    query_tokens
                ):

                    matches.append(value)

                    continue

            # ------------------------------------------------
            # Single-token metadata
            # ------------------------------------------------

            else:

                pattern = (
                    r"\b"
                    + re.escape(
                        value_normalized
                    )
                    + r"\b"
                )

                if re.search(
                    pattern,
                    query_normalized
                ):

                    matches.append(value)

        if matches:

            matches = list(
                dict.fromkeys(matches)
            )

            matches.sort(
                key=lambda x: len(
                    str(x)
                ),
                reverse=True
            )

            detected[field] = matches

    return detected


# ============================================================
# DETERMINE QUERY TYPE
# ============================================================

def determine_query_type(
    query_metadata
):
    """
    GENERIC:
        No business context specified.

    SPECIFIC:
        Region / Account / Project /
        Department specified.
    """

    context_fields = [
        "Region",
        "Account",
        "Project",
        "Department",
    ]

    for field in context_fields:

        if field in query_metadata:
            return "SPECIFIC"

    return "GENERIC"


# ============================================================
# CALCULATE METADATA SCORE
# ============================================================

def calculate_metadata_score(
    row,
    query_metadata
):

    if not query_metadata:
        return 0.0, []

    total_weight = 0.0
    matched_weight = 0.0

    matched_fields = []

    for field, query_values in (
        query_metadata.items()
    ):

        if field not in row.index:
            continue

        weight = METADATA_WEIGHTS.get(
            field,
            0.05
        )

        total_weight += weight

        candidate_value = row.get(
            field,
            ""
        )

        candidate_normalized = (
            normalize_text(
                candidate_value
            )
        )

        if not candidate_normalized:
            continue

        field_matched = False

        for query_value in query_values:

            query_value_normalized = (
                normalize_text(
                    query_value
                )
            )

            if not query_value_normalized:
                continue

            if (
                candidate_normalized
                == query_value_normalized
            ):

                field_matched = True
                break

            if (
                query_value_normalized
                in candidate_normalized
            ):

                field_matched = True
                break

        if field_matched:

            matched_weight += weight

            matched_fields.append(
                field
            )

    if total_weight > 0:

        score = (
            matched_weight
            / total_weight
        )

    else:

        score = 0.0

    score = normalize_score(
        score
    )

    return score, matched_fields


# ============================================================
# RERANK RESULTS
# ============================================================

def rerank_results(
    candidates,
    query_metadata
):

    reranked = []

    for candidate in candidates:

        row = candidate["row"]

        semantic_score = normalize_score(
            candidate["semantic_score"]
        )

        metadata_score, matched_fields = (
            calculate_metadata_score(
                row,
                query_metadata
            )
        )

        metadata_score = normalize_score(
            metadata_score
        )

        # ----------------------------------------------------
        # FINAL NORMALIZED SCORE
        # ----------------------------------------------------

        final_score = (
            (
                semantic_score
                * SEMANTIC_WEIGHT
            )
            +
            (
                metadata_score
                * METADATA_WEIGHT
            )
        )

        final_score = normalize_score(
            final_score
        )

        reranked.append(
            {
                "vector_id": candidate[
                    "vector_id"
                ],
                "row": row,
                "semantic_score": semantic_score,
                "metadata_score": metadata_score,
                "final_score": final_score,
                "matched_fields": matched_fields,
            }
        )

    reranked.sort(
        key=lambda x: x["final_score"],
        reverse=True
    )

    return reranked


# ============================================================
# SEPARATE GENERAL CANDIDATE POOL
# ============================================================

def build_general_candidate_pool(
    distances,
    indices
):
    """
    Build a GENERAL-only candidate pool.

    IMPORTANT:

    We do NOT depend on the top 50/100 FAISS
    results containing GENERAL KBs.

    Instead, we scan the FAISS result set and
    explicitly collect GENERAL KBs.

    Because the number of GENERAL KBs is small,
    we continue until all available GENERAL
    candidates have been collected.
    """

    candidates = []

    general_count = int(
        (
            metadata["KB_Level"]
            == "GENERAL"
        ).sum()
    )

    if general_count == 0:
        return candidates

    seen = set()

    # --------------------------------------------------------
    # First pass: FAISS candidates
    # --------------------------------------------------------

    for rank in range(
        len(indices[0])
    ):

        vector_id = int(
            indices[0][rank]
        )

        if vector_id < 0:
            continue

        if vector_id >= len(metadata):
            continue

        if vector_id in seen:
            continue

        seen.add(vector_id)

        row = metadata.iloc[
            vector_id
        ]

        kb_level = str(
            row.get(
                "KB_Level",
                ""
            )
        ).strip().upper()

        if kb_level != "GENERAL":
            continue

        semantic_score = normalize_score(
            distances[0][rank]
        )

        if (
            semantic_score
            < MIN_SEMANTIC_SCORE
        ):
            continue

        candidates.append(
            {
                "vector_id": vector_id,
                "row": row,
                "semantic_score": semantic_score,
            }
        )

    # --------------------------------------------------------
    # If FAISS top pool didn't contain enough GENERAL
    # KBs, perform a direct GENERAL scan.
    #
    # This is safe because GENERAL KB count is very small.
    # --------------------------------------------------------

    if len(candidates) < min(
        TOP_K,
        general_count
    ):

        general_indices = metadata.index[
            metadata["KB_Level"]
            == "GENERAL"
        ].tolist()

        if general_indices:

            general_vectors = (
                index.reconstruct_n(
                    0,
                    index.ntotal
                )
            )

            query_vectors = None

            # This function receives no query vector,
            # so direct reconstruction is handled below
            # through a separate helper.
            #
            # We only return current candidates here.
            #
            # The main search() function will complete
            # the GENERAL pool using direct vector search.
            pass

    return candidates


# ============================================================
# SEPARATE CONTEXT CANDIDATE POOL
# ============================================================

def build_context_candidate_pool(
    distances,
    indices
):
    """
    Build CONTEXT-only candidates from the FAISS
    candidate pool.
    """

    candidates = []

    seen = set()

    for rank in range(
        len(indices[0])
    ):

        vector_id = int(
            indices[0][rank]
        )

        if vector_id < 0:
            continue

        if vector_id >= len(metadata):
            continue

        if vector_id in seen:
            continue

        seen.add(vector_id)

        row = metadata.iloc[
            vector_id
        ]

        kb_level = str(
            row.get(
                "KB_Level",
                ""
            )
        ).strip().upper()

        if kb_level != "CONTEXT":
            continue

        semantic_score = normalize_score(
            distances[0][rank]
        )

        if (
            semantic_score
            < MIN_SEMANTIC_SCORE
        ):
            continue

        candidates.append(
            {
                "vector_id": vector_id,
                "row": row,
                "semantic_score": semantic_score,
            }
        )

    return candidates


# ============================================================
# DIRECT LEVEL SEARCH
# ============================================================

def direct_level_search(
    query_embedding,
    kb_level
):
    """
    Search ONLY vectors belonging to one KB level.

    This is the key fix.

    For GENERIC:

        Search GENERAL vectors only.

    For SPECIFIC:

        Search CONTEXT vectors only.

    This guarantees that a generic query can never
    fail simply because GENERAL KBs are rare in FAISS.
    """

    if kb_level not in [
        "GENERAL",
        "CONTEXT",
    ]:

        return []

    level_mask = (
        metadata["KB_Level"]
        == kb_level
    )

    level_indices = (
        metadata.index[
            level_mask
        ].tolist()
    )

    if not level_indices:
        return []

    # --------------------------------------------------------
    # Reconstruct vectors belonging to this level.
    # --------------------------------------------------------

    vectors = np.vstack(
        [
            index.reconstruct(
                int(vector_id)
            )
            for vector_id
            in level_indices
        ]
    ).astype(
        np.float32
    )

    # --------------------------------------------------------
    # Normalize vectors.
    # --------------------------------------------------------

    norms = np.linalg.norm(
        vectors,
        axis=1,
        keepdims=True
    )

    norms[norms == 0] = 1.0

    vectors = (
        vectors
        / norms
    )

    # --------------------------------------------------------
    # Normalize query.
    # --------------------------------------------------------

    query_vector = (
        query_embedding
        .astype(np.float32)
    )

    query_norm = np.linalg.norm(
        query_vector,
        axis=1,
        keepdims=True
    )

    query_norm[
        query_norm == 0
    ] = 1.0

    query_vector = (
        query_vector
        / query_norm
    )

    # --------------------------------------------------------
    # Calculate cosine similarity.
    # --------------------------------------------------------

    scores = np.dot(
        vectors,
        query_vector[0]
    )

    # --------------------------------------------------------
    # Sort highest first.
    # --------------------------------------------------------

    order = np.argsort(
        scores
    )[::-1]

    candidates = []

    for position in order:

        vector_id = int(
            level_indices[position]
        )

        semantic_score = normalize_score(
            scores[position]
        )

        if (
            semantic_score
            < MIN_SEMANTIC_SCORE
        ):
            continue

        row = metadata.iloc[
            vector_id
        ]

        candidates.append(
            {
                "vector_id": vector_id,
                "row": row,
                "semantic_score": semantic_score,
            }
        )

        if len(candidates) >= CANDIDATE_K:
            break

    return candidates


# ============================================================
# CONTEXT VALIDATION
# ============================================================

def has_all_required_context(
    result,
    query_metadata
):
    """
    For a SPECIFIC query, all explicitly mentioned
    context fields must match.

    Example:

        VPN issue in EMEA

    requires:

        Region = EMEA
    """

    context_fields = [
        "Region",
        "Account",
        "Project",
        "Department",
    ]

    row = result["row"]

    for field in context_fields:

        if field not in query_metadata:
            continue

        candidate_value = normalize_text(
            row.get(
                field,
                ""
            )
        )

        if not candidate_value:
            return False

        matched = False

        for query_value in (
            query_metadata[field]
        ):

            query_value_normalized = (
                normalize_text(
                    query_value
                )
            )

            if (
                candidate_value
                == query_value_normalized
            ):

                matched = True
                break

        if not matched:
            return False

    return True


# ============================================================
# SEARCH
# ============================================================

def search(
    query,
    top_k=TOP_K
):

    if (
        model is None
        or index is None
        or metadata is None
    ):

        load_system()

    query = str(
        query
    ).strip()

    if not query:

        return {
            "query": query,
            "query_metadata": {},
            "query_type": "GENERIC",
            "architecture": "GENERAL KB",
            "results": [],
        }

    # --------------------------------------------------------
    # Detect metadata.
    # --------------------------------------------------------

    query_metadata = (
        find_query_metadata(
            query
        )
    )

    # --------------------------------------------------------
    # Determine query type.
    # --------------------------------------------------------

    query_type = (
        determine_query_type(
            query_metadata
        )
    )

    # --------------------------------------------------------
    # Query embedding.
    # --------------------------------------------------------

    query_embedding = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    query_embedding = (
        query_embedding
        .astype(np.float32)
    )

    # --------------------------------------------------------
    # CHOOSE KB LEVEL FIRST
    # --------------------------------------------------------

    if query_type == "GENERIC":

        kb_level = "GENERAL"

        architecture = (
            "GENERAL KB"
        )

    else:

        kb_level = "CONTEXT"

        architecture = (
            "CONTEXT KB"
        )

    # --------------------------------------------------------
    # DIRECT LEVEL SEARCH
    # --------------------------------------------------------

    candidates = direct_level_search(
        query_embedding,
        kb_level
    )

    # --------------------------------------------------------
    # RERANK
    # --------------------------------------------------------

    reranked = rerank_results(
        candidates,
        query_metadata
    )

    # --------------------------------------------------------
    # SPECIFIC QUERY VALIDATION
    # --------------------------------------------------------

    if query_type == "SPECIFIC":

        valid_results = []

        for result in reranked:

            if has_all_required_context(
                result,
                query_metadata
            ):

                valid_results.append(
                    result
                )

        reranked = valid_results

    # --------------------------------------------------------
    # TOP K
    # --------------------------------------------------------

    results = reranked[:top_k]

    return {
        "query": query,
        "query_metadata": query_metadata,
        "query_type": query_type,
        "architecture": architecture,
        "results": results,
    }


# ============================================================
# DISPLAY RESULTS
# ============================================================

def display_results(
    search_response
):

    query = search_response[
        "query"
    ]

    query_metadata = search_response[
        "query_metadata"
    ]

    query_type = search_response[
        "query_type"
    ]

    architecture = search_response[
        "architecture"
    ]

    results = search_response[
        "results"
    ]

    print()
    print("=" * 70)
    print(
        "RETRIEVED KB ARTICLES"
    )
    print("=" * 70)

    print()
    print("Query:")
    print(query)

    print()
    print("Query Type:")
    print(
        f"  {query_type}"
    )

    print()
    print("Detected Query Metadata:")

    if query_metadata:

        for field, values in (
            query_metadata.items()
        ):

            print(
                f"  {field:<15}: "
                + ", ".join(
                    str(value)
                    for value in values
                )
            )

    else:

        print(
            "  None"
        )

    print()
    print(
        f"Retrieval Architecture : "
        f"{architecture}"
    )

    print()
    print("-" * 70)

    if not results:

        print()
        print(
            "No valid KB results found."
        )

        print()

        return

    for position, result in enumerate(
        results,
        start=1
    ):

        row = result["row"]

        print()
        print(
            f"#{position}"
        )

        print(
            f"KB ID             : "
            f"{row.get('KB_ID', 'N/A')}"
        )

        print(
            f"KB Level          : "
            f"{row.get('KB_Level', 'N/A')}"
        )

        print(
            f"Semantic Score    : "
            f"{result['semantic_score']:.4f}"
        )

        print(
            f"Metadata Score    : "
            f"{result['metadata_score']:.4f}"
        )

        print(
            f"Final Score       : "
            f"{result['final_score']:.4f}"
        )

        matched_fields = result[
            "matched_fields"
        ]

        if matched_fields:

            matched_text = (
                ", ".join(
                    matched_fields
                )
            )

        else:

            matched_text = "None"

        print(
            f"Matched Metadata  : "
            f"{matched_text}"
        )

        print(
            f"Title             : "
            f"{row.get('Title', 'N/A')}"
        )


# ============================================================
# GET BEST RESULT
# ============================================================

def get_best_result(
    search_response
):

    results = search_response[
        "results"
    ]

    if not results:
        return None

    return results[0]


# ============================================================
# INTERACTIVE SEARCH
# ============================================================

def interactive_search():

    load_system()

    print()
    print("=" * 70)
    print(
        "IT HELPDESK KB - "
        "INTERACTIVE GENERAL + CONTEXT SEARCH"
    )
    print("=" * 70)

    print()
    print("Example queries:")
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
        "  5. Application access for Finance users in Project X"
    )

    print()
    print(
        "Type 'exit' to stop."
    )

    print()
    print("-" * 70)

    while True:

        try:

            query = input(
                "Enter your question: "
            ).strip()

        except (
            KeyboardInterrupt,
            EOFError
        ):

            print()
            print(
                "Search ended."
            )

            break

        if query.lower() == "exit":

            print()
            print(
                "Search ended."
            )

            break

        if not query:

            print(
                "Please enter a question."
            )

            continue

        print()
        print(
            "Searching historical KB..."
        )

        try:

            response = search(
                query,
                top_k=TOP_K
            )

            display_results(
                response
            )

        except Exception as error:

            print()
            print("=" * 70)
            print(
                "SEARCH FAILED"
            )
            print("=" * 70)

            print(
                f"Error: {error}"
            )

            print()


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    try:

        interactive_search()

    except Exception as error:

        print()
        print("=" * 70)
        print(
            "SIMILARITY SEARCH FAILED"
        )
        print("=" * 70)

        print(
            f"Error: {error}"
        )

        sys.exit(1)
