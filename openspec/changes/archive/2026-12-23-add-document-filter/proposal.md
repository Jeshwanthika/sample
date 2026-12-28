## Why
With notes for several subjects in one index, a biology question can retrieve a networking chunk that merely shares words. Letting the student restrict a question to one file (or files matching a name) makes retrieval more precise. It also introduces **metadata filtering**, a core feature of every real vector database.

> **EXERCISE**: this change is specified but NOT implemented. Build it yourself (by hand, or with `/opsx:apply` in your AI coding tool), then make the tests pass and archive it.

## What Changes
- `Retriever.retrieve` accepts an optional `source` filter (a case-insensitive substring of the file name).
- Only chunks from matching files are scored and ranked.
- If no indexed file matches the filter, raise a clear error listing the available files.
- The CLI's `search` and `ask` accept `--source <name>`.

## Capabilities
### New Capabilities
- None

### Modified Capabilities
- `retrieval`: adds filtering by source document.

## Impact
- `notes_rag/vector_store.py` (search with a mask), `notes_rag/retriever.py`, `notes_rag/rag.py`, `cli.py`.
- New tests in `tests/test_8_filter.py`.
