## Context
All RAG behavior already lives in `notes_rag/`: `StudyNotesRAG` (`ingest`, `retrieve`, `ask`), `Conversation` (follow-up rewriting) and the `Answer`/`Hit`/`Citation` dataclasses. The CLI is a thin layer over them, and the API should be another. Library errors are `ValueError` (empty question, unknown source). Tests run offline with a hashing embedder and the extractive or fake LLMs, using the `rag` fixture in `tests/conftest.py`.

## Goals / Non-Goals
**Goals:** each endpoint is a few lines that call the library and convert its result to JSON; everything is testable in-process with TestClient; one module to read.

**Non-Goals:**
- CORS. A UI served from another origin (such as a Vite dev server) will need either a dev proxy or a follow-up change that adds `CORSMiddleware`. This change doesn't decide which origins to trust.
- Session expiry and persistence.
- Re-ingesting or removing a file that is uploaded again under the same name.
- An OpenAPI-driven client.

## Decisions

**1. FastAPI.** Request bodies are typed and validated by pydantic models, uploads come built in, the interactive docs at `/docs` are free (handy for trying the API before a UI exists), and `TestClient` runs the app in-process with no server, which keeps tests offline and fast.
*Rejected:*
- *Flask*: validation and upload parsing are by hand, and there are no generated docs. It's fine, but more boilerplate for the same result.
- *Streamlit / Gradio*: a UI framework rather than an API. It would merge the UI and the server into one Python app and give a separate web UI nothing to call.
- *Putting the logic in the UI* (calling the LLM and doing retrieval in JavaScript): duplicates the pipeline, splits the tests across two languages, and would expose the Groq key to the browser.
- *Django / DRF*: far more framework than six endpoints need.

**2. App factory in one module: `notes_rag/api.py`.** `create_app(rag=None, upload_dir=None, max_upload_bytes=20 * 1024 * 1024) -> FastAPI`. Tests inject the fixture's `rag` and a temporary upload folder, and `serve` calls it with defaults (`StudyNotesRAG()`, `Settings.upload_dir`). `fastapi` is imported only by `api.py` and by `serve`, so the other CLI commands and the library work without the web dependencies.
*Rejected:* a module-level `app = FastAPI()` with a global pipeline. It can't be pointed at a test index without monkeypatching.

**3. Endpoint bodies only translate; they don't compute.**
```
POST /api/search  -> rag.retrieve(question, source)          -> [hit_json(h)]
POST /api/chat    -> sessions[id].ask(question, source)       -> turn_json(turn)
POST /api/documents -> validate all -> save -> rag.ingest(path) per file
GET  /api/documents -> Counter(c.source for c in rag.store.chunks)
GET  /api/status    -> len(rag.store), rag.embedder.name, rag.llm.name, rag.s / rag.retriever
```
`hit_json`, `citation_json` and `turn_json` are format converters (dataclass → dict). The chunk counts per file are a read-only view of the store, so they stay in `api.py` instead of adding a method to `StudyNotesRAG`.

**4. Sessions: `dict[str, Conversation]` on the app.** A session is created on its first chat request. Reset pops it, which makes an unknown id a no-op. Each `Conversation` wraps the same shared `rag`, so sessions share the index but not their history.
*Rejected:* a session id in a cookie (the UI would lose control over "new chat") and a server-generated id endpoint (an extra round trip for no benefit in a single-user tool).

**5. One lock around pipeline calls.** The endpoints are plain `def` functions, which FastAPI runs in a thread pool. The store's lists and numpy arrays, and each conversation's turn list, aren't thread-safe: an upload that appends vectors while a search reads them could fail. A single `threading.Lock` serializes calls that touch `rag` or a conversation. That's acceptable for one student; requests that don't touch them, such as rejected uploads, don't wait.
*Rejected:*
- *async endpoints*: the work is blocking (numpy, model inference, the Groq HTTP call), so `async def` would block the event loop.
- *Per-session locks*: they don't protect the shared store.

**6. Conversation gets a source filter.** `Conversation.ask(question, source=None)` builds the standalone question as before, then calls `rag.ask(standalone, source)`. Because `rag.ask` raises before the turn is recorded, a bad source leaves the history unchanged. The filter doesn't go into the rewrite prompt: the rewrite only decides *what* to search, and the filter decides *where*.

**7. Uploads: validate everything, then write.**
- The file name is reduced to `Path(filename).name`, which blocks path traversal such as `../../evil.md`. A name that's empty afterwards is a 400.
- The extension is checked against the loader's `SUPPORTED` set (imported, not copied), and a failure is a 415.
- Each file is read in 1 MB pieces, stopping once the total passes the limit; that's a 413. Because these checks run before anything is written, one bad file rejects the batch with nothing saved.
- Then each file is saved to `upload_dir`, and `rag.ingest(saved_path)` runs on it alone. The response is `{"files": [{"name", "chunks", "new_chunks"}], "total_chunks"}`.

*Rejected:* ingesting the whole `uploads/` folder on every upload. Already-stored chunks would be skipped, but every file would be loaded and embedded again.

**8. Errors as `{"error": "..."}`.** Exception handlers map:
- `HTTPException` → its status code;
- `RequestValidationError` → 400, with a short message naming the bad field (instead of FastAPI's default 422 and `{"detail": [...]}`);
- library `ValueError` → 400, with its message;
- any other exception → 500 `{"error": "Internal server error"}`. The traceback is logged on the server and not sent to the client.

**9. `serve`.** `python cli.py serve [--host 127.0.0.1] [--port 8000]` calls `uvicorn.run(create_app(), host=..., port=...)`. A host other than 127.0.0.1 or localhost prints a warning that the API has no authentication.

**10. Settings.** New `upload_dir` (`NOTES_UPLOAD_DIR`, default `./uploads`), next to `index_dir`. The 20 MB limit is a `create_app` argument rather than a setting, since it's a safety limit and not a RAG knob.

## Risks / Trade-offs
- [No authentication: anyone who can reach the port can upload files and spend Groq quota] → it binds to 127.0.0.1 by default, warns when it doesn't, and authentication is explicitly out of scope.
- [Sessions live in memory and grow without limit] → acceptable for a single local user, and a restart clears them. Expiry can come later.
- [Uploading a changed file under the same name keeps the old chunks too] → documented. Deleting documents is out of scope.
- [The global lock serializes a slow Groq call behind an upload] → fine at one user. Revisit if it's ever multi-user.
- [A rewrite call is made even when the source filter turns out to be unknown] → one wasted call, with no wrong result.
- [Four new dependencies] → the library and the non-`serve` commands don't import them.
