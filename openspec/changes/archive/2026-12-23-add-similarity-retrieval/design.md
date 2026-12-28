## Context
Retrieval quality caps answer quality: if the right chunk isn't retrieved, no LLM can answer correctly. A retrieval-only command makes this step visible.

## Goals / Non-Goals
**Goals:** ranked, scored results; a relevance floor; easy inspection.
**Non-Goals:** keyword/hybrid search, reranking, query rewriting (advanced RAG; see the earlier advanced app).

## Decisions
- **top_k = 4**: about 500 tokens of context, enough for most study questions. Tune it with the eval set.
- **min_score = 0.25** for MiniLM: below that, matches are usually unrelated. *Trade-off:* too high and real answers get dropped. Check scores with `search`.
- **Rank numbers start at 1** and are reused as the citation numbers in the prompt (change 5/6), so "[2]" always means "the 2nd retrieved chunk".

## Risks / Trade-offs
- Similarity scores aren't comparable across models; the hashing fallback produces different ranges, so tests use `min_score=0`.
- Vector search alone misses exact terms such as error codes and rare names. Hybrid search (advanced RAG) fixes this.

## Learning notes
Run `python cli.py search "<question>"` for questions you know the answer to. Is the right chunk ranked first? What score does an unrelated question get? That gap tells you where to set `min_score`.
