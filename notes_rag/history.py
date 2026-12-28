"""Saved conversations for the web UI.

Each web-UI conversation is written to one JSON file, `<conversation_dir>/<session_id>.json`, after
every answered question, so it survives a server restart and can be reopened from the sidebar's
Conversations tab:

    {"id": "...", "title": "<first question>", "created": 1735..., "updated": 1735...,
     "turns": [<the same JSON /api/chat returned for each turn>]}

Reopening a conversation also rebuilds its `Conversation` history, so follow-ups like "and why?"
still work after a restart. Only the fields the follow-up rewrite needs (question, standalone
question, answer text) are restored; the saved JSON is what the page shows.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .conversation import Conversation, Turn
from .rag import Answer, StudyNotesRAG

_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")  # ids become file names: no dots, slashes or spaces


def valid_id(session_id: str) -> bool:
    return bool(_ID.match(session_id or ""))


class ConversationLog:
    def __init__(self, directory: str | Path):
        self.dir = Path(directory)

    def _path(self, session_id: str) -> Path:
        if not valid_id(session_id):
            raise ValueError(f"Invalid conversation id: {session_id!r}")
        return self.dir / f"{session_id}.json"

    def load(self, session_id: str) -> dict | None:
        path = self._path(session_id)
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def append(self, session_id: str, turn: dict) -> None:
        now = time.time()
        record = self.load(session_id) or {"id": session_id, "title": turn["question"], "created": now, "turns": []}
        record["turns"].append(turn)
        record["updated"] = now
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self._path(session_id).with_suffix(".tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self._path(session_id))  # write-then-rename: a crash never leaves half a file

    def list(self) -> list[dict]:
        if not self.dir.exists():
            return []
        items = []
        for path in self.dir.glob("*.json"):
            try:
                r = json.loads(path.read_text(encoding="utf-8"))
                items.append({"id": r["id"], "title": r["title"], "updated": r["updated"], "turns": len(r["turns"])})
            except (OSError, json.JSONDecodeError, KeyError, TypeError):
                continue  # skip unreadable files rather than break the whole list
        return sorted(items, key=lambda r: r["updated"], reverse=True)

    def delete(self, session_id: str) -> bool:
        path = self._path(session_id)
        if path.exists():
            path.unlink()
            return True
        return False


def restore(rag: StudyNotesRAG, record: dict) -> Conversation:
    """Rebuild a Conversation from saved turns so follow-ups can refer to them."""
    conv = Conversation(rag)
    for t in record.get("turns", []):
        answer = Answer(question=t["standalone_question"], text=t["answer"], citations=[], invalid_refs=[], hits=[])
        conv.turns.append(Turn(question=t["question"], standalone=t["standalone_question"], answer=answer))
    return conv
