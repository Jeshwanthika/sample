"""Change 10: add-http-api - one test per scenario in specs/http-api/spec.md (TestClient, fully offline)"""
import sys

import pytest
from fastapi.testclient import TestClient

from notes_rag.api import create_app

Q1 = "Where does the oxygen released in photosynthesis come from?"
NOTE = b"# Extra notes\n\nMitochondria are the powerhouse of the cell. They make ATP through cellular respiration.\n"
SAMPLES = ("biology_photosynthesis.pdf", "computer_networks.md", "python_basics.md")


@pytest.fixture
def uploads(tmp_path):
    return tmp_path / "uploads"


@pytest.fixture
def client(rag, uploads):
    return TestClient(create_app(rag, upload_dir=uploads), raise_server_exceptions=False)


def upload(client, *files):
    return client.post("/api/documents", files=[("files", (name, data, "application/octet-stream")) for name, data in files])


def chat(client, session, question, **extra):
    return client.post("/api/chat", json={"session_id": session, "question": question, **extra})


def assert_error(resp, status):
    assert resp.status_code == status
    assert set(resp.json()) == {"error"} and resp.json()["error"]


# ---------------------------------------------------------------- uploads
def test_upload_notes(client, uploads):
    resp = upload(client, ("extra_notes.md", NOTE))
    assert resp.status_code == 200
    files = resp.json()["files"]
    assert files[0]["name"] == "extra_notes.md" and files[0]["chunks"] > 0
    assert (uploads / "extra_notes.md").read_bytes() == NOTE
    listed = [d["source"] for d in client.get("/api/documents").json()["documents"]]
    assert "extra_notes.md" in listed


def test_upload_several_files(client):
    resp = upload(client, ("a.md", NOTE), ("b.txt", b"Plain text notes about TCP handshakes and ports."))
    assert resp.status_code == 200
    assert [f["name"] for f in resp.json()["files"]] == ["a.md", "b.txt"]
    assert all({"chunks", "new_chunks"} <= set(f) for f in resp.json()["files"])
    assert resp.json()["total_chunks"] > 0


def test_path_in_file_name_is_ignored(client, uploads, tmp_path):
    resp = upload(client, ("../../evil.md", NOTE))
    assert resp.status_code == 200
    assert (uploads / "evil.md").exists()
    assert not (tmp_path / "evil.md").exists() and not (tmp_path.parent / "evil.md").exists()
    from notes_rag.api import _safe_name

    assert _safe_name("..\\..\\evil.md") == "evil.md"  # Windows-style paths too


def test_no_files(client):
    assert_error(client.post("/api/documents"), 400)


def test_unsupported_type(client, rag, uploads):
    before = len(rag.store)
    resp = upload(client, ("slides.pptx", b"not really a pptx"))
    assert_error(resp, 415)
    assert ".pdf" in resp.json()["error"] and ".md" in resp.json()["error"]
    assert not uploads.exists() or not any(uploads.iterdir())
    assert len(rag.store) == before


def test_file_too_large(client, rag, uploads):
    before = len(rag.store)
    resp = upload(client, ("huge.txt", b"x" * (20 * 1024 * 1024 + 1)))
    assert_error(resp, 413)
    assert not uploads.exists() or not any(uploads.iterdir())
    assert len(rag.store) == before


def test_one_bad_file_rejects_the_batch(client, rag, uploads):
    before = len(rag.store)
    assert_error(upload(client, ("good.md", NOTE), ("bad.exe", b"MZ")), 415)
    assert not (uploads / "good.md").exists()
    assert len(rag.store) == before


# ---------------------------------------------------------------- documents
def test_sample_notes_listed(client, rag):
    docs = client.get("/api/documents").json()["documents"]
    assert [d["source"] for d in docs] == sorted(SAMPLES)
    assert all(d["chunks"] > 0 for d in docs)
    assert sum(d["chunks"] for d in docs) == len(rag.store)


# ---------------------------------------------------------------- search
def test_search(client, rag):
    calls = []
    rag.llm.complete = lambda s, u: calls.append(1) or "unused"
    resp = client.post("/api/search", json={"question": Q1})
    assert resp.status_code == 200
    hits = resp.json()["hits"]
    assert hits and all({"rank", "score", "source", "location", "text"} == set(h) for h in hits)
    expected = rag.retrieve(Q1)
    assert [(h["source"], h["location"], h["text"]) for h in hits] == [
        (e.chunk.source, e.chunk.location, e.chunk.text) for e in expected]
    assert [h["rank"] for h in hits] == [e.rank for e in expected]
    assert calls == []


