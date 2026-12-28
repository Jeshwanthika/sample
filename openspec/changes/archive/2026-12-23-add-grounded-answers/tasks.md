## 1. Prompt and LLM
- [x] 1.1 Write `SYSTEM_PROMPT` (use only context, cite with [n], exact not-found sentence, no outside facts)
- [x] 1.2 Implement `build_prompt(question, hits)` returning (system, user)
- [x] 1.3 Implement `GroqLLM` (groq SDK, openai SDK fallback, retry on 429)
- [x] 1.4 Implement `ExtractiveLLM` offline fallback and `get_llm`
- [x] 1.5 Implement `generate`, returning NOT_FOUND without an LLM call when there are no hits

## 2. Orchestrator and CLI
- [x] 2.1 Implement `StudyNotesRAG.ask` returning an `Answer` (text, hits, prompts, timings)
- [x] 2.2 Add `python cli.py ask` with `--show-prompt` and `--show-context`, plus `chat`

## 3. Tests and try-it
- [x] 3.1 Add `tests/test_5_generation.py` covering every scenario in the spec
- [x] 3.2 Try it: `python cli.py ask "Where does the oxygen in photosynthesis come from?" --show-prompt`
