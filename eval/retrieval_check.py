"""Quick retrieval check: baseline chunks vs moments on the gold questions.

hit@k = one of the top-k results overlaps the gold time range.
pin   = the moment's pinpoint (cite_ms) lands within the gold range (or up to 30 s before it).
For `none` questions, the relevance score should be low (the answer step must refuse).

Run:  python -m eval.retrieval_check
"""
from __future__ import annotations

import json
import re

from src.answer import mmss
from src.chunk_fixed import CHUNK_DIR
from src.embed import ROOT, embed_texts
from src.moment_store import MomentStore
from src.moments import MOMENT_DIR
from src.store import DenseStore


def load_gold() -> list[dict]:
    rows = []
    for line in (ROOT / "eval" / "gold_questions.md").read_text().splitlines():
        if not re.match(r"\|\s*\d+\s*\|", line):
            continue
        num, q, rng, typ, expected = [c.strip() for c in line.split("|")[1:-1]]
        a = b = None
        if "–" in rng:
            to_ms = lambda x: int(x[:2]) * 60000 + int(x[3:]) * 1000
            a, b = [to_ms(x) for x in rng.split("–")]
        rows.append({"n": int(num), "question": q, "start_ms": a, "end_ms": b,
                     "type": typ, "expected": expected})
    return rows


def overlaps(h: dict, g: dict) -> bool:
    return min(h["end_ms"], g["end_ms"]) - max(h["start_ms"], g["start_ms"]) > 0


def main(k: int = 3) -> None:
    gold = load_gold()
    base = DenseStore("fixed", json.loads((CHUNK_DIR / "fixed.json").read_text()))
    mom = MomentStore(json.loads((MOMENT_DIR / "moments_enriched.json").read_text()))
    qvecs = embed_texts([g["question"] for g in gold])

    tally = {"m1": 0, "m3": 0, "b1": 0, "b3": 0, "pin": 0, "n": 0}
    print(f"#  type   | moments: hit1 rel  ranks(d,b,q,u)  pin    | baseline: hit1 hit{k} rel")
    for g, v in zip(gold, qvecs):
        mh, bh = mom.search_vec(v, g["question"], k), base.search_vec(v, k)
        ranks = tuple(mh[0]["branch_ranks"].values())
        if g["start_ms"] is None:
            print(f"{g['n']:>2} {g['type']:6} | rel {mh[0]['score']:.2f} (should refuse)"
                  f"{'':22}| rel {bh[0]['score']:.2f}")
            continue
        m1, m3 = overlaps(mh[0], g), any(overlaps(h, g) for h in mh)
        b1, b3 = overlaps(bh[0], g), any(overlaps(h, g) for h in bh)
        pin = g["start_ms"] - 30000 <= mh[0]["cite_ms"] <= g["end_ms"]
        for key, ok in (("m1", m1), ("m3", m3), ("b1", b1), ("b3", b3), ("pin", pin and m1)):
            tally[key] += ok
        tally["n"] += 1
        tick = lambda x: "✓" if x else "✗"
        print(f"{g['n']:>2} {g['type']:6} | {tick(m1)}  {mh[0]['score']:.2f} {str(ranks):14} "
              f"{mmss(mh[0]['cite_ms'])}{tick(pin)} | {tick(b1)}  {tick(b3)}  {bh[0]['score']:.2f}")
    n = tally["n"]
    print(f"\nhit@1   moments {tally['m1']}/{n}   baseline {tally['b1']}/{n}")
    print(f"hit@{k}   moments {tally['m3']}/{n}   baseline {tally['b3']}/{n}")
    print(f"pin ok  {tally['pin']}/{n} (moment hit at #1 AND pinpoint inside the gold range)")


if __name__ == "__main__":
    main()
