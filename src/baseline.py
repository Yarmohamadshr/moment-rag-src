"""Part 1 — baseline semantic-search RAG over fixed-size transcript chunks.

  transcript → fixed 256-token windows (chunk_fixed.py) → embeddings (embed.py)
  → in-memory Qdrant (store.py) → top-k by cosine → grounded answer (answer.py)

Run:  python -m src.baseline "What does Karpathy mean by Software 3.0?"
"""
from __future__ import annotations

import json
import sys
import time

from .answer import answer, mmss
from .chunk_fixed import CHUNK_DIR, build
from .store import DenseStore

TOP_K = 5


class Baseline:
    def __init__(self):
        path = CHUNK_DIR / "fixed.json"
        if not path.exists():
            build()
        self.store = DenseStore("fixed", json.loads(path.read_text()))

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
        print(f"  {mark}[{i}] {h['score']:.3f}  {mmss(h['start_ms'])}-{mmss(h['end_ms'])}  {h['text'][:70]}…")
    print(f"A: {r['answer']}")
    print(f"   refused={r['refused']}  cited={r['cited']}  invalid={r['invalid_citations']}  "
          f"retrieve {r['retrieve_ms']} ms · total {r['total_ms']} ms · ${r['cost_usd']:.5f}")


if __name__ == "__main__":
    show(Baseline().ask(" ".join(sys.argv[1:]) or "What does Karpathy mean by Software 3.0?"))
