## Why
The HTTP API makes the assistant usable from a browser, but there's nothing to open yet: today the only way to try it is `curl` or the `/docs` page. A small web page makes the assistant usable day to day: drop in notes, chat, check sources.

The concept is **making RAG inspectable**, which is also why this is a learning tool. Every answer can open a "How this answer was made" panel. It shows the question that was actually searched, every retrieved chunk with its similarity score, and the timings, so the student can see *why* an answer came out the way it did: whether retrieval found the right passage, how close the scores were, or whether the follow-up rewrite changed the meaning. Citations link each claim back to the exact file and page.

## What Changes
- A single page served at `GET /`, built from plain HTML, CSS and vanilla JavaScript in `static/`, with no build step and no framework. It calls only the existing `/api` endpoints and contains no RAG logic.
- **Sidebar:**
  - drag-and-drop or file-picker upload, with progress and the ingest result;
  - the indexed documents with chunk counts;
  - a "Source" dropdown (All, or one file) that sets the document filter;
  - a status box (embedding model, LLM, chunk count, settings).
- **Chat:** message history, an input box (Enter sends), and a "New conversation" button that resets the session.
- **Under each answer:**
  - clickable citations `[n]` with file, page or section and snippet;
  - a `(searched: …)` line when the question was rewritten;
  - a warning for citations of passages that don't exist;
  - a collapsible "How this answer was made" panel.
- **Behavior:**
  - one `session_id` per browser tab;
  - the not-found reply in a distinct, neutral style;
  - API errors shown inline, never as alerts;
  - light and dark mode;
  - usable at 1280px and 375px wide;
  - keyboard accessible.
- **API additions:**
  - `GET /` serves the page and `/static/*` serves its files;
  - `/api/chat` also returns `not_found: true|false`, so the page doesn't have to compare answer text against a copy of the not-found sentence.
- **Bug fix:** errors raised by the web framework itself (an unknown route or a missing static file) currently return `{"detail": ...}` instead of the `{"error": ...}` format the `http-api` spec requires. They will use `{"error": ...}`.

## Capabilities
### New Capabilities
- `web-ui`: the browser page: layout, upload, document list and source filter, status, chat, citations, the rewrite line, the invalid-citation warning, the "How this answer was made" panel, error display, themes, responsiveness and keyboard access.

### Modified Capabilities
- `http-api`:
  - serves the page and its static files;
  - the chat response gains a `not_found` flag;
  - every error, including an unknown route or a missing static file, uses the `{"error": ...}` body.

## Impact
- New folder `static/` with `index.html`, `style.css` and `app.js`.
- `notes_rag/api.py`:
  - `GET /` (returns `static/index.html`) and a `StaticFiles` mount at `/static`;
  - `not_found` in `turn_json`;
  - a handler that turns the framework's own HTTP errors into `{"error": ...}`.
- New tests in `tests/test_11_web_ui.py`:
  - the page and static files are served;
  - no external assets;
  - the script calls only `/api/` URLs;
  - `not_found`;
  - 404 format.

  The UI scenarios are checked by hand from a checklist in `tasks.md`.
- No new Python dependencies; no JavaScript tooling.
- Out of scope: login, editing or deleting documents, streaming tokens, saving chat history across reloads.
