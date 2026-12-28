## Why
In `chat`, every question is searched on its own. A follow-up like "and why?" is embedded as two words with no topic, every chunk scores below `min_score`, and the student gets "I couldn't find this in your notes." Chat stops being useful after the first question.

This change introduces **conversational query rewriting** (also called *question condensation*). Before retrieval, the follow-up is rewritten into a question that makes sense on its own, using the recent conversation, for example "and why?" becomes "Why does photosynthesis release oxygen?". Retrieval only ever sees one string, so a RAG system needs this step to bring the context of earlier turns into that string. The rest of the pipeline stays unchanged: it just receives a better question.

## What Changes
- New `Conversation` object, kept by `chat`, that remembers the last few turns (question, rewritten question, answer).
- Before each turn after the first, the conversation rewrites the follow-up into a standalone question with one extra LLM call, then runs the normal `ask` on it.
- Each LLM declares whether it can rewrite (`can_rewrite`): Groq can; the offline extractive LLM can't.
- **Offline fallback**: when the LLM cannot rewrite, the standalone question is the typed questions of the last few turns followed by the new question. No LLM call is made. The same fallback is used when a rewrite comes back empty or the rewrite call fails, so a follow-up is always answered.
- The answering prompt is unchanged: it receives the rewritten question in its `Question:` line. Earlier answers are never pasted into the answering prompt, so citations still refer only to the current turn's passages.
- `chat` prints `(searched: <standalone question>)` when the rewrite differs from what was typed, and accepts `/reset` to start a new conversation.
- `ask`, `search` and `eval` are unchanged and stay stateless.

## Capabilities
### New Capabilities
- `conversation`: multi-turn chat: keeping recent history, rewriting follow-ups into standalone questions (with an offline fallback), and showing the rewrite in the CLI.

### Modified Capabilities
- None. `answer-generation` and `retrieval` behave exactly as before; the conversation layer calls them with a different question string.

## Impact
- New module `notes_rag/conversation.py` (`Conversation`, rewrite prompt, fallback).
- `notes_rag/generator.py`: each LLM class declares whether it can rewrite (`GroqLLM` yes, `ExtractiveLLM` no).
- `notes_rag/config.py`: new `history_turns` setting (`NOTES_HISTORY_TURNS`, default 3).
- `cli.py`: `chat` uses `Conversation`, prints the searched question, and supports `/reset`.
- New tests in `tests/test_9_conversation.py`. No new dependencies.
