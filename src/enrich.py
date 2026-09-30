"""Part 2, step 2: enrich each moment with LLM metadata, once, at ingest time.

For every moment, one gpt-4o-mini call returns:
  - summary:   2-3 clean sentences (the captions are messy; a clean summary embeds better)
  - questions: 4-6 questions a viewer might ask that this moment answers (HyDE at ingest,
               like the course's metadata.py: a user's question matches a stored question)
  - keywords:  names and terms, SPELLED CORRECTLY ("Karpathy", not the captions' "Carpathy"),
               so keyword search (BM25) can find them
  - kind:      one label from KINDS (for an optional filter)

Safety rule: these fields are used ONLY to find moments. The answer LLM still reads the
original transcript text, so a mistake here can mis-rank a moment but can never become a
"fact" in an answer.

Output (cached; a moment that already has a summary is skipped):
  data/moments/moments_enriched.json

Run:  python -m src.enrich
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

from openai import OpenAI

from .answer import mmss
from .moments import MOMENT_DIR, segment

ENRICH_MODEL = "gpt-4o-mini"
KINDS = ["intro", "definition", "analogy", "story", "example", "advice", "prediction",
         "conclusion", "other"]
PRICE_IN, PRICE_OUT = 0.15, 0.60   # USD per 1M tokens, gpt-4o-mini

PROMPT = """This is one moment ({start}-{end}) from Andrej Karpathy's talk "Software Is Changing (Again)".
The transcript is auto-generated: names and terms may be misspelled (e.g. "Carpathy" = Karpathy,
"Enthropic" = Anthropic).

Title: {title}
Transcript:
{text}

Return JSON with exactly these keys:
- "summary": 2-3 sentences stating what is said here, in plain English. Only what is said.
  Start with the idea itself, not with "Andrej Karpathy discusses" or "The speaker".
- "questions": 4-6 different questions a viewer might ask that THIS moment answers. Vary the
  wording; include at least one that does not reuse the speaker's exact phrases.
- "keywords": 5-12 names, products, companies and technical terms mentioned, spelled correctly.
- "kind": one of {kinds}."""

_client: OpenAI | None = None


def clean(data: dict) -> dict:
    """Keep only well-formed fields; never trust the LLM's JSON shape."""
    strs = lambda xs: [x.strip() for x in xs if isinstance(x, str) and x.strip()] if isinstance(xs, list) else []
    kind = data.get("kind")
    return {
        "summary": data.get("summary", "").strip() if isinstance(data.get("summary"), str) else "",
        "questions": strs(data.get("questions"))[:6],
        "keywords": strs(data.get("keywords"))[:12],
        "kind": kind if kind in KINDS else "other",
    }


def enrich_one(m: dict) -> tuple[dict, float]:
    global _client
    _client = _client or OpenAI()
    resp = _client.chat.completions.create(
        model=ENRICH_MODEL, temperature=0, response_format={"type": "json_object"},
        messages=[{"role": "user", "content": PROMPT.format(
            start=mmss(m["start_ms"]), end=mmss(m["end_ms"]), title=m["title"],
            text=m["text"], kinds=", ".join(KINDS))}])
    u = resp.usage
    cost = (u.prompt_tokens * PRICE_IN + u.completion_tokens * PRICE_OUT) / 1e6
    return {**m, **clean(json.loads(resp.choices[0].message.content))}, cost


def enrich(force: bool = False) -> list[dict]:
    out = MOMENT_DIR / "moments_enriched.json"
    moments = json.loads(out.read_text()) if out.exists() and not force else segment()
    todo = [i for i, m in enumerate(moments) if force or not m.get("summary")]
    cost = 0.0
    with ThreadPoolExecutor(max_workers=8) as pool:   # the 14 calls are independent
        for i, (m, c) in zip(todo, pool.map(enrich_one, [moments[i] for i in todo])):
            moments[i], cost = m, cost + c
    out.write_text(json.dumps(moments, indent=1))
    print(f"enriched {len(todo)} moments, ${cost:.4f}")
    return moments


if __name__ == "__main__":
    for m in enrich():
        print(f"\n{mmss(m['start_ms'])} [{m['kind']}] {m['title']}\n  {m['summary']}"
              f"\n  Q: {m['questions'][:2]}\n  K: {m['keywords']}")
