"""Change 5: add-grounded-answers"""
from notes_rag.generator import NOT_FOUND, SYSTEM_PROMPT, build_prompt, generate


class RecordingLLM:
    name = "fake"

    def __init__(self):
        self.calls = []

    def complete(self, system, user):
        self.calls.append((system, user))
        return "Oxygen comes from water [1]."


def test_prompt_contains_rules_numbered_context_and_question(rag):
    hits = rag.retrieve("Where does the oxygen come from?")
    system, user = build_prompt("Where does the oxygen come from?", hits)
    assert system == SYSTEM_PROMPT and "ONLY" in system
    assert user.startswith("Context passages:") and "[1] (biology_photosynthesis.pdf" in user
    assert user.strip().endswith("Question: Where does the oxygen come from?")


def test_llm_not_called_when_nothing_retrieved():
    llm = RecordingLLM()
    answer, _, _ = generate(llm, "anything", [])
    assert answer == NOT_FOUND and llm.calls == []


def test_end_to_end_with_llm(rag):
    rag.llm = RecordingLLM()
    ans = rag.ask("Where does the oxygen come from?")
    assert ans.text == "Oxygen comes from water [1]." and len(rag.llm.calls) == 1


def test_offline_fallback_answers_from_context(rag):
    ans = rag.ask("Where does the oxygen released in photosynthesis come from?")
    assert "water" in ans.text.lower() and "[" in ans.text
