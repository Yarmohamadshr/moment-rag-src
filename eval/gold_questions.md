# Gold questions — the test set for baseline vs Moment RAG

Written from the transcript **before** looking at either system's answers, so neither system can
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
| 2 | Which famous quote does he use to compare LLMs to a public utility? | 06:17–07:20 | simple | Andrew Ng's "AI is the new electricity": labs spend capex like building a grid, opex to serve it, metered per token |
| 3 | What happens to the world when the top LLMs go down? | 07:20–07:58 | simple | an "intelligence brownout": the planet gets dumber |
| 4 | Which movie character does he use to describe LLMs' huge memory? | 15:36–16:06 | simple | Rain Man (Dustin Hoffman), who could memorize a phone book |
| 5 | What kinds of silly mistakes show that LLM intelligence is uneven? | 16:06–16:38 | simple | "jagged intelligence": saying 9.11 > 9.9, two Rs in strawberry |
| 6 | Why can't an LLM learn on the job like a new coworker, and which movies illustrate it? | 16:38–17:39 | simple | no consolidation over time (anterograde amnesia); context window = working memory; Memento and 50 First Dates |
| 7 | How did the self-driving software at Tesla change as the neural network improved? | 04:25–05:45 | simple | the neural net grew and C++ (1.0) code was deleted; 2.0 "ate through" the stack |
| 8 | What was the hardest part of building his restaurant menu app? | 32:10–33:13 | simple | not the code: auth, payments, domain, deployment took a week of clicking in the browser |
| 9 | What file can a website add to explain itself to LLMs? | 34:15–34:45 | simple | an llm.txt markdown file, like robots.txt for crawlers |
| 10 | What does he say about the Model Context Protocol? | 36:18–36:35 | exact | a protocol from Anthropic for speaking directly to agents |
| 11 | In what ways are LLMs like operating systems? | 08:53–12:29 | span | closed vs open source (Windows/Mac vs Linux ~ Llama); LLM = CPU, context = memory; apps run on any LLM; 1960s-style time-sharing; chat = terminal, no GUI yet |
| 12 | How can users control how much an AI tool does on its own? | 20:15–21:49 | span | the "autonomy slider": Cursor from tab-complete to full agent; Perplexity from quick search to deep research |
| 13 | How should we work with AI so that checking its output stays fast? | 21:49–24:54 | span | speed up verification with GUIs; keep the AI "on the leash"; small incremental diffs; concrete prompts |
| 14 | What did his first self-driving ride teach him about AI agents? | 25:56–27:45 | span | a perfect 2013 Waymo demo, yet 12 years later driving isn't solved; so it's the "decade of agents", not the year; humans in the loop |
| 15 | What does Karpathy say about quantum computing? | — | none | not in the video, should refuse |
| 16 | Which programming language does he recommend beginners learn first? | — | none | not in the video, should refuse (a trap: he talks about English, Python and Swift, but recommends none) |
