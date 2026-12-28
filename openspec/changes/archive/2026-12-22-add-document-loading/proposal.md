## Why
An LLM only knows what's in its prompt. Before anything else, the app must turn the student's files into clean text and remember where each piece came from (file and page or section), so later answers can be cited and checked.

## What Changes
- Load `.pdf`, `.md` and `.txt` files, from a single file or a whole folder (recursively).
- PDFs become one record per page, with the page number.
- Markdown becomes one record per heading section, with the heading text.
- Clean extracted text: join hyphenated line breaks, collapse whitespace, keep paragraph breaks.
- Skip empty pages; reject unsupported file types.

## Capabilities
### New Capabilities
- `document-loading`: Read study files into `Page` records (text + source + location).

### Modified Capabilities
- None

## Impact
- New module `notes_rag/loader.py`. Dependency: `pypdf`.
