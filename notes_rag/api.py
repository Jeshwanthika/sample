"""CHANGE 10 - Serving the pipeline over HTTP.        Spec: openspec/changes/add-http-api

Concept
-------
A RAG system is usually used through a server, not a terminal. The important design rule: the
server is a THIN translation layer. It turns JSON into calls on the same library the CLI uses
(`StudyNotesRAG`, `Conversation`) and turns the results back into JSON. No loading, chunking,
retrieval, prompting or citation logic lives here, so the CLI, the tests and any web UI all run
exactly the same pipeline.

    POST /api/documents   -> validate all -> save to uploads/ -> rag.ingest(file)   (per file)
    GET  /api/documents   -> chunk count per file, read from the store
    POST /api/search      -> rag.retrieve(question, source)                (no LLM)
    POST /api/chat        -> sessions[session_id].ask(question, source)    (follow-ups rewritten)
    POST /api/chat/reset  -> forget one session
    POST /api/documents/delete     -> rag.remove(source) + delete the uploaded file
    GET  /api/conversations        -> saved conversations, newest first
    POST /api/conversations/open   -> one saved conversation (and restore it for follow-ups)
    POST /api/conversations/delete -> delete one saved conversation
    POST /api/playground  -> LLM vs. deterministic fallback on the same prompt
    GET  /api/status      -> index size, models, settings
    GET  /                -> the web UI (static/index.html); /static/* serves its CSS and JS  (change 11)

The one piece of state the server owns is the chat sessions: one `Conversation` per session_id,
kept in memory. All sessions share the same index but not their history.

Try it: `python cli.py serve`, then open http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import hashlib
import logging
import re
import threading
from collections import Counter
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from .conversation import Conversation, Turn
from .generator import NOT_FOUND
from .history import ConversationLog, restore, valid_id
from .loader import SUPPORTED
from .playground import compare
from .rag import StudyNotesRAG
from .retriever import Hit

log = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB per file
_READ_PIECE = 1024 * 1024  # read uploads 1 MB at a time so an oversized file is caught early
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"  # the web UI (change 11)


# ------------------------------------------------------------------ request bodies
class SearchRequest(BaseModel):
    question: str
    source: str | None = None


class ChatRequest(BaseModel):
    session_id: str
    question: str
    source: str | None = None


class PlaygroundRequest(BaseModel):
    question: str = Field(max_length=1000)
    instruction: str = Field("", max_length=300)
    temperature: float = Field(1.0, ge=0, le=1.5)
    runs: int = Field(3, ge=1, le=5)  # each run is a real, billed LLM call


class ResetRequest(BaseModel):
    session_id: str


class DeleteDocumentRequest(BaseModel):
    source: str


# ------------------------------------------------------------------ dataclass -> JSON
def hit_json(h: Hit) -> dict:
    c = h.chunk
    return {"rank": h.rank, "score": h.score, "source": c.source, "location": c.location, "text": c.text}


def citation_json(c) -> dict:
    return {"ref": c.ref, "source": c.source, "location": c.location, "snippet": c.snippet}


def turn_json(t: Turn) -> dict:
    a = t.answer
    return {
        "question": t.question,
        "standalone_question": t.standalone,
        "answer": a.text,
        "not_found": a.text == NOT_FOUND,  # so a UI needn't keep its own copy of the sentence
        "citations": [citation_json(c) for c in a.citations],
        "invalid_refs": a.invalid_refs,
        "hits": [hit_json(h) for h in a.hits],
        "timings": a.timings,
    }


def _required(value: str, field: str) -> str:
    value = value.strip()
    if not value:
        raise HTTPException(400, f"{field} must not be empty")
    return value


def _safe_name(filename: str | None) -> str:
    """Keep only the base name ('../../evil.md' -> 'evil.md'), whichever slash the client used."""
    name = re.split(r"[\\/]", filename or "")[-1].strip()
    if name in ("", ".", ".."):
        raise HTTPException(400, f"Invalid file name: {filename!r}")
    return name


def _versioned_page() -> str:
    """index.html with a content hash on each asset URL (/static/style.css?v=1a2b3c4d). A changed file gets a
    new URL, so after a deploy no browser or CDN can pair the new page with an old cached stylesheet."""
    def add_version(m: re.Match) -> str:
        path = STATIC_DIR / m[1]
        return f"{m[0]}?v={hashlib.sha256(path.read_bytes()).hexdigest()[:8]}" if path.is_file() else m[0]

    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    return re.sub(r'(?<=")/static/([\w.-]+)(?=")', add_version, html)


# ------------------------------------------------------------------ the app
def create_app(rag: StudyNotesRAG | None = None, upload_dir: str | Path | None = None,
               max_upload_bytes: int = MAX_UPLOAD_BYTES, conversation_dir: str | Path | None = None) -> FastAPI:
    rag = rag or StudyNotesRAG()
    uploads = Path(upload_dir or rag.s.upload_dir)
    log_book = ConversationLog(conversation_dir or rag.s.conversation_dir or Path(rag.s.index_dir) / "conversations")
    sessions: dict[str, Conversation] = {}
    lock = threading.Lock()  # the store and conversations aren't thread-safe; one student = no contention

    app = FastAPI(title="Study Notes Assistant", description="Local HTTP API over the RAG pipeline in notes_rag/.")
    app.state.rag, app.state.sessions = rag, sessions

    # ---- errors: always {"error": "..."}
    # Starlette's HTTPException is the base of FastAPI's, so this also catches the framework's own
    # errors: unknown route (404), wrong method (405), missing static file (404)
    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, exc: StarletteHTTPException):
        return JSONResponse({"error": str(exc.detail)}, status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _bad_body(_: Request, exc: RequestValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(p) for p in first.get("loc", ()) if p != "body") or "body"
        return JSONResponse({"error": f"Invalid request: {field}: {first.get('msg', 'invalid')}"}, status_code=400)

    @app.exception_handler(ValueError)  # the library's own input errors (empty question, unknown source)
    async def _value_error(_: Request, exc: ValueError):
        return JSONResponse({"error": str(exc)}, status_code=400)

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception):
        log.exception("Unhandled error", exc_info=exc)
        return JSONResponse({"error": "Internal server error"}, status_code=500)

    # ---- the web UI (change 11): a plain page that only calls the endpoints below
    @app.get("/", include_in_schema=False)
    def index():
        return HTMLResponse(_versioned_page(), headers={"Cache-Control": "no-cache"})  # always re-check the page

    app.mount("/static", StaticFiles(directory=STATIC_DIR, check_dir=False), name="static")

    # ---- endpoints
    @app.get("/api/status")
    def status():
        return {
            "chunks": len(rag.store),
            "embedding_model": rag.embedder.name,
            "llm": rag.llm.name,
            "llm_active": getattr(rag.llm, "is_llm", False),  # False = offline sentence-copying fallback
            "settings": {
                "chunk_size": rag.s.chunk_size,
                "chunk_overlap": rag.s.chunk_overlap,
                "top_k": rag.retriever.top_k,
                "min_score": rag.retriever.min_score,
            },
        }

    @app.get("/api/documents")
    def list_documents():
        with lock:
            counts = Counter(c.source for c in rag.store.chunks)
        return {"documents": [{"source": s, "chunks": n} for s, n in sorted(counts.items())]}

    @app.post("/api/documents")
    def upload_documents(files: list[UploadFile] | None = File(None)):
        if not files:
            raise HTTPException(400, "No files uploaded")
        # 1. validate EVERY file before saving any, so one bad file rejects the whole batch
        accepted: list[tuple[str, bytes]] = []
        for f in files:
            name = _safe_name(f.filename)
            if Path(name).suffix.lower() not in SUPPORTED:
                raise HTTPException(415, f"Unsupported file type: {name}. Allowed: {', '.join(sorted(SUPPORTED))}")
            data = bytearray()
            while piece := f.file.read(_READ_PIECE):
                data += piece
                if len(data) > max_upload_bytes:
                    raise HTTPException(413, f"{name} is larger than {max_upload_bytes // (1024 * 1024)} MB")
            accepted.append((name, bytes(data)))
        # 2. save and ingest each file on its own (ingesting the folder would re-embed old files)
        uploads.mkdir(parents=True, exist_ok=True)
        results = []
        with lock:
            for name, data in accepted:
                path = uploads / name
                path.write_bytes(data)
                stats = rag.ingest(str(path))
                results.append({"name": name, "chunks": stats["chunks"], "new_chunks": stats["new_chunks"]})
            total = len(rag.store)
        return {"files": results, "total_chunks": total}

    @app.post("/api/search")
    def search(body: SearchRequest):
        question = _required(body.question, "question")
        with lock:
            hits = rag.retrieve(question, body.source)
        return {"question": question, "hits": [hit_json(h) for h in hits]}

    @app.post("/api/chat")
    def chat(body: ChatRequest):
        session_id = _required(body.session_id, "session_id")
        question = _required(body.question, "question")
        with lock:
            conv = sessions.get(session_id) or Conversation(rag)
            turn = conv.ask(question, body.source)
            sessions[session_id] = conv  # only keep sessions whose first turn succeeded
            result = turn_json(turn)
            if valid_id(session_id):  # saved for the Conversations tab
                log_book.append(session_id, result)
        return {"session_id": session_id, **result}

    @app.post("/api/playground")
    def playground(body: PlaygroundRequest):
        question = _required(body.question, "question")
        with lock:
            hits = rag.retrieve(question)
        try:  # outside the lock: several LLM calls would block everyone's chat
            result = compare(rag.llm, question, hits, body.instruction.strip(), body.temperature, body.runs)
        except Exception as exc:
            log.exception("Playground LLM call failed")
            status = getattr(exc, "status_code", None)
            raise HTTPException(502, f"The LLM call failed ({f'HTTP {status}' if status else type(exc).__name__})") from exc
        return {"question": question, "hits": [hit_json(h) for h in hits], **result}

    @app.post("/api/chat/reset")
    def reset(body: ResetRequest):
        with lock:
            existed = sessions.pop(body.session_id.strip(), None) is not None
        return {"session_id": body.session_id, "reset": True, "existed": existed}

    @app.post("/api/documents/delete")
    def delete_document(body: DeleteDocumentRequest):
        source = _required(body.source, "source")
        with lock:
            removed = rag.remove(source)  # ValueError (-> 400) if it isn't indexed
            path = uploads / _safe_name(source)
            deleted_file = path.is_file()
            if deleted_file:
                path.unlink()
            total = len(rag.store)
        return {"source": source, "removed_chunks": removed, "deleted_file": deleted_file, "total_chunks": total}

    @app.get("/api/conversations")
    def list_conversations():
        with lock:
            return {"conversations": log_book.list()}

    @app.post("/api/conversations/open")
    def open_conversation(body: ResetRequest):
        session_id = _required(body.session_id, "session_id")
        with lock:
            record = log_book.load(session_id)
            if record is None:
                raise HTTPException(404, "Conversation not found")
            sessions[session_id] = restore(rag, record)
        return record

    @app.post("/api/conversations/delete")
    def delete_conversation(body: ResetRequest):
        session_id = _required(body.session_id, "session_id")
        with lock:
            deleted = log_book.delete(session_id)
            sessions.pop(session_id, None)
        return {"session_id": session_id, "deleted": deleted}

    return app
