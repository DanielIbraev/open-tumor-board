"""Tracker: analysis 02 as a tool. Pick the measure, when the counting starts and which scans
count (click a dot to take it out or put it back), add a made-up next scan, and every number on
the page is recomputed live with the analysis's own functions (app/tracker_core.py,
otb/mri_trend.py). Exports a one-page summary.

Reads results/ only, or a table the user uploads in the browser (kept in memory for this
session, never saved). Never opens data/private/.
"""
from __future__ import annotations

import importlib
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import altair as alt
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))
import otb.mri_trend  # noqa: E402
import tracker_core  # noqa: E402
import widgets  # noqa: E402
import trend_chart  # noqa: E402
import three_views  # noqa: E402

# Same reason as story.py: Streamlit Cloud can keep stale copies of imported modules after a pull.
importlib.reload(otb.mri_trend)
importlib.reload(widgets)
importlib.reload(tracker_core)
importlib.reload(trend_chart)
importlib.reload(three_views)
tc = tracker_core
mt = otb.mri_trend

RESULTS = ROOT / "results"
INK, INK_SOFT, RULE = "#2B231C", "#6B5E52", "#E4DCCB"
OXBLOOD, INDIGO, OCHRE, VERDIGRIS, PLUM = "#9B3A2E", "#2F4868", "#B5852A", "#4C7A5C", "#6E3F66"
GREY, PALE, CARD = "#A49B8F", "#DCD2C2", "#FFFDF9"
SANS = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
STATUS_COLOUR = {tc.USED: INDIGO, tc.ADDED: INDIGO, tc.ROUGH: OCHRE, tc.SETTLING: GREY,
                 tc.BEFORE: GREY, tc.LEFT_OUT: GREY, tc.WHAT_IF: PLUM}
SECTIONS = ["Scans", "Next scans", "Checks", "Report", "Your data"]
SECTION_ICONS = {"Scans": ":material/table_rows:", "Next scans": ":material/update:",
                 "Checks": ":material/fact_check:", "Report": ":material/description:",
                 "Your data": ":material/upload_file:"}

