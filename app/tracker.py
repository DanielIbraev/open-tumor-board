"""Tracker: analysis 02 as a tool. Pick the measure, when the counting starts, which scans
count, add a made-up next scan, and every number on the page is recomputed live with the
analysis's own functions (app/tracker_core.py, otb/mri_trend.py). Exports a one-page summary.

Reads results/ only, or a table the user uploads in the browser (kept in memory for this
session, never saved). Never opens data/private/.
"""
from __future__ import annotations

import importlib
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))
import otb.mri_trend  # noqa: E402
import tracker_core  # noqa: E402
import widgets  # noqa: E402

# Same reason as story.py: Streamlit Cloud can keep stale copies of imported modules after a pull.
importlib.reload(otb.mri_trend)
importlib.reload(widgets)
importlib.reload(tracker_core)
tc = tracker_core
mt = otb.mri_trend

RESULTS = ROOT / "results"
INK, INK_SOFT, RULE = "#2B231C", "#6B5E52", "#E4DCCB"
OXBLOOD, INDIGO, OCHRE, VERDIGRIS, PLUM = "#9B3A2E", "#2F4868", "#B5852A", "#4C7A5C", "#6E3F66"
GREY = "#A49B8F"
SANS = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
STATUS_COLOUR = {tc.USED: INDIGO, tc.ROUGH: OCHRE, tc.SETTLING: GREY, tc.BEFORE: GREY,
                 tc.LEFT_OUT: GREY, tc.WHAT_IF: PLUM}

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
  .tk-title {{ font-size: 1.45rem; }} }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background: #FFFDF9; border-color: {RULE} !important;
  border-radius: 12px !important; }}
.tk-head {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 1rem; flex-wrap: wrap;
  margin-bottom: .4rem; }}
.tk-eyebrow {{ font-size: .74rem; letter-spacing: .12em; text-transform: uppercase; color: {INK_SOFT}; margin: 0; }}
.tk-title {{ font-size: 1.7rem; font-weight: 650; color: {INK}; margin: .1rem 0 .15rem; letter-spacing: -.01em; }}
.tk-sub {{ color: {INK_SOFT}; font-size: .95rem; margin: 0; }}
.tk-sub b {{ color: {INK}; font-weight: 600; }}
.tk-badge {{ font-size: .78rem; color: {OXBLOOD}; border: 1px solid {OXBLOOD}33; background: {OXBLOOD}0D;
  border-radius: 999px; padding: .25rem .7rem; white-space: nowrap; }}
