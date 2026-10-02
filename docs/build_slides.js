// Moment RAG deck — 10 slides, structured (theme + layouts + sections).
const pptxgen = require("pptxgenjs");
const path = require("path");
// Built with pptxgenjs + the apply_theme helper from Claude Code's pptx skill (NODE_PATH=…/node_modules node build_slides.js)
const { applyTheme } = require(process.env.APPLY_THEME || "./apply_theme.js");

const OUT = process.argv[2] || "moment-rag-slides.pptx";
const HEX = { ink: "161A33", red: "E5484D", slate: "8A90A6", muted: "5B6178", light: "F3F4F7", white: "FFFFFF", line: "DADDE6" };
const THEME = {
  name: "Moment RAG", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "1B1E2B", lt1: HEX.white, dk2: HEX.ink, lt2: HEX.light,
    accent1: HEX.red, accent2: HEX.slate, accent3: HEX.muted, accent4: "2E3558",
    accent5: "F7C8CA", accent6: "C9CCD8", hlink: HEX.red, folHlink: HEX.muted },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";               // 10 x 5.625 in
pres.title = "Moment RAG: answers that jump to the moment";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE_DARK", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.75, w: 8.8, h: 1.65,
      fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.5, w: 8.8, h: 0.8,
      fontSize: 18, color: C.accent6, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  margin: [0.5, 0.5, 0.55, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.28, w: 9.0, h: 0.62,
      fontSize: 28, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Moment RAG  ·  Karpathy, Software Is Changing (Again)",
      options: { x: 0.5, y: 5.22, w: 6, h: 0.25, fontSize: 9, color: C.accent2, margin: 0 } } },
  ],
  slideNumber: { x: 9.1, y: 5.2, w: 0.4, h: 0.25, fontSize: 9, color: C.accent2, align: "right" },
});

// ---------- helpers ----------
const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontSize: 14, color: C.text1, ...o });
function pill(s, label, x, y, opts = {}) {   // the timestamp motif
  const w = opts.w || 0.95, h = opts.h || 0.32;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.16,
    fill: { color: opts.fill || C.accent1 }, line: { type: "none" }, objectName: `pill ${label}` });
  s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: x + 0.16, y: y + h / 2 - 0.065, w: 0.13, h: 0.12, rotate: 90,
    fill: { color: opts.color || C.background1 }, line: { type: "none" }, objectName: `play ${label}` });
  T(s, label, { x: x + 0.3, y, w: w - 0.38, h, fontSize: opts.size || 12, bold: true, align: "center", valign: "middle",
    color: opts.color || C.background1 });
}
function card(s, x, y, w, h, fill, name) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill },
    line: { type: "none" }, objectName: name,
    shadow: { type: "outer", color: "000000", opacity: 0.12, blur: 6, offset: 2, angle: 90 } });
}
function flow(s, steps, y, opts = {}) {      // boxes joined by arrows
  const n = steps.length, gap = 0.22, x0 = 0.5, W = 9.0;
  const w = (W - gap * (n - 1)) / n, h = opts.h || 0.95;
  steps.forEach((st, i) => {
    const x = x0 + i * (w + gap);
    const hot = opts.hot && opts.hot.includes(i);
    card(s, x, y, w, h, hot ? C.accent1 : C.background2, `step ${i + 1}`);
    T(s, [{ text: st[0], options: { bold: true, fontSize: 12, breakLine: true } },
          { text: st[1] || "", options: { fontSize: 10 } }],
      { x: x + 0.08, y: y + 0.06, w: w - 0.16, h: h - 0.12, valign: "middle", align: "center",
        color: hot ? C.background1 : C.text2 });
    if (i < n - 1) s.addShape(pres.shapes.RIGHT_TRIANGLE ? pres.shapes.ISOSCELES_TRIANGLE : pres.shapes.ISOSCELES_TRIANGLE,
      { x: x + w + 0.05, y: y + h / 2 - 0.07, w: 0.12, h: 0.14, rotate: 90, fill: { color: C.accent2 },
        line: { type: "none" }, objectName: `arrow ${i + 1}` });
  });
}
function bullets(s, items, o) {
  T(s, items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
    { fontSize: 13, paraSpaceAfter: 6, color: C.text1, valign: "top", ...o });
}
function stat(s, big, label, x, y, w, color) {
  T(s, big, { x, y, w, h: 0.62, fontSize: 36, bold: true, color: color || C.accent1 });
  T(s, label, { x, y: y + 0.62, w, h: 0.45, fontSize: 11, color: C.accent3, valign: "top" });
}

