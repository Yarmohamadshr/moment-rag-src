"""Part 2, step 3: hybrid search over moments, fused with RRF, plus a pinpoint.

Same idea as the course's qdrant_store.py, applied to our enriched moments. Four
branches each rank the 14 moments:
  - dense:     question vs the moment's title + summary + transcript (meaning)
  - bm25:      question words vs transcript + CORRECTED keywords + stored questions (exact words;
               the keywords fix caption misspellings like "Carpathy")
  - questions: question vs the moment's stored HyDE questions; a moment scores its BEST
               matching question (MaxSim)
  - units:     question vs each ~30 s unit; a moment scores its BEST unit (MaxSim). This is
               "small-to-big" retrieval: search small, answer with the whole moment. Added
               after the first gold run: a 15 s mention (e.g. MCP) inside a 4-minute moment is
               diluted in the moment's single vector, and the units branch finds it.
RRF merges the four lists: score = sum of 1/(60 + rank). Done in Python (not inside Qdrant)
so the formula and every branch's ranking are visible in the trace.

Pinpoint: a moment is 1.5-5 minutes long. Inside each returned moment, the ~30 s unit that
best matches the question becomes the citation time (`cite_ms`), so a click lands near the
answer instead of at the moment's start.

Relevance gate: RRF scores are tiny rank numbers (~0.03), so `score` (used by answer.py to
refuse off-topic questions) is the best cosine from the dense or questions branch.
"""
from __future__ import annotations

import numpy as np
from fastembed import SparseTextEmbedding
from qdrant_client import QdrantClient, models

from .embed import EMBED_DIM, embed_cached, embed_texts

RRF_K = 60
BRANCHES = ("dense", "bm25", "questions", "units")


def doc_text(m: dict) -> str:
    return f"{m['title']}\n{m.get('summary', '')}\n{m['text']}"


def bm25_text(m: dict) -> str:
    return " ".join([m["title"], m["text"], " ".join(m.get("keywords", [])),
                     " ".join(m.get("questions", []))])


class MomentStore:
    def __init__(self, moments: list[dict]):
        self.moments = moments
        n = len(moments)

        # Vectors, all cached on disk by text hash (paid once).
        self.doc_vecs, _ = embed_cached("moment_docs", [doc_text(m) for m in moments])
        qs = [(i, q) for i, m in enumerate(moments) for q in m.get("questions", [])]
        q_vecs, _ = embed_cached("moment_questions", [q for _, q in qs])
        self.q_vecs_by_moment = [q_vecs[[j for j, (i, _) in enumerate(qs) if i == k]] for k in range(n)]
        units = [u for m in moments for u in m["units"]]
        u_vecs, _ = embed_cached("moment_units", [u["text"] for u in units])
        self.unit_vecs, pos = [], 0
        for m in moments:                       # unit vectors grouped by moment, for pinpointing
            self.unit_vecs.append(u_vecs[pos:pos + len(m["units"])])
            pos += len(m["units"])

        # Qdrant (in memory): three named vector slots on one point per moment.
        self.sparse = SparseTextEmbedding("Qdrant/bm25")
        self.client = QdrantClient(location=":memory:")
        self.client.create_collection(
            "moments",
            vectors_config={
                "dense": models.VectorParams(size=EMBED_DIM, distance=models.Distance.COSINE),
                "questions": models.VectorParams(
                    size=EMBED_DIM, distance=models.Distance.COSINE,
                    multivector_config=models.MultiVectorConfig(
                        comparator=models.MultiVectorComparator.MAX_SIM)),
                "units": models.VectorParams(
                    size=EMBED_DIM, distance=models.Distance.COSINE,
                    multivector_config=models.MultiVectorConfig(
                        comparator=models.MultiVectorComparator.MAX_SIM)),
            },
            sparse_vectors_config={"bm25": models.SparseVectorParams(modifier=models.Modifier.IDF)})
        sparse_docs = list(self.sparse.embed([bm25_text(m) for m in moments]))
        self.client.upsert("moments", [
            models.PointStruct(id=i, vector={
                "dense": self.doc_vecs[i].tolist(),
                "questions": (self.q_vecs_by_moment[i] if len(self.q_vecs_by_moment[i])
                              else self.doc_vecs[i:i + 1]).tolist(),
                "units": self.unit_vecs[i].tolist(),
                "bm25": models.SparseVector(indices=sp.indices.tolist(), values=sp.values.tolist()),
            }) for i, sp in enumerate(sparse_docs)])

    def _branch(self, name: str, qvec: np.ndarray, question: str) -> list[int]:
        """One branch's ranking: moment indices, best first."""
        if name == "bm25":
            sp = next(iter(self.sparse.query_embed(question)))
            query = models.SparseVector(indices=sp.indices.tolist(), values=sp.values.tolist())
        elif name in ("questions", "units"):
            query = [qvec.tolist()]
        else:
            query = qvec.tolist()
        hits = self.client.query_points("moments", query=query, using=name,
                                        limit=len(self.moments)).points
        return [h.id for h in hits]

    def search_vec(self, qvec: np.ndarray, question: str, k: int = 3) -> list[dict]:
        ranks = {b: self._branch(b, qvec, question) for b in BRANCHES}
        rrf: dict[int, float] = {}
        for ranking in ranks.values():
            for r, i in enumerate(ranking, 1):
                rrf[i] = rrf.get(i, 0.0) + 1.0 / (RRF_K + r)
        top = sorted(rrf, key=rrf.get, reverse=True)[:k]

        out = []
        for i in top:
            m = self.moments[i]
            dense_cos = float(self.doc_vecs[i] @ qvec)
            q_cos = float((self.q_vecs_by_moment[i] @ qvec).max()) if len(self.q_vecs_by_moment[i]) else 0.0
            u_sims = self.unit_vecs[i] @ qvec
            best = int(u_sims.argmax())
            out.append({
                "moment_id": m["moment_id"], "video_id": m["video_id"], "title": m["title"],
                "text": m["text"], "start_ms": m["start_ms"], "end_ms": m["end_ms"],
                "cite_ms": m["units"][best]["start_ms"],          # the pinpoint
                "score": round(max(dense_cos, q_cos), 4),         # relevance gate (cosine)
                "rrf": round(rrf[i], 5),
                # None = this branch didn't return the moment at all (e.g. BM25 when no word
                # of the question appears anywhere): 0 RRF points from it, not a crash.
                "branch_ranks": {b: ranks[b].index(i) + 1 if i in ranks[b] else None
                                 for b in BRANCHES},
            })
        return out

    def search(self, question: str, k: int = 3) -> list[dict]:
        return self.search_vec(embed_texts([question])[0], question, k)
