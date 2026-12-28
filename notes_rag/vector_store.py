"""CHANGE 3b - Vector store.        Spec: openspec/changes/add-embedding-index

RAG concept
-----------
A vector store keeps (vector, chunk) pairs and answers "which vectors are closest to this one?".
Here it's ~60 lines of numpy so you can see there's no magic:

    matrix  = N x D array, one normalised row per chunk
    scores  = matrix @ query_vector      # cosine similarity for every chunk at once
    top_k   = argsort(scores)[::-1][:k]

Production stores (Chroma, Qdrant, pgvector, FAISS) add approximate-nearest-neighbour indexes so
this stays fast with millions of rows, plus filtering and persistence, but the idea is identical.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .chunker import Chunk


class VectorStore:
    def __init__(self, model_name: str, dim: int):
        self.model_name = model_name
        self.dim = dim
        self.chunks: list[Chunk] = []
        self.matrix = np.zeros((0, dim), dtype=np.float32)
        self._ids: set[str] = set()

    def __len__(self):
        return len(self.chunks)

    def add(self, chunks: list[Chunk], vectors: np.ndarray) -> int:
        """Add chunks, skipping ones already stored (same id). Returns how many were new."""
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")
        keep = [i for i, c in enumerate(chunks) if c.id not in self._ids]
        for i in keep:
            self.chunks.append(chunks[i])
            self._ids.add(chunks[i].id)
        if keep:
            self.matrix = np.vstack([self.matrix, vectors[keep]])
        return len(keep)

    def remove_source(self, source: str) -> int:
        """Drop every chunk (and its vector row) that came from `source`. Returns how many were removed."""
        keep = [i for i, c in enumerate(self.chunks) if c.source != source]
        removed = len(self.chunks) - len(keep)
        if removed:
            self.chunks = [self.chunks[i] for i in keep]
            self.matrix = self.matrix[keep] if keep else np.zeros((0, self.dim), dtype=np.float32)
            self._ids = {c.id for c in self.chunks}
        return removed

    def search(self, query_vector: np.ndarray, k: int, allowed: set[int] | None = None) -> list[tuple[Chunk, float]]:
        """Top-k chunks by cosine similarity. `allowed` (row indexes) is a metadata pre-filter:
        excluded rows get -inf so they can never make the top-k, and we still return up to k
        matching chunks (post-filtering the top-k could return fewer, or none)."""
        if not self.chunks:
            return []
        scores = self.matrix @ query_vector  # cosine similarity (all vectors are normalised)
        if allowed is not None:
            mask = np.zeros(len(self.chunks), dtype=bool)
            mask[list(allowed)] = True
            scores = np.where(mask, scores, -np.inf)
            k = min(k, int(mask.sum()))
        best = np.argsort(-scores)[:k]
        return [(self.chunks[i], float(scores[i])) for i in best]

    # ----- persistence: vectors in .npy, chunk metadata in .jsonl, settings in meta.json
    def save(self, directory: str | Path):
        d = Path(directory)
        d.mkdir(parents=True, exist_ok=True)
        np.save(d / "vectors.npy", self.matrix)
        with open(d / "chunks.jsonl", "w", encoding="utf-8") as f:
            for c in self.chunks:
                f.write(json.dumps(c.to_dict()) + "\n")
        (d / "meta.json").write_text(json.dumps({"model": self.model_name, "dim": self.dim, "count": len(self)}))

    @classmethod
    def load(cls, directory: str | Path, expected_model: str) -> "VectorStore":
        d = Path(directory)
        meta = json.loads((d / "meta.json").read_text())
        if meta["model"] != expected_model:
            # Vectors from different models live in different "spaces" - comparing them is meaningless.
            raise ValueError(
                f"Index was built with '{meta['model']}' but the current model is '{expected_model}'. "
                f"Delete '{d}' and run ingest again."
            )
        store = cls(meta["model"], meta["dim"])
        with open(d / "chunks.jsonl", encoding="utf-8") as f:
            store.chunks = [Chunk(**json.loads(line)) for line in f if line.strip()]
        store._ids = {c.id for c in store.chunks}
        store.matrix = np.load(d / "vectors.npy")
        return store

    @staticmethod
    def exists(directory: str | Path) -> bool:
        return (Path(directory) / "meta.json").exists()
