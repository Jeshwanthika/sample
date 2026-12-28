## Context
`notes_rag/api.py` already serves every endpoint the page needs (see the `http-api` spec), from one `create_app()` factory, with errors as `{"error": ...}`. The page has to be readable by a student who knows some HTML and JavaScript but no frontend tooling. Serving it from the same origin as the API means no CORS (see the `add-http-api` design, Non-Goals).

## Goals / Non-Goals
**Goals:**
- Three small files a student can read top to bottom.
- Everything the API returns is visible somewhere, with the learning details one click away.
- It works with no network beyond `127.0.0.1`.

**Non-Goals:**
- Markdown rendering. Answers are shown as plain text with line breaks kept.
- Automated browser tests. UI behavior is checked by hand from `tasks.md`; see Risks.
- Persisting sessions across reloads.
- Internationalization.

## Decisions

**1. Plain HTML + CSS + vanilla JS, served by FastAPI.**
- `static/index.html` holds the structure, `static/style.css` the layout, themes and states, and `static/app.js` the behavior (about 300 lines).
- `create_app` mounts `StaticFiles` at `/static` and returns `index.html` for `GET /`.
- `static/` is found relative to `api.py` (`Path(__file__).parent.parent / "static"`), so the current directory doesn't matter.

*Rejected:*
- *React / Vue / Svelte*: a build step, `node_modules` and framework concepts (state hooks, JSX) between the student and what the page does. Three files with no build are easier to read for this size.
- *Streamlit / Gradio*: Python-only UI that would bypass the HTTP API just built. Its layout and widgets are fixed, so the custom citation and "How this answer was made" views would be awkward. And it runs as a second server.
- *Server-rendered templates (Jinja2 + forms, or HTMX)*: every message would mean a full round trip, or a second way of rendering answers in Python next to the JSON API. Keeping the page a pure API client means the API is the only contract, and the page shows exactly what any other client would get.
- *A separate dev server (Vite) for the UI*: needs CORS and two processes for one local tool.

**2. All rendering builds DOM nodes with `textContent`, never `innerHTML` with data.** Answers, snippets, chunk text and file names come from the student's files and from the LLM, so treating them as HTML would allow script injection from a crafted note. A small helper `el(tag, attrs, ...children)` keeps this short and readable. Citation markers are made by splitting the answer on `/\[(\d+)\]/` and turning each match into a `<button>`.
*Rejected:* a markdown library (a dependency, and its own sanitization question). Instead, `white-space: pre-wrap` keeps the LLM's line breaks and `-` bullets readable.

**3. Session id per tab, held in a JavaScript variable.** `crypto.randomUUID()` runs on page load, so each tab and each reload gets a new id. That matches "no history across reloads": `sessionStorage` would keep the server-side history after a reload while the page showed an empty chat, which is confusing. "New conversation" calls `POST /api/chat/reset` with the old id and then generates a fresh one, so even a reset that failed on the server can't leak history into the new conversation.

**4. Upload progress needs `XMLHttpRequest`.** `fetch` can't report upload progress, so uploads use `XMLHttpRequest` with `upload.onprogress` driving a `<progress>` element. Everything else uses `fetch`. The drop zone is a `<label>` wrapping a hidden `<input type=file multiple accept=".pdf,.md,.txt">`, so clicking it, keyboard activation and screen readers work without custom code.

**5. A `not_found` flag from the API instead of string matching in JS.** `turn_json` adds `"not_found": answer.text == NOT_FOUND`, using the constant from `generator.py`. Otherwise the page would need its own copy of the sentence, which silently breaks if the wording changes.
*Rejected:* inferring not-found from `hits == []`. The LLM can also return the not-found sentence when passages were retrieved but don't contain the answer.

**6. Native elements for accessibility.**
- "How this answer was made" is a `<details>`/`<summary>` element: collapsible, keyboard-operable and announced by screen readers for free.
- Citation markers are `<button>`s.
- The message list has `aria-live="polite"`, so new answers are announced.
- Error areas have `role="alert"` and are only filled when there's an error.
- Focus rings are visible (`:focus-visible`).
- Enter sends and Shift+Enter adds a new line in the `<textarea>`.

**7. Theming with CSS custom properties and `prefers-color-scheme`.** One set of variables (`--bg`, `--fg`, `--muted`, `--accent`, `--warn`, `--notfound-bg`) is overridden in a dark media query, and there's no theme toggle. The layout is a CSS grid with a 300px sidebar and a flexible chat. Under 720px it becomes one column with the sidebar first, its sections inside `<details>` so they can be folded away.

**8. The framework's own HTTP errors become `{"error"}`.** The handler is registered for Starlette's `HTTPException`, which FastAPI's subclasses, instead of only FastAPI's. Today an unknown route returns `{"detail": "Not Found"}`, which breaks the existing JSON-errors requirement, and static 404s and 405s would do the same.

**9. Offline tests check what can be checked without a browser.** `tests/test_11_web_ui.py` checks:
- `GET /` and the static files are served with the right content types;
- the HTML has no `http(s)://` or protocol-relative `src`/`href`;
- every URL passed to `fetch(` or `xhr.open(` in `app.js` starts with `/api/`;
- the `not_found` flag;
- 404 and 405 bodies.

## Risks / Trade-offs
- [The UI behavior has no automated tests, unlike the rest of the project, whose scenarios are all checked by offline tests] → that was your choice for this change. The by-hand checklist in `tasks.md` mirrors the spec scenario for scenario, and the parts that can be checked mechanically (served files, no external assets, API-only calls, `not_found`) are tested. A later change could add Playwright.
- [The regex check of API calls in `app.js` can be fooled by building URLs dynamically] → `app.js` keeps every endpoint as a literal string in one `API` object at the top. The test checks that object and that `fetch`/`open` are only called with its values.
- [Plain-text answers lose markdown formatting such as bold or tables] → acceptable. The answering prompt asks for short bullet lists, which read fine as plain text.
- [Uploading large PDFs blocks other requests behind the API's lock] → the progress bar covers the transfer, and a "Processing…" state covers ingestion. That's fine for one student.
