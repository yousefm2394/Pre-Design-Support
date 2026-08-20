# Local RAG pipeline

This repository includes a small, persistent literature RAG index.

Configuration:

- Source: `docs/literature_extracted_data.md`
- Chunk size: 1,000 characters
- Overlap: 200 characters
- Embedding model: Chroma's ONNX `all-MiniLM-L6-v2` embedding function (downloaded on first build)
- Vector database: ChromaDB with cosine distance
- Persistent database: `.rag_data/chroma/` (ignored by Git)
- Expected footprint: suitable for a 2-vCPU/4-GB RAM server; the embedding model is downloaded once and reused locally

Install the RAG dependency in a dedicated environment:

```bash
python3 -m venv .rag-venv
.rag-venv/bin/pip install 'chromadb>=0.5,<1'
```

Build the index and download the model:

```bash
PYTHONPATH=src .rag-venv/bin/python -m spd.rag_pipeline build --reset
```

Query the index:

```bash
PYTHONPATH=src .rag-venv/bin/python -m spd.rag_pipeline query "What concrete loads were used in the Brazilian case study?"
```

The build command writes a manifest containing the model, chunk settings, source path, and indexed count. Retrieval returns chunk text plus source metadata, so a future generator can cite the source. This is retrieval only; generation will be added after retrieval quality is checked.
