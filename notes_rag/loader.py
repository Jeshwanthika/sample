"""CHANGE 1 - Document loading.        Spec: openspec/changes/add-document-loading

RAG concept
-----------
An LLM can only use text it is given. Step one is turning your files into clean text,
while remembering *where* each piece came from (file + page or section). That location
travels with the text through every later step, so the final answer can cite it.

Output: a list of `Page` records, the unit everything downstream works with.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SUPPORTED = {".pdf", ".md", ".txt"}


@dataclass
class Page:
    source: str  # file name, e.g. "photosynthesis.pdf"
    text: str  # cleaned text of this page/section
    page: int | None = None  # PDF page number (1-based)
    heading: str | None = None  # Markdown section heading

    @property
    def location(self) -> str:
        """Human-readable location used in citations."""
        if self.page is not None:
            return f"p. {self.page}"
        return f"§ {self.heading}" if self.heading else "whole file"


def clean_text(text: str) -> str:
    """PDF text is messy: words split across lines, random spacing. Normalise it."""
    text = text.replace("\r", "")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # "photo-\nsynthesis" -> "photosynthesis"
    text = re.sub(r"[ \t]+", " ", text)  # collapse runs of spaces
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)  # single newlines inside a paragraph -> space
    text = re.sub(r"\n{3,}", "\n\n", text)  # keep paragraph breaks, at most one blank line
    return text.strip()


def load_pdf(path: Path) -> list[Page]:
    from pypdf import PdfReader

    pages = []
    for number, pdf_page in enumerate(PdfReader(str(path)).pages, start=1):
        text = clean_text(pdf_page.extract_text() or "")
        if text:  # skip blank / image-only pages (scanned PDFs would need OCR)
            pages.append(Page(source=path.name, text=text, page=number))
    return pages


def load_markdown(path: Path) -> list[Page]:
    """Split Markdown at headings so each section can be cited by name."""
    raw = path.read_text(encoding="utf-8", errors="ignore")
    sections, heading, buf = [], None, []
    for line in raw.splitlines():
        match = re.match(r"^#{1,6}\s+(.*)", line)
        if match:
            if "".join(buf).strip():
                sections.append((heading, "\n".join(buf)))
            heading, buf = match.group(1).strip(), []
        else:
            buf.append(line)
    if "".join(buf).strip():
        sections.append((heading, "\n".join(buf)))
    return [Page(source=path.name, text=clean_text(t), heading=h) for h, t in sections if clean_text(t)]


def load_path(path: str | Path) -> list[Page]:
    """Load one file or every supported file in a folder (recursively)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.suffix.lower() in SUPPORTED)
    pages: list[Page] = []
    for f in files:
        suffix = f.suffix.lower()
        if suffix == ".pdf":
            pages += load_pdf(f)
        elif suffix in (".md", ".txt"):
            pages += load_markdown(f)  # .txt has no headings -> one "whole file" section
        else:
            raise ValueError(f"Unsupported file type: {f.name}")
    return pages
