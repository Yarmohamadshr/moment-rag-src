# Moment RAG — answers from a talk that jump to the exact moment

Ask a question about a 39-minute YouTube talk and get a grounded answer whose citations are
**clickable timestamps that jump to where it's said**. Two retrieval designs, built on the same
transcript and compared on a hand-made test set:

- **Baseline:** classic semantic search over fixed 1-minute transcript chunks.
- **Moment RAG:** the talk is split into **moments** (one complete idea each, 1.5–5 min),
  searched with four signals fused by RRF, and every citation is **pinpointed** to the best
  30 seconds inside its moment.

🎥 **5-minute walkthrough:** https://www.loom.com/share/1bdda485498b4979acf73fd5c49068d1 · 📊 **Slides:** [`docs/moment-rag-slides.pdf`](docs/moment-rag-slides.pdf)

Corpus: Andrej Karpathy, [*Software Is Changing (Again)*](https://www.youtube.com/watch?v=LCEmiRjPEtQ)
(YC AI Startup School), YouTube auto-generated captions only.

**Result in one line:** both designs find the right place equally often, but Moment RAG's first
citation lands a median **2.6 s** from where the answer starts, versus **16.3 s** for the
baseline, at 1.5× the answer cost.

![Moment RAG retrieval evaluation: same retrieval coverage, with more precise citation landing](docs/moment-rag-linkedin.png)

---

## The problem

Fixed-size chunking cuts a talk wherever the token count runs out. In this talk, the definition
of *Software 3.0* starts at **03:19**, right at the border of two chunks: the best chunk ranked
**#5**, and a citation link to a chunk start can open the video up to a minute before the point.
For video, the citation **is** the user experience: a click should play the moment, not the
minute around it.

## What I built

```
                 YouTube captions (1,139 cues, ~4 s each)
                                │
         ┌──────────────────────┴───────────────────────┐
   BASELINE                                        MOMENT RAG
   fixed 256-token windows,                        30 s units ──► LLM finds 14 moments
   64-token overlap (52 chunks)                    (one call, validated in code)
         │                                                │
   dense vectors (Qdrant)                          enrich: summary, questions it answers,
         │                                         correctly spelled keywords
   top 5 chunks                                           │
         │                                         4 judges rank the moments:
         │                                         dense · BM25 · stored questions · best 30 s unit
         │                                         ──► RRF ──► top 3 moments + pinpoint
         └──────────────────────┬───────────────────────┘
                                ▼
          SAME answer step: grounded prompt (gpt-4o-mini) → citation check in code
          → each [n] becomes a YouTube link to that second  ·  "not covered" → refusal
```

Both systems share the embedding model, the answer model, the prompt and the citation check,
so the comparison measures **retrieval only**.

## Engineering decisions

| Decision | Why |
|---|---|
| **Whole cues are never split** when chunking | Every chunk edge is a real caption boundary with an exact timestamp, so no word times have to be guessed. |
| **Auto-caption times clipped** | Captions "roll up": 1,134 of 1,139 cues overlapped the next one. Without clipping, every chunk's time range would be inflated. |
| **An LLM finds moments, code checks it** | Topic-shift chunkers cap at ~1 min; a real idea in a talk runs 2–5 min. The LLM returns only *start* units and titles; code validates order, range and minimum length and derives the ends, so moments can't overlap or leave gaps. |
| **Enrichment is used to find, never to answer** | Summaries, questions and keywords are LLM-written and can be wrong. They only affect ranking; the answer model reads the original transcript, so a bad summary can't become a "fact". |
| **Corrected keywords for keyword search** | The captions say "Carpathy" and "Enthropic": a keyword search for the real names finds nothing. The enrichment's correctly spelled keywords fix that for BM25. |
| **Small-to-big: a "best 30 s unit" judge** | A moment's single vector averages 4 minutes of talk, so a 15-second mention (the Model Context Protocol) is diluted: the right moment ranked #5 on meaning. Scoring each moment by its best 30 s unit ranks it #1. Search small, answer with the whole moment. |
| **RRF in Python, not inside the database** | Every judge's ranking stays visible, which is what made the dilution problem diagnosable. A judge that returns nothing gives 0 points (found when an off-topic test crashed it). |
| **Two refusal paths** | A cheap score gate refuses clearly off-topic questions with no LLM call; the model's `NOT_FOUND` marker catches near-topic ones. Scores alone can't do it: an off-topic question scored 0.47, a real one 0.33. |
| **Citations checked in code** | `[n]` outside the retrieved range is removed and reported; adjacent citations are grouped so they don't render as one strange time. |
| **Everything cached on disk** | Embeddings are keyed by text hash; moments and enrichment are saved. A rerun costs $0; a full evaluation run costs about $0.04. |

## Results

16 gold questions written from the transcript, each with the time range where the answer is
(8 simple facts, 5 ideas that span minutes, 1 exact term, 2 not in the talk).
Answer quality judged by gpt-4o, a different model from the one writing the answers.
Reproduce with `python -m eval.compare` → [`reports/compare.md`](reports/compare.md).

| Metric | Baseline | Moment RAG |
|---|---|---|
| Right place ranked first (hit@1) | 13/14 | 13/14 |
| Right place in top 3 (hit@3) | 14/14 | 14/14 |
| MRR | 0.952 | 0.964 |
| Answer score (0–2 each) | 24/28 | **25/28** |
| Score on ideas that span minutes | 8/10 | **9/10** |
| Refused questions the talk doesn't cover | 2/2 | 2/2 |
| First citation inside the right range | 12/14 | **13/14** |
| **Citation offset from the true start (median)** | 16.3 s | **2.6 s** |
| Context sent to the answer model | 1,239 tokens | 2,166 tokens |
| Answer cost, all 16 questions | $0.0041 | $0.0063 |
| Latency per question (median) | 1.6 s | 1.7 s |

Moments keep ideas whole: **12 of 14** gold answers fit inside a single moment, versus **3 of 14**
inside a single fixed chunk.

### What the numbers say

- **The clear win is citation precision.** A typical moment link lands within seconds of the
  point; a typical chunk link lands 16 s away.
- **Answer quality is nearly a tie.** The one difference is the longest idea in the set (the
  "LLMs as operating systems" analogy, 3.5 minutes), where 1-minute slices missed parts. That is
  the expected advantage, but one question is not proof.
- **Finding the right place is a tie.** On one talk with direct questions, plain chunks already
  do well.
- **4 of the lost points (2 per system) come from the captions, not retrieval:** answers
  repeated "lm.txt" and "Enthropic" faithfully. Being faithful to the transcript and being
  correct for the user pull in different directions here.

### Limitations

- 16 questions on one video: differences of one or two points are within noise.
- The "best unit" judge was added after seeing the first results, so the test set served as a
  development set, not a held-out one.
- Moment boundaries can only fall between 30 s units; two moments start ~30 s late because a
  unit held the end of one idea and the start of the next.
- One pinpoint picked the wrong 30 s inside the right moment (95 s off).
- An LLM judge has its own biases (it is strict about "added details").

## Demo

```bash
streamlit run app.py        # → http://localhost:8501
```

Ask a question (or pick a test one): both systems answer side by side. Each source has a **▶**
button that jumps the embedded video to that second, and the Moment RAG column shows how each
moment was found (every judge's rank, the RRF points, the pinpoint).

## Run it

```bash
conda create -n moment-rag python=3.11 && conda activate moment-rag
pip install -r requirements.txt
echo "OPENAI_API_KEY=sk-..." > .env

python -m src.baseline "What does Karpathy mean by Software 3.0?"     # Part 1
python -m src.moment_rag "What does he say about the Model Context Protocol?"   # Part 2
python -m eval.retrieval_check     # retrieval only, ~$0.001
python -m eval.compare             # full comparison with the judge, ~$0.04
streamlit run app.py               # side-by-side demo
```

The transcript, chunks, moments and embeddings are committed, so nothing is rebuilt (and nothing
is paid for) unless the inputs change. To start over from the video:
`python -m src.transcript LCEmiRjPEtQ`, then delete `data/chunks`, `data/moments` and
`data/embeddings`.

## Project layout

```
src/
  transcript.py      fetch YouTube captions → timed cues (clips rolled-up caption times)
  chunk_fixed.py     baseline: 256-token windows, 64-token overlap, whole cues
  embed.py           OpenAI text-embedding-3-large @ 1024, cached by text hash
  store.py           in-memory Qdrant dense index (baseline)
  moments.py         LLM segmentation into moments, validated in code
  enrich.py          summary / questions / keywords / kind per moment
  moment_store.py    4 judges (dense, BM25, questions, units) → RRF → pinpoint
  answer.py          shared grounded answer + citation check + timestamp links
  baseline.py        Part 1 pipeline
  moment_rag.py      Part 2 pipeline
eval/
  gold_questions.md  16 questions with answer time ranges
  retrieval_check.py hit@1 / hit@3 / pinpoint, both systems
  compare.py         full comparison incl. LLM judge → reports/
app.py               Streamlit side-by-side demo
data/                transcript, readable transcript, chunks, moments, embeddings
reports/             compare.md (tables) and compare.json (every answer + judge reason)
```

## Credit

Built as a project in an agent-engineering bootcamp. The idea of moment-level video RAG and a
reference implementation (hybrid dense + BM25 + question vectors fused with RRF, cross-encoder
re-ranking, cited synthesis) were provided by the course on a different corpus. This repository,
its baseline, the moment segmentation and pinpointing, the units judge, the test set and the
evaluation are my own work, written with Claude Code as a coding assistant.


## Usage and copyright

Copyright © 2026 Sahar Yarmohammadtoosky. All rights reserved.

This repository is publicly available for portfolio review and educational inspection. No permission is granted to copy, redistribute, publish, or use the source code commercially without written authorization.
