"""Create a separate FAISS index for KB portal articles."""

from __future__ import annotations

import argparse
from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parents[3]
MODEL_NAME = "all-MiniLM-L6-v2"
MODEL_PATH = ROOT / "models" / "embedding_model" / MODEL_NAME
KB_FILE = ROOT / "data" / "kb" / "kb_portal" / "kb_portal_articles.csv"
OUTPUT_DIR = ROOT / "models" / "faiss_index" / "kb_portal"
INDEX_FILE = OUTPUT_DIR / "kb_portal_faiss.index"
EMBEDDINGS_FILE = OUTPUT_DIR / "kb_portal_embeddings.npy"
METADATA_FILE = OUTPUT_DIR / "kb_portal_metadata.csv"


def create_index(kb_file: Path = KB_FILE) -> tuple[int, int]:
    if not kb_file.exists():
        raise FileNotFoundError(f"Portal KB file not found: {kb_file}")
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Embedding model not found: {MODEL_PATH}")

    articles = pd.read_csv(kb_file, encoding="utf-8-sig", low_memory=False)
    required = {"KB_ID", "Embedding_Text"}
    missing = sorted(required - set(articles.columns))
    if missing:
        raise ValueError(f"Portal KB is missing columns: {', '.join(missing)}")
    if articles.empty:
        raise ValueError("Portal KB contains no articles.")

    model = SentenceTransformer(str(MODEL_PATH))
    texts = articles["Embedding_Text"].fillna("").astype(str).tolist()
    vectors = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True,
    ).astype("float32")

    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_FILE))
    np.save(EMBEDDINGS_FILE, vectors)
    articles.to_csv(METADATA_FILE, index=False, encoding="utf-8-sig")

    print(f"Portal articles : {len(articles):,}")
    print(f"Embedding size  : {vectors.shape[1]}")
    print(f"FAISS vectors   : {index.ntotal:,}")
    print(f"Index           : {INDEX_FILE}")
    print(f"Metadata        : {METADATA_FILE}")
    return len(articles), vectors.shape[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Embed portal KB articles")
    parser.add_argument("--kb", type=Path, default=KB_FILE)
    args = parser.parse_args()
    create_index(args.kb)


if __name__ == "__main__":
    main()
