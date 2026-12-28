## Context
`chat` in `cli.py` loops over `rag.ask(q)`, and `StudyNotesRAG.ask` takes no history. Follow-ups fail in two places (see proposal.md, Why): retrieval embeds a question with no topic, and the answering prompt has no earlier turns. Both LLM backends share the interface `complete(system, user) -> str`. Tests run offline with `ExtractiveLLM` or fake LLMs.

## Goals / Non-Goals
**Goals:** one new idea (query rewriting) in one new module; `ask`, `search`, `eval` and the answering prompt unchanged; offline mode works without a rewrite call; the rewrite is visible to the student.

**Non-Goals:** saving conversations between runs; adding history to `ask --show-prompt`; deciding whether a question is a follow-up before rewriting (the LLM returns standalone questions unchanged); conversation-aware evaluation.

## Decisions

**1. Rewrite the question (query condensation) before retrieval.** One LLM call turns the follow-up plus recent turns into a standalone question, and the existing pipeline runs on it unchanged. This fixes retrieval and generation at once, because both receive the same complete question.
*Rejected:*
- *Send history to the answering LLM only*: retrieval still searches "and why?" and finds nothing.
- *Reuse the previous turn's hits*: breaks when the student switches topic ("and what about TCP?").
- *Blend query vectors* (`0.7*new + 0.3*prev`): hard to inspect, and it doesn't help the answering prompt.

**2. A `Conversation` wraps the pipeline; it doesn't live inside it.** New `notes_rag/conversation.py`:
```
Conversation(rag, history_turns)
  .ask(question) -> Turn(question, standalone, answer)
  .reset()
  .turns: list[Turn]
```
`Conversation.ask` builds the standalone question, then calls `rag.ask(standalone)`. `StudyNotesRAG` doesn't change, so `ask`, `search` and `eval` stay stateless by construction.
*Rejected:* a `history=` parameter on `StudyNotesRAG.ask`. It would put state handling into every caller and enlarge the core API.

**3. Rewrite prompt.**
- The system message says: rewrite the follow-up as a standalone question; keep the student's wording where possible; return only the question; don't answer it; if it's already standalone, return it unchanged.
- The user message is `Conversation:` followed by `Student: <standalone q>` / `Assistant: <answer>` lines for the last `history_turns` turns, then `Follow-up: <typed q>` and `Standalone question:`.
- Each turn stores the typed question, the standalone question and the answer.
- Earlier turns appear with their **standalone** questions, which carry their own context. *Rejected:* typed questions, which lose the topic after the second follow-up ("and why?" then "and how?").
- Earlier answers are cut to 300 characters, with `[n]` markers removed. Answers resolve "it" and "that" (for example, the student asks "what does it do?" after an answer that mentions RuBisCO). Citation markers would confuse the rewriter, because passage numbers change every turn. *Rejected:* full answers, which make prompts long and noisy.
- Not-found answers are kept: they show the student what wasn't covered.
- It reuses `llm.complete(system, user)`, so no new LLM code is needed.
- Output cleanup: keep the first non-empty line and strip surrounding quotes. If that leaves nothing, use the fallback.
- **The rewrite call failing never fails the turn.** Any exception from the rewrite call falls back to the offline question, and the turn is still answered. The rewrite only improves the search, so it's worth one degraded search rather than a crash. `GroqLLM.complete` already retries rate limits (429) before raising. An error in the *answering* call still propagates, as it does today.

**4. Which LLMs can rewrite: a class flag.** `GroqLLM.can_rewrite = True`, `ExtractiveLLM.can_rewrite = False`. The conversation reads it with `getattr(llm, "can_rewrite", False)`, so test fakes opt in explicitly.
New LLMs (OpenAI, Anthropic, a local model) only need to set the flag.
*Rejected:*
- *Checking the class* (`isinstance(llm, GroqLLM)`): ties the conversation to one class and makes fakes awkward.
- *Trying a rewrite call and catching errors*: slow, wastes a call, and hides real failures.
- *Letting the extractive LLM "rewrite" by returning sentences*: produces something that isn't a question.

**5. Offline fallback: the typed questions of the last `history_turns` turns, joined with spaces, then the follow-up.** It's bounded by the same setting as the rewrite history, deterministic and testable. Typed questions are joined, not standalone ones, because offline a standalone question is itself a join: joining those would repeat earlier questions and grow without limit.
*Rejected:* the previous turn's standalone question plus the follow-up, which grows by one question every turn until `/reset`.

**6. Settings.** `history_turns: int` in `Settings` (`NOTES_HISTORY_TURNS`, default 3). `Conversation` takes it from `rag.s` unless given explicitly.

**7. CLI.** `chat` creates one `Conversation`. It prints `(searched: …)` when `standalone != question`, and `/reset` calls `reset()` and prints `New conversation.` Output otherwise uses the existing `show()`.

## Risks / Trade-offs
- [The rewrite changes the meaning or loses detail] → the `(searched: …)` line shows it, so the student can rephrase or `/reset`.
- [An extra LLM call per follow-up adds latency and free-tier rate-limit pressure] → there's no call on the first turn or offline. `GroqLLM.complete` already retries on 429.
- [Offline, two follow-ups in a row keep only `history_turns` typed questions, so after enough turns the original topic can drop out] → bounded on purpose. Raise `NOTES_HISTORY_TURNS`, or restate the topic.
- [A failed rewrite is silent] → the `(searched: …)` line shows the fallback question, so the student can tell.
- [The offline fallback is wrong after a topic switch] → a known limit of a fallback with no LLM. `/reset` is the fix, and the design keeps the rewrite path as the real solution.
- [A prompt injection in an earlier answer influences the rewrite] → low risk. The answers come from the student's own notes, and the rewrite only produces a search query. Grounding rules still apply when answering.
