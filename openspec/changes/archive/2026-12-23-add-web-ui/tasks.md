## 1. API support

- [x] 1.1 Register the error handler for Starlette's `HTTPException` (which FastAPI's subclasses) in `notes_rag/api.py`, so unknown routes (404) and wrong methods (405) return `{"error": ...}`; verify with the 404/405 tests in 1.4
- [x] 1.2 Add `"not_found": answer.text == NOT_FOUND` to `turn_json` (import `NOT_FOUND` from `generator.py`); verify with the not-found test in 1.4 and that `pytest -q tests/test_10_api.py` still passes
- [x] 1.3 Serve the page: mount `StaticFiles` at `/static` from `static/` (found relative to `api.py`) and add `GET /` returning `static/index.html`; update the `api.py` docstring's endpoint map; verify with the page tests in 1.4
- [x] 1.4 Add `tests/test_11_web_ui.py`:
  - `GET /` is HTML and the web UI page; `/static/style.css` and `/static/app.js` have the right types; `/static/missing.js` is a JSON 404;
  - unknown route 404 and wrong method 405 have `{"error"}` and no `detail`;
  - `not_found` is true for a question with no hits, and false for a normal one;
  - `index.html` references no external `src`/`href`;
  - every `fetch(`/`open(` in `app.js` uses a value from its `API` object, and every `API` value starts with `/api/`.

  Verify `pytest -q tests/test_11_web_ui.py` passes (it needs the static files from group 2)

## 2. The page

- [x] 2.1 Create `static/index.html`:
  - a sidebar (upload `<label>` with hidden file input and `<progress>`, upload error area, document list, "Source" `<select>`, status box) and a main area (message list with `aria-live`, a `<textarea>` with a send button, "New conversation", a chat error area);
  - a short comment at the top explaining the three files and that the page only calls `/api`.

  Verify it opens at `/` with no console errors
- [x] 2.2 Create `static/style.css`:
  - CSS variables for light and dark (`prefers-color-scheme`);
  - a grid layout that becomes one column under 720px;
  - message, not-found, warning, citation-highlight and pending styles;
  - visible `:focus-visible`.

  Verify by eye in light and dark mode at 1280px and 375px
- [x] 2.3 Create `static/app.js`, top to bottom:
  - an `API` object with every endpoint, the `el()` helper (`textContent` only), and the session id from `crypto.randomUUID()`;
  - load status and documents into the sidebar and dropdown;
  - upload with `XMLHttpRequest` progress, results and inline errors;
  - chat send on Enter (Shift+Enter adds a new line), with pending state and inline errors that keep the typed text;
  - render answers: clickable `[n]` buttons, citation list, `(searched: …)`, invalid-refs warning, not-found style, and the "How this answer was made" `<details>`;
  - New conversation (reset, new id, clear the list).

  Verify with the checklist in group 3

## 3. Check by hand (mirrors `specs/web-ui/spec.md`)

Run `python cli.py ingest sample_notes/`, then `python cli.py serve`, and open `http://127.0.0.1:8000/`.

- [ ] 3.1 Page: the sidebar and chat load. DevTools → Network shows only `127.0.0.1` requests, and every XHR/fetch goes to `/api/…`
- [x] 3.2 Sidebar on load: three sample files with chunk counts; Source dropdown = All + three files; status shows model, LLM, chunk count, chunk size, overlap, top_k, min_score
- [ ] 3.3 Upload:
  - drag a `.md` file: progress shown, then the name and chunk count, and the file appears in the list and dropdown;
  - pick two files with the keyboard (Tab to the area, Enter or Space): both are listed;
  - a `.pptx` or a file over 20 MB: the error appears next to the upload area, with no alert, and the list is unchanged
- [x] 3.4 Chat:
  - ask "Where does the oxygen released in photosynthesis come from?" with Enter, then "and why?": both appear in order, and the second shows `(searched: …)`;
  - Shift+Enter adds a new line;
  - pressing Enter again while waiting doesn't send twice
- [x] 3.5 Source filter: choose `computer_networks.md`, ask "What are the layers?": every chunk in "How this answer was made" is from that file
- [x] 3.6 Citations: click `[n]`, then Tab to another `[n]` and press Enter: the matching citation is highlighted, with file, location and snippet
- [x] 3.7 "How this answer was made": closed by default; opened by click or keyboard, it shows the standalone question, chunks ranked from 1 with scores, and both timings
- [x] 3.8 Not found: ask "What is the capital of France?": neutral not-found style, no citations
- [x] 3.9 Invalid citations: temporarily make `/api/chat` return `invalid_refs: [7]` (or use a breakpoint to edit the response): the warning names 7. Undo the change afterwards
- [ ] 3.10 Sessions:
  - "New conversation" clears the list, and "and why?" then shows no `(searched: …)`;
  - a second tab's "and why?" shows no `(searched: …)`;
  - a reload empties the history
- [x] 3.11 Errors: stop the server and send a question: the error appears next to the input, with no alert, and the typed question stays
- [x] 3.12 Themes and widths: switch the OS to dark mode and the page is dark and readable; at 375px wide (DevTools device mode) the sidebar stacks and nothing scrolls sideways; at 1280px the two-column layout is used
- [ ] 3.13 Keyboard only: upload, choose a source, ask, open a citation and the panel, and start a new conversation, using only Tab, Shift+Tab, Enter and Space, with the focus always visible

## 4. Docs and integration

- [x] 4.1 Update `README.md`: "Open http://127.0.0.1:8000/ after `python cli.py serve`", a short tour of the page (especially "How this answer was made"), and change 11 in the change table; verify the documented steps work as written
- [x] 4.2 Run `pytest -q`: all tests pass, fully offline
- [x] 4.3 Run `openspec validate add-web-ui --strict`: it passes

## Workflow follow-up

- Archive the change once the checklist in group 3 has been done by hand.