// ---------- 1. title ----------
pres.addSection({ title: "Intro" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Intro" });
s.addText("Moment RAG", { placeholder: "title" });
s.addText("Answers from a 39-minute YouTube talk whose citations jump to the exact moment, compared with a classic semantic-search baseline",
  { placeholder: "body" });
pill(s, "03:19", 0.6, 3.75, { w: 1.05 }); pill(s, "16:06", 1.8, 3.75, { w: 1.05 }); pill(s, "36:18", 3.0, 3.75, { w: 1.05 });
T(s, "github.com/Yarmohamadshr/moment-rag", { x: 0.6, y: 4.85, w: 6, h: 0.3, fontSize: 12, color: C.accent6 });
s.addNotes("Hi. This project asks: how do you answer questions about a long video so that the citation takes you to the exact moment it is said? I built two systems on the same transcript, a classic semantic-search baseline and a Moment RAG, and measured them against each other.");

// ---------- 2. the video ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Intro" });
s.addText("The video: one talk, messy captions, many ideas", { placeholder: "title" });
card(s, 0.5, 1.15, 4.1, 3.75, C.text2, "video card");
s.addShape(pres.shapes.OVAL, { x: 2.15, y: 1.75, w: 0.8, h: 0.8, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "play button" });
s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: 2.43, y: 1.98, w: 0.3, h: 0.34, rotate: 90, fill: { color: C.background1 }, line: { type: "none" }, objectName: "play icon" });
T(s, "Andrej Karpathy\nSoftware Is Changing (Again)", { x: 0.75, y: 2.75, w: 3.6, h: 0.75, fontSize: 18, bold: true, color: C.background1, align: "center" });
T(s, "YC AI Startup School  ·  39.4 min\n1,139 auto-generated caption cues  ·  8,255 words", { x: 0.75, y: 3.55, w: 3.6, h: 0.6, fontSize: 11, color: C.accent6, align: "center" });
T(s, "youtube.com/watch?v=LCEmiRjPEtQ", { x: 0.75, y: 4.35, w: 3.6, h: 0.3, fontSize: 10, color: C.accent2, align: "center" });
const why = [
  ["14 distinct ideas", "Software 1.0/2.0/3.0, LLMs as utilities and operating systems, partial autonomy, vibe coding, building for agents"],
  ["Ideas that span minutes", "Several explanations run 2–4 minutes: exactly where fixed-size chunks cut ideas apart"],
  ["Realistic, messy input", "Auto captions only: little punctuation, \"uh\", and \"Carpathy\" / \"Enthropic\" misspellings"],
  ["A topic I can judge", "AI engineering, so I can write test questions and check answers myself"],
];
why.forEach(([h, d], i) => {
  const y = 1.15 + i * 0.95;
  s.addShape(pres.shapes.OVAL, { x: 4.95, y: y + 0.06, w: 0.36, h: 0.36, fill: { color: C.accent1 }, line: { type: "none" }, objectName: `reason dot ${i + 1}` });
  T(s, String(i + 1), { x: 4.95, y: y + 0.06, w: 0.36, h: 0.36, fontSize: 12, bold: true, color: C.background1, align: "center", valign: "middle" });
  T(s, [{ text: h, options: { bold: true, fontSize: 14, breakLine: true } }, { text: d, options: { fontSize: 11, color: C.accent3 } }],
    { x: 5.5, y, w: 4.0, h: 0.85, valign: "top" });
});
s.addNotes("I chose Karpathy's 'Software Is Changing (Again)'. It packs about 14 distinct ideas into 39 minutes, several explanations run for 2 to 4 minutes, which is where fixed chunks break, and it only has auto-generated captions, so the input is realistically messy: little punctuation and misspelled names. And it's my field, so I can judge the answers.");

