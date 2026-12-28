## 1. Embeddings
- [x] 1.1 Implement `normalise` (L2, float32)
- [x] 1.2 Implement `SentenceTransformerEmbedder` (name, dim, embed)
- [x] 1.3 Implement `HashingEmbedder` offline fallback
- [x] 1.4 Implement `get_embedder`, falling back when sentence-transformers is missing

## 2. Vector store
- [x] 2.1 Implement `VectorStore.add` with duplicate-id skipping
- [x] 2.2 Implement `VectorStore.search` (dot product, top-k, highest first)
- [x] 2.3 Implement `save` / `load` (`vectors.npy`, `chunks.jsonl`, `meta.json`) with model check
- [x] 2.4 Wire `StudyNotesRAG.ingest`: load → chunk → embed → add → save

## 3. Tests and try-it
- [x] 3.1 Add `tests/test_3_index.py` covering every scenario in the spec
- [x] 3.2 Try it: `python cli.py ingest sample_notes/` twice (the second run adds 0 chunks)
