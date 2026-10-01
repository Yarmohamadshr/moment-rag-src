"""Side-by-side demo: baseline semantic search vs Moment RAG on one YouTube talk.

Ask a question (or pick a gold one): both systems answer it next to each other. Every
source has a ▶ button that jumps the embedded video to that second: chunk starts for the
baseline, pinpointed 30 s units for Moment RAG.

Run:  streamlit run app.py
"""
from __future__ import annotations

import json

import streamlit as st

from eval.retrieval_check import load_gold
from src.answer import mmss
from src.baseline import Baseline
from src.chunk_fixed import ENC
from src.embed import ROOT
from src.moment_rag import MomentRAG

VIDEO_ID = "LCEmiRjPEtQ"
VIDEO_URL = f"https://www.youtube.com/watch?v={VIDEO_ID}"

st.set_page_config(page_title="Moment RAG vs baseline", layout="wide")


@st.cache_resource(show_spinner="Loading both indexes (cached embeddings, no API cost)…")
def load_systems():
    return Baseline(), MomentRAG()


def seek(ms: int) -> None:
    st.session_state.start_s = ms // 1000


def show_answer(name: str, r: dict, is_moment: bool) -> None:
    st.subheader(name)
    if r["refused"]:
        st.warning(f"{r['answer']}  \n_refused by: {r['refused'].replace('_', ' ')}_")
    else:
        st.markdown(r["answer"])
    # Refused by the score gate = nothing was sent to the LLM.
    tokens = 0 if r["refused"] == "low_score" else sum(len(ENC.encode(h["text"])) for h in r["sources"])
    c1, c2, c3 = st.columns(3)
    c1.metric("Latency", f"{r['total_ms'] / 1000:.1f} s")
    c2.metric("Cost", f"${r['cost_usd']:.5f}")
    c3.metric("Context", f"{tokens:,} tok")

    st.caption("Sources (★ = cited in the answer). ▶ jumps the video above.")
    for i, h in enumerate(r["sources"], 1):
        ms = h.get("cite_ms", h["start_ms"])
        label = h["title"] if is_moment else h["text"][:70] + "…"
        star = "★" if i in r["cited"] else "☆"
        a, b = st.columns([1, 5])
        a.button(f"▶ {mmss(ms)}", key=f"{name}-{i}", on_click=seek, args=(ms,))
        b.markdown(f"{star} **[{i}]** `{mmss(h['start_ms'])}–{mmss(h['end_ms'])}` · "
                   f"rel {h['score']:.2f}  \n{label}")

    if is_moment and r["sources"]:
        with st.expander("How it was found (4 judges → RRF → pinpoint)"):
            st.table([{
                "moment": h["title"][:45], "range": f"{mmss(h['start_ms'])}–{mmss(h['end_ms'])}",
                **{f"#{k}": ("—" if v is None else v) for k, v in h["branch_ranks"].items()},
                "RRF": h["rrf"], "pinpoint": mmss(h["cite_ms"]),
            } for h in r["sources"]])
            st.caption("Each judge ranks all 14 moments; RRF adds 1/(60 + rank) per judge. "
                       "The pinpoint is the best-matching 30 s unit inside the moment. "
                       "'—' = that judge didn't return the moment (0 points).")


baseline, moment = load_systems()
st.session_state.setdefault("start_s", 0)

st.title("Moment RAG vs baseline semantic search")
st.caption("One talk: Andrej Karpathy, *Software Is Changing (Again)* (YC AI Startup School, "
           "39 min, auto-generated captions). Same embeddings, same answer model "
           "(gpt-4o-mini) and prompt for both: only retrieval differs.")

st.video(VIDEO_URL, start_time=st.session_state.start_s)

gold = load_gold()
pick = st.selectbox("Pick a test question, or type your own below",
                    ["—"] + [f"#{g['n']} ({g['type']}) {g['question']}" for g in gold])
default = "" if pick == "—" else pick.split(") ", 1)[1]
question = st.text_input("Question", value=default,
                         placeholder="e.g. What does Karpathy mean by Software 3.0?")

if st.button("Ask both", type="primary") and question.strip():
    with st.spinner("Asking both systems…"):
        st.session_state.results = (question, baseline.ask(question), moment.ask(question))

if "results" in st.session_state:
    q, rb, rm = st.session_state.results
    st.markdown(f"#### {q}")
    left, right = st.columns(2)
    with left:
        show_answer("Baseline: fixed 1-minute chunks", rb, is_moment=False)
    with right:
        show_answer("Moment RAG: whole ideas, pinpointed", rm, is_moment=True)

report = ROOT / "reports" / "compare.md"
if report.exists():
    with st.expander("Evaluation results on 16 gold questions (python -m eval.compare)"):
        st.markdown(report.read_text().split("## Per question")[0])
