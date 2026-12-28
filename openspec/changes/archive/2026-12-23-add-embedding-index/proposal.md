## Why
To find relevant chunks by meaning rather than exact words, every chunk is turned into a vector with an embedding model. The vectors must be stored and searchable, and saved to disk so the notes don't need re-embedding on every run.

## What Changes
- Embed chunks with `sentence-transformers/all-MiniLM-L6-v2` (local, free, 384 dimensions).
- Fall back to a dependency-free hashing embedder (offline, used by tests).
- Add a hand-written numpy vector store: add, cosine search, save and load.
- Skip chunks already in the index (same id), so re-ingesting is safe.
- Record the embedding model in the index and refuse to load it with a different model.

## Capabilities
### New Capabilities
- `embedding-index`: Embed chunks and store, search and persist their vectors.

### Modified Capabilities
- None

## Impact
- New modules `notes_rag/embedder.py` and `notes_rag/vector_store.py`.
- New `index/` folder: `vectors.npy`, `chunks.jsonl`, `meta.json`.
- Dependencies: `numpy`, `sentence-transformers` (optional).
