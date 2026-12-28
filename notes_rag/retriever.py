"""CHANGE 4 - Similarity retrieval.        Spec: openspec/changes/add-similarity-retrieval

RAG concept
-----------
At question time: embed the question with the SAME model used for the chunks, then take the
top-k most similar chunks. Two knobs matter:
  * top_k     - more chunks = more chance the answer is included, but more noise and tokens.
  * min_score - a floor on similarity. Without it, a question your notes don't cover still
               returns the "least bad" chunks, and the LLM may build an answer from them.
"""
from __future__ import annotations

from dataclasses import dataclass

from .chunker import Chunk


@dataclass
class Hit:
    rank: int  # 1 = best match
    score: float  # cosine similarity, roughly -1..1 (higher = more similar)
    chunk: Chunk


class Retriever:
    def __init__(self, embedder, store, top_k: int = 4, min_score: float = 0.25):
        if top_k < 1:
            raise ValueError("top_k must be >= 1")
        self.embedder, self.store = embedder, store
        self.top_k, self.min_score = top_k, min_score

    def retrieve(self, question: str, source: str | None = None) -> list[Hit]:
        """`source`: optional case-insensitive substring of the file name, e.g. "networks"."""
        question = question.strip()
        if not question:
            raise ValueError("question must not be empty")
        allowed = self._rows_for_source(source) if source is not None else None
        query_vector = self.embedder.embed([question])[0]
        results = self.store.search(query_vector, self.top_k, allowed)
        hits = [(c, s) for c, s in results if s >= self.min_score]
        return [Hit(rank=i + 1, score=round(s, 4), chunk=c) for i, (c, s) in enumerate(hits)]

    def _rows_for_source(self, source: str) -> set[int]:
        """Metadata filter: row indexes of chunks whose file name contains `source`."""
        needle = source.lower()
        rows = {i for i, c in enumerate(self.store.chunks) if needle in c.source.lower()}
        if not rows:
            available = sorted({c.source for c in self.store.chunks})
            raise ValueError(f"No indexed file matches '{source}'. Available files: {', '.join(available) or '(none)'}")
        return rows
