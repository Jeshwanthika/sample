## Context
The prompt is the contract between retrieval and the LLM. Making it inspectable (`--show-prompt`) is the single most useful debugging tool in RAG.

## Goals / Non-Goals
**Goals:** answers based only on the notes; an explicit "not found" path; a fully offline mode.
**Non-Goals:** streaming, chat memory, automatic fact-checking of answers (advanced: grounding check).

## Decisions
- **Rules in the system message, data in the user message**: models follow system instructions more reliably, and it keeps the template readable.
- **Numbered passages with labels** (`[1] (file.pdf, p. 2)`): lets the model cite (change 6) and lets you see what it saw.
- **Skip the LLM when there are no hits**: the cheapest and most reliable hallucination guard. *Rejected:* always calling the LLM and trusting it to refuse.
- **Low temperature (0.1)**: factual Q&A should be consistent, not creative.
- **Groq**: fast and has a free tier. Its OpenAI-compatible API means the `openai` SDK works too.
- **Extractive offline fallback**: keeps the pipeline and tests runnable without a key. *Trade-off:* it quotes sentences rather than writing explanations.

## Risks / Trade-offs
- The model can still ignore the rules occasionally. Citations (change 6) make that visible.
- More context means more tokens and cost. `top_k` controls both.

## Learning notes
Run `python cli.py ask "<question>" --show-prompt`. Then ask something that's not in your notes (e.g. "Who won the 2022 World Cup?"): you should get the not-found reply. Try deleting the "Do not add facts…" rule and compare.