// ---------- 3. the course codebase ----------
pres.addSection({ title: "Codebase" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Codebase" });
s.addText("The reference Moment RAG codebase: how it works", { placeholder: "title" });
T(s, "A query-side pipeline over 10 podcast episodes (962 pre-built chunks)", { x: 0.5, y: 0.95, w: 9, h: 0.3, fontSize: 12, color: C.accent3 });
flow(s, [["Guardrail", "blocks abuse"], ["Self-query", "LLM → filters"], ["Decompose", "2–4 sub-queries"],
         ["Hybrid search", "dense · BM25 · HyDE\nfused with RRF"], ["Re-rank", "cross-encoder,\ntop 50"], ["Cited answer", "streamed, [n]\n→ timestamp"]],
     1.4, { h: 1.05, hot: [3] });
const cols = [
  ["What I reused as ideas", ["Hybrid retrieval with RRF (rank-based fusion)", "HyDE at ingest: store the questions a passage answers", "Pre-built, cached index: pay for embeddings once"]],
  ["What I noticed", ["A \"moment\" is just a chunk + its time range", "No check that cited [n] exist or support the claim", "Roll-up by video: with ONE video, only 3 citations"]],
];
cols.forEach(([h, items], i) => {
  const x = 0.5 + i * 4.6;
  card(s, x, 2.75, 4.4, 1.8, C.background2, `col ${i + 1}`);
  T(s, h, { x: x + 0.2, y: 2.88, w: 4.0, h: 0.35, fontSize: 15, bold: true, color: i ? C.accent1 : C.text2 });
  bullets(s, items, { x: x + 0.2, y: 3.3, w: 4.0, h: 1.2, fontSize: 12 });
});
s.addNotes("The provided codebase is a query-side pipeline: guardrail, self-query filters, decomposition into sub-queries, hybrid retrieval with dense, BM25 and HyDE question vectors fused by RRF, a cross-encoder re-rank, and a cited, streamed answer. Three things I noticed: a 'moment' there is just a chunk with its time range, nothing verifies the citations, and its roll-up by video would leave only three citations for a single video.");

// ---------- 4. baseline ----------
pres.addSection({ title: "Build" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Build" });
s.addText("Part 1: baseline semantic-search RAG", { placeholder: "title" });
flow(s, [["Captions", "1,135 cues, times\nclipped (roll-up)"], ["Fixed windows", "256 tokens,\n64 overlap"], ["Embed", "text-embedding-3-large\n@1024, cached"],
         ["Qdrant", "cosine, top 5"], ["Grounded answer", "gpt-4o-mini,\ncitation check"]], 1.15, { h: 1.05 });
stat(s, "52", "chunks, ~61 s each", 0.5, 2.55, 2.0, C.text2);
stat(s, "1,134", "of 1,139 caption cues overlapped the next: clipped", 2.6, 2.55, 2.4, C.text2);
card(s, 5.25, 2.5, 4.25, 2.0, C.background2, "weakness card");
T(s, "The weakness, on real data", { x: 5.45, y: 2.62, w: 3.9, h: 0.35, fontSize: 15, bold: true, color: C.accent1 });
T(s, "\"Software 3.0\" is defined at 03:19, right on the border of two chunks. The best chunk ranked #5, and a chunk link opens the video up to a minute early.",
  { x: 5.45, y: 3.0, w: 3.9, h: 0.85, fontSize: 12, valign: "top" });
pill(s, "02:25", 5.45, 3.95, { fill: C.accent2 }); pill(s, "03:14", 6.55, 3.95, { fill: C.accent2 });
T(s, "← idea cut here", { x: 7.65, y: 3.95, w: 1.8, h: 0.32, fontSize: 11, color: C.accent3, valign: "middle" });
s.addNotes("Part 1 is deliberately simple. Captions, with their rolled-up times clipped, glued into 256-token windows with 64 tokens of overlap: 52 chunks of about a minute each. OpenAI embeddings, Qdrant in memory, top 5, and a grounded answer whose citations become YouTube links. Its weakness shows immediately: Software 3.0 is defined right on a chunk border, so the best chunk only ranked fifth.");

// ---------- 5. moment rag ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Build" });
s.addText("Part 2: my Moment RAG", { placeholder: "title" });
const steps = [
  ["1  Find moments", "One gpt-4o call over 76 units of ~30 s returns where each idea starts. Code validates order, range and length: no gaps, no overlaps. → 14 moments, 1.6–4.7 min"],
  ["2  Enrich", "Per moment: summary, questions it answers, correctly spelled keywords (Karpathy, Anthropic). Used to FIND moments only; answers read the transcript"],
  ["3  Search: 4 judges", "dense · BM25 · stored questions · best 30 s unit, fused with RRF, then a pinpoint: the best 30 s inside the moment becomes the link"],
  ["4  Same answer step", "Top 3 moments → the baseline's prompt, model and citation check: only retrieval differs"],
];
steps.forEach(([h, d], i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.1 + Math.floor(i / 2) * 1.55;
  card(s, x, y, 4.4, 1.38, i === 2 ? C.text2 : C.background2, `part2 step ${i + 1}`);
  T(s, [{ text: h, options: { bold: true, fontSize: 15, breakLine: true } }, { text: d, options: { fontSize: 11 } }],
    { x: x + 0.2, y: y + 0.12, w: 4.0, h: 1.15, valign: "top", color: i === 2 ? C.background1 : C.text1 });
});
T(s, [{ text: "12/14 ", options: { bold: true, color: C.accent1, fontSize: 18 } },
      { text: "gold answers fit inside ONE moment  vs  ", options: { fontSize: 13 } },
      { text: "3/14 ", options: { bold: true, color: C.accent2, fontSize: 18 } },
      { text: "inside one fixed chunk", options: { fontSize: 13 } }],
  { x: 0.5, y: 4.4, w: 9, h: 0.5, valign: "middle", color: C.text1 });
s.addNotes("My version builds real moments. An LLM reads the whole talk once in 30-second units and says where each idea starts; code validates that. Each moment is enriched with a summary, the questions it answers and correctly spelled keywords, used only for finding. Four judges rank the moments, RRF fuses them, and a pinpoint picks the best 30 seconds for the link. The answer step is identical to the baseline. Result one: 12 of 14 test answers fit inside a single moment, versus 3 of 14 inside a single chunk.");

// ---------- 6. small-to-big ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Build" });
s.addText("The bug that taught me small-to-big retrieval", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Right moment (Building for Agents)", labels: ["Judged as a whole moment", "Judged by its best 30 s unit"], values: [0.308, 0.487] },
  { name: "Wrong moment (Understanding LLMs)", labels: ["Judged as a whole moment", "Judged by its best 30 s unit"], values: [0.327, 0.306] },
], { x: 0.5, y: 1.05, w: 5.2, h: 3.95, barDir: "col", barGapWidthPct: 60,
  chartColors: [HEX.red, HEX.slate], showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11,
  dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "0.000",
  showTitle: true, title: "Similarity to \"What does he say about the Model Context Protocol?\"", titleFontSize: 11, titleFontFace: "+mn-lt", titleColor: HEX.ink,
  catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 10, catAxisLabelColor: HEX.muted,
  valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 0.55,
  showLegend: true, legendPos: "b", legendFontSize: 10, legendFontFace: "+mn-lt", legendColor: HEX.muted });
T(s, "Dilution", { x: 6.0, y: 1.1, w: 3.5, h: 0.4, fontSize: 18, bold: true, color: C.accent1 });
T(s, "MCP is said once, for ~15 s, inside a 4-minute moment. One vector averages all 4 minutes, so the right moment looked less relevant than a wrong one.",
  { x: 6.0, y: 1.5, w: 3.5, h: 1.2, fontSize: 12, valign: "top" });
T(s, "The fix", { x: 6.0, y: 2.7, w: 3.5, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
T(s, "A 4th judge scores each moment by its best 30 s unit: search small, answer with the whole moment.",
  { x: 6.0, y: 3.1, w: 3.5, h: 0.85, fontSize: 12, valign: "top" });
T(s, [{ text: "hit@1  11/14 → 13/14", options: { bold: true, fontSize: 16, color: C.accent1, breakLine: true } },
      { text: "and the link lands on 36:18, where MCP is said", options: { fontSize: 11, color: C.accent3 } }],
  { x: 6.0, y: 4.05, w: 3.5, h: 0.85, valign: "top" });
s.addNotes("My first version had three judges and lost to the baseline at rank 1: 11 of 14. Debugging showed dilution. The Model Context Protocol is mentioned for 15 seconds inside a 4-minute moment, and a single vector for 4 minutes averages it away: the right moment scored 0.308, a wrong one 0.327. Scored by its best 30-second unit, the right moment jumps to 0.487. Adding that fourth judge took rank-1 hits to 13 of 14. Search small, answer big.");

// ---------- 7. comparison table ----------
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Comparison on 16 gold questions", { placeholder: "title" });
const hdr = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 } } });
const rows = [
  [hdr("Metric"), hdr("Baseline"), hdr("Moment RAG")],
  ["Right place ranked first (hit@1)", "13/14", "13/14"],
  ["Right place in top 3 (hit@3)", "14/14", "14/14"],
  ["Answer score, judged by gpt-4o (0–2 each)", "24/28", "25/28"],
  ["Score on ideas that span minutes", "8/10", "9/10"],
  ["Refused the 2 questions the talk doesn't cover", "2/2", "2/2"],
  ["First citation inside the right range", "12/14", "13/14"],
  ["Citation offset from true start (median)", "16.3 s", "2.6 s"],
  ["Context sent to the answer model", "1,239 tok", "2,166 tok"],
  ["Answer cost, all 16 questions", "$0.0041", "$0.0063"],
];
s.addTable(rows.map((r, i) => i === 0 ? r : r.map((c, j) => ({ text: c, options: {
  bold: j === 2 && (i === 3 || i === 4 || i === 6 || i === 7), color: j === 2 && i === 7 ? C.accent1 : C.text1,
  fill: { color: i % 2 ? C.background1 : C.background2 } } }))),
  { x: 0.5, y: 1.05, w: 6.2, colW: [3.4, 1.4, 1.4], fontSize: 11, rowH: 0.36, border: { type: "solid", pt: 0.5, color: HEX.line }, valign: "middle" });
T(s, "Fair test", { x: 7.0, y: 1.05, w: 2.5, h: 0.35, fontSize: 15, bold: true, color: C.text2 });
bullets(s, ["Same transcript, embeddings, answer model, prompt and citation check", "Only retrieval differs",
  "Judge (gpt-4o) ≠ answer model (gpt-4o-mini)", "Test set: 8 simple facts, 5 multi-minute ideas, 1 exact term, 2 not in the talk"],
  { x: 7.0, y: 1.45, w: 2.5, h: 3.2, fontSize: 11 });
s.addNotes("Here is the full comparison. Both systems use the same everything except retrieval, and the judge is a different model from the one writing answers. The test set has 16 questions I wrote with the time range of each answer: simple facts, ideas that span minutes, an exact term, and two questions the talk doesn't cover.");

// ---------- 8. findings ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("What the numbers say", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "Median citation offset (s)", labels: ["Baseline", "Moment RAG"], values: [16.3, 2.6] }],
  { x: 0.5, y: 1.05, w: 4.0, h: 3.9, barDir: "bar", barGapWidthPct: 45, chartColors: [HEX.slate, HEX.red],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\" s\"", dataLabelFontSize: 14, dataLabelFontBold: true, dataLabelFontFace: "+mn-lt",
    showTitle: true, title: "Median seconds from the citation link to where the answer starts", titleFontSize: 11, titleFontFace: "+mn-lt", titleColor: HEX.ink,
    catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 12, catAxisLabelColor: HEX.ink, valAxisHidden: true,
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 20, showLegend: false });
const finds = [
  ["Clear win: precision", "A moment link lands seconds from the point; a chunk link ~16 s away. For video, the citation is the experience."],
  ["Answers: nearly a tie", "25 vs 24. The one gap is the longest idea (3.5 min), where 1-minute slices missed parts: expected, but one question isn't proof."],
  ["Finding the place: a tie", "On one talk with direct questions, plain chunks already rank the right place first 13/14."],
  ["Cost: 1.5×", "Moments send 1.75× the context to the model. Same latency (~1.7 s)."],
];
finds.forEach(([h, d], i) => {
  const y = 1.05 + i * 0.98;
  T(s, [{ text: h, options: { bold: true, fontSize: 14, color: i === 0 ? C.accent1 : C.text2, breakLine: true } },
        { text: d, options: { fontSize: 11 } }], { x: 4.8, y, w: 4.7, h: 0.9, valign: "top" });
});
s.addNotes("What do the numbers say? The clear win is precision: a typical Moment RAG citation lands 2.6 seconds from where the answer starts, a chunk citation 16 seconds away. Answer quality is nearly a tie, 25 to 24, and the one difference is the longest idea in the set, which is the expected advantage but not proof on its own. Finding the right place is a tie. And moments cost about one and a half times more.");

