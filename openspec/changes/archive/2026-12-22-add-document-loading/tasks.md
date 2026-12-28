## 1. Loader
- [x] 1.1 Create `Page` dataclass with `source`, `text`, `page`, `heading` and a `location` label
- [x] 1.2 Implement `clean_text` (hyphenation, whitespace, paragraph breaks)
- [x] 1.3 Implement `load_pdf` (one Page per non-empty page, 1-based page numbers)
- [x] 1.4 Implement `load_markdown` (split at headings; `.txt` becomes one section)
- [x] 1.5 Implement `load_path` for a file or folder, rejecting unsupported types

## 2. Tests and try-it
- [x] 2.1 Add `tests/test_1_loading.py` covering every scenario in the spec
- [x] 2.2 Add sample notes in `sample_notes/` (a 3-page PDF and two Markdown files)
- [x] 2.3 Try it: `python cli.py ingest sample_notes/` then `python cli.py inspect`