st.markdown(f"""
<style>
html, body, p, li, td, th, label, input, textarea, h1, h2, h3, h4, h5, button, summary,
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"],
[data-baseweb="select"] *, [data-baseweb="tab"] * {{ font-family: {SANS} !important; }}
[data-testid="stIconMaterial"] {{ font-family: "Material Symbols Rounded" !important; }}
[data-testid="stAppViewContainer"] {{ background: #F5F1E8; }}
.block-container, [data-testid="stMainBlockContainer"] {{ max-width: 1240px !important; margin: 0 auto;
  padding: 3.6rem 2rem 3rem !important; }}
@media (max-width: 700px) {{ .block-container, [data-testid="stMainBlockContainer"] {{ padding: 3.8rem .7rem 2.5rem !important; }}
  .tk-title {{ font-size: 1.4rem !important; }} .tk-answer {{ font-size: 1rem !important; }} }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {CARD}; border-color: {RULE} !important;
  border-radius: 14px !important; }}
.tk-head {{ display: flex; justify-content: space-between; align-items: flex-end; gap: .6rem 1rem; flex-wrap: wrap;
  margin-bottom: .5rem; }}
.tk-eyebrow {{ font-size: .72rem; letter-spacing: .12em; text-transform: uppercase; color: {INK_SOFT}; }}
.tk-title {{ font-size: 1.7rem; font-weight: 680; color: {INK}; margin: .1rem 0 .15rem; letter-spacing: -.015em; }}
.tk-sub {{ color: {INK_SOFT}; font-size: .92rem; }}
.tk-sub b {{ color: {INK}; font-weight: 600; }}
.tk-badge {{ font-size: .76rem; color: {OXBLOOD}; border: 1px solid {OXBLOOD}33; background: {OXBLOOD}0D;
  border-radius: 999px; padding: .25rem .7rem; white-space: nowrap; }}
.tk-answer {{ display: flex; gap: .9rem; align-items: flex-start; background: {CARD}; border: 1px solid {RULE};
  border-left: 5px solid var(--vc); border-radius: 14px; padding: .95rem 1.1rem; margin: .9rem 0 .8rem;
  font-size: 1.08rem; line-height: 1.5; color: {INK}; }}
.tk-answer .tag {{ flex: 0 0 auto; font-size: .74rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase;
  color: var(--vc); background: color-mix(in srgb, var(--vc) 12%, transparent); border-radius: 999px;
  padding: .22rem .65rem; margin-top: .15rem; }}
.tk-answer b {{ font-weight: 650; }}
.tk-answer .dim {{ color: {INK_SOFT}; }}
.tk-kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: .7rem; margin: 0 0 .9rem; }}
@media (max-width: 1050px) {{ .tk-kpis {{ grid-template-columns: repeat(3, 1fr); }} }}
@media (max-width: 640px) {{ .tk-kpis {{ grid-template-columns: repeat(2, 1fr); }} }}
.tk-kpi {{ background: {CARD}; border: 1px solid {RULE}; border-radius: 14px; padding: .8rem .9rem .75rem;
  display: flex; flex-direction: column; gap: .2rem; }}
.tk-kpi .l {{ font-size: .7rem; letter-spacing: .08em; text-transform: uppercase; color: {INK_SOFT}; }}
.tk-kpi .v {{ font-size: 1.5rem; font-weight: 680; color: {INK}; line-height: 1.15;
  font-variant-numeric: tabular-nums; letter-spacing: -.015em; }}
.tk-kpi .v small {{ font-size: .78rem; font-weight: 500; color: {INK_SOFT}; margin-left: .2rem; letter-spacing: 0; }}
.tk-kpi svg {{ display: block; width: 100%; height: 34px; margin: .25rem 0 .1rem; overflow: visible; }}
.tk-kpi .s {{ font-size: .78rem; color: {INK_SOFT}; line-height: 1.35; }}
.tk-cardhead {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .4rem 1rem; }}
.tk-cardhead .t {{ font-weight: 650; font-size: 1.02rem; color: {INK}; }}
.tk-cardhead .h {{ font-size: .8rem; color: {INK_SOFT}; }}
.tk-legend {{ display: flex; flex-wrap: wrap; gap: .25rem .9rem; font-size: .78rem; color: {INK_SOFT}; margin: .35rem 0 0; }}
.tk-legend span {{ display: inline-flex; align-items: center; gap: .35rem; white-space: nowrap; }}
.tk-legend svg {{ width: 18px; height: 12px; }}
.tk-hint {{ display: inline-flex; align-items: center; gap: .35rem; font-size: .8rem; color: {INDIGO};
  background: {INDIGO}0F; border-radius: 999px; padding: .2rem .65rem; }}
.tk-checks {{ display: grid; grid-template-columns: 1fr 1fr; gap: .6rem; }}
@media (max-width: 640px) {{ .tk-checks {{ grid-template-columns: 1fr; }} }}
.tk-check {{ border: 1px solid {RULE}; border-radius: 12px; padding: .7rem .8rem; background: {CARD};
  display: flex; gap: .6rem; align-items: flex-start; }}
.tk-check .ic {{ flex: 0 0 1.5rem; height: 1.5rem; border-radius: 50%; color: white; font-size: .82rem;
  display: flex; align-items: center; justify-content: center; }}
.tk-check .t {{ font-weight: 650; color: {INK}; font-size: .92rem; line-height: 1.3; }}
.tk-check .d {{ color: {INK_SOFT}; font-size: .82rem; line-height: 1.4; margin-top: .15rem; }}
.tk-say {{ border-left: 3px solid {PLUM}; background: {PLUM}0A; border-radius: 0 10px 10px 0;
  padding: .7rem .9rem; font-size: .95rem; line-height: 1.5; color: {INK}; margin: .2rem 0 .6rem; }}
.tk-foot {{ color: {INK_SOFT}; font-size: .78rem; text-align: center; margin-top: 1.6rem; }}
.tk-tablewrap {{ overflow-x: auto; border: 1px solid {RULE}; border-radius: 12px; background: {CARD}; margin: .2rem 0 .5rem; }}
table.tk-table {{ border-collapse: collapse; width: 100%; font-size: .87rem; min-width: 700px; }}
.tk-table th {{ text-align: left; font-weight: 600; font-size: .7rem; letter-spacing: .06em; text-transform: uppercase;
  color: {INK_SOFT}; padding: .6rem .8rem; border-bottom: 1px solid {RULE}; background: #FBF7EF; white-space: nowrap; }}
.tk-table td {{ padding: .48rem .8rem; border-bottom: 1px solid #F0EADF; color: {INK}; white-space: nowrap; }}
.tk-table tr:last-child td {{ border-bottom: none; }}
.tk-table tbody tr:hover {{ background: #FBF7EF; }}
.tk-table tr.off td {{ color: {GREY}; }}
.tk-table tr.wi {{ background: {PLUM}0D; }}
.tk-table .n {{ text-align: right; font-variant-numeric: tabular-nums; }}
.tk-table .dim {{ color: {INK_SOFT}; }}
.tk-table .pill {{ font-size: .74rem; font-weight: 600; border-radius: 999px; padding: .12rem .55rem; }}
.tk-table .bar {{ display: inline-block; width: 46px; height: 5px; background: #F0EADF; border-radius: 3px;
  margin-right: .55rem; vertical-align: middle; overflow: hidden; }}
.tk-table .bar i {{ display: block; height: 100%; border-radius: 3px; opacity: .75; }}
[data-baseweb="select"] > div, [data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"],
[data-testid="stDateInput"] input, [data-testid="stFileUploaderDropzone"],
[data-testid="stButtonGroup"] button:not([kind$="Active"]), [data-testid="stPopover"] button,
.stDownloadButton button:not([kind="primary"]) {{ background: {CARD} !important; }}
.st-key-section [data-testid="stButtonGroup"] {{ margin: .2rem 0 .4rem; }}
.st-key-section [data-testid="stButtonGroup"] button {{ padding-left: 1rem; padding-right: 1rem; }}
.st-key-chartcard [data-testid="stElementToolbar"] {{ display: none; }}
.st-key-report h1 {{ font-size: 1.3rem !important; }} .st-key-report h2 {{ font-size: 1.02rem !important;
  border-bottom: 1px solid {RULE}; padding-bottom: .2rem; }}
.st-key-report p, .st-key-report li, .st-key-report td, .st-key-report th {{ font-size: .86rem !important; }}
.tk-eyebrow, .tk-title, .tk-sub {{ max-width: none !important; }}
/* calm reruns: Streamlit fades every element while it recalculates and shows a running icon.
   Keep everything solid, and hold the chart's and the section's space so nothing below jumps. */
[data-stale="true"] {{ opacity: 1 !important; transition: none !important; }}
[data-testid="stStatusWidget"] {{ visibility: hidden !important; }}
.st-key-chartslot {{ min-height: 430px; }}
.st-key-secbox {{ min-height: 560px; }}
.tk-answer {{ min-height: 6.9rem; }}
.tk-kpi .s {{ min-height: 2.1em; }}
@media (max-width: 1050px) {{ .tk-answer {{ min-height: 8.4rem; }} }}
.tk-hint .short {{ display: none; }}

/* small motion, in the same spirit as the first tab: a section rises in when you switch to it, and a
   number that just changed (after a click or a setting) lights up for a moment */
@property --vc {{ syntax: "<color>"; inherits: true; initial-value: {GREY}; }}
.tk-answer {{ transition: --vc .6s ease; }}
[class*="st-key-sec_"] {{ animation: tk-rise .35s ease both; }}
@keyframes tk-rise {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
.tk-answer.chg0 > div {{ animation: tk-txtA .5s ease both; }} .tk-answer.chg1 > div {{ animation: tk-txtB .5s ease both; }}
@keyframes tk-txtA {{ from {{ opacity: .15; transform: translateY(4px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes tk-txtB {{ from {{ opacity: .15; transform: translateY(4px); }} to {{ opacity: 1; transform: none; }} }}
.tk-kpi.chg0 {{ animation: tk-tileA 1.2s ease; }} .tk-kpi.chg1 {{ animation: tk-tileB 1.2s ease; }}
.tk-kpi.chg0 .v {{ animation: tk-txtA .5s ease both; }} .tk-kpi.chg1 .v {{ animation: tk-txtB .5s ease both; }}
@keyframes tk-tileA {{ 0%, 25% {{ border-color: {INDIGO}66; box-shadow: 0 0 0 3px {INDIGO}14; }} 100% {{ border-color: {RULE}; box-shadow: none; }} }}
@keyframes tk-tileB {{ 0%, 25% {{ border-color: {INDIGO}66; box-shadow: 0 0 0 3px {INDIGO}14; }} 100% {{ border-color: {RULE}; box-shadow: none; }} }}
@media (prefers-reduced-motion: reduce) {{ [class*="st-key-sec_"], .tk-answer > div, .tk-kpi, .tk-kpi .v {{ animation: none !important; }} }}

/* phones: the answer and the chart first, then the tiles, the settings and the sections */
@media (max-width: 640px) {{
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > div:has(.tk-kpis) {{ order: 1; }}
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > div:has(.st-key-controls) {{ order: 2; }}
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > .st-key-section,
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > div:has(.st-key-secbox),
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > div:has(.tk-foot) {{ order: 3; }}
  .tk-eyebrow {{ display: none; }}
  .tk-sub {{ font-size: .84rem; }}
  .tk-badge {{ font-size: .7rem; padding: .18rem .6rem; }}
  .tk-answer {{ flex-direction: column; gap: .4rem; padding: .8rem .9rem; margin: .6rem 0; min-height: 8.4rem; }}
  .tk-answer .more {{ display: none; }}
  .tk-kpis {{ gap: .5rem; margin: .7rem 0; }}
  .tk-kpi {{ padding: .6rem .7rem; }}
  .tk-kpi .v {{ font-size: 1.2rem; }}
  .tk-kpi .s {{ display: none; }}
  .tk-kpi:nth-child(5) {{ grid-column: span 2; }}
  .tk-hint .long {{ display: none; }} .tk-hint .short {{ display: inline; }}
  .tk-cardhead .t {{ font-size: .95rem; }}
  .tk-legend {{ font-size: .7rem; gap: .15rem .6rem; }}
  .st-key-controls::before {{ content: "Settings"; font-weight: 650; font-size: .95rem; color: {INK}; }}
  .st-key-controls {{ gap: .6rem !important; }}
  .st-key-controls [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap !important; gap: .6rem .8rem !important; }}
  .st-key-controls [data-testid="stColumn"] {{ flex: 1 1 auto !important; width: auto !important; min-width: 0 !important; }}
  .st-key-controls [data-testid="stColumn"]:nth-child(2) {{ flex-basis: 100% !important; order: -2; }}
  .st-key-controls [data-testid="stColumn"]:nth-child(3) {{ flex-basis: 100% !important; order: -1; }}
  .st-key-controls [data-testid="stColumn"]:nth-child(4) {{ flex-basis: 100% !important; order: 1; }}
  .st-key-section [data-testid="stButtonGroup"] > div {{ flex-wrap: nowrap !important; overflow-x: auto;
    scrollbar-width: none; }}
  .st-key-section [data-testid="stButtonGroup"] button {{ flex: 0 0 auto; padding-left: .5rem; padding-right: .5rem; }}
  .st-key-section [data-testid="stButtonGroup"] button p {{ font-size: .82rem; }}
  /* the scans table: date, value, status and the step from the previous scan */
  table.tk-table {{ min-width: 0; font-size: .82rem; }}
  .tk-table th:nth-child(2), .tk-table td:nth-child(2), .tk-table th:nth-child(6), .tk-table td:nth-child(6),
  .tk-table th:nth-child(7), .tk-table td:nth-child(7), .tk-table .bar {{ display: none; }}
  .tk-table th, .tk-table td {{ padding-left: .5rem; padding-right: .5rem; }}
  .tk-table th {{ white-space: normal; }}
}}
</style>
""", unsafe_allow_html=True)


