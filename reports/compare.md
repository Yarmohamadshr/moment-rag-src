# Baseline vs Moment RAG — results

16 gold questions (14 answerable + 2 not in the talk). Same embedding model, same answer model (gpt-4o-mini) and prompt; judge = gpt-4o.

| Metric | Baseline (fixed chunks) | Moment RAG |
|---|---|---|
| hit@1 (right place ranked first) | 13/14 | 13/14 |
| hit@3 | 14/14 | 14/14 |
| MRR | 0.952 | 0.964 |
| Answer score (judge, 0-2 each) | 24/28 | 25/28 |
| Fully correct answers | 10/14 | 11/14 |
| Score on `span` questions | 8/10 | 9/10 |
| Refused the 2 off-topic questions | 2/2 | 2/2 |
| First citation inside the gold range | 12/14 | 13/14 |
| Citation offset from true start (median / mean) | 16.3 s / 26.6 s | 2.6 s / 24.3 s |
| Context sent to the answer LLM (avg tokens) | 1239 | 2166 |
| Answer cost (all 16) | $0.0041 | $0.0063 |
| Latency per question (median) | 1616 ms | 1652 ms |

## Per question

| # | type | gold | baseline: score · cite · offset | moment: score · cite · offset |
|---|---|---|---|---|
| 1 | span | 03:14–04:25 | 2 · 02:25 · 49 s | 2 · 03:09 · 4 s |
| 2 | simple | 06:17–07:20 | 2 · 06:23 · 7 s | 2 · 07:52 · 95 s |
| 3 | simple | 07:20–07:58 | 2 · 07:14 · 6 s | 2 · 07:20 · 1 s |
| 4 | simple | 15:36–16:06 | 2 · 15:28 · 8 s | 2 · 15:36 · 0 s |
| 5 | simple | 16:06–16:38 | 2 · 16:11 · 6 s | 2 · 16:06 · 0 s |
| 6 | simple | 16:38–17:39 | 2 · 16:55 · 18 s | 2 · 16:38 · 1 s |
| 7 | simple | 04:25–05:45 | 2 · 04:52 · 28 s | 2 · 04:43 · 18 s |
| 8 | simple | 32:10–33:13 | 2 · 31:35 · 34 s | 2 · 32:10 · 0 s |
| 9 | simple | 34:15–34:45 | 1 · 34:00 · 15 s | 1 · 34:15 · 0 s |
| 10 | exact | 36:18–36:35 | 1 · 36:19 · 2 s | 1 · 36:18 · 0 s |
| 11 | span | 08:53–12:29 | 1 · 10:07 · 74 s | 2 · 09:56 · 63 s |
| 12 | span | 20:15–21:49 | 1 · 21:17 · 62 s | 1 · 21:17 · 62 s |
| 13 | span | 21:49–24:54 | 2 · 22:41 · 52 s | 2 · 22:51 · 63 s |
| 14 | span | 25:56–27:45 | 2 · 26:09 · 13 s | 2 · 26:27 · 31 s |
| 15 | none | — | 2 · — ·  | 2 · — ·  |
| 16 | none | — | 2 · — ·  | 2 · — ·  |
