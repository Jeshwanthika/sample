"""Change 4: add-similarity-retrieval"""
import pytest

from notes_rag.retriever import Retriever


def test_returns_ranked_hits(rag):
    hits = rag.retrieve("Where does the oxygen released in photosynthesis come from?")
    assert hits[0].chunk.location == "p. 2"
    assert [h.rank for h in hits] == list(range(1, len(hits) + 1))
    assert all(a.score >= b.score for a, b in zip(hits, hits[1:]))
    assert len(hits) <= 4


def test_min_score_filters_weak_matches(rag):
    strict = Retriever(rag.embedder, rag.store, top_k=4, min_score=0.99)
    assert strict.retrieve("quantum chromodynamics lagrangian") == []


def test_empty_question_rejected(rag):
    with pytest.raises(ValueError):
        rag.retrieve("   ")
