## Why
This is the "R" in RAG. For each question, the system must pick the few chunks most likely to contain the answer. Too few and the answer is missed; too many and the LLM gets noise. Weak matches should be dropped instead of passed along.

## What Changes
- Embed the question with the same model used for the chunks.
- Return the `top_k` most similar chunks (default 4), ranked, each with a similarity score.
- Drop chunks scoring below `min_score` (default 0.25).
- Add the `python cli.py search` command to inspect retrieval without calling an LLM.

## Capabilities
### New Capabilities
- `retrieval`: Find the chunks most relevant to a question.

### Modified Capabilities
- None

## Impact
- New module `notes_rag/retriever.py`. New settings `NOTES_TOP_K` and `NOTES_MIN_SCORE`. New CLI command `search`.
