"""Grounded answer from retrieved passages, with clickable [mm:ss] citations.

Shared by BOTH parts (baseline chunks and Part 2 moments), so the comparison measures
retrieval only: same model, same prompt, same citation check.

Steps:
  1. Refuse without calling the LLM if the best retrieval score is below MIN_SCORE
     (the video doesn't cover it; measured: off-topic ≈ 0.10, real questions ≈ 0.48+).
  2. Number the passages [1..k] with their time ranges, ask the LLM to answer ONLY from them.
  3. Check citations: any [n] outside 1..k is removed and reported (the course code has no
     such check), then each valid [n] becomes a YouTube link that jumps to that second:
     the passage's pinpoint (`cite_ms`) if it has one, else its start.
"""
from __future__ import annotations

import re
import time

from dotenv import load_dotenv
from openai import OpenAI

from .embed import ROOT

load_dotenv(ROOT / ".env")

ANSWER_MODEL = "gpt-4o-mini"
MIN_SCORE = 0.30          # below this the top passage isn't about the question
NOT_FOUND = "NOT_FOUND"
# USD per 1M tokens (gpt-4o-mini input / output). Update if OpenAI's prices change.
PRICE_IN, PRICE_OUT = 0.15, 0.60

PROMPT = """Answer the question using ONLY the numbered transcript passages below, from a talk by \
Andrej Karpathy. The transcript is auto-generated: names and words may be misspelled \
(e.g. "Carpathy" = Karpathy).

Rules:
- Cite every claim inline with the passage number, like [2] or [1][3].
- Use only what the passages say. No outside knowledge.
- If the passages do not answer the question, reply exactly: {not_found}
- Be concise: 2-5 sentences.

Question: {question}

Passages:
{passages}"""

_client: OpenAI | None = None


def mmss(ms: int) -> str:
    return f"{ms // 60000:02d}:{ms // 1000 % 60:02d}"


def yt_link(video_id: str, ms: int) -> str:
    return f"https://youtu.be/{video_id}?t={ms // 1000}"


def answer(question: str, hits: list[dict]) -> dict:
    """`hits` = retrieved passages, best first, each with text/start_ms/end_ms/video_id/score."""
    global _client
    t0 = time.perf_counter()
    base = {"question": question, "sources": hits, "cited": [], "invalid_citations": [],
            "cost_usd": 0.0}

    if not hits or hits[0]["score"] < MIN_SCORE:
        return {**base, "answer": "The video doesn't cover this.", "refused": "low_score",
                "latency_ms": round((time.perf_counter() - t0) * 1000)}

    passages = "\n\n".join(
        f"[{i}] ({mmss(h['start_ms'])}-{mmss(h['end_ms'])}) {h['text']}"
        for i, h in enumerate(hits, 1))
    _client = _client or OpenAI()
    resp = _client.chat.completions.create(
        model=ANSWER_MODEL, temperature=0,
        messages=[{"role": "user", "content": PROMPT.format(
            not_found=NOT_FOUND, question=question, passages=passages)}])
    text = resp.choices[0].message.content.strip()
    u = resp.usage
    cost = (u.prompt_tokens * PRICE_IN + u.completion_tokens * PRICE_OUT) / 1e6
    base["cost_usd"] = round(cost, 6)

    if NOT_FOUND in text:
        return {**base, "answer": "The video doesn't cover this.", "refused": "llm_not_found",
                "latency_ms": round((time.perf_counter() - t0) * 1000)}

    # Citation check: keep [n] only if passage n exists; link it to that passage's start.
    cited, invalid = set(), []

    def link(n: int) -> str:
        if not 1 <= n <= len(hits):
            invalid.append(n)
            return ""
        cited.add(n)
        h = hits[n - 1]
        ms = h.get("cite_ms", h["start_ms"])   # moments carry a pinpoint; chunks link to their start
        return f"[{mmss(ms)}]({yt_link(h['video_id'], ms)})"

    def group(m: re.Match) -> str:
        # "[3][4]" → "(13:56, 13:18)": adjacent links joined with ", " so they don't render
        # glued together as one strange time like "13:5613:18" (found in the demo).
        links = [x for x in (link(int(n)) for n in re.findall(r"\d+", m.group(0))) if x]
        return f" ({', '.join(links)})" if links else ""

    linked = re.sub(r"\s*\[\d+\](?:\s*\[\d+\])*", group, text).replace(" .", ".").replace(" ,", ",")
    return {**base, "answer": linked, "raw_answer": text, "refused": None,
            "cited": sorted(cited), "invalid_citations": invalid,
            "latency_ms": round((time.perf_counter() - t0) * 1000)}