def test_search_with_source_filter(client):
    hits = client.post("/api/search", json={"question": "What are the layers?", "source": "networks"}).json()["hits"]
    assert hits and all(h["source"] == "computer_networks.md" for h in hits)
    assert hits[0]["rank"] == 1


def test_unknown_source(client):
    resp = client.post("/api/search", json={"question": "What are the layers?", "source": "chemistry"})
    assert_error(resp, 400)
    for name in SAMPLES:
        assert name in resp.json()["error"]


# ---------------------------------------------------------------- chat and sessions
def test_chat_first_question(client):
    resp = chat(client, "s1", Q1)
    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] and body["standalone_question"] == Q1
    assert body["citations"] and {"ref", "source", "location", "snippet"} == set(body["citations"][0])
    assert body["hits"] and "score" in body["hits"][0]
    assert body["invalid_refs"] == []
    assert {"retrieve_s", "generate_s"} <= set(body["timings"])


def test_chat_follow_up_in_same_session(client):
    chat(client, "s1", Q1)
    assert chat(client, "s1", "and why?").json()["standalone_question"] == f"{Q1} and why?"


def test_chat_with_source_filter(client):
    hits = chat(client, "s1", "What are the layers?", source="networks").json()["hits"]
    assert hits and all(h["source"] == "computer_networks.md" for h in hits)


def test_two_sessions_are_independent(client):
    chat(client, "s1", Q1)
    assert chat(client, "s2", "and why?").json()["standalone_question"] == "and why?"


def test_reset_then_follow_up(client):
    chat(client, "s1", Q1)
    assert client.post("/api/chat/reset", json={"session_id": "s1"}).status_code == 200
    assert chat(client, "s1", "and why?").json()["standalone_question"] == "and why?"


def test_reset_keeps_other_sessions(client):
    chat(client, "s1", Q1)
    chat(client, "s2", "What are the layers?")
    client.post("/api/chat/reset", json={"session_id": "s1"})
    assert chat(client, "s2", "and why?").json()["standalone_question"] == "What are the layers? and why?"


def test_reset_unknown_session(client):
    assert client.post("/api/chat/reset", json={"session_id": "never-used"}).status_code == 200


# ---------------------------------------------------------------- status
def test_status(client, rag):
    body = client.get("/api/status").json()
    assert body["chunks"] == len(rag.store)
    assert body["embedding_model"] == rag.embedder.name and body["llm"] == rag.llm.name
    assert body["settings"] == {"chunk_size": rag.s.chunk_size, "chunk_overlap": rag.s.chunk_overlap,
                                "top_k": rag.retriever.top_k, "min_score": rag.retriever.min_score}


# ---------------------------------------------------------------- errors
@pytest.mark.parametrize("path", ["/api/search", "/api/chat"])
def test_empty_question(client, path):
    assert_error(client.post(path, json={"session_id": "s1", "question": "   "}), 400)


def test_malformed_body(client):
    resp = client.post("/api/chat", json={"question": Q1})
    assert_error(resp, 400)
    assert "session_id" in resp.json()["error"]


def test_unexpected_failure(client, rag):
    class BrokenLLM:
        name, can_rewrite = "broken", False

        def complete(self, system, user):
            raise RuntimeError("secret internal detail")

    rag.llm = BrokenLLM()
    resp = chat(client, "s1", Q1)
    assert_error(resp, 500)
    assert "secret" not in resp.json()["error"]


# ---------------------------------------------------------------- CLI serve
def _serve(monkeypatch, rag, *args):
    import uvicorn

    import cli

    calls = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, host, port: calls.update(app=app, host=host, port=port))
    monkeypatch.setattr(cli, "StudyNotesRAG", lambda: rag)
    monkeypatch.setattr(sys, "argv", ["cli.py", "serve", *args])
    cli.main()
    return calls


def test_serve_default_address(monkeypatch, rag):
    calls = _serve(monkeypatch, rag)
    assert (calls["host"], calls["port"]) == ("127.0.0.1", 8000)
    assert calls["app"].state.rag is rag


def test_serve_custom_port(monkeypatch, rag):
    calls = _serve(monkeypatch, rag, "--port", "9000")
    assert (calls["host"], calls["port"]) == ("127.0.0.1", 9000)
