"""The whole pipeline in one place - read this file first to see how the pieces connect.

    INGEST (once per document)                ASK (every question)
    ---------------------------               --------------------
    files                                      question
      -> loader.load_path      (Page)            -> retriever.retrieve      (embed question, top-k, min_score)
      -> chunker.chunk_pages   (Chunk)           -> generator.generate      (prompt = rules + numbered chunks + question)
      -> embedder.embed        (vectors)         -> citations.extract       ([n] -> file + page)
      -> vector_store.add/save (index/)          -> Answer
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .chunker import chunk_pages
from .citations import Citation, extract_citations, normalize_markers
from .config import Settings
from .embedder import get_embedder
from .generator import generate, get_llm
from .loader import load_path
from .retriever import Hit, Retriever
from .vector_store import VectorStore


@dataclass
class Answer:
    question: str
    text: str
    citations: list[Citation]
    invalid_refs: list[int]
    hits: list[Hit]
    system_prompt: str = ""
    user_prompt: str = ""
    timings: dict = field(default_factory=dict)


class StudyNotesRAG:
    def __init__(self, settings: Settings | None = None, llm=None):
        self.s = settings or Settings()
        self.embedder = get_embedder(self.s.embed_model)
        if VectorStore.exists(self.s.index_dir):
            self.store = VectorStore.load(self.s.index_dir, self.embedder.name)
        else:
            self.store = VectorStore(self.embedder.name, self.embedder.dim)
        self.retriever = Retriever(self.embedder, self.store, self.s.top_k, self.s.min_score)
        self.llm = llm or get_llm(self.s.groq_model, self.s.temperature)

    # ------------------------------------------------------------------ INGEST
    def ingest(self, path: str) -> dict:
        t0 = time.time()
        pages = load_path(path)  # 1. load
        chunks = chunk_pages(pages, self.s.chunk_size, self.s.chunk_overlap)  # 2. chunk
        vectors = self.embedder.embed([c.text for c in chunks]) if chunks else None  # 3. embed
        added = self.store.add(chunks, vectors) if chunks else 0  # 3. store
        self.store.save(self.s.index_dir)
        return {
            "files": len({p.source for p in pages}),
            "pages_or_sections": len(pages),
            "chunks": len(chunks),
            "new_chunks": added,
            "total_chunks": len(self.store),
            "embedder": self.embedder.name,
            "seconds": round(time.time() - t0, 2),
        }

    def remove(self, source: str) -> int:
        """Forget one file: its chunks and vectors leave the index. Raises ValueError if it isn't indexed."""
        removed = self.store.remove_source(source)
        if not removed:
            raise ValueError(f"Not in the index: {source}")
        self.store.save(self.s.index_dir)
        return removed

    # --------------------------------------------------------------------- ASK
    def retrieve(self, question: str, source: str | None = None) -> list[Hit]:
        return self.retriever.retrieve(question, source)

    def ask(self, question: str, source: str | None = None) -> Answer:
        t0 = time.time()
        hits = self.retrieve(question, source)  # 4. retrieve (optionally only from matching files)
        t1 = time.time()
        text, system, user = generate(self.llm, question, hits)  # 5. generate
        t2 = time.time()
        text = normalize_markers(text)  # 6. cite: 【1】 etc. -> [1], so every client sees one style
        citations, invalid = extract_citations(text, hits)
        return Answer(
            question=question, text=text, citations=citations, invalid_refs=invalid, hits=hits,
            system_prompt=system, user_prompt=user,
            timings={"retrieve_s": round(t1 - t0, 3), "generate_s": round(t2 - t1, 3)},
        )
