"""Part 2 — Moment RAG over the same transcript.

  transcript → 76 units (~30 s) → LLM-found moments (moments.py) → enriched with summary,
  questions, keywords (enrich.py) → hybrid search: dense + BM25 + questions + units, RRF
  (moment_store.py) → top-3 whole moments → the SAME grounded answer as the baseline
  (answer.py), with each citation linking to the pinpointed 30 s inside its moment.

Run:  python -m src.moment_rag "What does he say about the Model Context Protocol?"
"""
from __future__ import annotations

import sys
import time

from .answer import answer, mmss
from .enrich import enrich
from .moment_store import MomentStore

TOP_K = 3   # 3 whole moments ≈ 9-12 min of talk; the baseline reads 5 one-minute chunks


class MomentRAG:
    def __init__(self):
        self.store = MomentStore(enrich())   # enrich() reads its cache: no LLM call

    def ask(self, question: str, k: int = TOP_K) -> dict:
        t0 = time.perf_counter()
        hits = self.store.search(question, k)
        retrieve_ms = round((time.perf_counter() - t0) * 1000)
        out = answer(question, hits)
        out["retrieve_ms"] = retrieve_ms
        out["total_ms"] = retrieve_ms + out["latency_ms"]
        return out


def show(r: dict) -> None:
    print(f"\nQ: {r['question']}")
    for i, h in enumerate(r["sources"], 1):
        mark = "*" if i in r["cited"] else " "
        print(f"  {mark}[{i}] rel {h['score']:.2f}  {mmss(h['start_ms'])}-{mmss(h['end_ms'])} "
              f"pin {mmss(h['cite_ms'])}  ranks {tuple(h['branch_ranks'].values())}  {h['title'][:45]}")
    print(f"A: {r['answer']}")
    print(f"   refused={r['refused']}  cited={r['cited']}  invalid={r['invalid_citations']}  "
          f"retrieve {r['retrieve_ms']} ms · total {r['total_ms']} ms · ${r['cost_usd']:.5f}")


if __name__ == "__main__":
    show(MomentRAG().ask(" ".join(sys.argv[1:]) or "What does Karpathy mean by Software 3.0?"))
