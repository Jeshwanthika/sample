## 1. Code-aware markers in citations.py

- [x] 1.1 Add a helper in `notes_rag/citations.py` that splits text into code (fenced ```` ``` ```` blocks, `` `inline` `` spans) and non-code segments, treating an unclosed backtick or fence as plain text; update the module docstring to explain marker normalization and why code is skipped; verify with the code tests in 1.4
- [x] 1.2 Add `normalize_markers(text)` with the bracket table from design decision 2 (`【n】`, `【n†…】`, `［n］`, `〔n〕`, grouped `【1, 3】`/`【1，3】` → `[1][3]`), rewriting only non-code segments and leaving ASCII `[1, 2]` alone; verify with the normalization tests in 1.4
- [x] 1.3 Make `extract_citations` scan only non-code segments, and recognise the same marker forms, so the function is correct even on text that wasn't normalized; verify that `pytest -q tests/test_6_citations.py` still passes
- [x] 1.4 Add `tests/test_13_citation_markers.py` with one test per scenario in `specs/citations/spec.md`: valid citations, fullwidth markers, grouped fullwidth marker, fullwidth markers rewritten, ASCII answers unchanged, index in inline code, fenced code block. Also cover an unclosed backtick and `【1，3】` with a fullwidth comma. Verify `pytest -q tests/test_13_citation_markers.py` passes

## 2. Pipeline and prompt

- [x] 2.1 In `StudyNotesRAG.ask` (`notes_rag/rag.py`), normalize the generated text with `normalize_markers` before `extract_citations`, and return the normalized text in `Answer.text`; verify with the end-to-end tests in 2.3
- [x] 2.2 Add the ASCII-bracket instruction to the citation rule in `SYSTEM_PROMPT` (`notes_rag/generator.py`) as in design decision 4; verify `pytest -q tests/test_5_generation.py` still passes
- [x] 2.3 Add end-to-end tests to `tests/test_13_citation_markers.py`:
  - a fake LLM answering "Oxygen comes from water【1】 via photolysis【2†L4】【1, 3】." gives the normalized text and citations 1, 2 and 3 from `rag.ask` and from `POST /api/chat`;
  - the offline extractive answer is unchanged;
  - the system prompt contains the ASCII-bracket instruction.

  Verify they pass

## 3. Try it and integration

- [x] 3.1 Try it by hand: run `python cli.py ask "What are the key ideas in my biology photosynthesis notes?"` a few times (Groq key set); every answer shows `[n]` markers and a non-empty Sources list. In the web UI, the same question shows the sources list under the answer and clickable markers
- [x] 3.2 Run `pytest -q`: all tests pass, fully offline
- [x] 3.3 Run `openspec validate normalize-citation-markers --strict`: it passes

## Workflow follow-up

- Archive the change once it has been tried by hand.
