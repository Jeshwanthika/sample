"""Saved conversations (Conversations tab) and removing a document from the index."""
import pytest
from fastapi.testclient import TestClient

from notes_rag.api import create_app

Q1 = "Where does the oxygen released in photosynthesis come from?"


@pytest.fixture
def uploads(tmp_path):
    return tmp_path / "uploads"


@pytest.fixture
def client(rag, uploads, tmp_path):
    return TestClient(create_app(rag, upload_dir=uploads, conversation_dir=tmp_path / "convs"),
                      raise_server_exceptions=False)


def docs(client):
    return {d["source"]: d["chunks"] for d in client.get("/api/documents").json()["documents"]}


# ---------------------------------------------------------------- remove a document
def test_remove_document(client, rag):
    before = docs(client)
    body = client.post("/api/documents/delete", json={"source": "python_basics.md"}).json()
    assert body["removed_chunks"] == before["python_basics.md"]
    assert "python_basics.md" not in docs(client)
    assert all(c.source != "python_basics.md" for c in rag.store.chunks)
    assert len(rag.store.matrix) == len(rag.store.chunks)


def test_removed_document_is_never_retrieved(client):
    client.post("/api/documents/delete", json={"source": "biology_photosynthesis.pdf"})
    hits = client.post("/api/search", json={"question": Q1}).json()["hits"]
    assert all(h["source"] != "biology_photosynthesis.pdf" for h in hits)


def test_remove_persists_in_the_saved_index(client, rag, settings):
    client.post("/api/documents/delete", json={"source": "python_basics.md"})
    from notes_rag import StudyNotesRAG
    reloaded = StudyNotesRAG(settings)
    assert all(c.source != "python_basics.md" for c in reloaded.store.chunks)


def test_remove_deletes_the_uploaded_file(client, uploads):
    client.post("/api/documents", files=[("files", ("todo.md", b"# Todo\n\nBuy milk and study chlorophyll.", "text/markdown"))])
    assert (uploads / "todo.md").exists()
    body = client.post("/api/documents/delete", json={"source": "todo.md"}).json()
    assert body["deleted_file"] is True and not (uploads / "todo.md").exists()
    assert "todo.md" not in docs(client)


def test_remove_unknown_document(client):
    resp = client.post("/api/documents/delete", json={"source": "nope.pdf"})
    assert resp.status_code == 400 and "error" in resp.json()


def test_removed_file_can_be_uploaded_again(client):
    data = b"# Todo\n\nBuy milk and study chlorophyll."
    client.post("/api/documents", files=[("files", ("todo.md", data, "text/markdown"))])
    client.post("/api/documents/delete", json={"source": "todo.md"})
    body = client.post("/api/documents", files=[("files", ("todo.md", data, "text/markdown"))]).json()
    assert body["files"][0]["new_chunks"] > 0


# ---------------------------------------------------------------- saved conversations
def test_conversation_is_saved(client):
    assert client.get("/api/conversations").json() == {"conversations": []}
    client.post("/api/chat", json={"session_id": "abc", "question": Q1})
    client.post("/api/chat", json={"session_id": "abc", "question": "and why?"})
    [c] = client.get("/api/conversations").json()["conversations"]
    assert c["id"] == "abc" and c["title"] == Q1 and c["turns"] == 2


def test_open_returns_the_turns(client):
    answer = client.post("/api/chat", json={"session_id": "abc", "question": Q1}).json()
    record = client.post("/api/conversations/open", json={"session_id": "abc"}).json()
    assert record["turns"][0]["answer"] == answer["answer"]
    assert record["turns"][0]["citations"] == answer["citations"]


def test_reopened_conversation_survives_a_restart(rag, uploads, tmp_path):
    convs = tmp_path / "convs"
    first = TestClient(create_app(rag, upload_dir=uploads, conversation_dir=convs))
    first.post("/api/chat", json={"session_id": "abc", "question": Q1})
    second = TestClient(create_app(rag, upload_dir=uploads, conversation_dir=convs))  # "restart"
    second.post("/api/conversations/open", json={"session_id": "abc"})
    follow = second.post("/api/chat", json={"session_id": "abc", "question": "and why?"}).json()
    assert follow["standalone_question"] != "and why?"  # rewritten using the restored history


def test_newest_conversation_first(client):
    client.post("/api/chat", json={"session_id": "old", "question": Q1})
    client.post("/api/chat", json={"session_id": "new", "question": "What is TCP?"})
    ids = [c["id"] for c in client.get("/api/conversations").json()["conversations"]]
    assert ids == ["new", "old"]


def test_delete_conversation(client):
    client.post("/api/chat", json={"session_id": "abc", "question": Q1})
    assert client.post("/api/conversations/delete", json={"session_id": "abc"}).json()["deleted"] is True
    assert client.get("/api/conversations").json()["conversations"] == []
    assert client.post("/api/conversations/open", json={"session_id": "abc"}).status_code == 404


def test_bad_conversation_id_is_rejected(client):
    resp = client.post("/api/conversations/open", json={"session_id": "../../etc/passwd"})
    assert resp.status_code == 400 and "error" in resp.json()
