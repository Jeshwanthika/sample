## Context
Chunks are what get embedded, retrieved and pasted into the prompt. Their size trades precision (small) against context (large).

## Goals / Non-Goals
**Goals:** predictable sizes, readable boundaries, exact locations, stable ids for idempotent re-ingestion.
**Non-Goals:** token-based sizing, semantic or parent-child chunking (advanced topics for later).

## Decisions
- **Characters, not tokens**: easy to reason about, no tokenizer dependency. 500 characters is roughly 100–125 tokens, comfortably inside the embedding model's 256-token limit. *Rejected:* token counting (more precise, but a distraction while learning).
- **Snap to sentence, then word**: search the last 30% of the window for ". ", "? ", "! " or a newline, otherwise a space. *Rejected:* hard cuts (split words damage embeddings).
- **Never cross page/section boundaries**: keeps citations exact. *Trade-off:* a short section becomes one small chunk.
- **Deterministic ids** (`sha1(source|page|heading|index|text)`): re-ingesting the same notes adds nothing.

## Risks / Trade-offs
- Overlap stores roughly 20% duplicate text, which costs extra storage and embedding time but improves recall.
- One fixed size doesn't suit every document; measure with the eval set (change 7) before tuning.

## Learning notes
Try `NOTES_CHUNK_SIZE=200` and `=1500`, re-ingest into a fresh index each time, and compare `python cli.py eval`. Watch how hit rate and the chunks shown by `search` change.