// ---------- 9. limits ----------
pres.addSection({ title: "Wrap-up" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Wrap-up" });
s.addText("Limitations and what I'd do next", { placeholder: "title" });
const lim = [
  ["Limitations", C.accent1, ["16 questions, one video: 1–2 point gaps are within noise",
    "The 4th judge was added after seeing results: a development set, not held out",
    "Moment edges fall between 30 s units: two moments start ~30 s late",
    "Captions leak into answers: \"lm.txt\", \"Enthropic\" cost 2 points per system",
    "One pinpoint chose the wrong 30 s inside the right moment (95 s off)"]],
  ["Next improvements", C.text2, ["A held-out test set, more videos, more people writing questions",
    "Refine moment edges at the caption level (~4 s)",
    "Pass corrected keywords to the answer step: faithful AND correctly spelled",
    "Add the cross-encoder re-ranker and query decomposition from the reference",
    "Ingest many videos behind a queue (the scaled version of this problem)"]],
];
lim.forEach(([h, color, items], i) => {
  const x = 0.5 + i * 4.6;
  card(s, x, 1.05, 4.4, 3.45, C.background2, h);
  T(s, h, { x: x + 0.2, y: 1.18, w: 4.0, h: 0.4, fontSize: 17, bold: true, color });
  bullets(s, items, { x: x + 0.2, y: 1.68, w: 4.0, h: 3.2, fontSize: 12 });
});
s.addNotes("Honest limits: 16 questions on one video, so small differences are noise, and I added the fourth judge after seeing results. Moment boundaries can only fall between 30-second units, caption misspellings leak into answers, and one pinpoint missed. Next I would build a held-out test set across more videos, refine boundaries to the caption level, pass the corrected keywords to the answer step, and add the reference's re-ranker.");

// ---------- 10. closing ----------
s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Wrap-up" });
s.addText("Search small, answer big, cite the second", { placeholder: "title" });
s.addText("Moments keep ideas whole (12/14 vs 3/14), and pinpointed citations land a median 2.6 s from the point instead of 16.3 s.",
  { placeholder: "body" });
pill(s, "streamlit run app.py", 0.6, 3.75, { w: 2.6 });
T(s, "github.com/Yarmohamadshr/moment-rag", { x: 0.6, y: 4.85, w: 6, h: 0.3, fontSize: 12, color: C.accent6 });
s.addNotes("To sum up: search with small pieces so nothing gets diluted, answer with the whole moment so the idea stays intact, and cite the exact second. The code, the test set and the evaluation are on GitHub, and the side-by-side demo runs with one command.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", path.resolve(OUT));
})();
