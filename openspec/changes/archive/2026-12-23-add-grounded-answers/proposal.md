## Why
Retrieved chunks are just raw text; the student wants an answer. The "AG" in RAG means pasting the chunks into a prompt and having an LLM answer from them alone, saying so when the notes don't cover the question instead of falling back on general knowledge.

## What Changes
- Build a prompt: a system message with the grounding rules, plus a user message containing numbered context passages (labelled with file and location) followed by the question.
- Call Groq (`llama-3.3-70b-versatile`, temperature 0.1), retrying on rate limits.
- If retrieval returns nothing, answer "I couldn't find this in your notes." without calling the LLM.
- Add an offline extractive fallback, used when no API key is set.
- Add the `python cli.py ask` command, with `--show-prompt` to print the exact prompt.

## Capabilities
### New Capabilities
- `answer-generation`: Produce answers grounded in retrieved chunks.

### Modified Capabilities
- None

## Impact
- New modules `notes_rag/generator.py` and `notes_rag/rag.py` (orchestrator).
- New env var `GROQ_API_KEY`. Dependency: `groq` (optional).
