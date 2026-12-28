"""CHANGE 5 - Grounded answer generation.        Spec: openspec/changes/add-grounded-answers

RAG concept
-----------
"Augmented generation": paste the retrieved chunks into the prompt and instruct the LLM to
answer ONLY from them. The prompt is the contract:
  * system message - the rules (use only the context, cite, admit when it's missing)
  * user message   - numbered context blocks + the question

Two guards keep answers grounded:
  1. If retrieval found nothing above min_score, we don't call the LLM at all.
  2. The system prompt tells the model to say "not in your notes" instead of guessing.
"""
from __future__ import annotations

import os
import re
import time

from .retriever import Hit

NOT_FOUND = "I couldn't find this in your notes."

SYSTEM_PROMPT = """You are a study assistant. Answer the student's question using ONLY the numbered context passages from their notes.

Rules:
- Cite the passage numbers you used in square brackets after each claim, e.g. [1] or [2][3].
- Use plain ASCII square brackets with one number each, like [1] or [2][3], never 【】 or other brackets.
- If the passages don't contain the answer, reply exactly: "I couldn't find this in your notes."
- Do not add facts from outside the passages, even if you know them.
- Be clear and concise, like a good tutor. Use short bullet points for lists or steps."""


def build_prompt(question: str, hits: list[Hit]) -> tuple[str, str]:
    """Returns (system, user) messages. Kept separate so you can print and inspect them (`ask --show-prompt`)."""
    blocks = [f"[{h.rank}] ({h.chunk.label})\n{h.chunk.text}" for h in hits]
    user = "Context passages:\n\n" + "\n\n".join(blocks) + f"\n\nQuestion: {question}"
    return SYSTEM_PROMPT, user


class GroqLLM:
    """Minimal Groq client. Groq's API is OpenAI-compatible, so either SDK works."""

    can_rewrite = True  # change 9: can rewrite follow-ups into standalone questions

    def __init__(self, model: str, temperature: float = 0.1):
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise RuntimeError("GROQ_API_KEY is not set")
        try:
            from groq import Groq

            self.client = Groq(api_key=key)
        except ImportError:
            from openai import OpenAI

            self.client = OpenAI(api_key=key, base_url="https://api.groq.com/openai/v1")
        self.model, self.temperature = model, temperature
        self.name = f"groq:{model}"

    def complete(self, system: str, user: str) -> str:
        for attempt in range(4):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=800,
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                )
                return (resp.choices[0].message.content or "").strip()
            except Exception as e:  # free tier rate limits -> wait and retry
                if "429" in str(e) and attempt < 3:
                    time.sleep(2**attempt)
                    continue
                raise


class ExtractiveLLM:
    """Offline stand-in: returns the sentences that share the most words with the question, with citations.
    Lets you run the whole pipeline (and tests) without an API key."""

    name = "extractive (offline)"
    can_rewrite = False  # change 9: it can only pick sentences, not write a question

    def complete(self, system: str, user: str) -> str:
        question = user.rsplit("Question:", 1)[-1]
        q_words = set(re.findall(r"[a-z]{3,}", question.lower()))
        scored = []
        for ref, body in re.findall(r"\[(\d+)\] \([^)]*\)\n(.*?)(?=\n\n\[\d+\] \(|\n\nQuestion:)", user, re.S):
            for sentence in re.split(r"(?<=[.!?])\s+", body):
                overlap = len(q_words & set(re.findall(r"[a-z]{3,}", sentence.lower())))
                if overlap:
                    scored.append((overlap, ref, sentence.strip()))
        if not scored:
            return NOT_FOUND
        scored.sort(key=lambda x: -x[0])
        return " ".join(f"{s} [{r}]" for _, r, s in scored[:2])


def get_llm(model: str, temperature: float):
    try:
        return GroqLLM(model, temperature)
    except (RuntimeError, ImportError):
        return ExtractiveLLM()


def generate(llm, question: str, hits: list[Hit]) -> tuple[str, str, str]:
    """Returns (answer, system_prompt, user_prompt)."""
    if not hits:  # guard 1: nothing relevant retrieved -> don't let the LLM improvise
        return NOT_FOUND, "", ""
    system, user = build_prompt(question, hits)
    return llm.complete(system, user), system, user
