"""Text → vectors with OpenAI, cached on disk so each text is paid for once.

Both parts use the SAME model, so the Part 1 vs Part 2 comparison measures chunking
(windows vs moments), not the embedder. Same model and size as the course code.

Cache: data/embeddings/<name>.npz holds the vectors plus a hash of each text. If the texts
haven't changed, the vectors are loaded from disk (no API call); if they have, everything
is re-embedded (a few cents at most for one video).
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
EMBED_DIR = ROOT / "data" / "embeddings"

EMBED_MODEL = "text-embedding-3-large"
EMBED_DIM = 1024   # the API shortens the vector for us (Matryoshka); same as the course

load_dotenv(ROOT / ".env")
_client: OpenAI | None = None


def _openai() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def embed_texts(texts: list[str], batch: int = 100) -> np.ndarray:
    """Embed with no cache (used for questions at query time). Rows are unit length."""
    out = []
    for i in range(0, len(texts), batch):
        resp = _openai().embeddings.create(model=EMBED_MODEL, input=texts[i:i + batch],
                                           dimensions=EMBED_DIM)
        out.extend(d.embedding for d in resp.data)
    vecs = np.asarray(out, dtype=np.float32)
    return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)


def _hash(texts: list[str]) -> np.ndarray:
    return np.array([hashlib.sha1(t.encode()).hexdigest() for t in texts])


def embed_cached(name: str, texts: list[str]) -> tuple[np.ndarray, bool]:
    """Embed `texts`, reusing data/embeddings/<name>.npz when the texts are unchanged.
    Returns (vectors, from_cache)."""
    path = EMBED_DIR / f"{name}.npz"
    hashes = _hash(texts)
    if path.exists():
        saved = np.load(path)
        if (saved["model"].item() == f"{EMBED_MODEL}@{EMBED_DIM}"
                and len(saved["hashes"]) == len(hashes) and (saved["hashes"] == hashes).all()):
            return saved["vecs"], True
    vecs = embed_texts(texts)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, vecs=vecs, hashes=hashes, model=np.array(f"{EMBED_MODEL}@{EMBED_DIM}"))
    return vecs, False