.tk-kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: .7rem; margin: .2rem 0 .9rem; }}
@media (max-width: 1000px) {{ .tk-kpis {{ grid-template-columns: repeat(3, 1fr); }} }}
@media (max-width: 640px) {{ .tk-kpis {{ grid-template-columns: repeat(2, 1fr); }} }}
.tk-kpi {{ background: #FFFDF9; border: 1px solid {RULE}; border-radius: 12px; padding: .75rem .9rem .7rem; }}
.tk-kpi .l {{ font-size: .72rem; letter-spacing: .08em; text-transform: uppercase; color: {INK_SOFT}; }}
.tk-kpi .v {{ font-size: 1.55rem; font-weight: 650; color: {INK}; line-height: 1.15; margin: .25rem 0 .15rem;
  font-variant-numeric: tabular-nums; letter-spacing: -.01em; }}
.tk-kpi .v small {{ font-size: .8rem; font-weight: 500; color: {INK_SOFT}; margin-left: .15rem; }}
.tk-kpi .s {{ font-size: .8rem; color: {INK_SOFT}; line-height: 1.35; }}
.tk-chip {{ display: inline-block; font-size: .72rem; font-weight: 600; border-radius: 999px; padding: .1rem .55rem;
  margin-left: .35rem; vertical-align: middle; }}
.tk-row {{ display: flex; gap: .7rem; align-items: flex-start; padding: .55rem 0; border-bottom: 1px solid {RULE}; }}
.tk-row:last-child {{ border-bottom: none; }}
.tk-row .ic {{ flex: 0 0 1.4rem; height: 1.4rem; border-radius: 50%; color: white; font-size: .8rem;
  display: flex; align-items: center; justify-content: center; margin-top: .1rem; }}
.tk-row .t {{ font-weight: 600; color: {INK}; font-size: .95rem; }}
.tk-row .d {{ color: {INK_SOFT}; font-size: .86rem; line-height: 1.45; }}
.tk-foot {{ color: {INK_SOFT}; font-size: .8rem; text-align: center; margin-top: 1.6rem; }}
.tk-legend {{ font-size: .8rem; color: {INK_SOFT}; }}
.tk-legend i {{ display: inline-block; width: .6rem; height: .6rem; border-radius: 50%; margin: 0 .3rem 0 .8rem; }}
.tk-tablewrap {{ overflow-x: auto; border: 1px solid {RULE}; border-radius: 12px; background: #FFFDF9; margin: .4rem 0 .5rem; }}
table.tk-table {{ border-collapse: collapse; width: 100%; font-size: .88rem; min-width: 720px; }}
.tk-table th {{ text-align: left; font-weight: 600; font-size: .74rem; letter-spacing: .05em; text-transform: uppercase;
  color: {INK_SOFT}; padding: .6rem .8rem; border-bottom: 1px solid {RULE}; background: #FBF7EF; white-space: nowrap; }}
.tk-table td {{ padding: .5rem .8rem; border-bottom: 1px solid #F0EADF; color: {INK}; white-space: nowrap; }}
.tk-table tr:last-child td {{ border-bottom: none; }}
.tk-table tbody tr:hover {{ background: #FBF7EF; }}
.tk-table tr.wi {{ background: {PLUM}0D; }}
.tk-table .n {{ text-align: right; font-variant-numeric: tabular-nums; }}
.tk-table .dim {{ color: {INK_SOFT}; }}
.tk-table .big {{ color: {OXBLOOD}; font-weight: 700; }}
.tk-table .pill {{ font-size: .76rem; font-weight: 600; border-radius: 999px; padding: .12rem .55rem; }}
.tk-table .bar {{ display: inline-block; width: 46px; height: 5px; background: #F0EADF; border-radius: 3px;
  margin-right: .55rem; vertical-align: middle; overflow: hidden; }}
.tk-table .bar i {{ display: block; height: 100%; border-radius: 3px; opacity: .75; }}
[data-baseweb="select"] > div, [data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"], [data-testid="stDateInput"] input, [data-testid="stFileUploaderDropzone"], [data-testid="stButtonGroup"] button:not([kind$="Active"]),
[data-testid="stPopover"] button, .stDownloadButton button:not([kind="primary"]) {{ background: #FFFDF9 !important; }}
.tk-eyebrow, .tk-title, .tk-sub {{ max-width: none !important; }}
.st-key-report h1 {{ font-size: 1.35rem !important; }} .st-key-report h2 {{ font-size: 1.05rem !important;
  border-bottom: 1px solid {RULE}; padding-bottom: .2rem; }}
.st-key-report p, .st-key-report li, .st-key-report td, .st-key-report th {{ font-size: .88rem !important; }}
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

# ---------- header ------------------------------------------------------------------------------
head = st.empty()

# ---------- controls ----------------------------------------------------------------------------
with st.container(border=True):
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
        show_fan = st.checkbox("Range of trends", value=True)
        show_band = st.checkbox("One-scan noise range", value=True)
        show_paths = st.checkbox("Next scans: both paths", value=True)
        show_healthy = st.checkbox("Healthy side", value=False)
        show_tx = st.checkbox("Treatments", value=source == "Dan S.")
        show_early = st.checkbox("Scans before counting starts", value=False)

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
    unit, measure = "mL", "volume_ml from your table"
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

# ---------- slots, filled once everything is computed --------------------------------------------
kpi_slot = st.container()
chart_box = st.container(border=True)
t_scans, t_next, t_checks, t_report, t_data = st.tabs(
    [":material/table_rows: Scans", ":material/update: What if", ":material/fact_check: Checks",
     ":material/description: Report", ":material/dataset: Your data"])

real = series[series["day"] >= 0]
with t_scans:
    opts = [int(d) for d in real["day"]]
    left_out = st.multiselect("Leave scans out of the trend", opts, key=f"leave_{source}",
                              format_func=lambda d: f"{on_date(d):%d %b %Y}",
                              placeholder="Pick a scan to see the trend without it")
    scans_slot = st.container()

base_view = tc.View(settle=settle, with_rough=with_rough, left_out=frozenset(left_out), surgery=surgery)
base = tc.analyse(tc.label(series, base_view), settle, surgery)

with t_next:
    if "slope" in base:
        w1, w2, w3 = st.columns([1.4, 1.4, 1.2], vertical_alignment="bottom")
        k_ahead = w1.slider("Scans from now", 1, 12, 1, key="wi_k",
                            help=f"At the usual spacing of {base['every']:.0f} days.")
        wi_day = int(round(base["today"] + k_ahead * base["every"]))
        hi_val = float(np.nanmax(real["value"])) * 1.6
        wi_val = w2.slider(f"Its value ({unit})", 0.0, round(hi_val, 1),
                           round(float(base["level"]), 1), step=0.1 if unit == "mL" else 0.005,
                           key=f"wi_v_{source}_{key}")
        on = w3.toggle("Show on chart", value=False, key="wi_on")
        counts = w3.toggle("Count it in the trend", value=False, key="wi_count", disabled=not on)
        next_slot = st.container()
    else:
        on = False

view = tc.View(settle=settle, with_rough=with_rough, left_out=frozenset(left_out),
               what_if=(wi_day, wi_val) if on else None, what_if_counts=bool(on and counts),
               surgery=surgery)
s = tc.label(series, view)
a = tc.analyse(s, settle, surgery)
steps = tc.step_table(s, a.get("mdc", float("nan")))


def f(x: float, n: int = nd, sign: bool = True) -> str:
    return tc.fmt(x, n, sign)


# ---------- header ------------------------------------------------------------------------------
post = series[series["day"] >= 0]
head.markdown(f"""<div class="tk-head"><div>
<div class="tk-eyebrow">open-tumor-board · Tracker</div>
<div class="tk-title">MRI trend tracker</div>
<div class="tk-sub"><b>{case[0].upper() + case[1:]}</b> · surgery {surgery:%d %b %Y} · {len(post)} scans after surgery,
last {on_date(post['day'].max()):%d %b %Y}</div></div>
<span class="tk-badge">{tc.DISCLAIMER}</span></div>""", unsafe_allow_html=True)

# ---------- KPI tiles ---------------------------------------------------------------------------
VERDICT_STYLE = {"rising": (OXBLOOD, "Rising"), "falling": (VERDIGRIS, "Falling"),
                 "no trend found": (GREY, "No clear trend"), "too few scans": (GREY, "Too few scans")}
vc, vt = VERDICT_STYLE[a["verdict"]]
chip = f'<span class="tk-chip" style="color:{vc};background:{vc}1A">{vt}</span>'
counts_by = s[~s["what_if"]]["status"].value_counts()
PLURAL = {tc.ROUGH: ("rougher scan", "rougher scans"), tc.SETTLING: ("settling", "settling"),
          tc.LEFT_OUT: ("left out", "left out")}
other = ", ".join(f"{int(counts_by[k])} {PLURAL[k][int(counts_by[k]) != 1]}" for k in PLURAL if k in counts_by)
if "slope" in a:
    if a["k90"]:
        k90 = (f'{a["k90"]}<small>scans</small>', f'about {a["by90"]:%b %Y}, to be 90% sure which path'
               + ("" if a["verdict"] in ("rising", "falling") else " (if the trend is real)"))
    else:
        k90 = (f"{tc.N_AHEAD}+<small>scans</small>", "the trend is too small next to the noise to call")
    tiles = [
        ("Trend", f'{f(a["slope"])}<small>{u_short}/yr</small>{chip}',
         f'95% range {f(a["lo"])} to {f(a["hi"])}'),
        ("Smallest real change", f'{f(a["mdc"], sign=False)}<small>{u_short}</small>',
         f'one scan-to-scan step must beat this; the trend adds {f(abs(a["slope"]) * a["years"], sign=False)} '
         f'{u_short} over {a["years"]:.1f} yr'),
        ("Shuffle check", f'p = {a["p"]:.3f}',
         f'{a["p"] * 100:.1f} in 100 random orderings are as steep'),
        ("Next scans", *k90),
        ("Scans in the trend", f'{a["n"]}<small>of {a["n_post"]}</small>', other or "every scan after surgery"),
    ]
else:
    tiles = [("Trend", f"n/a{chip}", "fewer than 3 scans in the trend"),
             ("Scans in the trend", f'{a["n"]}<small>of {a["n_post"]}</small>', other)]
kpi_slot.markdown('<div class="tk-kpis">' + "".join(
    f'<div class="tk-kpi"><div class="l">{l}</div><div class="v">{v}</div><div class="s">{d}</div></div>'
    for l, v, d in tiles) + "</div>", unsafe_allow_html=True)


# ---------- the chart ---------------------------------------------------------------------------
def ts(day: float) -> pd.Timestamp:
    return pd.Timestamp(on_date(day))


def build_chart() -> go.Figure:
    fig = go.Figure()
    shown = s if show_early else s[(s["day"] >= settle - 1) | s["what_if"]]
    if "slope" in a:
        u = s[s["used"]]
        d0, d1 = float(u["day"].min()), float(u["day"].max())
        grid = np.linspace(d0, d1, 40)
        yl = np.array([mt.line_at(a["line"], d) for d in grid])
        xs = [ts(d) for d in grid]
        if show_band and np.isfinite(a["band"]):
            fig.add_trace(go.Scatter(x=xs + xs[::-1], y=list(yl + a["band"]) + list((yl - a["band"])[::-1]),
                                     fill="toself", fillcolor="rgba(47,72,104,.07)", line=dict(width=0),
                                     hoverinfo="skip", name="One-scan noise range"))
        if show_fan:
            yrs = u["day"].to_numpy(float) / 365.25
            xm, ym = float(np.median(yrs)), float(np.median(u["value"]))
            lo = ym + a["lo"] * (grid / 365.25 - xm)
            hi = ym + a["hi"] * (grid / 365.25 - xm)
            fig.add_trace(go.Scatter(x=xs + xs[::-1], y=list(hi) + list(lo[::-1]), fill="toself",
                                     fillcolor="rgba(155,58,46,.10)", line=dict(width=0),
                                     hoverinfo="skip", name="Range of trends (95%)"))
        fig.add_trace(go.Scatter(x=xs, y=yl, mode="lines", line=dict(color=OXBLOOD, width=3),
                                 name=f"Trend {f(a['slope'])} {u_short}/yr", hoverinfo="skip"))
        if show_paths and a["today"] > d1:
            fig.add_trace(go.Scatter(x=[ts(d1), ts(a["today"])], y=[yl[-1], a["level"]], mode="lines",
                                     line=dict(color=OXBLOOD, width=1.5, dash="dot"), hoverinfo="skip",
                                     showlegend=False))
        if show_paths and a["rows"]:
            k = min(a["k90"] or 8, 12)
            fd = np.linspace(a["today"], a["today"] + k * a["every"], 30)
            fx = [ts(d) for d in fd]
            rise = a["level"] + a["slope"] * (fd - a["today"]) / 365.25
            fig.add_trace(go.Scatter(x=fx, y=rise, mode="lines", line=dict(color=OXBLOOD, width=2, dash="dash"),
                                     name="If it keeps rising", hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=fx, y=np.full_like(fd, a["level"]), mode="lines",
                                     line=dict(color=VERDIGRIS, width=2, dash="dash"),
                                     name="If it levels off", hoverinfo="skip"))
            if a["k90"] and a["k90"] <= 12:
                fig.add_vline(x=ts(a["today"] + a["k90"] * a["every"]).timestamp() * 1000,
                              line=dict(color=INK_SOFT, width=1, dash="dot"),
                              annotation=dict(text=f"90% sure which path · {a['by90']:%b %Y}",
                                              font=dict(size=11, color=INK_SOFT)), annotation_position="bottom left")
    if show_healthy and shown["mirror"].notna().any():
        h = shown[~shown["what_if"] & (shown["day"] >= 0)]
        fig.add_trace(go.Scatter(x=[ts(d) for d in h["day"]], y=h["mirror"], mode="lines+markers",
                                 line=dict(color=GREY, width=1.4), marker=dict(size=5, color=GREY),
                                 name="Healthy side", hovertemplate="%{x|%d %b %Y}<br>healthy side %{y:.2f}<extra></extra>"))
    styles = {tc.USED: dict(color=INDIGO, size=10, line=dict(color="white", width=1.5)),
              tc.ROUGH: dict(color="rgba(0,0,0,0)", size=10, line=dict(color=OCHRE, width=2.4)),
              tc.SETTLING: dict(color="rgba(0,0,0,0)", size=8, line=dict(color=GREY, width=1.6)),
              tc.BEFORE: dict(color=GREY, size=7, symbol="diamond"),
              tc.LEFT_OUT: dict(color=GREY, size=9, symbol="x-thin", line=dict(color=GREY, width=2.4)),
              tc.WHAT_IF: dict(color=PLUM, size=16, symbol="star", line=dict(color="white", width=1))}
    for stt, m in styles.items():
        p = shown[shown["status"] == stt]
        if p.empty:
            continue
        cd = np.stack([p["status"], p["flags"].fillna(""), p["day"].astype(str)], axis=1)
        fig.add_trace(go.Scatter(x=[ts(d) for d in p["day"]], y=p["value"], mode="markers", marker=m,
                                 name=stt[0].upper() + stt[1:], customdata=cd,
                                 hovertemplate="<b>%{x|%d %b %Y}</b> · day %{customdata[2]}<br>"
                                               f"%{{y:.{nd}f}} {unit}<br>%{{customdata[0]}}"
                                               "<br><i>%{customdata[1]}</i><extra></extra>"))
    if show_tx and source == "Dan S.":
        groups: list[list] = []          # treatments within two months share one line and label
        for name, months in widgets.TREATMENTS:
            d = months * widgets.DAYS_PER_MONTH
            if not show_early and d < settle - 1:
                continue
            if groups and d - groups[-1][1][-1] < 62:
                groups[-1][0] += f" · {name}"
                groups[-1][1].append(d)
            else:
                groups.append([name, [d]])
        for name, days in groups:
            for j, d in enumerate(days):
                lab = dict(annotation=dict(text=name, font=dict(size=10, color=PLUM), textangle=-90, yanchor="top"),
                           annotation_position="top right") if j == 0 else {}
                fig.add_vline(x=ts(d).timestamp() * 1000, line=dict(color=PLUM, width=1, dash="dot"), opacity=.5, **lab)
    fig.update_layout(
        height=470, margin=dict(l=8, r=8, t=24, b=8), paper_bgcolor="#FFFDF9", plot_bgcolor="#FFFDF9",
        font=dict(family=SANS, color=INK, size=13), hovermode="closest",
        legend=dict(orientation="h", yanchor="top", y=-0.1, x=0, font=dict(size=12)),
        hoverlabel=dict(bgcolor="white", font=dict(family=SANS, size=12)))
    fig.update_xaxes(showgrid=True, gridcolor="#F0EADF", linecolor=RULE, ticks="outside", tickcolor=RULE,
                     tickformat="%b %Y")
    fig.update_yaxes(title=dict(text=f"{measure.split(',')[0]} ({unit})", font=dict(size=12, color=INK_SOFT)),
                     showgrid=True, gridcolor="#F0EADF", zeroline=False, linecolor=RULE, rangemode="tozero")
    return fig


fig = build_chart()
with chart_box:
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True},
                    key="tk_chart")
    st.caption(f"{measure}. Filled dots are in the trend; hollow amber dots are rougher scans; hover a dot for "
               f"its date and notes. {tc.DISCLAIMER} {tc.CREDIT if source == 'Dan S.' else ''}")

# ---------- scans table -------------------------------------------------------------------------
with scans_slot:
    tbl = steps[steps["day"] >= (-10**6 if show_early else 0)]
    vmax = float(np.nanmax(tbl["value"])) or 1.0

    def delta(x: float | None, big: bool = False) -> str:
        if x is None or pd.isna(x):
            return '<span class="dim">·</span>'
        return f'<span class="{"big" if big else ""}">{x:+.{nd}f}</span>'

    body = "".join(
        f'<tr class="{"wi" if r.status == tc.WHAT_IF else ""}"><td>{r.date:%d %b %Y}</td><td class="n dim">{r.day}</td>'
        f'<td class="n"><span class="bar"><i style="width:{max(r.value, 0) / vmax * 100:.0f}%;'
        f'background:{STATUS_COLOUR.get(r.status, INK)}"></i></span>{r.value:.{nd}f}</td>'
        f'<td><span class="pill" style="color:{STATUS_COLOUR.get(r.status, INK)};'
        f'background:{STATUS_COLOUR.get(r.status, INK)}17">{r.status}</span></td>'
        f'<td class="n">{delta(r.d_prev, r.step_beyond_noise)}</td><td class="n">{delta(r.d_low)}</td>'
        f'<td class="dim">{r.notes or ""}</td></tr>' for r in tbl.itertuples())
    html(f'''<div class="tk-tablewrap"><table class="tk-table"><thead><tr><th>Date</th><th class="n">Day</th>
<th class="n">Value ({unit})</th><th>Status</th><th class="n">Change from previous</th>
<th class="n">Change from lowest so far</th><th>Notes</th></tr></thead><tbody>{body}</tbody></table></div>''')
    tbl = pd.DataFrame({"date": [str(d) for d in tbl["date"]], "day": tbl["day"], f"value_{unit}": tbl["value"].round(4),
                        "status": tbl["status"], "change_from_previous": tbl["d_prev"],
                        "change_from_lowest": tbl["d_low"], "notes": tbl["notes"]})
    n_big = int(steps["step_beyond_noise"].sum())
    st.caption(
        f"{n_big} step{'s' if n_big != 1 else ''} between neighbouring scans in the trend "
        f"{'is' if n_big == 1 else 'are'} bigger than the smallest real change ({f(a.get('mdc'), sign=False)} {u_short}). "
        "Radiology follow-up compares each scan with the previous one and with the lowest one so far. "
        "A lowest value is partly noise, so change from it runs a little high.")
    st.download_button("Download this table (CSV)", tbl.to_csv(index=False), "scans.csv", "text/csv",
                       icon=":material/download:")

# ---------- what if -----------------------------------------------------------------------------
if "slope" in base:
    with next_slot:
        wp = tc.which_path(base, wi_day, wi_val)
        g1, g2 = st.columns(2)
        with g1:
            html(f"""<div class="tk-row"><span class="ic" style="background:{INDIGO}">?</span><div>
<div class="t">A scan on {on_date(wi_day):%d %b %Y} reading {wi_val:.{nd}f} {u_short}</div>
<div class="d">If the rise continues, that day should read about <b>{wp['rising']:.{nd}f}</b>. If it has levelled off,
about <b>{wp['level']:.{nd}f}</b>. This value sits closer to <b>{wp['closer']}</b>, and
{'inside' if wp['inside_band'] else 'outside'} the range one scan can land in by noise alone.</div></div></div>""")
        with g2:
            if a.get("slope") is not None and view.what_if_counts:
                html(f"""<div class="tk-row"><span class="ic" style="background:{PLUM}">★</span><div>
<div class="t">Trend with it counted: {f(a['slope'])} {u_short}/yr ({a['verdict']})</div>
<div class="d">Range {f(a['lo'])} to {f(a['hi'])}, from {a['n']} scans. Without it: {f(base['slope'])}
({base['verdict']}).</div></div></div>""")
            else:
                html(f"""<div class="tk-row"><span class="ic" style="background:{GREY}">i</span><div>
<div class="t">One scan rarely settles it</div>
<div class="d">The two paths are only {abs(wp['rising'] - wp['level']):.{nd}f} {u_short} apart on that day, and one
scan can land {f(base['band'], sign=False)} {u_short} either side by noise. Turn on <i>Count it in the trend</i> to see
how one more scan moves the trend.</div></div></div>""")
        if base["rows"]:
            fc = pd.DataFrame(base["rows"])[["k", "days_ahead", "accuracy"]].head(12)
            fc["date"] = [f"{on_date(base['today'] + d):%b %Y}" for d in fc["days_ahead"]]
            fc["if rising"] = [base["level"] + base["slope"] * d / 365.25 for d in fc["days_ahead"]]
            ffig = go.Figure(go.Bar(x=fc["date"], y=fc["accuracy"] * 100,
                                    marker_color=[OXBLOOD if v >= 90 else "#D9C9B0" for v in fc["accuracy"] * 100],
                                    hovertemplate="%{x}: right %{y:.0f}% of the time<extra></extra>"))
            ffig.add_hline(y=90, line=dict(color=INK_SOFT, dash="dot", width=1),
                           annotation=dict(text="90%", font=dict(size=11, color=INK_SOFT)),
                           annotation_position="top left")
            ffig.update_layout(height=230, margin=dict(l=8, r=8, t=30, b=8), paper_bgcolor="#FFFDF9",
                               plot_bgcolor="#FFFDF9", font=dict(family=SANS, color=INK, size=12),
                               title=dict(text="How often the next scans would pick the right path",
                                          font=dict(size=13, family=SANS), x=0, xanchor="left"))
            ffig.update_yaxes(range=[50, 100], ticksuffix="%", gridcolor="#F0EADF")
            st.plotly_chart(ffig, width="stretch", config={"displayModeBar": False}, key="tk_fc")
            st.caption("After 1, 2, 3 … more scans at the usual spacing, choosing the path that fits better is "
                       "right this often. Assumes steady noise and spacing, so it estimates when, not a promise.")

# ---------- checks ------------------------------------------------------------------------------
with t_checks:
    if "slope" not in a:
        st.info("Too few scans in the trend for the checks.")
    else:
        def row(ok: bool | None, title: str, detail: str) -> str:
            c, sym = (VERDIGRIS, "✓") if ok else ((PLUM, "✗") if ok is False else (GREY, "·"))
            return (f'<div class="tk-row"><span class="ic" style="background:{c}">{sym}</span><div>'
                    f'<div class="t">{title}</div><div class="d">{detail}</div></div></div>')

        k1, k2 = st.columns([1, 1.15], gap="large")
        with k1:
            st.markdown("**Checks on this trend**")
            items = [row(a["p"] < 0.05, f"Shuffle check: p = {a['p']:.3f}",
                         "Shuffling which value belongs to which date breaks any real link with time. "
                         f"{a['p'] * 100:.1f} in 100 shuffles give a trend this steep."),
                     row(a["loo_all_rising"], f"Drop any one scan: {f(a['loo_min'])} to {f(a['loo_max'])} {u_short}/yr",
                         "No single scan makes the rise." if a["loo_all_rising"] else
                         "Leaving out one scan can flip the direction.")]
            if a["first_out"]:
                fo = a["first_out"]
                items.append(row(a["first_out_verdict"] == a["verdict"],
                                 f"Without the first scan ({on_date(a['first_day']):%b %Y}): "
                                 f"{f(fo['slope_per_year'])}, {a['first_out_verdict']}",
                                 f"Range {f(fo['lo'])} to {f(fo['hi'])}. The first scan is often the lowest, "
                                 "so it pulls the trend up the most."))
            if a["healthy"]:
                h = a["healthy"]
                ratio = abs(h["slope_per_year"] / a["slope"]) if a["slope"] else float("nan")
                items.append(row(a["healthy_verdict"] == "no trend found",
                                 f"Healthy side: {f(h['slope_per_year'])} {u_short}/yr, {a['healthy_verdict']}",
                                 f"About {ratio:.0%} of the rise near the cavity. A scanner or setting change "
                                 "would tend to move both sides, so part of the rise may come from the scans."))
            n_big = int(steps["step_beyond_noise"].sum())
            items.append(row(None, f"{n_big} single step{'s' if n_big != 1 else ''} beyond noise",
                             "A slow rise shows across many scans, not in any one step."))
            html("".join(items))
        with k2:
            if source == "Dan S.":
                st.markdown("**Change one choice at a time**")
                rb = robustness(scans)
                rb = rb.iloc[::-1]
                col = [OXBLOOD if c == "main" else (INDIGO if v == "rising" else GREY)
                       for c, v in zip(rb["choice"], rb["verdict"])]
                rfig = go.Figure(go.Scatter(
                    x=rb["slope"], y=rb["choice"], mode="markers", marker=dict(size=10, color=col),
                    error_x=dict(type="data", symmetric=False, array=rb["hi"] - rb["slope"],
                                 arrayminus=rb["slope"] - rb["lo"], color="#B9AE9C", thickness=2, width=0),
                    customdata=np.stack([rb["lo"], rb["hi"], rb["verdict"], rb["n"]], axis=1),
                    hovertemplate="%{y}: %{x:+.2f} mL/yr<br>range %{customdata[0]:+.2f} to %{customdata[1]:+.2f}"
                                  "<br>%{customdata[2]}, %{customdata[3]} scans<extra></extra>"))
                rfig.add_vline(x=0, line=dict(color=INK_SOFT, width=1))
                rfig.update_layout(height=330, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="#FFFDF9",
                                   plot_bgcolor="#FFFDF9", font=dict(family=SANS, color=INK, size=12),
                                   showlegend=False)
                rfig.update_xaxes(title=dict(text="mL a year, with 95% range", font=dict(size=11)),
                                  gridcolor="#F0EADF")
                st.plotly_chart(rfig, width="stretch", config={"displayModeBar": False}, key="tk_rb")
                n_r = int((rb["verdict"] == "rising").sum()) - 1
                st.caption(f"{n_r} of the 8 alternatives still find a rise; the others' ranges reach zero. "
                           "Recomputed live from results/, and they match the stored sensitivity table.")
            else:
                st.markdown("**Change one choice at a time**")
                st.caption("Shown for Dan's scans, where several measures exist. Your table has one.")

# ---------- report ------------------------------------------------------------------------------
md = tc.report_markdown(case[0].upper() + case[1:], measure, unit, view, a, steps, date.today())
with t_report:
    r1, r2 = st.columns([2.2, 1], gap="large")
    with r2:
        st.markdown("**Take it to an appointment**")
        st.caption("A one-page summary of what's on screen now: the settings, the trend and its checks, "
                   "every scan, and the question to ask. It follows the settings above.")
        st.download_button("Download report (HTML)", tc.report_html(md, fig.to_html(
            full_html=False, include_plotlyjs="cdn", config={"displayModeBar": False})),
            "mri-trend-report.html", "text/html", icon=":material/download:", type="primary",
            width="stretch")
        st.download_button("Download report (Markdown)", md, "mri-trend-report.md", "text/markdown",
                           icon=":material/download:", width="stretch")
        st.caption("Open the HTML file in a browser and print it to PDF if you need paper.")
    with r1:
        with st.container(height=520, border=True, key="report"):
            st.markdown(md)

# ---------- your data ---------------------------------------------------------------------------
with t_data:
    d1, d2 = st.columns([1.4, 1], gap="large")
    with d1:
        st.markdown("**Track someone else's scans**")
        st.markdown(
            "The Tracker takes any table of volumes measured the same way at each scan: one row per scan "
            "with the date and the volume, and optionally whether the scan was taken differently. Choose "
            "**Your table** under *Data*, upload the CSV and set the surgery date. It stays in this browser "
            "session and is never saved.\n\n"
            "To get the volumes from the MRI files themselves, the analysis needs the scans aligned to one "
            "another and a brain mask. Those came from the case's data lab for Dan. The repository's "
            "`docs/INPUTS.md` lists exactly what `analyses/02_mri_trend/run.py` reads.")
    with d2:
        st.markdown("**Template**")
        st.code("\n".join(l for l in tc.TEMPLATE.splitlines() if not l.startswith("#"))[:200] + "\n…",
                language="text")
        st.download_button("Download the template", tc.TEMPLATE, "tracker-template.csv", "text/csv",
                           icon=":material/download:", key="tmpl2")

html(f'<div class="tk-foot">{tc.DISCLAIMER} A question for the care team, not a diagnosis. '
     f'{tc.CREDIT} · <a href="https://github.com/DanielIbraev/open-tumor-board" target="_blank">'
     'method and code</a></div>')
