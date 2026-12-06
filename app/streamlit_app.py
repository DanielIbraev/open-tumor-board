"""The demo page for analysis 02: one scroll from the question to the questions for the doctors.

Reads results/, runs/*.ks.json, docs/ and assets/ only. Never opens data/private/. The live
chart recomputes the trend from results/mri_trend_scans.csv with the same functions the
analysis uses (otb/mri_trend.py), so a visitor can change one choice and watch the answer.

Run:  streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from otb import mri_trend as mt  # noqa: E402

RESULTS = ROOT / "results"
KS_PATH = ROOT / "runs/02_mri_trend.ks.json"
DISCLAIMER = "Research prototype. Not medical advice."
CREDIT = "Data: Dan S. / openastrocytoma.com"
DAYS_PER_MONTH = 30.44

# docs/STYLE.md
PARCHMENT, FOXING, INK, INK_SOFT, RULE = "#EFE6D2", "#E3D5B8", "#2B231C", "#5E5044", "#B8A684"
OXBLOOD, INDIGO, OCHRE, VERDIGRIS, PLUM = "#9B3A2E", "#2F4868", "#B5852A", "#4C7A5C", "#6E3F66"
SERIF = "'IM Fell English', 'Iowan Old Style', Palatino, 'Palatino Linotype', Georgia, serif"

# Public timeline from docs/CASE.md, months since surgery, month precision (as on Plate III).
TREATMENTS = [("ivosidenib", 3.6), ("Optune", 5.6), ("vaccine", 15.6), ("TMZ ends", 16.6),
              ("pembrolizumab", 27.6), ("AutEM", 33.6)]

st.set_page_config(page_title="open-tumor-board · Dan's MRI trend", page_icon="🧠", layout="centered")

st.markdown(f"""
<style>
html, body, [class*="css"], .stMarkdown, .stCaption, h1, h2, h3, h4, p, li, td, th, label,
button, [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {{ font-family: {SERIF} !important; }}
h1, h2, h3 {{ color: {INK}; letter-spacing: .01em; }}
h2 {{ border-bottom: 1px solid {RULE}; padding-bottom: .25rem; margin-top: 2.2rem; }}
.plate {{ font-variant: small-caps; letter-spacing: .18em; color: {INK_SOFT}; font-size: .85rem; margin-bottom: -.6rem; }}
.note {{ border-left: 3px solid {OCHRE}; padding: .55rem .9rem; background: {FOXING}; margin: .6rem 0 1rem; }}
.card {{ border: 1px solid {RULE}; padding: .8rem 1rem; margin: .55rem 0; background: #F4ECDB; }}
.card q {{ font-style: italic; }}
.chip {{ display: inline-block; padding: 0 .5rem; margin-right: .4rem; font-size: .8rem;
         font-variant: small-caps; letter-spacing: .08em; color: {PARCHMENT}; }}
.verdict {{ font-size: 1.15rem; margin: .3rem 0 .8rem; }}
.foot {{ color: {INK_SOFT}; font-style: italic; font-size: .85rem; border-top: 1px solid {RULE};
         padding-top: .6rem; margin-top: 2.5rem; text-align: center; }}
[data-testid="stMetricValue"] {{ color: {OXBLOOD}; }}
</style>
""", unsafe_allow_html=True)


# ---------- data (results/ and runs/ only) ----------------------------------------------------
@st.cache_data
def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    scans = pd.read_csv(RESULTS / "mri_trend_scans.csv", comment="#")
    sens = pd.read_csv(RESULTS / "mri_trend_sensitivity.csv", comment="#")
    ev = pd.read_csv(RESULTS / "mri_trend_evidence.csv", comment="#", dtype={"pmid": str})
    ks = json.loads(KS_PATH.read_text())
    return scans, sens, ev, ks


def svg_img(path: Path, alt: str) -> str:
    """Embed an SVG as an <img> so its own CSS and SMIL animations run."""
    b64 = base64.b64encode(path.read_bytes()).decode()
    return f'<img src="data:image/svg+xml;base64,{b64}" alt="{alt}" style="width:100%">'


def trend_line(days: np.ndarray, values: np.ndarray, slope: float) -> tuple[np.ndarray, np.ndarray]:
    """Theil-Sen line through the median point, as scipy defines the intercept."""
    x = days / 365.25
    b = np.median(values) - slope * np.median(x)
    xs = np.array([x.min(), x.max()])
    return xs * 365.25 / DAYS_PER_MONTH, b + slope * xs


def base_layout(fig: go.Figure, height: int, ytitle: str) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor=PARCHMENT,
        plot_bgcolor=PARCHMENT, font=dict(family=SERIF, color=INK, size=14),
        legend=dict(orientation="h", y=-0.2, x=0, bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(font_family=SERIF, bgcolor=PARCHMENT), showlegend=True)
    fig.update_xaxes(title="months since surgery", gridcolor=RULE, gridwidth=0.5, zeroline=False,
                     linecolor=INK, title_font=dict(size=13))
    fig.update_yaxes(title=ytitle, gridcolor=RULE, gridwidth=0.5, zeroline=False, linecolor=INK,
                     title_font=dict(size=13))
    return fig


def add_timeline(fig: go.Figure, settle_days: int, top: float) -> None:
    fig.add_vrect(x0=-1, x1=settle_days / DAYS_PER_MONTH, fillcolor=FOXING, line_width=0, layer="below")
    for name, m in TREATMENTS:
        fig.add_vline(x=m, line=dict(color=INK_SOFT, width=0.7, dash="dot"))
        fig.add_annotation(x=m, y=top, text=f"<i>{name}</i>", showarrow=False, textangle=-90,
                           xanchor="right", yanchor="top", font=dict(size=11, color=INK_SOFT))


scans, sens, ev, ks = load()
post = scans[~scans["pre_resection"]].copy()
claims = {c["id"]: c for c in ks["claims"]}
c7 = claims["c7"]["value"]
main = sens[sens["main"]].iloc[0]

# ---------- I. the question ------------------------------------------------------------------
st.markdown(svg_img(ROOT / "assets/banner.svg", "An engraved brain with a scan plane sweeping "
                    "through it and twenty dots for twenty scans"), unsafe_allow_html=True)
st.markdown(f'<div class="note"><b>{DISCLAIMER}</b> Anything here goes to Dan\'s family through '
            f'the hack organizers, as a question for his doctors. {CREDIT}</div>',
            unsafe_allow_html=True)

st.markdown("Dan has a brain tumor. It was removed in December 2023, and he has had several "
            "treatments since. Every few months he gets an MRI, a radiologist compares it with "
            "the last one, and every report so far says nothing grew. His 20 scans came from "
            "different machines with different settings, so we asked one of his own questions: "
            "**when two scans differ, is it the brain or the machine?** We measured every scan "
            "the same way and lined them all up.")

# ---------- II. the answer -------------------------------------------------------------------
st.markdown('<p class="plate">Plate I · the short version</p>', unsafe_allow_html=True)
st.header("A slow rise, too small to see scan by scan")
c2, c3, c4 = claims["c2"]["value"], claims["c3"]["value"], claims["c4"]["value"]
m1, m2, m3 = st.columns(3)
m1.metric("Bright FLAIR near the cavity", f"+{main.slope_per_year:.1f} mL/yr",
          f"95%: {main.lo:+.1f} to {main.hi:+.1f}", delta_color="off", delta_arrow="off")
m2.metric("Smallest real scan-to-scan change", f"{c3['mdc95_ml']:.1f} mL",
          "no single jump passes it", delta_color="off", delta_arrow="off")
m3.metric("Water movement (ADC)", "flat", "no trend found", delta_color="off", delta_arrow="off")
st.markdown("Around the hole left by surgery, the tissue that looks bright on FLAIR (the setting "
            "where swelling and scarring show up) fell fast for six months, then crept up by "
            "about 1.8 mL a year. Each step is too small to notice between two scans, which fits "
            "the reports calling them stable. The rise only shows when the twelve settled scans "
            "are lined up. **This doesn't say the tumor is growing.** Bright FLAIR can be "
            "swelling, scar, radiation change or tumor, and this method can't tell which.")

# ---------- III. try it ----------------------------------------------------------------------
st.markdown('<p class="plate">Plate II · change our choices yourself</p>', unsafe_allow_html=True)
st.header("See the trend")
st.caption("Every analysis makes choices. Change one and the trend is recomputed from the "
           "measured volumes, with the same code the analysis uses.")

r1a, r1b = st.columns(2)
measure = r1a.segmented_control("Brightness cut-off", ["1.6", "1.8", "2.0", "scaled per scan"],
                                default="1.8", help="How much brighter than healthy white matter "
                                "a voxel must be to count. 'Scaled per scan' corrects the cut-off "
                                "for each scan's overall brightness.")
region = r1b.segmented_control("Region around the cavity", ["30 mm", "40 mm", "50 mm"], default="40 mm")
r2a, r2b = st.columns(2)
settle = r2a.segmented_control("Trend starts after", ["90 days", "180 days", "240 days"],
                               default="180 days")
extras = r2b.pills("Also show", ["rougher scans", "healthy side", "data lab's numbers"],
                   selection_mode="multi", default=["healthy side"])
measure, region, settle = measure or "1.8", region or "40 mm", settle or "180 days"
extras = extras or []

if region != "40 mm":
    if measure != "1.8":
        st.info("The 30 and 50 mm regions were measured at the 1.8 cut-off only, so this view "
                "uses 1.8.")
    col, mirror_col = (f"flair_ml_roi{region.split()[0]}", f"mirror_ml_roi{region.split()[0]}")
elif measure == "scaled per scan":
    col, mirror_col = "flair_ml_driftcorr", "mirror_ml_driftcorr"
else:
    col, mirror_col = f"flair_ml_t{measure}", f"mirror_ml_t{measure}"

settle_days = int(settle.split()[0])
use_flagged = "rougher scans" in extras
in_trend = (post["days_since_surgery"] >= settle_days) & (use_flagged | ~post["flagged"])
tr = post[in_trend]
days, vals = tr["days_since_surgery"].to_numpy(float), tr[col].to_numpy(float)
trend = mt.theil_sen(days, vals)
verdict = mt.verdict(trend)
mdc = mt.smallest_real_change(vals)

fig = go.Figure()
shown = post if use_flagged else post[~post["flagged"]]
fig.add_trace(go.Scatter(
    x=shown["months_since_surgery"], y=shown[col], mode="lines+markers", name="near the cavity",
    line=dict(color=OXBLOOD, width=2),
    marker=dict(size=9, color=OXBLOOD, line=dict(color=np.where(shown["flagged"], OCHRE, OXBLOOD),
                                                 width=np.where(shown["flagged"], 3, 0))),
    hovertemplate="month %{x:.1f}<br>%{y:.1f} mL<extra></extra>"))
if "healthy side" in extras:
    fig.add_trace(go.Scatter(x=shown["months_since_surgery"], y=shown[mirror_col],
                             mode="lines+markers", name="healthy side, mirror spot",
                             line=dict(color=INK_SOFT, width=1.2, dash="dash"),
                             marker=dict(size=5, color=INK_SOFT),
                             hovertemplate="month %{x:.1f}<br>%{y:.2f} mL<extra></extra>"))
if "data lab's numbers" in extras:
    fig.add_trace(go.Scatter(x=shown["months_since_surgery"], y=shown["viewer_strict_ml"],
                             mode="lines+markers", name="data lab viewer, whole brain (strict)",
                             line=dict(color=INK, width=1, dash="dot"), marker=dict(size=5, color=INK),
                             hovertemplate="month %{x:.1f}<br>%{y:.1f} mL<extra></extra>"))
if trend["n"] >= 3 and np.isfinite(trend["slope_per_year"]):
    lx, ly = trend_line(days, vals, trend["slope_per_year"])
    fig.add_trace(go.Scatter(x=lx, y=ly, mode="lines", name="trend",
                             line=dict(color=OXBLOOD, width=3, dash="longdash"), hoverinfo="skip"))
top = float(np.nanmax(shown[[col] + (["viewer_strict_ml"] if "data lab's numbers" in extras else [])]
                      .to_numpy())) * 1.05
add_timeline(fig, settle_days, top)
fig.update_yaxes(range=[0, top])
st.plotly_chart(base_layout(fig, 470, "bright FLAIR volume, mL"), use_container_width=True,
                config={"displayModeBar": False})

word = {"rising": f'<span style="color:{OXBLOOD}"><b>rising</b></span>',
        "falling": f'<span style="color:{INDIGO}"><b>falling</b></span>'}.get(verdict, f"<b>{verdict}</b>")
st.markdown(f'<div class="verdict">With these choices: {word}, {trend["slope_per_year"]:+.2f} mL a '
            f'year (95% {trend["lo"]:+.2f} to {trend["hi"]:+.2f}) over {trend["n"]} scans. '
            f'A single scan-to-scan change would need to pass {mdc:.1f} mL to stand out.</div>',
            unsafe_allow_html=True)
st.caption("Shaded: the settling period, left out of the trend. Ochre rings: rougher scans "
           "(1.5 T, thick slices, or unusual settings). Treatment lines are placed to the month. "
           f"{DISCLAIMER} {CREDIT}")

with st.expander("Water movement (ADC) in the same area"):
    fa = go.Figure()
    fa.add_trace(go.Scatter(x=shown["months_since_surgery"], y=shown["radc_roi"], mode="lines+markers",
                            name="near the cavity", line=dict(color=INDIGO, width=2),
                            marker=dict(size=8, color=INDIGO,
                                        line=dict(color=np.where(shown["flagged"], OCHRE, INDIGO),
                                                  width=np.where(shown["flagged"], 3, 0)))))
    fa.add_trace(go.Scatter(x=shown["months_since_surgery"], y=shown["radc_mirror"], mode="lines+markers",
                            name="healthy side", line=dict(color=INK_SOFT, width=1.2, dash="dash"),
                            marker=dict(size=5, color=INK_SOFT)))
    fa.add_hline(y=1.0, line=dict(color=RULE, width=1))
    add_timeline(fa, settle_days, 1.16)
    fa.update_yaxes(range=[0.9, 1.16])
    st.plotly_chart(base_layout(fa, 340, "ADC relative to healthy tissue"), use_container_width=True,
                    config={"displayModeBar": False})
    st.markdown(f"ADC tends to drop where cells pack tightly. Near the cavity it sits about 4% above "
                f"healthy tissue with no trend ({c4['slope_per_year']:+.3f} a year). "
                "The two highest points are rougher 2026 scans.")

# ---------- IV. checking our own work --------------------------------------------------------
st.markdown('<p class="plate">Plate III · did it hold up</p>', unsafe_allow_html=True)
st.header("Checking our own work")
alt = sens[~sens["main"] & ~sens["group"].isin(["healthy side", "drop one scan"])].copy()
alt["label"] = alt["group"] + ": " + alt["setting"]
fs = go.Figure()
fs.add_vrect(x0=main.lo, x1=main.hi, fillcolor=FOXING, line_width=0, layer="below")
fs.add_vline(x=0, line=dict(color=INK, width=1))
fs.add_vline(x=main.slope_per_year, line=dict(color=OXBLOOD, width=1, dash="dot"))
for _, r in alt.iterrows():
    color = OXBLOOD if r.verdict == "rising" else INK_SOFT
    fs.add_trace(go.Scatter(x=[r.lo, r.hi], y=[r.label] * 2, mode="lines", showlegend=False,
                            line=dict(color=color, width=2), hoverinfo="skip"))
    fs.add_trace(go.Scatter(x=[r.slope_per_year], y=[r.label], mode="markers", showlegend=False,
                            marker=dict(size=10, color=color),
                            hovertemplate=f"{r.label}<br>{r.slope_per_year:+.2f} mL/yr "
                                          f"({r.lo:+.2f} to {r.hi:+.2f}), {r.n_scans} scans<extra></extra>"))
base_layout(fs, 330, "")
fs.update_xaxes(title="trend, mL a year (dot) with its 95% interval")
fs.update_yaxes(autorange="reversed", gridcolor=PARCHMENT)
st.plotly_chart(fs, use_container_width=True, config={"displayModeBar": False})
st.caption("Shaded band and dotted line: the main analysis's interval and slope. Red: still rising. Grey: the interval includes zero.")
st.markdown(f"We redid the trend {len(alt)} ways, changing one choice each time. The slope stays "
            f"between {alt.slope_per_year.min():+.1f} and {alt.slope_per_year.max():+.1f} mL a year. "
            f"In {int((alt.verdict != 'rising').sum())} of them (grey) the interval widens to "
            f"include zero. Dropping any one scan gives {c7['leave_one_out'][0]:+.1f} to "
            f"{c7['leave_one_out'][1]:+.1f}. Shuffling the scan order 10,000 times gives a trend "
            f"this steep {c7['shuffle_p']:.1%} of the time.")

st.subheader("Controls: tests where the right answer is \"nothing happened\"")
for nc in ks["negative_controls"]:
    ok = nc["passed"]
    chip = (f'<span class="chip" style="background:{VERDIGRIS}">passed</span>' if ok
            else f'<span class="chip" style="background:{PLUM}">failed</span>')
    st.markdown(f'<div class="card">{chip}<b>{nc["name"]}</b><br>{nc["observed"]}</div>',
                unsafe_allow_html=True)
st.markdown("The failed one matters. The healthy side reads near zero on every scan but creeps up "
            "at about a ninth of the rate near the cavity. Its overall brightness is flat, so the "
            "scans aren't simply getting brighter. It may be a change in image processing, or real "
            "radiation change on the healthy side (see the papers below). We report it instead of "
            "hiding it.")

# ---------- V. the papers --------------------------------------------------------------------
st.markdown('<p class="plate">Plate IV · what published work says</p>', unsafe_allow_html=True)
st.header("What the papers say")
n_ok = int(ev["verified"].sum())
st.markdown(f"We checked {len(ev)} quotes from {ev.pmid.nunique()} PubMed papers. Each quote had "
            f"to appear word for word in its abstract; {n_ok} of {len(ev)} did, and anything that "
            "failed would have been dropped. The label is our reading, so you can disagree with it.")
st.markdown('<div class="note">The papers changed how we read our own result. FLAIR can swing for '
            'about 18 months after radiation, and Dan\'s radiation probably ended around mid-2024, '
            'close to where our trend starts. So part of the rise may be the brain still settling '
            'after radiation.</div>', unsafe_allow_html=True)
LABEL = {"SUPPORT": VERDIGRIS, "PARTIAL": OCHRE, "REFUTE": PLUM, "NO_EVIDENCE": INK_SOFT}
hyps = {h["id"]: h for h in ks["hypotheses"]}
for hid in ["h2", "h3"]:
    h = hyps.get(hid)
    if not h:
        continue
    st.subheader(h["statement"])
    st.caption(f"Status: {h['status']}")
    for _, r in ev[ev.hypothesis == hid].iterrows():
        chip = f'<span class="chip" style="background:{LABEL.get(r.supports, INK_SOFT)}">{r.supports.lower()}</span>'
        tick = "verified" if r.verified else "NOT verified"
        st.markdown(f'<div class="card">{chip}<q>{r.snippet}</q><br>{r.our_reading}<br>'
                    f'<small><a href="https://pubmed.ncbi.nlm.nih.gov/{r.pmid}/" target="_blank">'
                    f'PMID {r.pmid}</a> · {r.year} · {r.title} · {tick}</small></div>',
                    unsafe_allow_html=True)

# ---------- VI. the questions ----------------------------------------------------------------
st.markdown('<p class="plate">Plate V · what we would ask</p>', unsafe_allow_html=True)
st.header("Questions for the doctors and the data lab")
oq = (ROOT / "docs/OPEN_QUESTIONS.md").read_text()
oq = oq.split("## For the care team", 1)[1]
st.markdown("#### For the care team" + oq.replace("## ", "#### "))

# ---------- VII. how it works ----------------------------------------------------------------
st.markdown('<p class="plate">Plate VI · how it works</p>', unsafe_allow_html=True)
st.header("How it works")
st.markdown(svg_img(ROOT / "assets/how-it-works.svg", "Five engraved figures: twenty scans, one "
                    "grid, dividers measuring, a balance, and a small chart"), unsafe_allow_html=True)
st.markdown("Every scan is lined up on one grid. Brightness is measured against healthy white "
            "matter in the same scan, so a brighter machine doesn't look like more swelling. The "
            "same measurement runs on the mirror-image spot in the healthy half, where nothing "
            "should change. The trend uses a method that one odd scan can't drag around, and "
            "it's judged against the smallest change the measurement can actually resolve.")
with st.expander("Full method"):
    st.markdown((ROOT / "docs/METHODS.md").read_text().split("\n", 1)[1])

d1, d2, d3 = st.columns(3)
d1.download_button("Knowledge state (JSON)", KS_PATH.read_bytes(), "02_mri_trend.ks.json",
                   help="Every claim with its numbers, the controls, hypotheses, papers and open questions")
d2.download_button("Per-scan table (CSV)", (RESULTS / "mri_trend_scans.csv").read_bytes(),
                   "mri_trend_scans.csv")
d3.link_button("Code on GitHub", "https://github.com/DanielIbraev/open-tumor-board")

st.markdown(f'<div class="foot">{DISCLAIMER} {CREDIT}<br>Built at Sundai Hack 152 with Research '
            'to the People. No scan images are shown or stored here; every number comes from '
            'the analysis outputs in <code>results/</code> and <code>runs/</code>.</div>', unsafe_allow_html=True)
