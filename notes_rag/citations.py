"""CHANGE 6 - Source citations.        Spec: openspec/changes/add-source-citations
CHANGE 13 - Citation marker styles.  Spec: openspec/changes/normalize-citation-markers

RAG concept
-----------
Citations make RAG checkable. The LLM writes [1], [2]... referring to the numbered passages in
the prompt; we map each number back to the chunk's file and page/section.

LLMs sometimes cite a number that wasn't in the context (e.g. [7] when only 4 passages were
given). We never show those as sources - we report them as invalid so you can spot it.

Marker styles (change 13)
-------------------------
The prompt asks for [n], but models don't always obey. gpt-oss, for example, often writes
【1】 or 【2†L3-L5】, its training-time citation style. A parser that only knows [n] then finds no
citations at all, and the answer loses its sources. So before extracting, normalize_markers()
rewrites every recognised style to plain [n] (one number per bracket). Every client - CLI, API,
web page - then sees one style.

Code is skipped: `xs[1]` in inline code or data[7] in a ``` block is an index, not a citation.
Without this, the parser would report [9] in `ys[9]` as "the model cited a passage that
doesn't exist". An unclosed ` or ``` is treated as plain text, so citations keep working.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .retriever import Hit

# One number, or a group like "1, 3" / "1，3" (fullwidth comma).
_NUMS = r"(\d+(?:\s*[,，]\s*\d+)*)"

# Non-ASCII citation styles, one regex per bracket pair. All of them become [n][m]...
# To support another style later, add one line here.
FULLWIDTH_MARKERS = [
    re.compile(rf"【{_NUMS}(?:†[^】]*)?】"),  # CJK lenticular brackets, optional †suffix (gpt-oss)
    re.compile(rf"［{_NUMS}］"),             # fullwidth square brackets
    re.compile(rf"〔{_NUMS}〕"),             # CJK tortoise-shell brackets
]
# ASCII: one number only. A grouped [1, 2] is usually a list in prose or code, so it's left alone.
ASCII_MARKER = re.compile(r"\[(\d+)\]")

# Fenced blocks first (so their backticks aren't read as inline code), then inline code on one line.
_CODE = re.compile(r"```[\s\S]*?```|`[^`\n]+`")


def split_code(text: str) -> list[tuple[bool, str]]:
    """Splits text into (is_code, segment) pieces, in order. Joining the segments gives the text back."""
    pieces, pos = [], 0
    for m in _CODE.finditer(text):
        if m.start() > pos:
            pieces.append((False, text[pos:m.start()]))
        pieces.append((True, m.group(0)))
        pos = m.end()
    if pos < len(text):
        pieces.append((False, text[pos:]))
    return pieces


def _numbers(group: str) -> list[int]:
    return [int(n) for n in re.split(r"\s*[,，]\s*", group)]


def normalize_markers(text: str) -> str:
    """Rewrites 【1】, 【2†L4】, ［3］, 〔1〕 and 【1, 3】 to [1], [2], [3], [1] and [1][3], outside code."""
    def to_ascii(m: re.Match) -> str:
        return "".join(f"[{n}]" for n in _numbers(m.group(1)))

    out = []
    for is_code, seg in split_code(text):
        if not is_code:
            for pattern in FULLWIDTH_MARKERS:
                seg = pattern.sub(to_ascii, seg)
        out.append(seg)
    return "".join(out)


def _marker_refs(text: str) -> list[int]:
    """Every cited number outside code, in order of appearance, in any recognised style."""
    patterns = [ASCII_MARKER, *FULLWIDTH_MARKERS]
    refs = []
    for is_code, seg in split_code(text):
        if is_code:
            continue
        found = sorted((m.start(), m.group(1)) for p in patterns for m in p.finditer(seg))
        for _, group in found:
            refs.extend(_numbers(group))
    return refs


@dataclass
class Citation:
    ref: int
    source: str
    location: str
    snippet: str

    def __str__(self):
        return f"[{self.ref}] {self.source}, {self.location}"


def extract_citations(answer: str, hits: list[Hit]) -> tuple[list[Citation], list[int]]:
    """Returns (valid citations in order of first appearance, invalid reference numbers)."""
    by_rank = {h.rank: h for h in hits}
    seen, valid, invalid = set(), [], []
    for ref in _marker_refs(answer):
        if ref in seen:
            continue
        seen.add(ref)
        if ref in by_rank:
            c = by_rank[ref].chunk
            valid.append(Citation(ref, c.source, c.location, c.text[:160] + ("…" if len(c.text) > 160 else "")))
        else:
            invalid.append(ref)
    return valid, invalid
