"""Change 1: add-document-loading"""
import pytest

from notes_rag.loader import clean_text, load_path
from tests.conftest import NOTES


def test_pdf_pages_keep_page_numbers():
    pages = [p for p in load_path(NOTES / "biology_photosynthesis.pdf")]
    assert [p.page for p in pages] == [1, 2, 3]
    assert "chloroplasts" in pages[0].text and pages[0].location == "p. 1"


def test_markdown_split_by_heading():
    pages = load_path(NOTES / "computer_networks.md")
    headings = [p.heading for p in pages]
    assert "TCP vs UDP" in headings and "DNS" in headings
    assert all(p.page is None for p in pages)


def test_folder_loads_all_supported_files():
    assert {p.source for p in load_path(NOTES)} == {
        "biology_photosynthesis.pdf", "computer_networks.md", "python_basics.md"}


def test_clean_text_fixes_hyphenation_and_spacing():
    assert clean_text("photo-\nsynthesis   is\ncool") == "photosynthesis is cool"


def test_unsupported_and_missing(tmp_path):
    (tmp_path / "x.docx").write_text("hi")
    with pytest.raises(ValueError):
        load_path(tmp_path / "x.docx")
    with pytest.raises(FileNotFoundError):
        load_path(tmp_path / "nope.pdf")
