"""A dense vector index in Qdrant, running in memory (no server, no Docker).

One point per chunk: a 1,024-number vector (its meaning) + a payload (text, start/end
times) that rides along for citations. search() embeds the question and returns the
k nearest chunks by cosine similarity.

Part 1 uses only this one "text" slot. Part 2 reuses the class over moments and adds
more signals (BM25, stored questions), like the course's qdrant_store.py.
"""
from __future__ import annotations

import numpy as np
from qdrant_client import QdrantClient, models

from .embed import EMBED_DIM, embed_cached, embed_texts


class DenseStore:
    def __init__(self, name: str, items: list[dict], text_key: str = "text"):
        """`name` picks the embedding cache file; `items` are chunk (or moment) dicts."""
        self.name = name
        self.items = items
        vecs, self.from_cache = embed_cached(name, [it[text_key] for it in items])

        self.client = QdrantClient(location=":memory:")
        self.client.create_collection(
            name, vectors_config=models.VectorParams(size=EMBED_DIM, distance=models.Distance.COSINE))
        self.client.upsert(name, [
            models.PointStruct(id=i, vector=vecs[i].tolist(), payload=it)
            for i, it in enumerate(items)
        ])

    def search(self, question: str, k: int = 5) -> list[dict]:
        """Top-k items for a question, best first, each with its cosine `score`."""
        qvec = embed_texts([question])[0]
        return self.search_vec(qvec, k)

    def search_vec(self, qvec: np.ndarray, k: int = 5) -> list[dict]:
        """Same, for an already-embedded question (lets two stores share one embedding)."""
        hits = self.client.query_points(self.name, query=qvec.tolist(), limit=k).points
        return [{**self.items[h.id], "score": round(h.score, 4)} for h in hits]
