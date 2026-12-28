## Why
The Study Notes Assistant can only be used from the command line. A web UI needs a way to upload notes, search them and chat with them over HTTP. This change adds a small local HTTP API so a UI can be built on top without touching the RAG code.

The concept is **serving a RAG pipeline**. The pipeline (load → chunk → embed → retrieve → generate → cite) stays a plain Python library, and the server is a thin translation layer: JSON in, call `StudyNotesRAG`, JSON out. Real RAG products are built this way. Keeping the logic out of the web layer means the CLI, the tests and any UI all exercise the same code, and the per-session state of a chat (which earlier turns a follow-up refers to) has a clear home.

## What Changes
- New local HTTP API (FastAPI), started with `python cli.py serve` (127.0.0.1, port 8000, `--port`):
  - `POST /api/documents`: upload `.pdf`/`.md`/`.txt` files, which are saved under `./uploads` and ingested; returns the ingest stats. Other types are rejected (415), as are files over 20 MB (413).
  - `GET /api/documents`: the indexed files with chunk counts.
  - `POST /api/search`: retrieval only, with an optional source filter; returns ranked hits.
  - `POST /api/chat`: one turn of a conversation per `session_id`, with follow-up rewriting and an optional source filter; returns the answer, the standalone question, citations, invalid refs, hits and timings.
  - `POST /api/chat/reset`: clears one session (an unknown session is a no-op).
  - `GET /api/status`: chunk count, embedding model, LLM name and the retrieval/chunking settings.
- Every error is JSON `{"error": "..."}` with a fitting status code (400, 413, 415, 500).
- Conversations are kept in memory, one per `session_id`, independent of each other.
- A chat turn can be restricted to a source file. This needs the conversation layer to pass the filter through to retrieval, which it doesn't do today.
- New dependencies: `fastapi`, `uvicorn`, `python-multipart` (uploads), `httpx` (FastAPI's TestClient).

## Capabilities
### New Capabilities
- `http-api`: the local HTTP interface: endpoints, request/response shapes, upload limits, error format, session handling, and the `serve` command.

### Modified Capabilities
- `conversation`: a conversation turn can take an optional source filter, applied to that turn's retrieval in the same way as for a single question.

## Impact
- New module `notes_rag/api.py` (app factory, endpoints, error handlers, session store). No RAG logic is duplicated: every endpoint calls `StudyNotesRAG` or `Conversation`.
- `notes_rag/conversation.py`: `Conversation.ask(question, source=None)` passes `source` to `rag.ask`.
- `notes_rag/config.py`: new `upload_dir` setting (`NOTES_UPLOAD_DIR`, default `./uploads`).
- `cli.py`: new `serve` command (`--port`, `--host`, default 127.0.0.1).
- `requirements.txt`: the four new dependencies. `.gitignore`: `uploads/`. README: the new `serve` command, the endpoints and the `./uploads` folder.
- New tests in `tests/test_10_api.py`, using FastAPI's TestClient fully offline.
- Out of scope: authentication, multiple users, deleting documents, streaming responses, deployment.
