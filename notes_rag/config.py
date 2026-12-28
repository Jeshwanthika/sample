"""All tunable settings in one place. Override any of them with an environment variable or a .env file.

Changing these and re-running `python cli.py eval` is the best way to *feel* how each knob affects RAG.
"""
import os
from dataclasses import dataclass, field

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv is optional
    pass


def _env(name, default):
    value = os.getenv(name)
    return default if value is None else type(default)(value)


@dataclass
class Settings:
    # Where the index (vectors + chunk metadata) is saved
    index_dir: str = field(default_factory=lambda: _env("NOTES_INDEX_DIR", "./index"))

    # Change 2 - chunking
    chunk_size: int = field(default_factory=lambda: _env("NOTES_CHUNK_SIZE", 500))  # characters per chunk
    chunk_overlap: int = field(default_factory=lambda: _env("NOTES_CHUNK_OVERLAP", 100))  # characters shared with previous chunk

    # Change 3 - embeddings ("hashing" = offline fallback, no download)
    embed_model: str = field(default_factory=lambda: _env("NOTES_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))

    # Change 4 - retrieval
    top_k: int = field(default_factory=lambda: _env("NOTES_TOP_K", 4))  # how many chunks to send to the LLM
    min_score: float = field(default_factory=lambda: _env("NOTES_MIN_SCORE", 0.25))  # drop weak matches

    # Change 5 - generation (Groq)
    groq_model: str = field(default_factory=lambda: _env("NOTES_GROQ_MODEL", "openai/gpt-oss-120b"))
    temperature: float = field(default_factory=lambda: _env("NOTES_TEMPERATURE", 0.1))

    # Change 9 - conversation (chat): how many earlier turns follow-ups can refer to
    history_turns: int = field(default_factory=lambda: _env("NOTES_HISTORY_TURNS", 3))

    # Change 10 - HTTP API: where uploaded files are saved before ingesting
    upload_dir: str = field(default_factory=lambda: _env("NOTES_UPLOAD_DIR", "./uploads"))

    # Saved web-UI conversations (one JSON file each). Empty = "<index_dir>/conversations"
    conversation_dir: str = field(default_factory=lambda: _env("NOTES_CONVERSATION_DIR", ""))
