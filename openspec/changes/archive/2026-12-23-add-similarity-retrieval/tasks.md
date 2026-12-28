## 1. Retriever
- [x] 1.1 Create `Hit` dataclass (rank, score, chunk)
- [x] 1.2 Implement `Retriever.retrieve`: embed question → store.search(top_k) → filter by min_score → rank from 1
- [x] 1.3 Validate inputs (empty question, top_k < 1)
- [x] 1.4 Add `top_k` and `min_score` to `Settings`

## 2. CLI, tests and try-it
- [x] 2.1 Add `python cli.py search "<question>"` showing rank, score, location and text
- [x] 2.2 Add `tests/test_4_retrieval.py` covering every scenario in the spec
- [x] 2.3 Try it: `python cli.py search "Why do leaves look green?"`
