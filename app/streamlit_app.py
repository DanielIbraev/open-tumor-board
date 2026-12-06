"""Reads results/ and runs/*.ks.json only. Never opens data/private/.

Run:  streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
RUNS = ROOT / "runs"
DISCLAIMER = ("Research prototype. Not medical advice. Findings are hypotheses for the care "
              "team, shared through the organizers. Data: Dan S. / openastrocytoma.com")

st.set_page_config(page_title="Open Tumor Board", layout="wide")
st.title("Open Tumor Board")
st.caption(DISCLAIMER)

runs = sorted(RUNS.glob("*.ks.json"))
if not runs:
    st.info("No run yet. Run an analysis in analyses/ to produce runs/<name>.ks.json.")
    st.stop()

choice = st.sidebar.selectbox("Analysis", [p.name for p in runs])
ks = json.loads((RUNS / choice).read_text())

st.header(ks["question"])
st.caption(f"run {ks['run_id']} · code {ks['code_version']} · {ks['created_at']}")

tabs = st.tabs(["Result", "Controls", "Method", "Open questions", "Evidence", "Data terms"])

with tabs[0]:
    if ks.get("consensus_answer"):
        st.success(ks["consensus_answer"])
    for c in ks.get("claims", []):
        st.subheader(c["statement"])
        if c.get("value"):
            st.json(c["value"])
        st.caption(f"Method: {c['method']}")
        for cav in c.get("caveats", []):
            st.warning(cav)
    for fig in sorted(RESULTS.glob("*.png")):
        st.image(str(fig), caption=f"{fig.name} · {DISCLAIMER}")
    for tab in sorted(RESULTS.glob("*.csv")):
        with st.expander(tab.name):
            st.dataframe(pd.read_csv(tab, comment="#"))

with tabs[1]:
    st.write("A control says what should happen if the method works, and what happened.")
    nc = ks.get("negative_controls", [])
    if nc:
        st.dataframe(pd.DataFrame(nc))
        failed = [c for c in nc if not c["passed"]]
        if failed:
            st.error(f"{len(failed)} control(s) did not pass. They are reported, not hidden.")
    else:
        st.warning("No controls recorded. Add one before presenting.")

with tabs[2]:
    p = ROOT / "docs" / "METHODS.md"
    st.markdown(p.read_text() if p.exists() else "METHODS.md not written yet.")
    st.subheader("Steps taken in this run")
    st.dataframe(pd.DataFrame(ks.get("iterations", [])).drop(columns=["provenance"], errors="ignore"))

with tabs[3]:
    oq = ks.get("open_questions", [])
    st.dataframe(pd.DataFrame(oq)) if oq else st.info("No open questions recorded yet.")

with tabs[4]:
    rows = [{**e, "hypothesis": h["statement"]}
            for h in ks.get("hypotheses", []) for e in h.get("evidence", [])]
    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df)
        st.caption(f"{int(df['verified'].sum())} of {len(df)} citations passed verification "
                   "(the reference resolves and the quoted sentence appears verbatim).")
    else:
        st.info("No citations attached yet.")

with tabs[5]:
    p = ROOT / "docs" / "DATA_TERMS.md"
    st.markdown(p.read_text() if p.exists() else "DATA_TERMS.md not written yet.")

st.sidebar.caption("Built at Sundai Hack 152")
st.sidebar.caption(DISCLAIMER)
