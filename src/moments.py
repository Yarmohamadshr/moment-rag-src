"""Part 2, step 1: split the talk into MOMENTS — self-contained ideas, 1–5 minutes each.

Why not the course's semantic.py? Its topic-shift cuts are capped at 256 tokens (~1 min
of speech), shorter than a real idea in a talk. Here an LLM reads the whole talk once and
decides where each idea starts; code then checks its answer.

  1. Group cues into ~30 s UNITS (the same paragraphs as data/transcript_readable.md).
  2. One LLM call over all units with their timestamps → [{start_unit, title}].
  3. Validate: starts sorted and unique, first = 0, all in range; moments shorter than
     MIN_MOMENT_S merge into the previous one. Each moment ends where the next starts,
     so moments can't overlap or leave gaps (every second of the talk is in exactly one).

Output (cached; delete it to re-segment): data/moments/moments.json
  [{"moment_id", "video_id", "title", "text", "start_ms", "end_ms", "n_tokens",
    "units": [{"start_ms", "end_ms", "text"}]}]     ← units kept for pinpointing later

Run:  python -m src.moments
"""
from __future__ import annotations

import json
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from .answer import mmss
from .chunk_fixed import ENC, load_cues

ROOT = Path(__file__).resolve().parent.parent
MOMENT_DIR = ROOT / "data" / "moments"
load_dotenv(ROOT / ".env")

SEGMENT_MODEL = "gpt-4o"     # one call per video; quality matters more than cost here
UNIT_S = 30                  # unit length in seconds
MIN_MOMENT_S = 45            # shorter moments are merged into the previous one

PROMPT = """Below is the transcript of a talk, split into numbered units of about 30 seconds.
The transcript is auto-generated (misspellings, filler words).

Split the talk into MOMENTS. A moment is one self-contained idea, story, example or argument
that a viewer could watch on its own and understand. Typical length: 1 to 5 minutes
(2 to 10 units). Start a new moment where the speaker moves to a new idea.

Return JSON: {{"moments": [{{"start_unit": <int>, "title": "<5-10 word title>"}}, ...]}}
- The first moment starts at unit 0; start_units increase; every unit belongs to a moment.
- Titles should name the idea specifically (e.g. "Software 3.0: prompts are programs in English"),
  using correct spellings of names.

Units:
{units}"""


def make_units(cues: list[dict], unit_s: int = UNIT_S) -> list[dict]:
    units, cur = [], []
    for c in cues:
        cur.append(c)
        if c["end_ms"] - cur[0]["start_ms"] >= unit_s * 1000:
            units.append(cur)
            cur = []
    if cur:
        units.append(cur)
    return [{"start_ms": u[0]["start_ms"], "end_ms": u[-1]["end_ms"],
             "text": " ".join(c["text"] for c in u)} for u in units]


def validate_starts(raw: list[dict], n_units: int, units: list[dict]) -> list[tuple[int, str]]:
    """LLM output → clean [(start_unit, title)]: in range, sorted, unique, first = 0,
    no moment shorter than MIN_MOMENT_S."""
    starts: dict[int, str] = {}
    for m in raw:
        s = m.get("start_unit")
        if isinstance(s, int) and 0 <= s < n_units and s not in starts:
            starts[s] = str(m.get("title", "")).strip() or f"Moment at unit {s}"
    if 0 not in starts:
        starts[0] = "Introduction"
    ordered = sorted(starts.items())

    merged: list[tuple[int, str]] = []
    for i, (s, title) in enumerate(ordered):
        end_unit = ordered[i + 1][0] - 1 if i + 1 < len(ordered) else n_units - 1
        dur_s = (units[end_unit]["end_ms"] - units[s]["start_ms"]) / 1000
        if merged and dur_s < MIN_MOMENT_S:
            continue  # too short: its units stay with the previous moment
        merged.append((s, title))
    return merged


def build_moments(video_id: str, units: list[dict], starts: list[tuple[int, str]]) -> list[dict]:
    moments = []
    for i, (s, title) in enumerate(starts):
        e = starts[i + 1][0] if i + 1 < len(starts) else len(units)
        us = units[s:e]
        text = " ".join(u["text"] for u in us)
        moments.append({
            "moment_id": f"{video_id}_m{i:02d}",
            "video_id": video_id,
            "title": title,
            "text": text,
            "start_ms": us[0]["start_ms"],
            "end_ms": us[-1]["end_ms"],
            "n_tokens": len(ENC.encode(text)),
            "units": us,
        })
    return moments


def segment(video_id: str = "LCEmiRjPEtQ", force: bool = False) -> list[dict]:
    out = MOMENT_DIR / "moments.json"
    if out.exists() and not force:
        return json.loads(out.read_text())

    _, cues = load_cues(video_id)
    units = make_units(cues)
    listing = "\n".join(f"[{i}] ({mmss(u['start_ms'])}) {u['text']}" for i, u in enumerate(units))
    resp = OpenAI().chat.completions.create(
        model=SEGMENT_MODEL, temperature=0, response_format={"type": "json_object"},
        messages=[{"role": "user", "content": PROMPT.format(units=listing)}])
    raw = json.loads(resp.choices[0].message.content).get("moments", [])

    moments = build_moments(video_id, units, validate_starts(raw, len(units), units))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(moments, indent=1))
    return moments


if __name__ == "__main__":
    ms = segment()
    for m in ms:
        print(f"{mmss(m['start_ms'])}-{mmss(m['end_ms'])}  "
              f"{(m['end_ms'] - m['start_ms']) / 60000:4.1f} min  {m['n_tokens']:4d} tok  {m['title']}")
    print(f"\n{len(ms)} moments")
