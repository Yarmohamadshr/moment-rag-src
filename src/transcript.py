"""Fetch a YouTube transcript and save it as timed cues.

Output: data/transcripts/<video_id>.json
  {"video_id", "title", "url", "source", "cues": [{"start_ms", "end_ms", "text"}]}

Same cue shape as the course's Moment_RAG corpus, so its ideas carry over directly.
Every cue keeps its timestamps: they are what lets a citation jump to the moment.

Run:  python -m src.transcript LCEmiRjPEtQ
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

from youtube_transcript_api import YouTubeTranscriptApi

TRANSCRIPT_DIR = Path(__file__).resolve().parent.parent / "data" / "transcripts"


def video_title(video_id: str) -> str:
    """Title via YouTube's public oEmbed endpoint (no API key needed)."""
    url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.load(r)["title"]


def fetch(video_id: str) -> Path:
    listing = YouTubeTranscriptApi().list(video_id)
    # Prefer human captions; fall back to auto-generated. Say which one we got.
    try:
        t = listing.find_manually_created_transcript(["en"])
    except Exception:
        t = listing.find_generated_transcript(["en"])
    raw = t.fetch()

    cues = []
    for s in raw:
        text = " ".join(s.text.split())  # auto captions contain line breaks
        if not text:
            continue
        start = round(s.start * 1000)
        cues.append({"start_ms": start, "end_ms": start + round(s.duration * 1000), "text": text})

    # Auto captions "roll up": each cue's end runs past the next cue's start (1134 of
    # 1139 cues on the first video). Clip, or every chunk's time range gets inflated.
    for a, b in zip(cues, cues[1:]):
        a["end_ms"] = min(a["end_ms"], b["start_ms"])

    out = TRANSCRIPT_DIR / f"{video_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "video_id": video_id,
        "title": video_title(video_id),
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "source": "auto-generated" if t.is_generated else "manual",
        "cues": cues,
    }, indent=1))
    return out


if __name__ == "__main__":
    print(fetch(sys.argv[1] if len(sys.argv) > 1 else "LCEmiRjPEtQ"))
