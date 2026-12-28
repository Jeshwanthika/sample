"""Change 2: add-text-chunking"""
import pytest

from notes_rag.chunker import chunk_pages, chunk_text
from notes_rag.loader import Page

TEXT = " ".join(f"Sentence number {i} talks about topic {i}." for i in range(60))


def test_chunks_respect_size():
    assert all(len(c) <= 200 for c in chunk_text(TEXT, 200, 40))


def test_consecutive_chunks_overlap():
    chunks = chunk_text(TEXT, 200, 60)
    for a, b in zip(chunks, chunks[1:]):
        assert a[-20:].split()[-1] in b  # the tail of one chunk reappears in the next


def test_chunks_end_on_sentence_boundary_when_possible():
    assert all(c.endswith(".") for c in chunk_text(TEXT, 200, 40)[:-1])


def test_no_text_is_lost():
    chunks = chunk_text(TEXT, 150, 30)
    for i in range(60):
        assert any(f"Sentence number {i} " in c for c in chunks)


def test_invalid_settings():
    with pytest.raises(ValueError):
        chunk_text(TEXT, 100, 100)


def test_chunks_keep_location_and_stable_ids():
    pages = [Page("a.pdf", TEXT, page=2)]
    one, two = chunk_pages(pages, 200, 40), chunk_pages(pages, 200, 40)
    assert all(c.page == 2 and c.label == "a.pdf, p. 2" for c in one)
    assert [c.id for c in one] == [c.id for c in two]
