## 1. Evaluation
- [x] 1.1 Define `EvalCase` and `CaseResult`; implement `load_cases` (JSON)
- [x] 1.2 Implement `evaluate` (rank of first correct chunk, hit rate, MRR)
- [x] 1.3 Add optional answer generation with keyword recall
- [x] 1.4 Write `eval/questions.json` (9 questions across all three sample files)

## 2. CLI, tests and try-it
- [x] 2.1 Add `python cli.py eval [file] [--with-answers]` with a per-question table and a summary
- [x] 2.2 Add `tests/test_7_evaluation.py` covering every scenario in the spec
- [x] 2.3 Try it: run `eval`, change `NOTES_CHUNK_SIZE`, re-ingest into a new `NOTES_INDEX_DIR`, run `eval` again
