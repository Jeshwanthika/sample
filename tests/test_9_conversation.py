"""Change 9: add-conversational-followups - one test per scenario in specs/conversation/spec.md"""
import pytest

from notes_rag import Conversation, StudyNotesRAG
from notes_rag.conversation import REWRITE_SYSTEM_PROMPT
from notes_rag.generator import NOT_FOUND, ExtractiveLLM, GroqLLM, get_llm

Q1 = "Where does the oxygen released in photosynthesis come from?"
REWRITE = "Why does photosynthesis release oxygen?"


class FakeLLM:
    """Records every call. Rewrite calls are told apart from answer calls by their system prompt."""

    name = "fake"
    can_rewrite = True

    def __init__(self, rewrite=REWRITE, answer="Oxygen comes from water [1]."):
        self.rewrite, self.answer = rewrite, answer
        self.calls = []  # (kind, system, user)

    def complete(self, system, user):
        kind = "rewrite" if system == REWRITE_SYSTEM_PROMPT else "answer"
        self.calls.append((kind, system, user))
        reply = self.rewrite if kind == "rewrite" else self.answer
        if isinstance(reply, Exception):
            raise reply
        return reply(len(self.calls)) if callable(reply) else reply

    def rewrite_prompts(self):
        return [user for kind, _, user in self.calls if kind == "rewrite"]


@pytest.fixture
def fake(rag):
    rag.llm = FakeLLM()
    return rag.llm


# ---------------------------------------------------------------- first question
def test_first_turn_used_as_typed(rag, fake):
    turn = Conversation(rag).ask(Q1)
    assert turn.standalone == Q1
    assert [k for k, _, _ in fake.calls] == ["answer"]


# ---------------------------------------------------------------- LLM rewrite
def test_follow_up_rewritten_by_llm(rag, fake):
    conv = Conversation(rag)
    conv.ask(Q1)
    before = len(fake.calls)
    turn = conv.ask("and why?")
    assert turn.standalone == REWRITE
    assert [k for k, _, _ in fake.calls[before:]] == ["rewrite", "answer"]
    assert turn.answer.user_prompt.strip().endswith(f"Question: {REWRITE}")
    assert [h.chunk.id for h in turn.answer.hits] == [h.chunk.id for h in rag.retrieve(REWRITE)]


def test_rewrite_prompt_contains_recent_turns(rag, fake):
    conv = Conversation(rag)
    conv.ask(Q1)
    conv.ask("and why?")
    system, user = fake.calls[1][1], fake.calls[1][2]
    assert Q1 in user and "Oxygen comes from water" in user  # earlier standalone question + answer
    assert "Follow-up: and why?" in user
    assert "ONLY the rewritten question" in system and "Do not answer" in system


@pytest.mark.parametrize("reply", ["", "   \n  "])
def test_empty_rewrite_falls_back(rag, fake, reply):
    fake.rewrite = reply
    conv = Conversation(rag)
    conv.ask(Q1)
    assert conv.ask("and why?").standalone == f"{Q1} and why?"


def test_rewrite_call_fails(rag, fake):
    fake.rewrite = RuntimeError("rate limited")
    conv = Conversation(rag)
    conv.ask(Q1)
    turn = conv.ask("and why?")
    assert turn.standalone == f"{Q1} and why?"
    assert turn.answer.text == "Oxygen comes from water [1]."


# ---------------------------------------------------------------- offline fallback
def test_offline_follow_up(rag):
    assert isinstance(rag.llm, ExtractiveLLM)
    conv = Conversation(rag)
    conv.ask(Q1)
    turn = conv.ask("and why?")
    assert turn.standalone == f"{Q1} and why?"
    assert turn.answer.hits and turn.answer.text != NOT_FOUND


def test_offline_question_stays_bounded(rag):
    conv = Conversation(rag, history_turns=2)
    for q in ["What is photosynthesis?", "What is chlorophyll?", "What is TCP?", "What is UDP?"]:
        conv.ask(q)
    assert conv.ask("and why?").standalone == "What is TCP? What is UDP? and why?"


# ---------------------------------------------------------------- can_rewrite
def test_groq_can_rewrite():
    assert GroqLLM.can_rewrite is True


def test_offline_llm_cannot_rewrite(rag, monkeypatch):
    llm = get_llm("any", 0.1)  # conftest removes GROQ_API_KEY
    assert isinstance(llm, ExtractiveLLM) and llm.can_rewrite is False
    systems = []
    original = llm.complete
    monkeypatch.setattr(llm, "complete", lambda s, u: systems.append(s) or original(s, u))
    rag.llm = llm
    conv = Conversation(rag)
    conv.ask(Q1)
    conv.ask("and why?")
    assert REWRITE_SYSTEM_PROMPT not in systems


def test_test_double_chooses_the_path(rag, fake):
    conv = Conversation(rag)
    conv.ask(Q1)
    conv.ask("and why?")
    assert len(fake.rewrite_prompts()) == 1


# ---------------------------------------------------------------- history
def test_old_turns_dropped(rag, fake):
    fake.rewrite = lambda n: f"Standalone question at call {n}?"
    fake.answer = lambda n: f"Answer text at call {n}."
    conv = Conversation(rag, history_turns=2)
    for q in ["Question one?", "Question two?", "Question three?", "Question four?"]:
        conv.ask(q)
    conv.ask("Question five?")
    prompt = fake.rewrite_prompts()[-1]
    old, recent = conv.turns[:2], conv.turns[2:4]
    for t in recent:
        assert t.standalone in prompt and t.answer.text in prompt
    for t in old:
        assert t.standalone not in prompt and t.answer.text not in prompt


