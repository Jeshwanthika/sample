"""Change 3: add-embedding-index"""
import numpy as np
import pytest

from notes_rag import StudyNotesRAG
from notes_rag.embedder import HashingEmbedder
from notes_rag.vector_store import VectorStore
from tests.conftest import NOTES


def test_embeddings_are_normalised():
    v = HashingEmbedder().embed(["plants make glucose", "tcp handshake"])
    assert np.allclose(np.linalg.norm(v, axis=1), 1.0)


def test_similar_text_scores_higher():
    e = HashingEmbedder()
    q, a, b = e.embed(["oxygen from water", "the oxygen comes from water", "python dictionaries"])
    assert q @ a > q @ b


def test_ingest_persists_and_reloads(settings):
    r = StudyNotesRAG(settings)
    stats = r.ingest(str(NOTES))
    assert stats["new_chunks"] == stats["total_chunks"] > 0
    again = StudyNotesRAG(settings)
    assert len(again.store) == stats["total_chunks"]
    assert np.allclose(again.store.matrix, r.store.matrix)


def test_reingest_is_idempotent(rag):
    assert rag.ingest(str(NOTES))["new_chunks"] == 0


def test_model_mismatch_is_rejected(rag, settings):
    with pytest.raises(ValueError, match="Delete"):
        VectorStore.load(settings.index_dir, "some-other-model")
