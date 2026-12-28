"""CHANGE 9 - Conversational follow-ups.        Spec: openspec/changes/add-conversational-followups

RAG concept
-----------
"Query rewriting" (also called question condensation). Retrieval embeds ONE string, so a
follow-up like "and why?" finds nothing: it has no topic. Before retrieving, we ask the LLM to
rewrite the follow-up into a question that makes sense on its own, using the last few turns:

    Student: Where does the oxygen released in photosynthesis come from?
    Assistant: It comes from splitting water molecules...
    Follow-up: and why?        ->  "Why does photosynthesis split water to release oxygen?"

The normal pipeline (retrieve -> generate -> cite) then runs on that standalone question,
unchanged. Earlier answers go ONLY into the rewrite prompt, never into the answering prompt,
so citations [n] always point at this turn's passages.

Offline fallback
----------------
The extractive LLM can't write a question (`can_rewrite = False`), so we glue the typed
questions of the last few turns in front of the follow-up instead. Crude, but deterministic,
bounded, and enough to give retrieval a topic. The same fallback is used if a rewrite comes back
empty or the rewrite call fails, so a follow-up is always answered.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .rag import Answer, StudyNotesRAG

ANSWER_CHARS = 300  # how much of each earlier answer the rewrite prompt sees

REWRITE_SYSTEM_PROMPT = """You rewrite a student's follow-up question so it can be understood without the conversation.

Rules:
- Use the conversation only to fill in what the follow-up refers to ("it", "that", "why?").
- Keep the student's wording where possible.
- If the follow-up is already a complete question, return it unchanged.
- Return ONLY the rewritten question on one line. Do not answer it."""


@dataclass
class Turn:
    question: str  # what the student typed
    standalone: str  # what was actually searched and answered
    answer: Answer


def _short_answer(text: str) -> str:
    """Drop citation markers (passage numbers change every turn) and cut to ANSWER_CHARS."""
    text = re.sub(r"\s*\[\d+\]", "", text).strip()
    return text[:ANSWER_CHARS]


def build_rewrite_prompt(history: list[Turn], question: str) -> tuple[str, str]:
    """Returns (system, user). `history` should already be limited to the last few turns."""
    lines = []
    for t in history:
        lines.append(f"Student: {t.standalone}")
        lines.append(f"Assistant: {_short_answer(t.answer.text)}")
    user = "Conversation:\n" + "\n".join(lines) + f"\n\nFollow-up: {question}\n\nStandalone question:"
    return REWRITE_SYSTEM_PROMPT, user


def fallback_question(history: list[Turn], question: str) -> str:
    """Offline: the typed questions of the recent turns, then the follow-up, joined with spaces."""
    return " ".join([t.question for t in history] + [question])


def _clean(rewrite: str) -> str:
    """First non-empty line, without quotes or an echoed 'Standalone question:' label."""
    for line in (rewrite or "").splitlines():
        line = line.strip()
        line = re.sub(r"^standalone question:\s*", "", line, flags=re.I)
        line = line.strip().strip("\"'`\u201c\u201d").strip()
        if line:
            return line
    return ""


class Conversation:
    """Keeps recent turns for `chat`. `StudyNotesRAG.ask` itself stays stateless."""

    def __init__(self, rag: StudyNotesRAG, history_turns: int | None = None):
        self.rag = rag
        self.history_turns = rag.s.history_turns if history_turns is None else history_turns
        self.turns: list[Turn] = []

    def reset(self) -> None:
        self.turns = []

    def recent(self) -> list[Turn]:
        return self.turns[-self.history_turns:] if self.history_turns > 0 else []

    def standalone_question(self, question: str) -> str:
        question = question.strip()
        if not self.turns:  # first question: use it as typed, no extra LLM call
            return question
        history = self.recent()
        llm = self.rag.llm
        if getattr(llm, "can_rewrite", False):
            try:
                rewritten = _clean(llm.complete(*build_rewrite_prompt(history, question)))
            except Exception:  # the rewrite only improves the search; never fail the turn over it
                rewritten = ""
            if rewritten:
                return rewritten
        return fallback_question(history, question)

    def ask(self, question: str, source: str | None = None) -> Turn:
        """`source`: optional file-name filter for this turn's retrieval (change 10). It decides WHERE
        to search, not WHAT to search, so it doesn't affect the standalone question."""
        standalone = self.standalone_question(question)
        answer = self.rag.ask(standalone, source)  # the normal, unchanged pipeline; raises before recording
        turn = Turn(question=question.strip(), standalone=standalone, answer=answer)
        self.turns.append(turn)
        return turn
