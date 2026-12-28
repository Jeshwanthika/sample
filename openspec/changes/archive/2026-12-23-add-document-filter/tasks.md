## 1. Implementation
- [x] 1.1 Add optional filtering to `VectorStore.search` (pre-filter before top-k)
- [x] 1.2 Add a `source: str | None = None` parameter to `Retriever.retrieve`
- [x] 1.3 Raise `ValueError` listing the available sources when nothing matches
- [x] 1.4 Pass `source` through `StudyNotesRAG.retrieve` and `StudyNotesRAG.ask`
- [x] 1.5 Add `--source` to the `search` and `ask` CLI commands

## 2. Tests and try-it
- [x] 2.1 Add `tests/test_8_filter.py` with one test per scenario in the spec
- [x] 2.2 Run `pytest -q`: all tests pass
- [x] 2.3 Try it: `python cli.py search "layers" --source networks` vs without `--source`
- [x] 2.4 Run `openspec validate add-document-filter --strict`, then archive the change
