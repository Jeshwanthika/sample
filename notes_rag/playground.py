"""Playground - is a real LLM writing the answers?

The app has two answer writers: an LLM (GroqLLM) and an offline fallback that only copies sentences
out of the notes (ExtractiveLLM). The playground gives both the SAME passages, question and
instruction, several times, so the difference can be seen instead of claimed:
  * instructions - an LLM follows "answer as a poem"; the fallback can't
  * wording      - an LLM writes new sentences; the fallback's are copied word for word
  * repetition   - an LLM's wording can change between runs; the fallback's never does
  * receipts     - the model name, response id and token counts the provider returned

Nothing is simulated: without an API key there are no LLM runs, and the result says so.
"""
from __future__ import annotations

import re

from .citations import normalize_markers
from .generator import ExtractiveLLM, build_prompt
from .retriever import Hit


def _plain(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def copied_sentences(text: str, hits: list[Hit]) -> tuple[int, int]:
    """(sentences found word for word in one of the passages, all sentences)."""
    text = re.sub(r"\[\d+\]", "", text)
    sentences = [s for s in map(_plain, re.split(r"(?<=[.!?])\s+|\n+", text)) if s]
    passages = [f" {_plain(h.chunk.text)} " for h in hits]
    return sum(any(f" {s} " in p for p in passages) for s in sentences), len(sentences)


def _summary(runs: list[dict]) -> dict:
    return {"runs": runs, "distinct": len({r["text"] for r in runs})}


def compare(llm, question: str, hits: list[Hit], instruction: str = "", temperature: float = 1.0, runs: int = 3) -> dict:
    """Runs both answer writers `runs` times on one prompt."""
    active = getattr(llm, "is_llm", False)
    result = {"llm_active": active, "llm_name": llm.name, "system_prompt": "", "user_prompt": "",
              "llm": _summary([]), "deterministic": _summary([])}
    if not hits:  # same guard as generate(): nothing retrieved -> the LLM isn't called
        return result

    system, user = build_prompt(question, hits)
    if instruction:
        system += f"\n\nHow to write this answer: {instruction}"

    def run(text: str, **receipt) -> dict:
        text = normalize_markers(text)
        copied, total = copied_sentences(text, hits)
        return {"text": text, "copied": copied, "sentences": total, **receipt}

    def llm_run() -> dict:
        c = llm.complete_detailed(system, user, temperature)
        return run(c.text, model=c.model, response_id=c.response_id, prompt_tokens=c.prompt_tokens,
                   completion_tokens=c.completion_tokens, seconds=c.seconds)

    fallback = ExtractiveLLM()
    return {**result, "system_prompt": system, "user_prompt": user,
            "deterministic": _summary([run(fallback.complete(system, user)) for _ in range(runs)]),
            "llm": _summary([llm_run() for _ in range(runs)] if active else [])}
