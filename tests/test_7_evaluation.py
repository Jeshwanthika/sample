"""Change 7: add-retrieval-evaluation"""
from pathlib import Path

from notes_rag.evaluation import EvalCase, evaluate, load_cases

EVAL = Path(__file__).parent.parent / "eval" / "questions.json"


def test_eval_file_loads():
    cases = load_cases(EVAL)
    assert len(cases) >= 8 and all(c.expected_source and c.expected_location for c in cases)


def test_metrics(rag):
    cases = [
        EvalCase("Where does the oxygen released in photosynthesis come from?", "biology_photosynthesis.pdf", "p. 2"),
        EvalCase("Where does the oxygen released in photosynthesis come from?", "nope.pdf", "p. 9"),
    ]
    rep = evaluate(rag, cases)
    assert rep["results"][0].rank == 1 and rep["results"][1].rank is None
    assert rep["summary"]["hit_rate"] == 0.5 and rep["summary"]["mrr"] == 0.5


def test_keyword_recall_with_answers(rag):
    case = EvalCase("Where does the oxygen released in photosynthesis come from?", "biology_photosynthesis.pdf",
                    "p. 2", ["water", "xyzzy"])
    rep = evaluate(rag, [case], with_answers=True)
    assert rep["results"][0].keyword_recall == 0.5 and rep["summary"]["keyword_recall"] == 0.5


def test_sample_set_baseline(rag):
    """Even the offline hashing embedder should find most answers; a real model does better."""
    assert evaluate(rag, load_cases(EVAL))["summary"]["hit_rate"] >= 0.75
