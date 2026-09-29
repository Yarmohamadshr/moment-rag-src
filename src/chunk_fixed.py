"""Part 1 baseline chunker: fixed-size token windows with overlap.

Glues whole caption cues together until a window holds ~CHUNK_TOKENS tokens, then starts
the next window ~OVERLAP_TOKENS back, so an idea sitting on a border lands whole in at
least one chunk. A cue is never split: cues are ~4 s long, so every chunk edge is a real
caption boundary with an exact timestamp (unlike the course code, which interpolates
per-word times).

Deliberately simple: it counts tokens and knows nothing about topics. That blindness is
what Part 2 (moments) is compared against.

Output: data/chunks/fixed.json
  [{"chunk_id", "video_id", "text", "start_ms", "end_ms", "n_tokens"}]

Run:  python -m src.chunk_fixed
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import tiktoken

ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPT_DIR = ROOT / "data" / "transcripts"
CHUNK_DIR = ROOT / "data" / "chunks"

CHUNK_TOKENS = 256    # same as the course code
OVERLAP_TOKENS = 64   # 25% of the window, same as the course's CHUNK_STRIDE = 0.25

ENC = tiktoken.get_encoding("cl100k_base")
NOISE = re.compile(r"^\[(music|applause|laughter)\]$", re.I)  # caption tags, not speech


def load_cues(video_id: str) -> tuple[dict, list[dict]]:
    data = json.loads((TRANSCRIPT_DIR / f"{video_id}.json").read_text())
    cues = [c for c in data["cues"] if not NOISE.match(c["text"])]
    return data, cues


def window_chunks(video_id: str, cues: list[dict],
                  size: int = CHUNK_TOKENS, overlap: int = OVERLAP_TOKENS) -> list[dict]:
    counts = [len(ENC.encode(c["text"])) for c in cues]
    chunks: list[dict] = []
    i = 0
    while i < len(cues):
        # Grow the window cue by cue until the next cue would overflow it.
        j, total = i, 0
        while j < len(cues) and total + counts[j] <= size:
            total += counts[j]
            j += 1
        if j == i:  # a single cue bigger than the window: take it alone
            total, j = counts[i], i + 1

        chunks.append({
            "chunk_id": f"{video_id}_f{len(chunks):03d}",
            "video_id": video_id,
            "text": " ".join(c["text"] for c in cues[i:j]),
            "start_ms": cues[i]["start_ms"],
            "end_ms": cues[j - 1]["end_ms"],
            "n_tokens": total,
        })
        if j >= len(cues):
            break

        # Next window starts at the latest cue that still leaves >= overlap tokens shared.
        k, shared = j, 0
        while k > i + 1 and shared < overlap:
            k -= 1
            shared += counts[k]
        i = k
    return chunks


def build(video_id: str = "LCEmiRjPEtQ") -> Path:
    _, cues = load_cues(video_id)
    chunks = window_chunks(video_id, cues)
    out = CHUNK_DIR / "fixed.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(chunks, indent=1))
    return out


if __name__ == "__main__":
    p = build()
    chunks = json.loads(p.read_text())
    print(f"{p.name}: {len(chunks)} chunks, "
          f"avg {sum(c['n_tokens'] for c in chunks) / len(chunks):.0f} tokens, "
          f"avg {sum(c['end_ms'] - c['start_ms'] for c in chunks) / len(chunks) / 1000:.0f} s")
