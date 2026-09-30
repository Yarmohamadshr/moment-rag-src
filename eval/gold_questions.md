# Gold questions — the test set for baseline vs Moment RAG

Written by hand, **before** looking at either system's answers, so neither system can
bias the test. Each row says where in the video the answer really is. The comparison
script (Day 4) reads this table and checks whether each system retrieves and cites
that time range.

**How to fill it in**
- Find answers in `data/transcript_readable.md` (timestamps every ~30 s) or on YouTube.
- `start–end` = the stretch of the talk that answers the question, as `mm:ss–mm:ss`.
  Generous is fine (±15 s). Leave it `—` for questions the video doesn't answer.
- `type`:
  - `simple`: one fact, said in one place (~8 of these)
  - `span`: an idea explained over 2–3+ minutes (~4): **where moments should win**
  - `none`: not in the video, the right answer is a refusal (~2)
  - `exact`: uses an exact name or term (~1)
- `expected` = a few words of the right answer, so the LLM judge can check correctness.

| # | question | start–end | type | expected |
|---|---|---|---|---|
| 1 | What does Karpathy mean by Software 3.0? | 03:14–04:25 | span | prompts written in English are the programs; LLMs are the new computer |
| 2 |  |  |  |  |
| 3 |  |  |  |  |
| 4 |  |  |  |  |
| 5 |  |  |  |  |
| 6 |  |  |  |  |
| 7 |  |  |  |  |
| 8 |  |  |  |  |
| 9 |  |  |  |  |
| 10 |  |  |  |  |
| 11 |  |  |  |  |
| 12 |  |  |  |  |
| 13 |  |  |  |  |
| 14 |  |  |  |  |
| 15 |  |  |  |  |