def test_standalone_question_not_the_typed_one(rag, fake):
    conv = Conversation(rag)
    conv.ask(Q1)
    conv.ask("and why?")  # standalone: REWRITE
    conv.ask("and how?")
    prompt = fake.rewrite_prompts()[-1]
    assert f"Student: {REWRITE}" in prompt and "Student: and why?" not in prompt


def test_answer_shortened_and_citations_removed(rag, fake):
    long_answer = "Photosynthesis splits water [1] and releases oxygen [2]. " + "x" * 800
    fake.answer = long_answer
    conv = Conversation(rag)
    conv.ask(Q1)
    conv.ask("and why?")
    prompt = fake.rewrite_prompts()[-1]
    assistant = next(line for line in prompt.splitlines() if line.startswith("Assistant: "))[len("Assistant: "):]
    assert len(assistant) <= 300
    assert "[1]" not in prompt and "[2]" not in prompt
    assert "Photosynthesis splits water and releases oxygen." in assistant


def test_follow_up_refers_to_previous_answer(rag, fake):
    fake.answer = "The enzyme RuBisCO fixes carbon dioxide [1]."
    conv = Conversation(rag)
    conv.ask("What enzyme fixes carbon in the Calvin cycle?")
    conv.ask("what does it do?")
    assert "RuBisCO" in fake.rewrite_prompts()[-1]


def test_not_found_turn_kept(rag, fake):
    conv = Conversation(rag)
    rag.retriever.min_score = 1.1  # nothing can score this high -> not-found, no LLM call
    first = conv.ask("What is the capital of France?")
    rag.retriever.min_score = 0.0
    assert first.answer.text == NOT_FOUND
    conv.ask("and why?")
    prompt = fake.rewrite_prompts()[-1]
    assert "Student: What is the capital of France?" in prompt
    assert f"Assistant: {NOT_FOUND}" in prompt


# ---------------------------------------------------------------- grounding, reset, stateless
def test_earlier_answer_not_in_answering_prompt(rag, fake):
    fake.answer = "A very distinctive earlier answer about water splitting [1]."
    conv = Conversation(rag)
    conv.ask(Q1)
    turn = conv.ask("and why?")
    assert "distinctive earlier answer" not in turn.answer.user_prompt
    assert "distinctive earlier answer" not in turn.answer.system_prompt


def test_reset(rag, fake):
    conv = Conversation(rag)
    conv.ask(Q1)
    conv.ask("and why?")
    conv.reset()
    before = len(fake.rewrite_prompts())
    turn = conv.ask("What is TCP?")
    assert turn.standalone == "What is TCP?" and len(fake.rewrite_prompts()) == before


def test_ask_after_a_conversation_is_stateless(rag, settings):
    conv = Conversation(rag)
    conv.ask(Q1)
    conv.ask("and why?")
    after = rag.ask("and why?")
    fresh = StudyNotesRAG(settings).ask("and why?")  # loads the same saved index
    assert after.question == fresh.question == "and why?"
    assert after.text == fresh.text and after.user_prompt == fresh.user_prompt
    assert [h.chunk.id for h in after.hits] == [h.chunk.id for h in fresh.hits]


# ---------------------------------------------------------------- CLI chat
def _run_chat(rag, lines, capsys):
    from cli import chat

    feed = iter(lines)

    def read(_prompt):
        try:
            return next(feed)
        except StopIteration:
            raise EOFError

    chat(rag, read)
    return capsys.readouterr().out


def test_chat_follow_up(rag, capsys):
    out = _run_chat(rag, [Q1, "and why?"], capsys)
    first, second = out.split("Sources:", 1)
    assert "(searched:" not in first
    assert f"(searched: {Q1} and why?)" in second


def test_chat_reset(rag, capsys):
    out = _run_chat(rag, [Q1, "/reset", "What is TCP?"], capsys)
    assert "New conversation." in out
    assert "(searched:" not in out


# ---------------------------------------------------------------- change 10: source filter
def test_filtered_follow_up(rag, fake):
    unfiltered = Conversation(rag)
    unfiltered.ask("What are the layers?")
    expected = unfiltered.ask("and why?").standalone

    conv = Conversation(rag)
    conv.ask("What are the layers?")
    turn = conv.ask("and why?", source="networks")
    assert turn.answer.hits and all(h.chunk.source == "computer_networks.md" for h in turn.answer.hits)
    assert turn.standalone == expected


def test_unknown_source_in_a_conversation(rag):
    conv = Conversation(rag)
    conv.ask(Q1)
    with pytest.raises(ValueError) as err:
        conv.ask("and why?", source="chemistry")
    for name in ("biology_photosynthesis.pdf", "computer_networks.md", "python_basics.md"):
        assert name in str(err.value)
    assert len(conv.turns) == 1


def test_no_source_filter_behaves_as_before(rag):
    a, b = Conversation(rag), Conversation(rag)
    for q in (Q1, "and why?"):
        ta, tb = a.ask(q), b.ask(q, source=None)
        assert ta.standalone == tb.standalone and ta.answer.text == tb.answer.text
        assert [h.chunk.id for h in ta.answer.hits] == [h.chunk.id for h in rag.ask(ta.standalone).hits]
