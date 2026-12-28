## 1. Rewrite capability flag and setting

- [x] 1.1 Add `can_rewrite = True` to `GroqLLM` and `can_rewrite = False` to `ExtractiveLLM` in `notes_rag/generator.py`; verify `pytest -q tests/test_5_generation.py` still passes
- [x] 1.2 Add `history_turns` (`NOTES_HISTORY_TURNS`, default 3) to `Settings` in `notes_rag/config.py` with a "Change 9 - conversation" comment; verify `Settings().history_turns == 3`

## 2. Conversation module

- [x] 2.1 Create `notes_rag/conversation.py` with a module docstring in the same style as the others ("CHANGE 9 - Conversational follow-ups", the RAG concept, the offline fallback). Add a `Turn` dataclass (question, standalone, answer) and a `Conversation(rag, history_turns=None)` class with `turns`, `ask()` and `reset()`; verify it imports
- [x] 2.2 Store each turn as (typed question, standalone question, answer) in `Turn`; verify through the turn-contents tests in 2.6
- [x] 2.3 Implement `build_rewrite_prompt(history, question) -> (system, user)` as described in design decision 3: the last `history_turns` turns, each as its standalone question plus its answer cut to 300 chars with `[n]` removed (not-found answers kept), then the typed follow-up, ending with `Standalone question:`; verify with the prompt tests in 2.6
- [x] 2.4 Implement the offline fallback question: the typed questions of the last `history_turns` turns, joined with spaces, then the follow-up; verify with the offline tests in 2.6
- [x] 2.5 Implement `Conversation.ask`: no rewrite on the first turn; rewrite via `llm.complete` when `can_rewrite`; clean the output (first non-empty line, strip quotes); use the fallback when the LLM can't rewrite, the rewrite is empty, or the rewrite call raises; then call `rag.ask(standalone)` and record the turn. Export `Conversation` from `notes_rag/__init__.py`; verify `from notes_rag import Conversation` works and the tests in 2.6 pass
- [x] 2.6 Add `tests/test_9_conversation.py` with one test per scenario in `specs/conversation/spec.md`. Use a fake LLM with `can_rewrite = True` that records calls and can return a fixed rewrite, an empty one, or raise, plus the offline `ExtractiveLLM`. Cover:
  - first turn; LLM rewrite (2 calls, `Question:` line);
  - rewrite prompt contents; empty rewrite and failing rewrite fallbacks;
  - offline follow-up and offline question stays bounded;
  - `can_rewrite` paths (Groq class attribute, offline LLM, fake);
  - bounded history; turn contents (standalone question, 300-char cut with citations removed, RuBisCO reference, not-found turn kept);
  - no earlier answer in the answering prompt; reset; `ask` stateless.

  Verify `pytest -q tests/test_9_conversation.py` passes

## 3. CLI chat

- [x] 3.1 Change `chat` in `cli.py` to use one `Conversation`: print `(searched: …)` when the standalone question differs from the typed one, handle `/reset` (prints `New conversation.`), and update the module docstring usage lines; verify by hand: `python cli.py chat`, ask "Where does the oxygen released in photosynthesis come from?", then "and why?" (a `(searched: …)` line appears, and the answer isn't the not-found sentence), then `/reset`
- [x] 3.2 Update the `chat` row in `README.md` and the `add-chat-memory` idea in `GUIDE.md` to point to this change; verify the documented commands run as written

## 4. Integration check

- [x] 4.1 Run `pytest -q`: all tests pass, fully offline
- [x] 4.2 Run `openspec validate add-conversational-followups --strict`: it passes

## Workflow follow-up

- Archive the change once it has been reviewed and tried by hand.
