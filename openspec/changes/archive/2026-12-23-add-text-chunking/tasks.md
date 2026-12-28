## 1. Chunker
- [x] 1.1 Create `Chunk` dataclass (id, text, source, page, heading, index, label)
- [x] 1.2 Implement `_find_cut` (sentence end → space → hard cut, within the last 30% of the window)
- [x] 1.3 Implement `chunk_text` with overlap, validating `size > overlap >= 0`
- [x] 1.4 Implement `chunk_pages` with deterministic ids and per-page chunk indexes
- [x] 1.5 Add `chunk_size` and `chunk_overlap` to `Settings`

## 2. Tests and try-it
- [x] 2.1 Add `tests/test_2_chunking.py` covering every scenario in the spec
- [x] 2.2 Try it: `python cli.py inspect --chunks 5` and look at where chunks start and end
