import shutil
import tempfile
from pathlib import Path

import pytest

from notes_rag import StudyNotesRAG
from notes_rag.config import Settings

NOTES = Path(__file__).parent.parent / "sample_notes"


@pytest.fixture(autouse=True)
def offline_llm(monkeypatch):
    """Keep tests hermetic: never call Groq, even if .env has a key. get_llm() falls back to ExtractiveLLM."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)


@pytest.fixture
def settings():
    d = tempfile.mkdtemp()
    yield Settings(index_dir=d, embed_model="hashing", min_score=0.0, top_k=4, chunk_size=500, chunk_overlap=100)
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture
def rag(settings):
    r = StudyNotesRAG(settings)
    r.ingest(str(NOTES))
    return r
