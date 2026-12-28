"""Change 6: add-source-citations"""
from notes_rag.citations import extract_citations


def test_maps_refs_to_file_and_location(rag):
    hits = rag.retrieve("Where does the oxygen released in photosynthesis come from?")
    cits, invalid = extract_citations("From water [1]. Also ATP [1][2].", hits)
    assert [c.ref for c in cits] == [1, 2] and invalid == []
    assert cits[0].source == "biology_photosynthesis.pdf" and cits[0].location == "p. 2"
    assert str(cits[0]).startswith("[1] biology_photosynthesis.pdf, p. 2")


def test_invalid_refs_are_reported_not_shown(rag):
    hits = rag.retrieve("oxygen")
    cits, invalid = extract_citations("Made up [9].", hits)
    assert cits == [] and invalid == [9]


def test_ask_returns_citations(rag):
    ans = rag.ask("Where does the oxygen released in photosynthesis come from?")
    assert ans.citations and ans.invalid_refs == []
