"""Change 13: normalize-citation-markers - one test per scenario in specs/citations/spec.md,
plus end-to-end checks through rag.ask and POST /api/chat. Fully offline (fake LLM)."""
import pytest
from fastapi.testclient import TestClient

from notes_rag.api import create_app
from notes_rag.citations import extract_citations, normalize_markers, split_code
from notes_rag.generator import SYSTEM_PROMPT

Q1 = "Where does the oxygen released in photosynthesis come from?"
GPT_OSS_ANSWER = "Oxygen comes from water【1】 via photolysis【2†L4】【1, 3】."
NORMALIZED = "Oxygen comes from water[1] via photolysis[2][1][3]."


class FakeLLM:
    name, can_rewrite = "fake", False

    def __init__(self, answer):
        self.answer = answer

    def complete(self, system, user):
        return self.answer


@pytest.fixture
def hits(rag):
    found = rag.retrieve(Q1)
    assert len(found) == 4  # top_k=4 and min_score=0.0 in the test settings
    return found


def refs(answer, hits):
    cits, invalid = extract_citations(answer, hits)
    return [c.ref for c in cits], invalid


# ---------------------------------------------------------------- Map citation markers to sources
def test_valid_citations(hits):
    cits, invalid = extract_citations("From water [1]. Also ATP [1][2].", hits)
    assert [c.ref for c in cits] == [1, 2] and invalid == []
    assert str(cits[0]).startswith("[1] biology_photosynthesis.pdf, p. 2")


def test_fullwidth_markers(hits):
    assert refs("From water【1】. Also ATP【2†L3-L5】 and NADPH［3］〔1〕.", hits) == ([1, 2, 3], [])


def test_grouped_fullwidth_marker(hits):
    assert refs("Light and CO₂ limit it【1, 3】.", hits) == ([1, 3], [])


def test_grouped_with_fullwidth_comma(hits):
    assert refs("Both【1，3】.", hits) == ([1, 3], [])
    assert normalize_markers("Both【1，3】.") == "Both[1][3]."


# ---------------------------------------------------------------- Answer text uses one citation style
def test_fullwidth_markers_rewritten(hits):
    assert normalize_markers(GPT_OSS_ANSWER) == NORMALIZED
    assert refs(NORMALIZED, hits) == ([1, 2, 3], [])


def test_ascii_answers_unchanged():
    text = "Oxygen comes from water [1]. Lists look like [1, 2]."
    assert normalize_markers(text) == text


def test_answer_from_the_offline_llm(rag):
    ans = rag.ask(Q1)  # conftest removes GROQ_API_KEY -> ExtractiveLLM
    assert normalize_markers(ans.text) == ans.text
    assert ans.citations and ans.invalid_refs == []
    assert [c.ref for c in ans.citations] == [c.ref for c in extract_citations(ans.text, ans.hits)[0]]


# ---------------------------------------------------------------- Code is not a citation
def test_index_in_inline_code(hits):
    text = "Use `xs[1]` and `ys[9]` to read items [2]."
    assert refs(text, hits) == ([2], [])
    assert normalize_markers(text) == text


def test_fenced_code_block(hits):
    text = "Example:\n```python\nprint(data[7])\nmark = '【4】'\n```\nSee [1]."
    assert refs(text, hits) == ([1], [])
    assert normalize_markers(text) == text  # the 【4】 inside the fence stays as written


def test_unclosed_backtick_is_plain_text(hits):
    text = "A stray ` then water【1】 and ATP [2]."
    assert refs(text, hits) == ([1, 2], [])
    assert normalize_markers(text) == "A stray ` then water[1] and ATP [2]."


def test_split_code_round_trips():
    text = "a `b[1]` c\n```\nd[2]\n```\ne"
    pieces = split_code(text)
    assert "".join(seg for _, seg in pieces) == text
    assert [seg for code, seg in pieces if code] == ["`b[1]`", "```\nd[2]\n```"]


# ---------------------------------------------------------------- end to end
def test_rag_ask_normalizes(rag):
    rag.llm = FakeLLM(GPT_OSS_ANSWER)
    ans = rag.ask(Q1)
    assert ans.text == NORMALIZED
    assert [c.ref for c in ans.citations] == [1, 2, 3] and ans.invalid_refs == []


def test_api_chat_normalizes(rag, tmp_path):
    rag.llm = FakeLLM(GPT_OSS_ANSWER)
    client = TestClient(create_app(rag, upload_dir=tmp_path / "uploads"))
    body = client.post("/api/chat", json={"session_id": "s1", "question": Q1}).json()
    assert body["answer"] == NORMALIZED
    assert [c["ref"] for c in body["citations"]] == [1, 2, 3] and body["invalid_refs"] == []


def test_prompt_asks_for_ascii_brackets():
    assert "Use plain ASCII square brackets with one number each" in SYSTEM_PROMPT
    assert "never 【】" in SYSTEM_PROMPT
