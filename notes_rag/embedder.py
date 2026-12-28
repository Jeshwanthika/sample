"""CHANGE 3a - Embeddings.        Spec: openspec/changes/add-embedding-index

RAG concept
-----------
An embedding model turns text into a list of numbers (a vector, here 384 numbers) so that
texts with similar *meaning* end up close together: "How do plants make food?" lands near
"Photosynthesis converts light energy into glucose" even with no words in common.

We L2-normalise every vector (length 1). Then cosine similarity is just a dot product,
which makes search a single matrix multiplication.

Three implementations (get_embedder tries them in this order):
  * SentenceTransformerEmbedder - real model (all-MiniLM-L6-v2), runs locally, free. Needs PyTorch.
  * FastEmbedEmbedder - the SAME model run with ONNX Runtime instead of PyTorch (~200 MB of RAM
    instead of 500+). Used for small servers, e.g. Render's free plan (requirements-render.txt).
  * HashingEmbedder - offline fallback: hashes words into a vector. Only matches shared
    words, not meaning. Used by the tests, and when the model isn't installed.
"""
from __future__ import annotations

import hashlib
import os
import re

import numpy as np


def normalise(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (vectors / norms).astype(np.float32)


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer  # downloads ~90 MB once

        self.model = SentenceTransformer(model_name)
        self.name = model_name
        self.dim = self.model.get_sentence_embedding_dimension()

    def embed(self, texts: list[str]) -> np.ndarray:
        return normalise(np.asarray(self.model.encode(texts, show_progress_bar=False)))


class FastEmbedEmbedder:
    def __init__(self, model_name: str):
        from fastembed import TextEmbedding  # ONNX Runtime, no PyTorch

        # Keep the downloaded model inside the project folder: on hosts like Render, only the
        # project folder survives from the build (where `ingest` downloads it) to the running app.
        cache = os.getenv("FASTEMBED_CACHE_PATH", os.path.join(os.getcwd(), ".fastembed_cache"))
        self.model = TextEmbedding(model_name=model_name, cache_dir=cache)
        # A different name from the PyTorch version, so an index built with one is never mixed with the other
        self.name = f"fastembed:{model_name}"
        self.dim = len(next(iter(self.model.embed(["dimension probe"]))))

    def embed(self, texts: list[str]) -> np.ndarray:
        return normalise(np.asarray(list(self.model.embed(texts))))


class HashingEmbedder:
    name = "hashing"

    def __init__(self, dim: int = 512):
        self.dim = dim

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                h = int(hashlib.md5(word.encode()).hexdigest(), 16)
                out[row, h % self.dim] += 1.0
        return normalise(out)


def get_embedder(model_name: str):
    if model_name == "hashing":
        return HashingEmbedder()
    try:
        return SentenceTransformerEmbedder(model_name)
    except ImportError:
        pass
    try:
        return FastEmbedEmbedder(model_name)
    except ImportError:
        print("[embedder] neither sentence-transformers nor fastembed installed -> using offline hashing embedder")
        return HashingEmbedder()
