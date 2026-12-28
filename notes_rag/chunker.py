"""CHANGE 2 - Text chunking.        Spec: openspec/changes/add-text-chunking

RAG concept
-----------
We can't embed or send a whole textbook per question, so we cut text into chunks.
  * Too big  -> one chunk mixes several topics; its embedding becomes a blurry average and
               the LLM gets lots of irrelevant text.
  * Too small -> a chunk loses context ("It releases oxygen." - what does?).
  * Overlap   -> the last N characters of a chunk repeat at the start of the next one, so a
               sentence that falls on a boundary is still complete in at least one chunk.

This is a sliding window over characters that snaps to sentence or word boundaries, and never
crosses a page/section (so every chunk has exactly one citation location).
"""
from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass

from .loader import Page


@dataclass
class Chunk:
    id: str
    text: str
    source: str
    page: int | None
    heading: str | None
    index: int  # position of this chunk within its page/section

    @property
    def location(self) -> str:
        if self.page is not None:
            return f"p. {self.page}"
        return f"§ {self.heading}" if self.heading else "whole file"

    @property
    def label(self) -> str:
        return f"{self.source}, {self.location}"

    def to_dict(self) -> dict:
        return asdict(self)


def _find_cut(text: str, start: int, end: int) -> int:
    """Prefer to end a chunk at a sentence end, else a space, searching the last 30% of the window."""
    if end >= len(text):
        return len(text)
    floor = start + int((end - start) * 0.7)
    for marker in (". ", "? ", "! ", "\n"):
        pos = text.rfind(marker, floor, end)
        if pos != -1:
            return pos + len(marker)
    pos = text.rfind(" ", floor, end)
    return pos + 1 if pos != -1 else end  # no space found -> hard cut


def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("need size > 0 and 0 <= overlap < size")
    chunks, start = [], 0
    while start < len(text):
        end = _find_cut(text, start, start + size)
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        # step back by `overlap`, then move forward to the next word start so we never begin mid-word
        next_start = max(end - overlap, start + 1)
        while 0 < next_start < len(text) and not text[next_start - 1].isspace():
            next_start += 1
        start = next_start
    return chunks


def chunk_pages(pages: list[Page], size: int = 500, overlap: int = 100) -> list[Chunk]:
    out = []
    for page in pages:
        for i, piece in enumerate(chunk_text(page.text, size, overlap)):
            key = f"{page.source}|{page.page}|{page.heading}|{i}|{piece}"
            out.append(
                Chunk(
                    id=hashlib.sha1(key.encode()).hexdigest()[:16],  # same text -> same id (re-ingest is idempotent)
                    text=piece,
                    source=page.source,
                    page=page.page,
                    heading=page.heading,
                    index=i,
                )
            )
    return out
