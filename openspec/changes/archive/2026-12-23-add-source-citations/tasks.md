## 1. Citations
- [x] 1.1 Create `Citation` dataclass (ref, source, location, snippet, readable string)
- [x] 1.2 Implement `extract_citations(answer, hits)` returning (valid, invalid)
- [x] 1.3 Attach citations and invalid refs to `Answer` in `StudyNotesRAG.ask`
- [x] 1.4 Print "Sources:" and invalid-reference warnings in the CLI

## 2. Tests and try-it
- [x] 2.1 Add `tests/test_6_citations.py` covering every scenario in the spec
- [x] 2.2 Try it: `python cli.py ask "Which port does DNS use?" --show-context`
