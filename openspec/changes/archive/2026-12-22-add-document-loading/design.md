## Context
First step of the pipeline. Its output, `Page(source, text, page | heading)`, is the unit every later step builds on. The location must survive all the way to the answer.

## Goals / Non-Goals
**Goals:** exact page numbers for PDFs; meaningful section names for Markdown; text clean enough to embed.
**Non-Goals:** OCR for scanned PDFs, tables/images, Word or HTML files (possible later changes).

## Decisions
- **One record per PDF page** rather than per file: a citation like "p. 3" is only possible if the page is known now. *Rejected:* concatenating the whole PDF (loses page numbers).
- **Split Markdown at headings**: notes are naturally organised by topic, and "§ TCP vs UDP" is a better citation than "line 40". *Rejected:* one record per file (citations too vague).
- **`pypdf`** for extraction: pure Python, no system dependencies. *Rejected:* `pdfplumber` / `PyMuPDF` (better layout handling, but heavier; easy to swap later).

## Risks / Trade-offs
- PDF extraction can garble multi-column layouts or equations → the clean-up handles common cases only.
- Scanned PDFs return no text → those pages are skipped silently; an OCR change could address this.

## Learning notes
Garbage in, garbage out: every later step (chunking, embedding, retrieval) depends on this text being clean. Print a few pages (`python cli.py inspect`) whenever you add a new kind of document.
