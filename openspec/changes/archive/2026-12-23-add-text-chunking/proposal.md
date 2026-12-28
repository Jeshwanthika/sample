## Why
Embedding models and prompts work best on short, focused passages. A whole page mixes several topics, which blurs its embedding and fills the prompt with noise. A tiny fragment loses its context. Splitting pages into overlapping, mid-sized chunks is the most important quality knob in basic RAG.

## What Changes
- Split each page or section into chunks of at most `chunk_size` characters (default 500).
- Neighbouring chunks share about `chunk_overlap` characters (default 100), so boundary sentences stay whole.
- Cut at sentence ends when possible, otherwise at a space, never mid-word.
- Chunks never cross a page or section boundary, so each one has exactly one citation location.
- Give each chunk a deterministic id (hash of its source, location and text).

## Capabilities
### New Capabilities
- `text-chunking`: Turn `Page` records into overlapping `Chunk` records that keep their location.

### Modified Capabilities
- None

## Impact
- New module `notes_rag/chunker.py`. New settings `NOTES_CHUNK_SIZE` and `NOTES_CHUNK_OVERLAP`.
