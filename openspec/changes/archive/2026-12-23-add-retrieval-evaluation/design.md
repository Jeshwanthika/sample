## Context
Retrieval is the bottleneck of basic RAG, and it's cheap to measure without an LLM. This change makes every future change (chunking tweaks, new models, the advanced techniques) measurable.

## Goals / Non-Goals
**Goals:** simple, explainable metrics; runs offline; per-question detail to debug misses.
**Non-Goals:** LLM-as-judge scoring, frameworks like RAGAS (good next steps once the basics are clear).

## Decisions
- **Match on source + location**, not exact chunk id: ids change whenever chunking changes, but "p. 2" doesn't, so the same eval set works across experiments.
- **Hit rate@k + MRR**: the two standard retrieval metrics, both easy to compute by hand.
- **Keyword recall is optional**: it needs LLM calls (cost, rate limits) and is a rough proxy for answer quality.
- **Show MISS per question**: the misses are where you learn the most.

## Risks / Trade-offs
- 9 questions is tiny. Add questions from your own notes; aim for 30 or more before trusting small differences.
- Keyword recall can be fooled (right words, wrong answer). Read the answers too.

## Learning notes
The core loop of RAG engineering: change one setting → `ingest` into a fresh index → `eval` → keep the change if the numbers improve. With the offline hashing embedder, the TCP handshake question is a MISS. Run the same eval with MiniLM and compare: the difference is the value of semantic embeddings, measured.