def html(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


@st.cache_data
def load(version: float) -> pd.DataFrame:
    return pd.read_csv(RESULTS / "mri_trend_scans.csv", comment="#")


@st.cache_data
def robustness(scans: pd.DataFrame) -> pd.DataFrame:
    return tc.robustness(scans)


SCANS_CSV = RESULTS / "mri_trend_scans.csv"
scans = load(SCANS_CSV.stat().st_mtime)

# Streamlit forgets a widget's value on any run that doesn't draw it. The what-if controls only
# show under "Next scans", so keep their values while another section is open.
for k in [k for k in st.session_state.keys() if str(k).startswith("wi_")]:
    st.session_state[k] = st.session_state[k]
st.session_state["tk_run"] = st.session_state.get("tk_run", 0) + 1   # alternates the "just changed" marker
st.session_state.setdefault("wi_on", False)
st.session_state.setdefault("wi_count", False)
st.session_state.setdefault("wi_k", 1)

head = st.container()      # a container, not st.empty(): an empty slot blanks while the page reruns

# ---------- controls ----------------------------------------------------------------------------
with st.container(border=True, key="controls"):
    c_src, c_meas, c_start, c_rough, c_layers = st.columns([1.4, 1.85, 2.0, 1.55, 0.95],
                                                           vertical_alignment="bottom")
    source = c_src.segmented_control("Data", ["Dan S.", "Your table"], default="Dan S.",
                                     required=True, key="src")
    if source == "Dan S.":
        key = c_meas.selectbox("Measure", list(tc.MEASURES), format_func=lambda k: tc.MEASURES[k][0],
                               key="measure")
    else:
        key = None
        c_meas.text_input("Measure", "volume_ml from your table", disabled=True)
    settle = c_start.segmented_control("Start counting at", list(tc.SETTLE_CHOICES),
                                       format_func=tc.SETTLE_CHOICES.get, default=mt.SETTLE_DAYS,
                                       required=True, key="settle")
    with_rough = c_rough.toggle("Count rougher scans", value=False, key="rough",
                                help="Scans taken differently: another scanner, thicker or low-res "
                                     "slices, a PET-MR. Left out of the main analysis.")
    with c_layers.popover("Layers", icon=":material/layers:", width="stretch"):
        show_fan = st.checkbox("Range of trends", value=True, key="ly_fan")
        show_band = st.checkbox("One-scan noise range", value=True, key="ly_band")
        show_paths = st.checkbox("Next scans: both paths", value=True, key="ly_paths")
        show_healthy = st.checkbox("Healthy side", value=False, key="ly_healthy")
        show_tx = st.checkbox("Treatments", value=True, key="ly_tx")
        show_early = st.checkbox("Scans before counting starts", value=False, key="ly_early")

    if source == "Your table":
        u1, u2, u3 = st.columns([2.2, 1.1, 1.2], vertical_alignment="bottom")
        up = u1.file_uploader("Your scans (CSV)", type=["csv"], key="upload",
                              help="Stays in this browser session. Nothing is saved.")
        surgery = u2.date_input("Surgery date", value=date(2023, 12, 1), key="surgery")
        u3.download_button("Get the template", tc.TEMPLATE, "tracker-template.csv", "text/csv",
                           icon=":material/download:", width="stretch")

if source == "Dan S.":
    series = tc.from_results(scans, key)
    measure, unit = tc.MEASURES[key][0], tc.MEASURES[key][3]
    case = "Dan S. (shared case)"
    surgery = tc.SURGERY
else:
    unit, measure = "mL", "Volume from your table"
    try:
        series = tc.from_upload(up.getvalue() if up else tc.TEMPLATE.encode(), surgery)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    case = "your table" if up else "the made-up example"
    if not up:
        st.info("Showing a made-up example. Upload your own table to track it.", icon=":material/info:")


def on_date(day: float) -> date:
    return tc.on_date(day, surgery)


nd = 2 if unit == "mL" else 3
u_short = "mL" if unit == "mL" else ""
per_yr = f"{u_short}/yr" if u_short else "a year"
real = series[series["day"] >= 0]
valid = [int(d) for d in real["day"]]
TKEY = f"toggled_{source}"
st.session_state["tk_valid"] = valid
if TKEY in st.session_state:            # a new upload can drop scans that were toggled
    st.session_state[TKEY] = [d for d in st.session_state[TKEY] if d in valid]


def f(x: float | None, n: int = nd, sign: bool = True) -> str:
    return tc.fmt(x, n, sign)


def chart_key() -> str:
    return "tk_chart"        # never changes, so the chart is updated in place and never redrawn


def on_chart_click() -> None:
    """A click on a scan flips it: in the trend -> left out, left out -> back in.

    The chart sends the scan's day once per click. The chart stays on the page and animates to
    the new numbers when they come back."""
    ev = st.session_state.get(chart_key()) or {}
    try:
        d = int(ev.get("flip"))
    except (TypeError, ValueError):
        return
    if d not in set(st.session_state.get("tk_valid", [])):
        return
    st.session_state[TKEY] = sorted(set(st.session_state.get(TKEY, [])) ^ {d})


# ---------- page skeleton: filled once everything is computed ------------------------------------
answer_slot = st.container()
tiles_slot = st.container()
with st.container(border=True, key="chartcard"):
    chart_head = st.container()
    chart_slot = st.container(key="chartslot")
    flipped = st.multiselect(
        "Changed by hand", valid, key=TKEY, format_func=lambda d: f"{on_date(d):%d %b %Y}",
        placeholder="None yet. Click a dot to change one",
        help="Each scan listed here is flipped: taken out if it was in the trend, put in if it wasn't. "
             "Remove it here, or click the dot again, to undo.")
section = st.segmented_control("Section", SECTIONS, default="Scans", required=True, key="section",
                               format_func=lambda s: s, label_visibility="collapsed")
sec_box = st.container(key="secbox")

# ---------- the analysis: once without the made-up scan, once with it -----------------------------
base_view = tc.View(settle=settle, with_rough=with_rough, toggled=frozenset(flipped), surgery=surgery)
base = tc.analyse(tc.label(series, base_view), settle, surgery)
wi_on = bool(st.session_state.wi_on) and "slope" in base
wi_day = wi_val = None
VKEY = f"wi_v_{source}_{key}"
if "slope" in base:
    wi_day = int(round(base["today"] + int(st.session_state.wi_k) * base["every"]))
    st.session_state.setdefault(VKEY, round(float(base["level"]), 1))
    wi_val = float(st.session_state[VKEY])
view = tc.View(settle=settle, with_rough=with_rough, toggled=frozenset(flipped),
               what_if=(wi_day, wi_val) if wi_on else None,
               what_if_counts=bool(wi_on and st.session_state.wi_count), surgery=surgery)
s = tc.label(series, view)
a = tc.analyse(s, settle, surgery)
steps = tc.step_table(s, a.get("mdc", float("nan")))

# ---------- header ------------------------------------------------------------------------------
post = series[series["day"] >= 0]
head.markdown(f"""<div class="tk-head"><div>
<div class="tk-eyebrow">Parallax · Tracker</div>
<div class="tk-title">MRI trend tracker</div>
<div class="tk-sub"><b>{case[0].upper() + case[1:]}</b> · surgery {surgery:%d %b %Y} · {len(post)} scans after surgery,
last {on_date(post['day'].max()):%d %b %Y}</div></div>
<span class="tk-badge">{tc.DISCLAIMER}</span></div>""", unsafe_allow_html=True)

# ---------- the answer, in one sentence ----------------------------------------------------------
VERDICT = {"rising": (OXBLOOD, "Rising"), "falling": (VERDIGRIS, "Falling"),
           "no trend found": (GREY, "No clear trend"), "too few scans": (GREY, "Too few scans")}
vc, vt = VERDICT[a["verdict"]]
if "slope" not in a:
    sentence = "Fewer than 3 scans are in the trend. Put scans back in or change the settings."
else:
    since = f"{on_date(a['first_day']):%b %Y}"
    if a["verdict"] in ("rising", "falling"):
        sentence = (f"<b>{'Up' if a['slope'] > 0 else 'Down'} about {abs(a['slope']):.{max(nd - 1, 1)}f} "
                    f"{u_short} a year</b> since {since} <span class='dim'>(95% range {f(a['lo'])} to {f(a['hi'])})</span>.")
    else:
        sentence = (f"<b>No clear direction</b> since {since}: the range of trends, {f(a['lo'])} to "
                    f"{f(a['hi'])} {per_yr}, includes zero.")
    more = ""                        # the extra sentences, hidden on a phone
    if np.isfinite(a["mdc"]) and abs(a["slope"]) < a["mdc"]:
        more += (f" A year of it is smaller than the {f(a['mdc'], sign=False)} {u_short} two scans must differ by "
                     "to show a real change, so it only shows across many scans.")
    if a["k90"] and a["verdict"] in ("rising", "falling"):
        more += (f" About <b>{a['k90']} more scans (around {a['by90']:%b %Y})</b> tell whether it keeps "
                     "going or levels off.")
    sentence += f'<span class="more">{more}</span>'
def changed(name: str, value: str) -> str:
    """' chg0' or ' chg1' when this value differs from the last run, so its CSS animation plays.
    The name alternates from run to run, which makes the browser restart the animation each time."""
    prev = st.session_state.setdefault("tk_prev", {})
    was, prev[name] = prev.get(name), value
    if was is None or was == value:
        return ""
    return f" chg{st.session_state.tk_run % 2}"


answer_slot.markdown(f'<div class="tk-answer{changed("answer", sentence)}" style="--vc:{vc}"><span class="tag">{vt}</span>'
                     f'<div>{sentence}</div></div>', unsafe_allow_html=True)


# ---------- tiles, each with a small picture -----------------------------------------------------
def svg(body: str, w: int = 220, h: int = 34) -> str:
    return f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet" aria-hidden="true">{body}</svg>'


def range_svg(lo: float, hi: float, v: float, colour: str) -> str:
    """The trend and its 95% range against zero."""
    lo_, hi_ = min(lo, 0, v), max(hi, 0, v)
    pad = (hi_ - lo_) * .12 or 1
    x = lambda t: 4 + (t - (lo_ - pad)) / ((hi_ + pad) - (lo_ - pad)) * 212
    return svg(f'<line x1="4" x2="216" y1="14" y2="14" stroke="#EEE6D8" stroke-width="2"/>'
               f'<line x1="{x(0):.1f}" x2="{x(0):.1f}" y1="4" y2="24" stroke="{INK_SOFT}" stroke-width="1"/>'
               f'<text x="{x(0):.1f}" y="33" font-size="9" fill="{INK_SOFT}" text-anchor="middle">0</text>'
               f'<rect x="{x(lo):.1f}" y="9" width="{max(x(hi) - x(lo), 2):.1f}" height="10" rx="5" '
               f'fill="{colour}" opacity=".22"/><circle cx="{x(v):.1f}" cy="14" r="5.5" fill="{colour}"/>')


def compare_svg(year: float, mdc: float) -> str:
    """One year of the trend next to the smallest real change."""
    m = max(year, mdc) or 1
    bar = lambda y, val, c: (f'<rect x="58" y="{y}" width="{max(val / m * 150, 2):.1f}" height="9" rx="4.5" fill="{c}"/>')
    return svg(f'<text x="0" y="11" font-size="9.5" fill="{INK_SOFT}">1 yr trend</text>{bar(3, year, OXBLOOD)}'
               f'<text x="0" y="28" font-size="9.5" fill="{INK_SOFT}">real step</text>{bar(20, mdc, PALE)}')


def hist_svg(null: np.ndarray, obs: float) -> str:
    """Trends from shuffled scans, and where the real one falls."""
    r = max(abs(obs) * 1.7, float(np.quantile(np.abs(null), .995)))
    counts, edges = np.histogram(np.clip(null, -r, r), bins=30, range=(-r, r))
    top = counts.max() or 1
    w = 216 / 30
    bars = "".join(f'<rect x="{2 + i * w:.1f}" y="{28 - c / top * 24:.1f}" width="{w - 1:.1f}" '
                   f'height="{c / top * 24:.1f}" fill="{OXBLOOD if abs((edges[i] + edges[i + 1]) / 2) >= abs(obs) else PALE}"/>'
                   for i, c in enumerate(counts))
    xo = 2 + (obs + r) / (2 * r) * 216
    return svg(f'{bars}<line x1="{xo:.1f}" x2="{xo:.1f}" y1="0" y2="30" stroke="{INK}" stroke-width="1.5"/>'
               f'<line x1="2" x2="218" y1="28.5" y2="28.5" stroke="{RULE}"/>')


def acc_svg(rows: list[dict], k90: int | None) -> str:
    """How often the next 1..12 scans would pick the right path."""
    rs = rows[:12]
    w = 216 / max(len(rs), 1)
    bars = "".join(f'<rect x="{2 + i * w:.1f}" y="{30 - (r["accuracy"] - .5) / .5 * 28:.1f}" width="{w - 3:.1f}" '
                   f'height="{max((r["accuracy"] - .5) / .5 * 28, 1):.1f}" rx="2" '
                   f'fill="{OXBLOOD if r["accuracy"] >= .9 else PALE}"/>' for i, r in enumerate(rs))
    return svg(f'{bars}<line x1="0" x2="218" y1="{30 - .8 * 28:.1f}" y2="{30 - .8 * 28:.1f}" stroke="{INK_SOFT}" '
               f'stroke-dasharray="2 2" stroke-width=".8"/>')


def strip_svg(st_: list[str]) -> str:
    """Every scan after surgery, coloured by whether it is in the trend."""
    n = max(len(st_), 2)
    step = 204 / (n - 1)
    out = []
    for i, k in enumerate(st_):
        cx = 8 + i * step
        c = STATUS_COLOUR.get(k, GREY)
        if k in (tc.USED, tc.ADDED, tc.WHAT_IF):
            out.append(f'<circle cx="{cx:.1f}" cy="16" r="5" fill="{c}"/>')
        elif k == tc.LEFT_OUT:
            out.append(f'<path d="M{cx - 4:.1f},12 l8,8 m0,-8 l-8,8" stroke="{GREY}" stroke-width="1.8"/>')
        else:
            out.append(f'<circle cx="{cx:.1f}" cy="16" r="4.2" fill="none" stroke="{c}" stroke-width="1.6"/>')
    return svg(f'<line x1="8" x2="212" y1="16" y2="16" stroke="#EEE6D8"/>{"".join(out)}')


real_st = s[~s["what_if"] & (s["day"] >= 0)]["status"].tolist()
counts_by = pd.Series(real_st).value_counts()
NAMES = {tc.ROUGH: ("rougher scan", "rougher scans"), tc.SETTLING: ("settling", "settling"),
         tc.LEFT_OUT: ("left out by you", "left out by you"), tc.ADDED: ("added by you", "added by you")}
other = ", ".join(f"{int(counts_by[k])} {NAMES[k][int(counts_by[k]) != 1]}" for k in NAMES if k in counts_by)
if "slope" in a:
    year = abs(a["slope"])
    tiles = [
        ("Trend", f'{f(a["slope"])}<small>{per_yr}</small>', range_svg(a["lo"], a["hi"], a["slope"], vc),
         f'95% range {f(a["lo"])} to {f(a["hi"])}'),
        ("Smallest real change", f'{f(a["mdc"], sign=False)}<small>{u_short}</small>', compare_svg(year, a["mdc"]),
         f'a year of trend is {year / a["mdc"]:.0%} of it' if a["mdc"] else ""),
        ("Shuffle check", f'p = {a["p"]:.3f}', hist_svg(a["null"], a["slope"]),
         f'{a["p"] * 100:.1f} in 100 shuffled orders are as steep'),
        ("Next scans", f'{a["k90"]}<small>scans</small>' if a["k90"] else f"{tc.N_AHEAD}+<small>scans</small>",
         acc_svg(a["rows"], a["k90"]) if a["rows"] else "",
         f'to be 90% sure which path, about {a["by90"]:%b %Y}' if a["k90"] else "too small next to the noise"),
        ("Scans in the trend", f'{a["n"]}<small>of {a["n_post"]}</small>', strip_svg(real_st),
         other or "every scan after surgery"),
    ]
else:
    tiles = [("Scans in the trend", f'{a["n"]}<small>of {a["n_post"]}</small>', strip_svg(real_st), other)]
tiles_slot.markdown('<div class="tk-kpis">' + "".join(
    f'<div class="tk-kpi{changed("tile_" + l, v)}"><div class="l">{l}</div><div class="v">{v}</div>{p}'
    f'<div class="s">{d}</div></div>' for l, v, p, d in tiles) + "</div>", unsafe_allow_html=True)


# ---------- the chart ---------------------------------------------------------------------------
def ts(day: float) -> pd.Timestamp:
    return pd.Timestamp(on_date(day))


CLICK = {tc.USED: "click to leave it out", tc.LEFT_OUT: "click to put it back",
         tc.ADDED: "click to take it out again", tc.ROUGH: "click to add it", tc.SETTLING: "click to add it",
         tc.BEFORE: "", tc.WHAT_IF: "made up"}


DOMAIN = [tc.USED, tc.ADDED, tc.ROUGH, tc.SETTLING, tc.BEFORE, tc.LEFT_OUT, tc.WHAT_IF]
X_PATH = "M-0.7,-0.7L0.7,0.7M-0.7,0.7L0.7,-0.7"
STAR = ("M0,-1L0.24,-0.33L0.95,-0.31L0.38,0.12L0.59,0.81L0,0.4L-0.59,0.81L-0.38,0.12L-0.95,-0.31"
        "L-0.24,-0.33Z")


def y_top() -> float:
    """Top of the y axis, from the scans on view (and a made-up scan, if shown), rounded up. It stays
    the same while scans are clicked in and out, so the chart keeps its place; lines that run
    higher are clipped at the top."""
    on_view = series if show_early else series[series["day"] >= settle - 1]
    vals = list(on_view["value"].dropna()) + ([wi_val] if wi_on and wi_val is not None else [])
    top = max(vals) * 1.12 if vals and max(vals) > 0 else 1.0
    step = 10 ** np.floor(np.log10(top)) / 5
    return float(np.ceil(top / step) * step)


def build_chart() -> alt.LayerChart:
    """The chart in Vega-Lite, for the downloadable report. The page itself draws the same layers
    with trend_chart (see chart_data), which animates when a scan is clicked."""
    shown = s if show_early else s[(s["day"] >= settle - 1) | s["what_if"] | s["status"].eq(tc.ADDED)]
    pts = pd.DataFrame({"date": [ts(d) for d in shown["day"]], "value": shown["value"].to_numpy(),
                        "status": shown["status"].to_numpy(), "day": shown["day"].astype(int).to_numpy(),
                        "notes": shown["flags"].fillna("").to_numpy(),
                        "action": [CLICK[k] for k in shown["status"]]})
    layers, ys = [], list(pts["value"])
    if "slope" in a:
        u = s[s["used"]]
        d0, d1 = float(u["day"].min()), float(u["day"].max())
        grid = np.linspace(d0, d1, 40)
        yl = np.array([mt.line_at(a["line"], d) for d in grid])
        g = pd.DataFrame({"date": [ts(d) for d in grid], "y": yl})
        if show_band and np.isfinite(a["band"]):
            g["blo"], g["bhi"] = yl - a["band"], yl + a["band"]
            layers.append(alt.Chart(g).mark_area(color=INDIGO, opacity=.07, clip=True).encode(x="date:T", y="blo:Q", y2="bhi"))
            ys += list(g["bhi"])
        if show_fan:
            yrs = u["day"].to_numpy(float) / 365.25
            xm, ym = float(np.median(yrs)), float(np.median(u["value"]))
            g["flo"] = ym + a["lo"] * (grid / 365.25 - xm)
            g["fhi"] = ym + a["hi"] * (grid / 365.25 - xm)
            layers.append(alt.Chart(g).mark_area(color=OXBLOOD, opacity=.11, clip=True).encode(x="date:T", y="flo:Q", y2="fhi"))
            ys += list(g["fhi"])
        layers.append(alt.Chart(g).mark_line(color=OXBLOOD, strokeWidth=3).encode(x="date:T", y="y:Q"))
        if show_paths and a["rows"]:
            k = min(a["k90"] or 8, 12)
            fd = np.linspace(a["today"], a["today"] + k * a["every"], 20)
            paths = pd.concat([
                pd.DataFrame({"date": [ts(d1), ts(a["today"])], "y": [yl[-1], a["level"]], "path": "to today"}),
                pd.DataFrame({"date": [ts(d) for d in fd], "y": a["level"] + a["slope"] * (fd - a["today"]) / 365.25,
                              "path": "keeps rising"}),
                pd.DataFrame({"date": [ts(d) for d in fd], "y": a["level"], "path": "levels off"})])
            ys += list(paths["y"])
            layers.append(alt.Chart(paths).mark_line(strokeWidth=2, clip=True).encode(
                x="date:T", y="y:Q", detail="path:N",
                color=alt.Color("path:N", scale=alt.Scale(domain=["to today", "keeps rising", "levels off"],
                                                          range=[OXBLOOD, OXBLOOD, VERDIGRIS]), legend=None),
                strokeDash=alt.StrokeDash("path:N", scale=alt.Scale(domain=["to today", "keeps rising", "levels off"],
                                                                    range=[[2, 3], [7, 4], [7, 4]]), legend=None)))
            # always drawn (empty when out of reach), so a click never changes the chart's layers
            r90 = pd.DataFrame({"date": [ts(a["today"] + a["k90"] * a["every"])],
                                "label": [f"90% sure · {a['by90']:%b %Y}"]}) \
                if a["k90"] and a["k90"] <= 12 else pd.DataFrame({"date": pd.Series([], dtype="datetime64[ns]"),
                                                                    "label": pd.Series([], dtype=str)})
            layers.append(alt.Chart(r90).mark_rule(color=INK_SOFT, strokeDash=[2, 3]).encode(x="date:T"))
            layers.append(alt.Chart(r90).mark_text(align="right", baseline="bottom", dx=-4, dy=-4, fontSize=11,
                                                   color=INK_SOFT).encode(x="date:T", y=alt.datum(0), text="label:N"))
    if show_healthy and shown["mirror"].notna().any():
        h = shown[~shown["what_if"] & (shown["day"] >= 0)]
        hd = pd.DataFrame({"date": [ts(d) for d in h["day"]], "y": h["mirror"].to_numpy()})
        layers.append(alt.Chart(hd).mark_line(color=GREY, strokeWidth=1.4, point=alt.OverlayMarkDef(color=GREY, size=20))
                      .encode(x="date:T", y="y:Q"))
    ytop = y_top()
    if show_tx and source == "Dan S.":
        groups: list[list] = []          # treatments within two months share one label
        for name, months in widgets.TREATMENTS:
            d = months * widgets.DAYS_PER_MONTH
            if not show_early and d < settle - 1:
                continue
            if groups and d - groups[-1][1][-1] < 62:
                groups[-1][0] += f" · {name}"
                groups[-1][1].append(d)
            else:
                groups.append([name, [d]])
        tx = pd.DataFrame([{"date": ts(d), "label": name if j == 0 else ""}
                           for name, days in groups for j, d in enumerate(days)])
        if not tx.empty:
            layers.append(alt.Chart(tx).mark_rule(color=PLUM, strokeDash=[2, 3], opacity=.5).encode(x="date:T"))
            layers.append(alt.Chart(tx).mark_text(angle=270, align="right", baseline="bottom", dx=-4, dy=-3,
                                                  fontSize=10, color=PLUM)
                          .encode(x="date:T", y=alt.datum(ytop), text="label:N"))
    layers.append(alt.Chart(pts).mark_point(filled=True, strokeWidth=2.2, opacity=1).encode(
        x=alt.X("date:T", title=None, axis=alt.Axis(format="%b %Y", tickCount={"interval": "month", "step": 4}, labelOverlap="greedy", labelColor=INK_SOFT, tickColor=RULE,
                                                    domainColor=RULE, gridColor="#F0EADF", labelFontSize=11)),
        y=alt.Y("value:Q", title=unit, scale=alt.Scale(domain=[0, ytop], nice=False),
                axis=alt.Axis(labelColor=INK_SOFT, tickColor=RULE, domainColor=RULE, gridColor="#F0EADF",
                              titleColor=INK_SOFT, titleFontWeight="normal", labelFontSize=11)),
        shape=alt.Shape("status:N", scale=alt.Scale(domain=DOMAIN, range=["circle", "circle", "circle", "circle",
                                                                          "diamond", X_PATH, STAR]), legend=None),
        fill=alt.Fill("status:N", scale=alt.Scale(domain=DOMAIN, range=[INDIGO, INDIGO, CARD, CARD, GREY, GREY, PLUM]),
                      legend=None),
        stroke=alt.Stroke("status:N", scale=alt.Scale(domain=DOMAIN, range=["#FFFFFF", OCHRE, OCHRE, GREY, GREY,
                                                                            GREY, PLUM]), legend=None),
        size=alt.Size("status:N", scale=alt.Scale(domain=DOMAIN, range=[150, 150, 130, 90, 50, 120, 380]), legend=None),
        tooltip=[alt.Tooltip("date:T", title="Scan", format="%d %b %Y"),
                 alt.Tooltip("value:Q", title=unit, format=f".{nd}f"), alt.Tooltip("status:N", title="Status"),
                 alt.Tooltip("notes:N", title="Notes")],
    ))
    return (alt.layer(*layers).properties(height=430)
            .configure(font="Inter, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif", background=CARD)
            .configure_view(strokeWidth=0)
            .configure_axis(grid=True, labelFont="Inter, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"))


STYLE = {tc.USED: (INDIGO, "#FFFFFF", "circle", 150), tc.ADDED: (INDIGO, OCHRE, "circle", 150),
         tc.ROUGH: (CARD, OCHRE, "circle", 130), tc.SETTLING: (CARD, GREY, "circle", 90),
         tc.BEFORE: (GREY, GREY, "diamond", 50), tc.LEFT_OUT: (GREY, GREY, "x", 120),
         tc.WHAT_IF: (PLUM, PLUM, "star", 380)}


def _style(status: str) -> dict:
    f_, s_, sh, z = STYLE[status]
    return {"f": f_, "s": s_, "sh": sh, "z": z}


def _rows(xs, *cols) -> list[list[float]]:
    return [[round(float(x), 2)] + [round(float(c[i]), 4) for c in cols] for i, x in enumerate(xs)]


def chart_data() -> dict:
    """Everything the animated chart draws, in days since surgery. Same layers as build_chart()."""
    shown = s if show_early else s[(s["day"] >= settle - 1) | s["what_if"] | s["status"].eq(tc.ADDED)]
    flips = set(flipped)
    after = {}                               # each dot's look after one more click, shown at once
    for d in shown["day"]:
        d = int(d)
        if d in valid and not shown.loc[shown["day"] == d, "what_if"].any():
            alt_s = tc.label(series, replace(view, toggled=frozenset(flips ^ {d})))
            after[d] = alt_s.loc[alt_s["day"] == d, "status"].iloc[0]
    pts = []
    for _, r in shown.iterrows():
        d = int(r["day"])
        clickable = d in after
        pts.append({"d": d, "v": round(float(r["value"]), 4), "st": _style(r["status"]), "label": r["status"],
                    "notes": "" if pd.isna(r["flags"]) else str(r["flags"]).replace(";", ", ").replace("_", " "),
                    "act": CLICK[r["status"]], "c": clickable,
                    "alt": _style(after[d]) if clickable else None})
    out = {"h": 430, "unit": unit, "nd": nd, "surgery": f"{surgery:%Y-%m-%d}", "pts": pts,
           "line": None, "band": None, "fan": None, "paths": None, "r90": None, "healthy": None, "tx": []}
    days = [p["d"] for p in pts]
    if "slope" in a:
        u = s[s["used"]]
        d0, d1 = float(u["day"].min()), float(u["day"].max())
        grid = np.linspace(d0, d1, 40)
        yl = np.array([mt.line_at(a["line"], d) for d in grid])
        out["line"] = _rows(grid, yl)
        if show_band and np.isfinite(a["band"]):
            out["band"] = _rows(grid, yl - a["band"], yl + a["band"])
        if show_fan:
            yrs = u["day"].to_numpy(float) / 365.25
            xm, ym = float(np.median(yrs)), float(np.median(u["value"]))
            out["fan"] = _rows(grid, ym + a["lo"] * (grid / 365.25 - xm), ym + a["hi"] * (grid / 365.25 - xm))
        if show_paths and a["rows"]:
            k = min(a["k90"] or 8, 12)
            fd = np.linspace(a["today"], a["today"] + k * a["every"], 20)
            out["paths"] = {"today": _rows([d1, a["today"]], [yl[-1], a["level"]]),
                            "rise": _rows(fd, a["level"] + a["slope"] * (fd - a["today"]) / 365.25),
                            "level": _rows(fd, np.full_like(fd, a["level"]))}
            days += [float(fd[-1])]
            if a["k90"] and a["k90"] <= 12:
                out["r90"] = {"d": round(float(a["today"] + a["k90"] * a["every"]), 2),
                              "label": f"90% sure · {a['by90']:%b %Y}"}
    if show_healthy and shown["mirror"].notna().any():
        h = shown[~shown["what_if"] & (shown["day"] >= 0) & shown["mirror"].notna()]
        out["healthy"] = _rows(h["day"], h["mirror"].to_numpy())
    if show_tx and source == "Dan S.":
        groups: list[list] = []
        for name, months in widgets.TREATMENTS:
            d = months * widgets.DAYS_PER_MONTH
            if not show_early and d < settle - 1:
                continue
            if groups and d - groups[-1][1][-1] < 62:
                groups[-1][0] += f" · {name}"
                groups[-1][1].append(d)
            else:
                groups.append([name, [d]])
        out["tx"] = [{"d": round(d, 2), "label": name if j == 0 else ""}
                     for name, ds in groups for j, d in enumerate(ds)]
        days += [t["d"] for t in out["tx"]]
    lo, hi = min(days), max(days)
    pad = (hi - lo) * .03 or 10
    out["x0"], out["x1"] = round(lo - pad, 2), round(hi + pad, 2)
    out["ytop"] = y_top()
    return out


LANE_KEYS = ["f16", "f18", "f20"]       # the three cut-offs, looser to stricter


def trend3d_data(x0: float, x1: float) -> dict:
    """The 3D view: the same scans measured several ways, one lane each, with the current choices
    (start date, rougher scans, scans changed by hand). Each lane gets its own trend line, worked
    out here with the analysis's own code. A made-up scan goes on the main lane only."""
    v = replace(view, what_if=None, what_if_counts=False)
    if source == "Dan S." and unit == "mL":
        keys = LANE_KEYS if key in LANE_KEYS else LANE_KEYS + [key]
        lanes = [(tc.MEASURES[k][0].replace("Bright tissue, ", "").replace(" (main)", ""),
                  tc.from_results(scans, k), k == key) for k in keys]
        name_main = tc.MEASURES[key][0].replace("Bright tissue, ", "").replace(" (main)", "")
    else:
        lanes = [(measure, series, True)]
        name_main = measure
    main_series = next(sr for _, sr, m in lanes if m)
    if main_series["mirror"].notna().any():
        lanes.append((f"healthy side ({name_main})",
                      main_series.assign(value=main_series["mirror"]).dropna(subset=["value"]), False))
    out, top = [], 0.0
    for name, sr, is_main in lanes:
        ls = tc.label(sr, view if is_main else v)
        u = ls[ls["used"]]                      # the 3D view needs only each lane's trend, not the checks
        ud, uv = u["day"].to_numpy(float), u["value"].to_numpy(float)
        shown = ls if show_early else ls[ls["day"] >= settle - 1]
        shown = shown[(shown["day"] >= x0) & (shown["day"] <= x1)]
        healthy = name.startswith("healthy")
        pts = []
        for _, r in shown.iterrows():
            st_ = _style(r["status"])
            c = st_["f"] if st_["f"] not in (CARD, "#FFFFFF") else st_["s"]
            if healthy and r["used"]:
                c = VERDIGRIS
            pts.append({"d": int(r["day"]), "v": round(float(r["value"]), 4), "c": c,
                        "o": 1.0 if r["used"] else 0.55, "used": bool(r["used"]), "s": r["status"]})
            top = max(top, float(r["value"]))
        short = ("healthy" if healthy else name.split("cut-off ")[-1] if "cut-off" in name and "scaled" not in name
                 else "")
        lane = {"name": name, "short": short, "main": is_main, "pts": pts, "line": None, "slope": "",
                "trend": OXBLOOD if is_main else (VERDIGRIS if healthy else INDIGO)}
        if len(u) >= 3:                         # same rule and same functions as tc.analyse
            line, slope = mt.trend_line(ud, uv), mt.theil_sen(ud, uv)["slope_per_year"]
            d0, d1 = float(ud.min()), float(ud.max())
            lane["line"] = [[round(d0, 2), round(float(mt.line_at(line, d0)), 4)],
                            [round(d1, 2), round(float(mt.line_at(line, d1)), 4)]]
            lane["slope"] = f"{slope:+.{1 if unit == 'mL' else 3}f} {per_yr}"
        out.append(lane)
    days = [p["d"] for ln in out for p in ln["pts"]] or [x0, x1]
    pad = (max(days) - min(days)) * .03 or 10
    x0, x1 = round(min(days) - pad, 2), round(max(days) + pad, 2)
    top = top * 1.1 if top > 0 else 1.0
    step = 10 ** np.floor(np.log10(top)) / 2
    return {"lanes": out, "x0": x0, "x1": x1, "ytop": float(np.ceil(top / step) * step), "unit": unit,
            "nd": nd, "surgery": f"{surgery:%Y-%m-%d}"}


def swatch(kind: str, c: str) -> str:
    body = {"dot": f'<circle cx="9" cy="6" r="4.5" fill="{c}"/>',
            "ring": f'<circle cx="9" cy="6" r="4" fill="none" stroke="{c}" stroke-width="2"/>',
            "x": f'<path d="M5,2 l8,8 m0,-8 l-8,8" stroke="{c}" stroke-width="1.8"/>',
            "line": f'<line x1="1" x2="17" y1="6" y2="6" stroke="{c}" stroke-width="3"/>',
            "dash": f'<line x1="1" x2="17" y1="6" y2="6" stroke="{c}" stroke-width="2" stroke-dasharray="4 2"/>',
            "band": f'<rect x="1" y="1" width="16" height="10" rx="2" fill="{c}"/>'}[kind]
    return f'<svg viewBox="0 0 18 12">{body}</svg>'


legend = [("dot", INDIGO, "in the trend"), ("ring", OCHRE, "rougher scan"), ("x", GREY, "left out"),
          ("line", OXBLOOD, "trend"), ("band", "rgba(155,58,46,.18)", "range of trends")]
if show_band:
    legend.append(("band", "rgba(47,72,104,.12)", "one-scan noise"))
if show_paths:
    legend += [("dash", OXBLOOD, "keeps rising"), ("dash", VERDIGRIS, "levels off")]
if wi_on:
    legend.append(("dot", PLUM, "made-up scan"))
chart = build_chart()
with chart_head:
    h1, h2 = st.columns([5, 1.25], vertical_alignment="center")
    mode = h2.segmented_control("View", ["Basic", "3D"], default="3D", required=True, key="tk_mode",
                                label_visibility="collapsed", width="stretch",
                                help="3D shows the same scans measured several ways side by side. Drag to turn it.")
    if mode == "3D":
        hint = ('<span class="long">Each lane measures the same scans another way. Drag to turn it</span>'
                '<span class="short">Drag to turn. One lane per way of measuring</span>')
    else:
        hint = ('<span class="long">Click a dot to take it out of the trend, or put it back</span>'
                '<span class="short">Tap a dot to take it out, or put it back</span>')
    with h1:
        html(f'<div class="tk-cardhead"><span class="t">{measure}</span><span class="tk-hint">☝ {hint}</span></div>')
    if mode == "Basic":
        html('<div class="tk-legend">' + "".join(f"<span>{swatch(k, c)}{t}</span>" for k, c, t in legend)
             + "</div>")
    else:
        html('<div class="tk-legend">' + "".join(f"<span>{swatch(k, c)}{t}</span>" for k, c, t in [
            ("dot", INDIGO, "in the trend"), ("ring", OCHRE, "rougher scan"), ("x", GREY, "left out"),
            ("line", OXBLOOD, "your measure"), ("line", INDIGO, "other cut-offs"),
            ("line", VERDIGRIS, "healthy side")] + ([("dot", PLUM, "made-up scan")] if wi_on else []))
             + "</div>")
with chart_slot:
    cd = chart_data()
    if mode == "3D":
        three_views.trend3d(trend3d_data(cd["x0"], cd["x1"]), key="tk_3d", height=430)
    else:
        trend_chart.trend_chart(cd, key=chart_key(), on_flip=on_chart_click, height=430)


def vega_snippet(c: alt.LayerChart) -> str:
    """The chart as a self-contained snippet for the HTML report (draws from the Vega CDN)."""
    return ('<div id="vis" style="width:100%"></div>'
            '<script src="https://cdn.jsdelivr.net/npm/vega@6"></script>'
            '<script src="https://cdn.jsdelivr.net/npm/vega-lite@6"></script>'
            '<script src="https://cdn.jsdelivr.net/npm/vega-embed@7"></script>'
            f'<script>vegaEmbed("#vis", {c.properties(width="container").to_json()}, {{actions: false}});</script>')


# ---------- sections ----------------------------------------------------------------------------
def check(ok: bool | None, title: str, detail: str) -> str:
    c, sym = (VERDIGRIS, "✓") if ok else ((PLUM, "✗") if ok is False else (GREY, "·"))
    return (f'<div class="tk-check"><span class="ic" style="background:{c}">{sym}</span><div>'
            f'<div class="t">{title}</div><div class="d">{detail}</div></div></div>')


def scans_section() -> None:
    tbl = steps[steps["day"] >= (-10**6 if show_early else 0)]
    vmax = float(np.nanmax(tbl["value"])) or 1.0

    def delta(x: float | None) -> str:
        return '<span class="dim">·</span>' if x is None or pd.isna(x) else f"{x:+.{nd}f}"

    body = "".join(
        f'<tr class="{"wi" if r.status == tc.WHAT_IF else ("" if r.status in (tc.USED, tc.ADDED) else "off")}">'
        f'<td>{r.date:%d %b %Y}</td><td class="n dim">{r.day}</td>'
        f'<td class="n"><span class="bar"><i style="width:{max(r.value, 0) / vmax * 100:.0f}%;'
        f'background:{STATUS_COLOUR.get(r.status, INK)}"></i></span>{r.value:.{nd}f}</td>'
        f'<td><span class="pill" style="color:{STATUS_COLOUR.get(r.status, INK)};'
        f'background:{STATUS_COLOUR.get(r.status, INK)}17">{r.status}</span></td>'
        f'<td class="n">{delta(r.d_prev)}</td><td class="n">{delta(r.d_low)}</td>'
        f'<td class="dim">{r.notes or ""}</td></tr>' for r in tbl.itertuples())
    html(f'''<div class="tk-tablewrap"><table class="tk-table"><thead><tr><th>Date</th><th class="n">Day</th>
<th class="n">Value ({unit})</th><th>Status</th><th class="n">vs previous</th>
<th class="n">vs lowest so far</th><th>Notes</th></tr></thead><tbody>{body}</tbody></table></div>''')
    n_big = int(steps["step_beyond_noise"].sum())
    st.caption(f"Each scan in the trend is compared with the one before it and with the lowest so far, as "
               f"radiology follow-up does. {n_big} step{'s' if n_big != 1 else ''} between neighbouring scans "
               f"{'is' if n_big == 1 else 'are'} bigger than the smallest real change "
               f"({f(a.get('mdc'), sign=False)} {u_short}).")
    out = pd.DataFrame({"date": [str(d) for d in tbl["date"]], "day": tbl["day"], f"value_{unit}": tbl["value"].round(4),
                        "status": tbl["status"], "change_from_previous": tbl["d_prev"],
                        "change_from_lowest": tbl["d_low"], "notes": tbl["notes"]})
    st.download_button("Download this table (CSV)", out.to_csv(index=False), "scans.csv", "text/csv",
                       icon=":material/download:")


def next_section() -> None:
    if "slope" not in base:
        st.info("Too few scans in the trend to look ahead.")
        return
    left, right = st.columns([1, 1.25], gap="large")
    with left:
        st.markdown("**Try a made-up next scan**")
        st.toggle("Put a made-up scan on the chart", key="wi_on")
        st.slider("How many scans from now", 1, 12, key="wi_k", disabled=not st.session_state.wi_on,
                  help=f"At the usual spacing of {base['every']:.0f} days.")
        hi_val = round(float(np.nanmax(real["value"])) * 1.6, 1)
        st.slider(f"What it reads ({unit})", 0.0, hi_val, key=VKEY, step=0.1 if unit == "mL" else 0.005,
                  disabled=not st.session_state.wi_on)
        st.toggle("Count it in the trend", key="wi_count", disabled=not st.session_state.wi_on)
        if wi_on:
            wp = tc.which_path(base, wi_day, wi_val)
            msg = (f"A scan on <b>{on_date(wi_day):%d %b %Y}</b> reading <b>{wi_val:.{nd}f}</b> sits closer to "
                   f"<b>{wp['closer']}</b> (rising path {wp['rising']:.{nd}f}, level path {wp['level']:.{nd}f}). "
                   f"The paths are only {abs(wp['rising'] - wp['level']):.{nd}f} {u_short} apart that day, and one "
                   f"scan can land {f(base['band'], sign=False)} {u_short} either side by chance, so one scan rarely "
                   "settles it.")
            if view.what_if_counts:
                msg += f" Counted in, the trend becomes <b>{f(a['slope'])} {per_yr}</b> ({a['verdict']})."
            html(f'<div class="tk-say">{msg}</div>')
    with right:
        if base["rows"]:
            rows = base["rows"][:12]
            labels = [f"{on_date(base['today'] + r['days_ahead']):%b %y}" for r in rows]
            acc = [r["accuracy"] * 100 for r in rows]
            ffig = go.Figure(go.Bar(x=labels, y=acc, marker_color=[OXBLOOD if v >= 90 else PALE for v in acc],
                                    marker_line_width=0, text=[f"{v:.0f}%" for v in acc], textposition="outside",
                                    textfont=dict(size=10, color=INK_SOFT),
                                    hovertemplate="%{x}: right %{y:.0f}% of the time<extra></extra>"))
            ffig.add_hline(y=90, line=dict(color=INK_SOFT, dash="dot", width=1))
            ffig.update_layout(height=280, margin=dict(l=6, r=6, t=8, b=6), paper_bgcolor=CARD, plot_bgcolor=CARD,
                               font=dict(family=SANS, color=INK, size=11), bargap=.25)
            ffig.update_yaxes(range=[50, 105], ticksuffix="%", gridcolor="#F0EADF", fixedrange=True)
            ffig.update_xaxes(fixedrange=True)
            st.markdown("**How often the next scans pick the right path**")
            st.plotly_chart(ffig, config={"displayModeBar": False}, key="tk_fc")
            st.caption("After 1, 2, 3 … more scans at the usual spacing, choosing the path that fits better is "
                       "right this often. It assumes steady noise and spacing, so it estimates when, not a promise.")


def checks_section() -> None:
    if "slope" not in a:
        st.info("Too few scans in the trend for the checks.")
        return
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        items = [check(a["p"] < 0.05, f"Shuffle check · p = {a['p']:.3f}",
                       f"Shuffling which value goes with which date breaks any link with time. "
                       f"{a['p'] * 100:.1f} in 100 shuffles are as steep."),
                 check(a["loo_all_rising"] if a["slope"] > 0 else None,
                       f"Drop any one scan · {f(a['loo_min'])} to {f(a['loo_max'])}",
                       "No single scan makes the trend." if a["loo_all_rising"] else
                       "Leaving out one scan can flip the direction.")]
        if a["first_out"]:
            fo = a["first_out"]
            items.append(check(a["first_out_verdict"] == a["verdict"],
                               f"Without the first scan · {a['first_out_verdict']}",
                               f"{f(fo['slope_per_year'])} {per_yr}, range {f(fo['lo'])} to {f(fo['hi'])}. "
                               "The first scan is often the lowest, so it pulls the hardest."))
        if a["healthy"]:
            h = a["healthy"]
            share = abs(h["slope_per_year"] / a["slope"]) if a["slope"] else float("nan")
            items.append(check(a["healthy_verdict"] == "no trend found",
                               f"Healthy side · {f(h['slope_per_year'])} {per_yr}",
                               f"Creeps up too, about {share:.0%} as fast. A scanner change would move both sides, "
                               "so part of the rise may come from the scans."))
        html('<div class="tk-checks">' + "".join(items) + "</div>")
    with right:
        if source != "Dan S.":
            st.caption("The one-choice-at-a-time chart needs several measures of the same scans, as Dan's have.")
            return
        rb = robustness(scans).iloc[::-1]
        col = [OXBLOOD if c == "main" else (INDIGO if v == "rising" else GREY)
               for c, v in zip(rb["choice"], rb["verdict"])]
        rfig = go.Figure(go.Scatter(
            x=rb["slope"], y=rb["choice"], mode="markers", marker=dict(size=10, color=col),
            error_x=dict(type="data", symmetric=False, array=rb["hi"] - rb["slope"],
                         arrayminus=rb["slope"] - rb["lo"], color="#C9BFAE", thickness=2.2, width=0),
            customdata=np.stack([rb["lo"], rb["hi"], rb["verdict"], rb["n"]], axis=1),
            hovertemplate="%{y}: %{x:+.2f} mL/yr<br>range %{customdata[0]:+.2f} to %{customdata[1]:+.2f}"
                          "<br>%{customdata[2]}, %{customdata[3]} scans<extra></extra>"))
        rfig.add_vline(x=0, line=dict(color=INK_SOFT, width=1))
        rfig.update_layout(height=300, margin=dict(l=6, r=6, t=6, b=6), paper_bgcolor=CARD, plot_bgcolor=CARD,
                           font=dict(family=SANS, color=INK, size=11), showlegend=False)
        rfig.update_xaxes(title=dict(text="mL a year, with 95% range", font=dict(size=10)), gridcolor="#F0EADF",
                          fixedrange=True)
        rfig.update_yaxes(fixedrange=True)
        n_r = int((rb["verdict"] == "rising").sum()) - 1
        st.markdown(f"**Change one choice at a time** · {n_r} of 8 still rise")
        st.plotly_chart(rfig, config={"displayModeBar": False}, key="tk_rb")


def report_section() -> None:
    md = tc.report_markdown(case[0].upper() + case[1:], measure, unit, view, a, steps, date.today())
    left, right = st.columns([2.2, 1], gap="large")
    with right:
        st.markdown("**Take it to an appointment**")
        st.caption("A one-page summary of what's on screen: the settings, the trend and its checks, "
                   "every scan, and the question to ask.")
        st.download_button("Download report (HTML)", tc.report_html(md, vega_snippet(chart)),
            "mri-trend-report.html", "text/html", icon=":material/download:", type="primary", width="stretch")
        st.download_button("Download report (Markdown)", md, "mri-trend-report.md", "text/markdown",
                           icon=":material/download:", width="stretch")
        st.caption("Open the HTML file in a browser and print it to PDF for paper.")
    with left:
        with st.container(height=480, border=True, key="report"):
            st.markdown(md)


def data_section() -> None:
    left, right = st.columns([1.4, 1], gap="large")
    with left:
        st.markdown("**Track someone else's scans**")
        st.markdown(
            "Any table of volumes measured the same way at each scan works: one row per scan with the date "
            "and the volume, and optionally whether the scan was taken differently. Choose **Your table** "
            "under *Data*, upload the CSV and set the surgery date. It stays in this browser session and is "
            "never saved.\n\n"
            "Getting the volumes from the MRI files themselves needs the scans aligned to one another and a "
            "brain mask, which the case's data lab made for Dan. `docs/INPUTS.md` in the repository lists "
            "what the full analysis reads.")
    with right:
        st.markdown("**Template**")
        st.code("\n".join(l for l in tc.TEMPLATE.splitlines() if not l.startswith("#"))[:200] + "\n…",
                language="text")
        st.download_button("Download the template", tc.TEMPLATE, "tracker-template.csv", "text/csv",
                           icon=":material/download:", key="tmpl2")


with sec_box, st.container(key=f"sec_{SECTIONS.index(section)}"):
    {"Scans": scans_section, "Next scans": next_section, "Checks": checks_section,
     "Report": report_section, "Your data": data_section}[section]()

html(f'<div class="tk-foot">{tc.DISCLAIMER} A question for the care team, not a diagnosis. '
     f'{tc.CREDIT} · <a href="https://github.com/DanielIbraev/parallax" target="_blank">'
     'method and code</a></div>')
