"""Baseline vs Moment RAG on the gold questions: retrieval, citations, answers, cost.

For every question in eval/gold_questions.md, both systems answer it, then:
  - hit@1 / hit@3 / MRR: does a retrieved passage overlap the gold time range, and how high?
  - citation offset: seconds between the answer's FIRST link and the gold start
    (moments link to their pinpoint, chunks to their start)
  - answer score: 0 wrong / 1 partial / 2 correct vs the gold `expected` text, judged by
    gpt-4o (a different model from the gpt-4o-mini that writes answers: no self-grading)
  - `none` questions: correct = refused
  - context tokens sent to the answer LLM, cost, latency

Writes reports/compare.json (every answer, for checking) and reports/compare.md (tables).
Run:  python -m eval.compare        (~2 min, ~$0.05)
"""
from __future__ import annotations

import json
import re
import statistics as st

from openai import OpenAI

from src.answer import mmss
from src.baseline import Baseline
from src.chunk_fixed import ENC
from src.embed import ROOT
from src.moment_rag import MomentRAG

from .retrieval_check import load_gold, overlaps

JUDGE_MODEL = "gpt-4o"
PRICE_IN, PRICE_OUT = 2.50, 10.00   # USD per 1M tokens, gpt-4o
REPORT_DIR = ROOT / "reports"

JUDGE = """You grade an answer to a question about a talk, against the reference answer.

Question: {question}
Reference (what the talk says): {expected}
Answer to grade: {answer}

Score 2 = covers the reference's main point correctly; 1 = partly right or missing the main
point; 0 = wrong, off-topic, or says the talk doesn't cover it. Ignore citation markers and
misspellings of names. Return JSON: {{"score": 0|1|2, "reason": "<one sentence>"}}"""

_client: OpenAI | None = None


def judge(question: str, expected: str, answer: str) -> tuple[int, str, float]:
    global _client
    _client = _client or OpenAI()
    resp = _client.chat.completions.create(
        model=JUDGE_MODEL, temperature=0, response_format={"type": "json_object"},
        messages=[{"role": "user", "content": JUDGE.format(
            question=question, expected=expected, answer=answer)}])
    data = json.loads(resp.choices[0].message.content)
    u = resp.usage
    cost = (u.prompt_tokens * PRICE_IN + u.completion_tokens * PRICE_OUT) / 1e6
    score = data.get("score")
    return (score if score in (0, 1, 2) else 0), str(data.get("reason", "")), cost


def first_cited_ms(r: dict) -> int | None:
    """Time the answer's first link points to (the first valid [n] in the raw answer)."""
    for m in re.finditer(r"\[(\d+)\]", r.get("raw_answer", "")):
        n = int(m.group(1))
        if 1 <= n <= len(r["sources"]):
            h = r["sources"][n - 1]
            return h.get("cite_ms", h["start_ms"])
    return None


def evaluate(system, g: dict) -> tuple[dict, float]:
    r = system.ask(g["question"])
    srcs = r["sources"]
    row = {
        "answer": r["answer"], "refused": r["refused"], "cited": r["cited"],
        "invalid_citations": r["invalid_citations"],
        "cost_usd": r["cost_usd"], "total_ms": r["total_ms"],
        "context_tokens": sum(len(ENC.encode(h["text"])) for h in srcs),
        "sources": [{"start": mmss(h["start_ms"]), "end": mmss(h["end_ms"]),
                     "cite": mmss(h.get("cite_ms", h["start_ms"]))} for h in srcs],
    }
    judge_cost = 0.0
    if g["start_ms"] is None:                    # `none`: the right answer is a refusal
        row["score"] = 2 if r["refused"] else 0
        row["reason"] = "refused" if r["refused"] else "answered a question the talk doesn't cover"
        return row, judge_cost

    hits = [overlaps(h, g) for h in srcs]
    row["hit1"], row["hit3"] = hits[0], any(hits[:3])
    row["rr"] = next((1 / (i + 1) for i, ok in enumerate(hits) if ok), 0.0)
    cm = first_cited_ms(r)
    row["cite"] = mmss(cm) if cm is not None else None
    row["offset_s"] = abs(cm - g["start_ms"]) / 1000 if cm is not None else None
    row["cite_in_range"] = cm is not None and g["start_ms"] - 30000 <= cm <= g["end_ms"]
    if r["refused"]:
        row["score"], row["reason"] = 0, "refused an answerable question"
    else:
        row["score"], row["reason"], judge_cost = judge(g["question"], g["expected"], r["raw_answer"])
    return row, judge_cost


