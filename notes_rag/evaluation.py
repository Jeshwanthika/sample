"""CHANGE 7 - Retrieval evaluation.        Spec: openspec/changes/add-retrieval-evaluation

RAG concept
-----------
"It seems to work" isn't good enough: change the chunk size and some questions get better while
others silently get worse. An eval set is a list of questions where you KNOW which page/section
holds the answer. We then measure:

  * Hit rate@k - fraction of questions where the right page/section is anywhere in the top-k.
                 If retrieval misses it, the LLM cannot answer, however good it is.
  * MRR        - mean reciprocal rank: 1 if the right chunk is ranked 1st, 0.5 if 2nd, 0.33 if 3rd...
                 Rewards putting the answer near the top.
  * Keyword recall (optional, needs an LLM) - fraction of must-include terms present in the answer.

Rule of thumb: fix retrieval first (hit rate), then work on the answer.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class EvalCase:
    question: str
    expected_source: str
    expected_location: str  # e.g. "p. 2" or "§ TCP vs UDP"
    must_include: list[str] = field(default_factory=list)


@dataclass
class CaseResult:
    case: EvalCase
    rank: int | None  # rank of the first correct chunk, None = not retrieved
    keyword_recall: float | None = None
    answer: str | None = None


def load_cases(path: str | Path) -> list[EvalCase]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [EvalCase(**item) for item in data]


def evaluate(rag, cases: list[EvalCase], with_answers: bool = False) -> dict:
    results = []
    for case in cases:
        hits = rag.retrieve(case.question)
        rank = next(
            (h.rank for h in hits if h.chunk.source == case.expected_source and h.chunk.location == case.expected_location),
            None,
        )
        res = CaseResult(case, rank)
        if with_answers:
            answer = rag.ask(case.question).text
            terms = case.must_include or []
            res.answer = answer
            res.keyword_recall = (
                sum(t.lower() in answer.lower() for t in terms) / len(terms) if terms else None
            )
        results.append(res)

    n = len(results) or 1
    summary = {
        "questions": len(results),
        "top_k": rag.retriever.top_k,
        "hit_rate": round(sum(r.rank is not None for r in results) / n, 3),
        "mrr": round(sum(1 / r.rank for r in results if r.rank) / n, 3),
    }
    recalls = [r.keyword_recall for r in results if r.keyword_recall is not None]
    if recalls:
        summary["keyword_recall"] = round(sum(recalls) / len(recalls), 3)
    return {"summary": summary, "results": results}
