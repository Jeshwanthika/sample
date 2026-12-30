"""LLM playground: LLM vs. deterministic fallback on the same prompt (offline, with a fake LLM)."""
import pytest
from fastapi.testclient import TestClient

from notes_rag.api import create_app
from notes_rag.generator import Completion

Q = "Where does the oxygen released in photosynthesis come from?"


class FakeLLM:
    name = "groq:fake"
    is_llm = can_rewrite = True

    def __init__(self):
        self.calls = []

    def complete_detailed(self, system, user, temperature=None):
        self.calls.append((system, user, temperature))
        n = len(self.calls)
        return Completion(f"Freshly worded reply number {n} 【1】.", "fake-model", f"id-{n}", 100, 20, 0.1)


@pytest.fixture
def client(rag, tmp_path):
    return TestClient(create_app(rag, upload_dir=tmp_path / "uploads"), raise_server_exceptions=False)


def play(client, **body):
    return client.post("/api/playground", json={"question": Q, **body})


def test_both_sides_run_on_the_same_prompt(client, rag):
    rag.llm = FakeLLM()
    body = play(client, instruction="Answer as a poem", temperature=0.7, runs=3).json()
    assert body["llm_active"] is True
    assert rag.llm.calls == [(body["system_prompt"], body["user_prompt"], 0.7)] * 3
    assert "Answer as a poem" in body["system_prompt"]
    llm, fixed = body["llm"], body["deterministic"]
    assert (len(llm["runs"]), llm["distinct"]) == (3, 3)
    assert (len(fixed["runs"]), fixed["distinct"]) == (3, 1)
    assert llm["runs"][0]["response_id"] == "id-1" and llm["runs"][0]["prompt_tokens"] == 100
    assert llm["runs"][0]["text"].endswith("[1].") and llm["runs"][0]["copied"] == 0
    assert all(r["copied"] == r["sentences"] > 0 for r in fixed["runs"])


def test_without_a_key_it_never_claims_an_llm(client):
    body = play(client).json()
    assert body["llm_active"] is False and body["llm"]["runs"] == []
    assert body["deterministic"]["runs"]
    assert client.get("/api/status").json()["llm_active"] is False


def test_no_passages_means_no_llm_call(client, rag):
    rag.llm, rag.retriever.min_score = FakeLLM(), 1.1
    body = play(client).json()
    assert body["hits"] == [] and body["llm"]["runs"] == [] and rag.llm.calls == []


@pytest.mark.parametrize("bad", [{"question": " "}, {"runs": 0}, {"runs": 6}, {"temperature": 2}, {"instruction": "x" * 301}])
def test_bad_input(client, bad):
    resp = play(client, **bad)
    assert resp.status_code == 400 and resp.json()["error"]


def test_llm_failure_is_reported(client, rag):
    class Broken(FakeLLM):
        def complete_detailed(self, *_):
            raise RuntimeError("secret detail")

    rag.llm = Broken()
    resp = play(client)
    assert resp.status_code == 502 and "RuntimeError" in resp.json()["error"] and "secret" not in resp.json()["error"]