def summarize(rows: list[dict], key: str) -> dict:
    ans = [r[key] for r in rows if r["type"] != "none"]
    none = [r[key] for r in rows if r["type"] == "none"]
    span = [r[key] for r in rows if r["type"] == "span"]
    offs = [a["offset_s"] for a in ans if a.get("offset_s") is not None]
    return {
        "hit@1": sum(a["hit1"] for a in ans), "hit@3": sum(a["hit3"] for a in ans),
        "mrr": round(st.mean(a["rr"] for a in ans), 3), "n": len(ans),
        "score": sum(a["score"] for a in ans), "max_score": 2 * len(ans),
        "correct": sum(a["score"] == 2 for a in ans),
        "span_score": sum(a["score"] for a in span), "span_max": 2 * len(span),
        "refused_none": sum(a["refused"] is not None for a in none), "n_none": len(none),
        "cite_in_range": sum(a["cite_in_range"] for a in ans),
        "offset_median_s": round(st.median(offs), 1) if offs else None,
        "offset_mean_s": round(st.mean(offs), 1) if offs else None,
        "context_tokens_avg": round(st.mean(r[key]["context_tokens"] for r in rows)),
        "cost_usd_total": round(sum(r[key]["cost_usd"] for r in rows), 4),
        "latency_ms_median": round(st.median(r[key]["total_ms"] for r in rows)),
    }


def write_markdown(rows: list[dict], s: dict) -> str:
    b, m = s["baseline"], s["moment"]
    L = ["# Baseline vs Moment RAG — results", "",
         f"16 gold questions ({b['n']} answerable + {b['n_none']} not in the talk). "
         "Same embedding model, same answer model (gpt-4o-mini) and prompt; judge = gpt-4o.", "",
         "| Metric | Baseline (fixed chunks) | Moment RAG |", "|---|---|---|",
         f"| hit@1 (right place ranked first) | {b['hit@1']}/{b['n']} | {m['hit@1']}/{m['n']} |",
         f"| hit@3 | {b['hit@3']}/{b['n']} | {m['hit@3']}/{m['n']} |",
         f"| MRR | {b['mrr']} | {m['mrr']} |",
         f"| Answer score (judge, 0-2 each) | {b['score']}/{b['max_score']} | {m['score']}/{m['max_score']} |",
         f"| Fully correct answers | {b['correct']}/{b['n']} | {m['correct']}/{m['n']} |",
         f"| Score on `span` questions | {b['span_score']}/{b['span_max']} | {m['span_score']}/{m['span_max']} |",
         f"| Refused the {b['n_none']} off-topic questions | {b['refused_none']}/{b['n_none']} | {m['refused_none']}/{m['n_none']} |",
         f"| First citation inside the gold range | {b['cite_in_range']}/{b['n']} | {m['cite_in_range']}/{m['n']} |",
         f"| Citation offset from true start (median / mean) | {b['offset_median_s']} s / {b['offset_mean_s']} s | {m['offset_median_s']} s / {m['offset_mean_s']} s |",
         f"| Context sent to the answer LLM (avg tokens) | {b['context_tokens_avg']} | {m['context_tokens_avg']} |",
         f"| Answer cost (all 16) | ${b['cost_usd_total']} | ${m['cost_usd_total']} |",
         f"| Latency per question (median) | {b['latency_ms_median']} ms | {m['latency_ms_median']} ms |",
         "", "## Per question", "",
         "| # | type | gold | baseline: score · cite · offset | moment: score · cite · offset |",
         "|---|---|---|---|---|"]
    for r in rows:
        cell = lambda x: (f"{x['score']} · {x.get('cite') or '—'} · "
                          f"{'' if x.get('offset_s') is None else str(round(x['offset_s'])) + ' s'}")
        L.append(f"| {r['n']} | {r['type']} | {r['gold']} | {cell(r['baseline'])} | {cell(r['moment'])} |")
    return "\n".join(L) + "\n"


def main() -> None:
    gold = load_gold()
    systems = {"baseline": Baseline(), "moment": MomentRAG()}
    rows, judge_cost = [], 0.0
    for g in gold:
        row = {"n": g["n"], "type": g["type"], "question": g["question"],
               "expected": g["expected"],
               "gold": "—" if g["start_ms"] is None else f"{mmss(g['start_ms'])}–{mmss(g['end_ms'])}"}
        for name, sys_ in systems.items():
            row[name], c = evaluate(sys_, g)
            judge_cost += c
        rows.append(row)
        print(f"#{g['n']:>2} {g['type']:6} baseline {row['baseline']['score']}  moment {row['moment']['score']}")

    summary = {k: summarize(rows, k) for k in systems}
    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / "compare.json").write_text(json.dumps(
        {"summary": summary, "judge_cost_usd": round(judge_cost, 4), "rows": rows}, indent=1))
    md = write_markdown(rows, summary)
    (REPORT_DIR / "compare.md").write_text(md)
    print("\n" + md.split("## Per question")[0] + f"judge cost ${judge_cost:.4f}")


if __name__ == "__main__":
    main()
