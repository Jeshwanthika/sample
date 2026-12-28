## 1. Dependencies and settings

- [x] 1.1 Add `fastapi`, `uvicorn`, `python-multipart` and `httpx` to `requirements.txt` (with short comments, like the existing lines) and install them into `.venv`; verify `python -c "import fastapi, uvicorn, multipart, httpx"` succeeds
- [x] 1.2 Add `upload_dir` (`NOTES_UPLOAD_DIR`, default `./uploads`) to `Settings` with a "Change 10 - HTTP API" comment, and add `uploads/` to `.gitignore`; verify `Settings().upload_dir == "./uploads"`

## 2. Conversation source filter

- [x] 2.1 Add `source: str | None = None` to `Conversation.ask` and pass it to `rag.ask`; the standalone question is built exactly as before; verify `pytest -q tests/test_9_conversation.py` still passes
- [x] 2.2 Add tests for the three scenarios in `specs/conversation/spec.md` (filtered follow-up, unknown source leaves history unchanged, no filter) to `tests/test_9_conversation.py`; verify they pass

## 3. API module

- [x] 3.1 Create `notes_rag/api.py` with a module docstring in the same style as the others ("CHANGE 10 - Serving the pipeline over HTTP", the concept, the endpoint map from design decision 3). Add `create_app(rag=None, upload_dir=None, max_upload_bytes=20 MB)`, the session dict, the lock, the `hit_json`/`citation_json`/`turn_json` converters, and the error handlers from design decision 8; verify `create_app(rag)` returns an app and `GET /api/status` works in TestClient
- [x] 3.2 Implement `GET /api/status` and `GET /api/documents`; verify with the status and list tests in 4.1
- [x] 3.3 Implement `POST /api/search` (pydantic body: `question`, optional `source`); verify with the search tests in 4.1
- [x] 3.4 Implement `POST /api/chat` and `POST /api/chat/reset` (pydantic bodies; sessions created on first chat, popped on reset); verify with the chat, session and reset tests in 4.1
- [x] 3.5 Implement `POST /api/documents` as in design decision 7: base names only, extension checked against `loader.SUPPORTED`, size checked in 1 MB pieces, all files validated before any is saved, then save and ingest each file; verify with the upload tests in 4.1

## 4. Tests

- [x] 4.1 Add `tests/test_10_api.py` with a TestClient fixture built from `create_app(rag, upload_dir=<tmp dir>)` and one test per scenario in `specs/http-api/spec.md`:
  - uploads: upload, several files, path in name, no files, unsupported type, too large (20 MB + 1 byte), one bad file rejects the batch;
  - documents list; search, search with filter, unknown source;
  - chat first question, follow-up, chat with filter; two sessions; reset then follow-up, reset keeps other sessions, unknown session;
  - status; empty question, malformed body, unexpected failure (a fake LLM that raises).

  Verify `pytest -q tests/test_10_api.py` passes with no network access

## 5. CLI serve and docs

- [x] 5.1 Add `serve` to `cli.py` (`--host` default 127.0.0.1, `--port` default 8000), importing `uvicorn` and `create_app` only inside that branch, with a warning for a non-local host; update the module docstring usage lines; add tests for the two serve scenarios to `tests/test_10_api.py` by monkeypatching `uvicorn.run`; verify they pass
- [x] 5.2 Try it by hand: `python cli.py serve`, open `http://127.0.0.1:8000/docs`, upload a note, search, chat a question and then "and why?" for one session id, and reset it; verify each response matches the spec
- [x] 5.3 Update `README.md`: the `serve` command row, an endpoint table, the `NOTES_UPLOAD_DIR` setting, and change 10 in the change table; verify the documented commands run as written

## 6. Integration check

- [x] 6.1 Run `pytest -q`: all tests pass, fully offline
- [x] 6.2 Run `openspec validate add-http-api --strict`: it passes

## Workflow follow-up

- Archive the change once it has been reviewed and tried by hand.
