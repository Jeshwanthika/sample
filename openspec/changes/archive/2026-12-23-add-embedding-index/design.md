## Context
Embeddings make retrieval semantic: "How do plants make food?" can match "Photosynthesis converts light energy into glucose" even with no shared words.

## Goals / Non-Goals
**Goals:** a vector store you can read in two minutes; correct cosine similarity; reliable persistence; safety against mixing models.
**Non-Goals:** approximate nearest-neighbour search, millions of chunks, metadata filtering (see the exercise change).

## Decisions
- **all-MiniLM-L6-v2**: small (~90 MB), fast on CPU, good quality for English notes. *Rejected:* API embeddings (Groq has none, and local is free and private).
- **L2-normalise every vector**: cosine similarity then becomes a plain dot product, so search is one matrix multiply.
- **Brute-force numpy search** instead of FAISS, Chroma or Qdrant: you see exactly how vector search works, and it's instant for a few thousand chunks. *Rejected:* a vector DB (the whole point is to learn what it does for you).
- **Storage format**: `.npy` for the matrix and JSON Lines for chunk metadata. Both are human-inspectable.
- **Model name stored in `meta.json`**: vectors from different models aren't comparable, so a mismatch raises an error with instructions.

## Risks / Trade-offs
- Brute force is O(N) per query. Fine below roughly 100k chunks; beyond that, swap in FAISS or a vector DB behind the same `add`/`search` interface.
- The hashing fallback matches words, not meaning, so expect lower eval scores offline.

## Learning notes
Open `index/chunks.jsonl` in an editor, and run `python -c "import numpy as np; m=np.load('index/vectors.npy'); print(m.shape, (m[0]**2).sum())"`: you'll see N×384 and a squared length of 1.0.
