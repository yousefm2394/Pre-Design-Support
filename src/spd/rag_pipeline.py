"""Small local RAG index for the literature extraction corpus.

The pipeline intentionally separates retrieval from answer generation. It chunks
Markdown with provenance metadata, embeds chunks with a small Hugging Face model,
and stores vectors in a persistent ChromaDB collection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Iterator

DEFAULT_MODEL = "all-MiniLM-L6-v2 (Chroma ONNX embedding function)"
DEFAULT_COLLECTION = "egypt-conference-literature"
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_OVERLAP = 200
DEFAULT_SOURCE = Path("docs/literature_extracted_data.md")
DEFAULT_DB = Path(".rag_data/chroma")


def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[str]:
    """Split text into deterministic character chunks with overlap."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")
    text = text.strip()
    if not text:
        return []
    step = chunk_size - overlap
    return [text[start : start + chunk_size] for start in range(0, len(text), step)]


def source_chunks(source: Path, chunk_size: int, overlap: int) -> Iterator[tuple[str, dict, str]]:
    text = source.read_text(encoding="utf-8")
    chunks = chunk_text(text, chunk_size, overlap)
    source_id = source.name
    for index, chunk in enumerate(chunks):
        digest = hashlib.sha256(f"{source_id}:{index}:{chunk}".encode()).hexdigest()[:16]
        yield digest, {
            "source": source_id,
            "source_path": str(source),
            "chunk_index": index,
            "chunk_size": len(chunk),
            "content_sha256_16": digest,
        }, chunk


def build_index(source: Path = DEFAULT_SOURCE, db_path: Path = DEFAULT_DB, collection_name: str = DEFAULT_COLLECTION, model_name: str = DEFAULT_MODEL, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_OVERLAP, reset: bool = False) -> dict:
    """Embed source chunks and persist them in ChromaDB."""
    import chromadb
    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
    if not source.exists():
        raise FileNotFoundError(f"Source file not found: {source}")
    db_path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(db_path))
    if reset:
        try:
            client.delete_collection(collection_name)
        except Exception:
            pass
    embedding_function = DefaultEmbeddingFunction()
    collection = client.get_or_create_collection(name=collection_name, embedding_function=embedding_function, metadata={"hnsw:space": "cosine", "embedding_model": model_name})
    records = list(source_chunks(source, chunk_size, overlap))
    if records:
        collection.upsert(ids=[r[0] for r in records], metadatas=[r[1] for r in records], documents=[r[2] for r in records])
    manifest = {"collection": collection_name, "database_path": str(db_path), "source": str(source), "model": model_name, "chunk_size": chunk_size, "overlap": overlap, "chunks_written": len(records), "collection_count": collection.count()}
    (db_path / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def retrieve(query: str, db_path: Path = DEFAULT_DB, collection_name: str = DEFAULT_COLLECTION, model_name: str = DEFAULT_MODEL, k: int = 4) -> list[dict]:
    """Retrieve the top-k chunks for a query."""
    import chromadb
    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
    client = chromadb.PersistentClient(path=str(db_path))
    collection = client.get_collection(name=collection_name, embedding_function=DefaultEmbeddingFunction())
    result = collection.query(query_texts=[query], n_results=k)
    return [{"id": item_id, "document": document, "metadata": metadata, "distance": distance} for item_id, document, metadata, distance in zip(result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0])]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build/query the local ChromaDB literature RAG index")
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    build.add_argument("--db", type=Path, default=DEFAULT_DB)
    build.add_argument("--model", default=os.getenv("RAG_EMBEDDING_MODEL", DEFAULT_MODEL))
    build.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    build.add_argument("--overlap", type=int, default=DEFAULT_OVERLAP)
    build.add_argument("--reset", action="store_true")
    query = sub.add_parser("query")
    query.add_argument("text")
    query.add_argument("--db", type=Path, default=DEFAULT_DB)
    query.add_argument("--model", default=os.getenv("RAG_EMBEDDING_MODEL", DEFAULT_MODEL))
    query.add_argument("-k", type=int, default=4)
    args = parser.parse_args()
    if args.command == "build":
        print(json.dumps(build_index(args.source, args.db, model_name=args.model, chunk_size=args.chunk_size, overlap=args.overlap, reset=args.reset), indent=2))
    else:
        print(json.dumps(retrieve(args.text, args.db, model_name=args.model, k=args.k), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
