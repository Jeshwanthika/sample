"""Change 8: add-document-filter - one test per scenario in specs/retrieval/spec.md"""
import pytest

from notes_rag.retriever import Retriever


def test_restrict_to_one_file(rag):
    hits = rag.retrieve("What are the layers?", source="networks")
    assert hits and all(h.chunk.source == "computer_networks.md" for h in hits)
    assert hits[0].rank == 1
    assert [h.rank for h in hits] == list(range(1, len(hits) + 1))


def test_filter_is_case_insensitive(rag):
    hits = rag.retrieve("What are the layers?", source="NETWORKS")
    assert hits and all(h.chunk.source == "computer_networks.md" for h in hits)


def test_filter_keeps_k_results(rag):
    source = "computer_networks.md"
    assert sum(c.source == source for c in rag.store.chunks) >= rag.s.top_k  # precondition
    # A question about another subject: post-filtering would drop most of the global top-k.
    hits = rag.retrieve("Where does the oxygen released in photosynthesis come from?", source="networks")
    assert len(hits) == rag.s.top_k  # min_score is 0.0 in the test settings


def test_no_matching_file(rag):
    with pytest.raises(ValueError) as err:
        rag.retrieve("What are the layers?", source="chemistry")
    for name in ("biology_photosynthesis.pdf", "computer_networks.md", "python_basics.md"):
        assert name in str(err.value)


def test_no_filter_behaves_as_before(rag):
    q = "What are the layers?"
    unfiltered = Retriever(rag.embedder, rag.store, rag.s.top_k, rag.s.min_score).retrieve(q)
    assert rag.retrieve(q) == unfiltered == rag.retrieve(q, source=None)
    # ...and is the same as a plain top-k over the whole store
    v = rag.embedder.embed([q])[0]
    assert [h.chunk.id for h in unfiltered] == [c.id for c, _ in rag.store.search(v, rag.s.top_k)]


def test_ask_passes_source_through(rag):
    ans = rag.ask("What are the layers?", source="networks")
    assert ans.hits and all(h.chunk.source == "computer_networks.md" for h in ans.hits)
