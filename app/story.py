"""The demo page for analysis 02, in one scroll: what we did, what we found, whether it holds,
what could explain it, and what we'd ask Dan's doctors.

Reads results/, runs/*.ks.json, docs/ and assets/ only. Never opens data/private/. Every number
in the animated widgets is computed in Python with the analysis's own functions (app/widgets.py);
the browser only draws and animates between those answers.

Run:  streamlit run app/streamlit_app.py (this is its first tab; the password gate and the
page setup live there)
"""
from __future__ import annotations

import base64
import importlib
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))
import otb.mri_trend  # noqa: E402
import widgets  # noqa: E402
import three_views  # noqa: E402

# After a git pull on Streamlit Cloud the server reruns this page but can keep older copies of
# the modules it imports, both otb/ and app/widgets.py, which breaks on any new function. So
# reload both on every run (they're small and have no side effects): the analysis first, then
# widgets, which uses it.
importlib.reload(otb.mri_trend)
importlib.reload(widgets)
importlib.reload(three_views)

RESULTS = ROOT / "results"
KS_PATH = ROOT / "runs/02_mri_trend.ks.json"
DISCLAIMER = "Research prototype. Not medical advice."
CREDIT = "Data: Dan S. / openastrocytoma.com"
REPO = "https://github.com/DanielIbraev/parallax"
SURGERY = "2023-12-28"  # docs/CASE.md; days_since_surgery counts from here

# docs/STYLE.md
PARCHMENT, FOXING, INK, INK_SOFT, RULE = "#EFE6D2", "#E3D5B8", "#2B231C", "#5E5044", "#B8A684"
OXBLOOD, INDIGO, OCHRE, VERDIGRIS, PLUM = "#9B3A2E", "#2F4868", "#B5852A", "#4C7A5C", "#6E3F66"
SERIF = "'IM Fell English', 'Iowan Old Style', Palatino, 'Palatino Linotype', Georgia, serif"


st.markdown(f"""
<style>
html, body, [class*="css"], .stMarkdown, .stCaption, h1, h2, h3, h4, p, li, td, th, label,
button, summary {{ font-family: {SERIF} !important; }}
.stMarkdown p, .stMarkdown li {{ font-size: 1.08rem; line-height: 1.6; }}
/* page width: wide enough for the charts, with even margins; prose kept to a readable line length */
.block-container, [data-testid="stMainBlockContainer"] {{ max-width: 1180px !important; margin: 0 auto;
  padding: 3.6rem 2.5rem 3rem !important; }}   /* clears the page bar, like the Tracker */
@media (max-width: 700px) {{ .block-container, [data-testid="stMainBlockContainer"] {{ padding: 3.8rem 1rem 2.5rem !important; }} }}
[data-testid="stExpander"] table {{ display: block; overflow-x: auto; max-width: 100%; }}
.stMarkdown > div > p, .lede, .note {{ max-width: 50rem; }}
.card p {{ max-width: none; }}
h2 {{ color: {INK}; border-bottom: 1px solid {RULE}; padding-bottom: .3rem; margin-top: 2.6rem; }}
.plate {{ font-variant: small-caps; letter-spacing: .18em; color: {INK_SOFT}; font-size: .85rem; margin: 2.2rem 0 -.9rem; }}
.lede {{ font-size: 1.3rem !important; line-height: 1.5 !important; margin: .6rem 0 1rem; }}
/* the opening: the banner on the left, a QR code on the right so people watching a shared screen can
   open the Tracker on their phones. Hidden on narrow screens, where the reader is already on a phone. */
.open-row {{ display: flex; gap: 1.6rem; align-items: flex-start; }}
.open-row .words {{ flex: 1 1 auto; }}
.open-row {{ align-items: center; }}
.qr {{ flex: 0 0 12.5rem; border: 1px solid {RULE}; background: #FFFDF9; padding: .8rem .8rem .7rem;
  text-align: center; }}
.qr img {{ width: 100%; display: block; }}
.qr p {{ margin: .5rem 0 0 !important; font-size: 1rem !important; line-height: 1.35 !important; }}
.qr .k {{ font-style: italic; color: {INK_SOFT}; font-size: .9rem !important; }}
@media (max-width: 640px) {{ .qr {{ display: none; }} }}
.st-key-open_look {{ display: flex; justify-content: flex-end; margin-bottom: -.6rem; }}
.note {{ border-left: 3px solid {OCHRE}; padding: .6rem 1rem; background: {FOXING}; margin: .8rem 0 1.2rem; font-size: 1rem; }}
.grid {{ display: grid; gap: .8rem; margin: .8rem 0 1rem; }}
.g3 {{ grid-template-columns: repeat(3, 1fr); }} .g2 {{ grid-template-columns: repeat(2, 1fr); }}
@media (max-width: 640px) {{ .g3, .g2 {{ grid-template-columns: 1fr; }} }}
.card {{ border: 1px solid {RULE}; background: #F4ECDB; padding: .9rem 1rem; margin-bottom: .6rem; }}
.grid .card {{ margin-bottom: 0; }}
.card .num {{ font-size: .8rem; font-variant: small-caps; letter-spacing: .14em; color: {INK_SOFT}; }}
.card h4 {{ margin: .15rem 0 .4rem; font-size: 1.12rem; }}
.card p, .card li {{ font-size: .98rem !important; line-height: 1.5 !important; margin: .25rem 0; }}
.card ul {{ padding-left: 1.1rem; margin: .2rem 0; }}
.card .big {{ font-size: 1.9rem !important; color: {OXBLOOD}; line-height: 1.1 !important; }}
.card .k {{ font-style: italic; color: {INK_SOFT}; font-size: .9rem !important; }}
.chip {{ display: inline-block; padding: 0 .5rem; font-size: .78rem; font-variant: small-caps; letter-spacing: .08em;
         color: {PARCHMENT}; margin-right: .35rem; }}
.mark {{ display: inline-flex; width: 1.5rem; height: 1.5rem; border-radius: 50%; color: {PARCHMENT};
         align-items: center; justify-content: center; font-size: .95rem; margin-right: .5rem; vertical-align: middle; }}
abbr {{ text-decoration: underline dotted {INK_SOFT}; cursor: help; }}
.g4 {{ grid-template-columns: repeat(4, 1fr); }}
@media (max-width: 900px) {{ .g4 {{ grid-template-columns: repeat(2, 1fr); }} }}
.card .fig {{ display: block; margin: .3rem 0 .5rem; }}
h4.sub {{ margin: 1.4rem 0 .2rem; font-size: 1.2rem; }}
.k a {{ color: {INK_SOFT}; }}
/* check marks */
.m {{ display: inline-flex; width: 1.35rem; height: 1.35rem; border-radius: 50%; color: {PARCHMENT};
      align-items: center; justify-content: center; font-size: .85rem; flex: 0 0 auto; }}
.m.none {{ color: {RULE}; }}
.ledger {{ display: flex; gap: .6rem; align-items: flex-start; border-bottom: 1px solid {RULE}; padding: .45rem .2rem; }}
.ledger .k {{ font-style: italic; color: {INK_SOFT}; }}
.tight {{ gap: 0 1.6rem; }}
/* evidence grid */
.evwrap {{ overflow-x: auto; margin: .6rem 0 1rem; }}
table.ev {{ border-collapse: collapse; width: 100%; max-width: 860px; font-size: 1rem; }}
table.ev th {{ font-weight: normal; font-variant: small-caps; letter-spacing: .06em; font-size: .95rem;
               padding: .3rem .4rem; border-bottom: 1.5px solid {INK}; text-align: center; line-height: 1.2; }}
table.ev td {{ padding: .42rem .4rem; border-bottom: 1px solid {RULE}; text-align: center; vertical-align: middle; }}
table.ev td:first-child {{ text-align: left; width: 52%; }}
table.ev tbody tr {{ transition: background .3s; }}
table.ev tbody tr:hover {{ background: {FOXING}; }}
table.ev tfoot td {{ font-style: italic; color: {INK_SOFT}; font-size: .88rem; border-bottom: none; padding-top: .6rem; vertical-align: top; }}
table.ev .short {{ display: none; }}
@media (max-width: 640px) {{ table.ev {{ font-size: .88rem; }} table.ev td:first-child {{ width: 58%; }}
  table.ev th {{ font-size: .78rem; letter-spacing: 0; padding: .3rem .1rem; }} table.ev td {{ padding: .4rem .15rem; }}
  table.ev .full {{ display: none; }} table.ev .short {{ display: inline; }} table.ev tfoot td {{ font-size: .75rem; }} }}
/* timeline */
.tl {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; position: relative; margin: .8rem 0 .6rem; }}
.tl::before {{ content: ""; position: absolute; left: 1rem; right: 1rem; top: 1rem; border-top: 1.5px dashed {RULE}; }}
.tl .st {{ position: relative; }}
.tl .dot {{ width: 2rem; height: 2rem; border-radius: 50%; background: {OXBLOOD}; color: {PARCHMENT};
            display: flex; align-items: center; justify-content: center; font-size: 1rem; margin-bottom: .35rem; }}
.tl .when {{ font-variant: small-caps; letter-spacing: .1em; color: {INK_SOFT}; font-size: .85rem; }}
.tl p {{ font-size: .95rem !important; margin: .2rem 0 0; line-height: 1.4 !important; }}
@media (max-width: 700px) {{ .tl {{ grid-template-columns: repeat(2, 1fr); }} .tl::before {{ display: none; }} }}
.foot {{ color: {INK_SOFT}; font-style: italic; font-size: .9rem; border-top: 1px solid {RULE};
         padding-top: .7rem; margin-top: 2.8rem; text-align: center; }}
/* cards rise in as they scroll into view, where the browser supports scroll-driven animation */
@supports (animation-timeline: view()) {{
  .card {{ animation: rise linear both; animation-timeline: view(); animation-range: entry 0% cover 22%; }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(18px); }} to {{ opacity: 1; transform: none; }} }}
}}
@supports (animation-timeline: view()) {{
  .tl .st, .ledger, table.ev tbody tr {{ animation: rise linear both; animation-timeline: view(); animation-range: entry 0% cover 20%; }}
  .fig .draw {{ animation: draw linear both; animation-timeline: view(); animation-range: entry 30% cover 45%; }}
  .fig .pop {{ animation: fade linear both; animation-timeline: view(); animation-range: entry 10% cover 35%; }}
  @keyframes draw {{ from {{ stroke-dashoffset: 1; }} to {{ stroke-dashoffset: 0; }} }}
  @keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
}}
.fig .draw {{ stroke-dasharray: 1; }}
@media (prefers-reduced-motion: reduce) {{ .card, .tl .st, .ledger, table.ev tbody tr, .fig * {{ animation: none !important; }} }}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load(version: float) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """The analysis outputs. `version` is the newest file time, so rerunning the analysis
    refreshes the page without a restart."""
    scans = pd.read_csv(RESULTS / "mri_trend_scans.csv", comment="#")
    sens = pd.read_csv(RESULTS / "mri_trend_sensitivity.csv", comment="#")
    ev = pd.read_csv(RESULTS / "mri_trend_evidence.csv", comment="#", dtype={"pmid": str})
    return scans, sens, ev, json.loads(KS_PATH.read_text())


def stamp(name: str) -> float:
    """Cache key part, so an edited widget template is picked up."""
    return (ROOT / "app" / name).stat().st_mtime


@st.cache_data
def explorer(scans: pd.DataFrame, version: float) -> str:
    return widgets.explorer_html(scans)


@st.cache_data
def checks(scans: pd.DataFrame, sens: pd.DataFrame, version: float) -> str:
    return widgets.checks_html(scans, sens)


@st.cache_data
def forecast(scans: pd.DataFrame, version: float) -> str:
    fc = pd.read_csv(RESULTS / "mri_trend_forecast.csv", comment="#")
    return widgets.forecast_html(scans, fc, claims["c9"]["value"])


@st.cache_data
def first_out(scans: pd.DataFrame) -> dict:
    return widgets.without_first_scan(scans)


def frame(src: str, fallback_height: int) -> None:
    """Show one of our own widgets (built from results/, never user input). st.iframe sizes it to
    its content; older Streamlit falls back to components.html at a fixed height."""
    if hasattr(st, "iframe"):
        st.iframe(src, height="content")
    else:
        components.html(src, height=fallback_height, scrolling=False)


def svg_img(path: Path, alt: str) -> str:
    """Embed an SVG as an <img> so its own CSS and SMIL animations run."""
    b64 = base64.b64encode(path.read_bytes()).decode()
    return f'<img src="data:image/svg+xml;base64,{b64}" alt="{alt}" style="width:100%">'


def brain_scans(scans: pd.DataFrame) -> dict:
    """Dates for the 3D brain's sweeps, one per scan, and which scans were rougher. Dates only."""
    days = scans.sort_values("days_since_surgery")
    return {"cap": "FIG. 1 · ONE SWEEP PER SCAN",
            "scans": [{"date": (pd.Timestamp(SURGERY) + pd.Timedelta(days=int(r.days_since_surgery))).strftime("%Y-%m-%d"),
                       "r": bool(r.flagged)} for r in days.itertuples()]}


def html(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def plate(label: str) -> None:
    html(f'<p class="plate">{label}</p>')


def pm(pmid: str) -> str:
    return f'<a href="https://pubmed.ncbi.nlm.nih.gov/{pmid}/" target="_blank">PMID {pmid}</a>'


OUTPUTS = [RESULTS / "mri_trend_scans.csv", RESULTS / "mri_trend_sensitivity.csv",
           RESULTS / "mri_trend_evidence.csv", RESULTS / "mri_trend_forecast.csv", KS_PATH]
scans, sens, ev, ks = load(max(p.stat().st_mtime for p in OUTPUTS))
claims = {c["id"]: c for c in ks["claims"]}
c2, c7, c9 = claims["c2"]["value"], claims["c7"]["value"], claims["c9"]["value"]
alts = sens[~sens["main"] & ~sens["group"].isin(["healthy side", "drop one scan"])]
n_rise = int((alts["verdict"] == "rising").sum())

with st.sidebar:
    st.markdown("**On this page**")
    for anchor, name in [("minute", "In one minute"), ("stable", "Why no step stands out"),
                         ("real", "Is the rise real?"), ("why", "What could explain it"),
                         ("ask", "What we'd ask"), ("next", "What happens next"),
                         ("helps", "Who this helps"), ("how", "How it works"),
                         ("words", "Words used on this page")]:
        st.markdown(f"[{name}](#{anchor})")
    st.caption(f"{DISCLAIMER} {CREDIT}")


# ---------- small drawings for the text sections ---------------------------------------------
def fig_scans() -> str:
    """One mark per scan in date order: a dot, or an ochre ring for a rougher scan."""
    s = scans.sort_values("days_since_surgery")
    w, n = 300, len(s)
    step = (w - 24) / (n - 1)
    marks = "".join(
        f'<circle class="pop" style="animation-delay:{0.04 * i:.2f}s" cx="{12 + i * step:.1f}" cy="22" r="5.2" '
        + (f'fill="none" stroke="{OCHRE}" stroke-width="2.2"/>' if f else f'fill="{INK}"/>')
        for i, f in enumerate(s["flagged"]))
    return (f'<svg class="fig" viewBox="0 0 {w} 44" width="100%" aria-hidden="true">'
            f'<line x1="12" x2="{w - 12}" y1="22" y2="22" stroke="{RULE}"/>{marks}'
            f'<text x="12" y="42" font-size="11" fill="{INK_SOFT}">Dec 2023</text>'
            f'<text x="{w - 12}" y="42" font-size="11" fill="{INK_SOFT}" text-anchor="end">Nov 2026</text></svg>')


def fig_rise() -> str:
    """The twelve clean settled scans and their trend line, as a small sketch."""
    t = scans[scans["in_trend_unflagged"]]
    d, v = t["days_since_surgery"].to_numpy(float), t["flair_ml_t1.8"].to_numpy(float)
    line = otb.mri_trend.trend_line(d, v)
    w, h, p = 300, 84, 10
    x = lambda q: p + (q - d.min()) / (d.max() - d.min()) * (w - 2 * p)
    y = lambda q: h - p - q / (v.max() * 1.1) * (h - 2 * p)
    dots = "".join(f'<circle cx="{x(a):.1f}" cy="{y(b):.1f}" r="3.4" fill="{INK}" opacity=".75"/>'
                   for a, b in zip(d, v))
    y0, y1 = y(otb.mri_trend.line_at(line, d.min())), y(otb.mri_trend.line_at(line, d.max()))
    return (f'<svg class="fig" viewBox="0 0 {w} {h}" width="100%" aria-hidden="true">'
            f'<line x1="{p}" x2="{w - p}" y1="{h - p}" y2="{h - p}" stroke="{RULE}"/>{dots}'
            f'<path class="draw" pathLength="1" d="M{x(d.min()):.1f},{y0:.1f} L{x(d.max()):.1f},{y1:.1f}" '
            f'stroke="{OXBLOOD}" stroke-width="2.6" fill="none" stroke-linecap="round"/></svg>')


def fig_three() -> str:
    """Three possible causes, one question mark."""
    items = [("radiation", VERDIGRIS), ("scanners", OCHRE), ("tumor", PLUM)]
    out = "".join(
        f'<g class="pop" style="animation-delay:{0.15 * i:.2f}s"><circle cx="{50 + i * 100}" cy="24" r="17" fill="none" '
        f'stroke="{c}" stroke-width="2.2"/><text x="{50 + i * 100}" y="31" font-size="20" text-anchor="middle" '
        f'fill="{c}">?</text><text x="{50 + i * 100}" y="60" font-size="13" text-anchor="middle" '
        f'fill="{INK_SOFT}">{name}</text></g>' for i, (name, c) in enumerate(items))
    return f'<svg class="fig" viewBox="0 0 300 66" width="100%" aria-hidden="true">{out}</svg>'


def mark(kind: str) -> str:
    if kind == "fit":
        return f'<span class="m" style="background:{VERDIGRIS}" title="fits">✓</span>'
    if kind == "no":
        return f'<span class="m" style="background:{PLUM}" title="points against">✗</span>'
    return '<span class="m none">·</span>'


# ---------- opening --------------------------------------------------------------------------
_pw_note = '<br><span class="k">Password in the chat</span>' if st.session_state.get("gated") else ""
QR = (f'<div class="qr">{svg_img(ROOT / "assets/qr-tracker.svg", "QR code that opens the Tracker")}'
      f'<p><b>Try it on your phone</b><br>Scan to open the Tracker{_pw_note}</p></div>')
look = st.segmented_control("Picture", ["Engraving", "3D"], default="3D", required=True,
                            key="open_look", label_visibility="collapsed",
                            help="3D: a drawn brain you can turn, with a scan plane sweeping through it.")
if look == "3D":
    b3, q3 = st.columns([4.2, 1], vertical_alignment="center")
    with b3:
        three_views.brain3d(brain_scans(scans), key="brain3d", height=400)
    with q3:
        html(QR)
else:
    html('<div class="open-row"><div class="words">'
         + svg_img(ROOT / "assets/banner.svg", "An engraved brain with a scan plane sweeping through it "
                   "and twenty dots for twenty scans")
         + f'</div>{QR}</div>')
html('<p class="lede">Dan has a brain tumor and has shared his data publicly. We measured his 20 '
     'brain scans the same way and found a slow rise too small to see from one scan to the next.</p>')
html(f'<div class="note"><b>{DISCLAIMER}</b> Results go to Dan\'s family through the organizers, as '
     f'questions for his doctors. {CREDIT}</div>')

# ---------- in one minute --------------------------------------------------------------------
plate("Plate I · in one minute")
st.header("In one minute", anchor="minute")
html(f"""<div class="grid g3">
<div class="card"><div class="num">what we did</div>{fig_scans()}
<h4>20 scans, measured the same way</h4><p>Each one against healthy tissue in the same scan.</p></div>
<div class="card"><div class="num">what we found</div>{fig_rise()}
<p class="big">+{c2['slope_per_year']:.1f} mL a year</p>
<p class="k">range {c2['slope_lo']:+.1f} to {c2['slope_hi']:+.1f}, since mid-2024. Too small to see from one scan to the next.</p></div>
<div class="card"><div class="num">what it means</div>{fig_three()}
<h4>A question for his doctors</h4><p>We list what would settle it. No diagnosis.</p></div>
</div>""")

# ---------- the explorer ---------------------------------------------------------------------
plate("Plate II · seeing it")
st.header("Why no single step stands out", anchor="stable")
html("Click through the three steps.")
frame(explorer(scans, stamp("explorer.html")), 1010)
st.caption(f"Computed from `results/mri_trend_scans.csv` with the analysis's own code. {DISCLAIMER} {CREDIT}")

# ---------- is it real -----------------------------------------------------------------------
plate("Plate III · trying to break it")
st.header("Is the rise real?", anchor="real")
html("We tried to make it go away. It mostly survived. One check failed, and we show it.")
frame(checks(scans, sens, stamp("checks.html")), 730)

plain = {
    "mirror region: volume": ("Healthy side reads near zero", "0.45 mL at most."),
    "mirror region: trend": ("Healthy side stays flat", "It creeps up too, about a ninth as fast."),
    "relative ADC on the healthy side": ("Healthy-side water movement is normal", "1.00, no trend."),
    "shuffled scan order": ("Random orders give no trend",
                            f"The real order is steeper than {100 - c7['shuffle_p'] * 100:.0f}% of them."),
}
rows = []
for nc in ks["negative_controls"]:
    title, body = plain.get(nc["name"], (nc["name"], ""))
    rows.append(f'<div class="ledger">{mark("fit" if nc["passed"] else "no")}<div><b>{title}</b>'
                f'<span class="k"> {body}</span></div></div>')
html('<h4 class="sub">Checks where the right answer is "nothing happened"</h4>'
     f'<div class="grid g2 tight">{"".join(rows)}</div>')
nf = first_out(scans)
first_month = (pd.Timestamp(SURGERY) + pd.Timedelta(days=nf["main"]["first_day"])).strftime("%B %Y")
html(f'<p class="k">Dropping any one scan keeps the slope between {c7["leave_one_out"][0]:+.1f} and '
     f'{c7["leave_one_out"][1]:+.1f} mL a year. One scan matters more than the rest: without the first '
     f'settled scan ({first_month}, the lowest), the main range runs {nf["main"]["lo"]:+.2f} to '
     f'{nf["main"]["hi"]:+.2f}, so zero is back in. Without it, the drift-checked measure '
     f'({nf["drift"]["lo"]:+.2f} to {nf["drift"]["hi"]:+.2f}) and the version with the rougher scans '
     f'({nf["all"]["lo"]:+.2f} to {nf["all"]["hi"]:+.2f}) still rise. The next scans decide it.</p>')

# ---------- what could explain it ------------------------------------------------------------
plate("Plate IV · compare the explanations")
st.header("What could explain it", anchor="why")
html("Three explanations. Each row is one piece of evidence; ✓ fits that explanation, ✗ points "
     "against it. They can mix.")
EVIDENCE = [
    (f"The rise starts about when radiation probably ended ({pm('40814426')})", ("fit", "", "")),
    (f"The healthy side creeps up too ({pm('39126664')})", ("fit", "fit", "")),
    ("Overall scan brightness stays flat", ("", "no", "")),
    ("The data lab's whole-brain numbers slope down", ("", "fit", "")),
    (f"The rise survives {n_rise} of {len(alts)} changed choices and 10,000 shuffles", ("fit", "", "fit")),
    ("August 2026 PET scan: no uptake", ("", "", "no")),
    ("Every radiology report: no progression", ("", "", "no")),
]
SETTLE = ["radiation date and type; the next scans level off",
          "scanner settings for each date", "a radiologist's read"]
body = "".join(f'<tr><td>{label}</td>{"".join(f"<td>{mark(k)}</td>" for k in ks_)}</tr>'
               for label, ks_ in EVIDENCE)
html(f"""<div class="evwrap"><table class="ev">
<thead><tr><th></th><th style="color:{VERDIGRIS}"><span class="full">Radiation<br>after-effects</span><span class="short">Radiation</span></th>
<th style="color:{OCHRE}"><span class="full">The scans<br>themselves</span><span class="short">Scans</span></th><th style="color:{PLUM}">Tumor</th></tr></thead>
<tbody>{body}</tbody>
<tfoot><tr><td>What would settle it</td>{"".join(f"<td>{s}</td>" for s in SETTLE)}</tr></tfoot>
</table></div>""")

with st.expander(f"All {len(ev)} checked quotes from {ev.pmid.nunique()} papers"):
    names = {h["id"]: h["statement"] for h in ks["hypotheses"]}
    colors = {"SUPPORT": VERDIGRIS, "PARTIAL": OCHRE, "REFUTE": PLUM}
    for hid in ("h2", "h3"):
        st.markdown(f"**{names.get(hid, hid)}**")
        for r in ev[ev.hypothesis == hid].itertuples():
            html(f'<div class="card" style="animation:none"><span class="chip" style="background:'
                 f'{colors.get(r.supports, INK_SOFT)}">{r.supports.lower()}</span><i>"{r.snippet}"</i>'
                 f'<p>{r.our_reading}</p><p class="k">{pm(r.pmid)} · {r.year} · {r.title} · '
                 f'{"verified word for word" if r.verified else "NOT verified"}</p></div>')
    st.caption("The label is our own reading of each abstract. Method: docs/METHODS.md, "
               "'Literature check'.")

# ---------- questions ------------------------------------------------------------------------
plate("Plate V · what we would ask")
st.header("What we'd ask", anchor="ask")
html("Through the organizers. Each answer changes the plan.")
QUESTIONS = [
    ("his care team", "Is a slow rise like this expected after his treatment?",
     "If yes, the radiation explanation gains ground.", "a radiologist's look at the chart"),
    ("his care team", "When did radiation end, and was it photon or proton?",
     "Sets where the trend should start. Photon radiation could explain the healthy-side creep.",
     "the radiation record"),
    ("his care team", "Can the two 2026 scans be matched to the others?",
     "Two more points count now, instead of in months.", "protocol details or a repeat scan"),
    ("the data lab", "How are the viewer's brightness cut-offs set?",
     "Would explain why their trend goes down and ours goes up.", "one line describing the method"),
    ("the data lab", "Did scanner settings or processing change from 2024 to 2026?",
     "If yes, we correct for it and see if the rise shrinks.", "settings for each scan date"),
    ("the data lab", "Is there an expert outline to check our region against?",
     "Checks our measurement on Dan's own scans.", "one expert segmentation"),
]
html('<div class="grid g3">' + "".join(
    f'<div class="card"><div class="num">for {who}</div><h4>{q}</h4><p>→ {then}</p>'
    f'<p class="k">Settles it: {settle}</p></div>' for who, q, then, settle in QUESTIONS) + "</div>")
html(f'<p class="k">Full wording, with the papers behind each: '
     f'<a href="{REPO}/blob/main/docs/OPEN_QUESTIONS.md" target="_blank">docs/OPEN_QUESTIONS.md</a></p>')

# ---------- what happens next ----------------------------------------------------------------
plate("Plate VI · what happens next")
st.header("What happens next", anchor="next")
html("Each explanation predicts a different future. We wrote down what the next scans should show "
     "before they exist.")
frame(forecast(scans, stamp("forecast.html")), 900)
st.caption(f"From `results/mri_trend_forecast.csv` (claim c9). If the true rise is at the slow end of "
           f"its range it takes about {c9['scans_for_90_slow_end']} scans; at the fast end, "
           f"{c9['scans_for_90_fast_end']}. {DISCLAIMER} {CREDIT}")

by90 = pd.Timestamp(c9["by_90"] + "-01").strftime("%b %Y")
STEPS = [("Dec 2026", "Prediction written", "Saved before the next scans exist."),
         ("+2 months", "Check the ruler", "A specialist outlines a few scans; we compare."),
         ("+5 months", "Test on 389 patients", "Public glioma scans with expert ratings or outlines."),
         (by90, "Score the prediction", "Did it level off, or keep rising?")]
html('<h4 class="sub">What it becomes</h4><div class="tl">' + "".join(
    f'<div class="st" style="animation-delay:{0.12 * i:.2f}s"><div class="dot">{i + 1}</div>'
    f'<div class="when">{when}</div><b>{what}</b><p>{line}</p></div>'
    for i, (when, what, line) in enumerate(STEPS)) + "</div>")
html(f'<p class="k">That becomes a case report and a methods paper. Public data: LUMIERE (91 patients) '
     f'and UCSF-ALPTDG (298). Full plan: <a href="{REPO}/blob/main/docs/RESEARCH_PLAN.md" '
     f'target="_blank">docs/RESEARCH_PLAN.md</a></p>')

# ---------- who this helps -------------------------------------------------------------------
plate("Plate VII · why it's useful")
st.header("Who this helps", anchor="helps")
HELPS = [("Dan and his family", "One clear question for the next appointment."),
         ("His radiologists", "Every scan measured the same way, read as one trend."),
         ("The data lab", "Three concrete questions about their numbers."),
         ("Other patients", "Open code another team can adapt to other patients' scans.")]
html('<div class="grid g4">' + "".join(f'<div class="card"><h4>{who}</h4><p>{what}</p></div>'
                                       for who, what in HELPS) + "</div>")

# ---------- how it works ---------------------------------------------------------------------
plate("Plate VIII · how it works")
st.header("How it works", anchor="how")
html(svg_img(ROOT / "assets/how-it-works.svg", "Five engraved figures: twenty scans, one grid, "
             "dividers measuring, a balance, and a small chart"))
with st.expander("The full method"):
    st.markdown((ROOT / "docs/METHODS.md").read_text().split("\n", 1)[1])

d1, d2, d3 = st.columns(3)
d1.download_button("Knowledge state (JSON)", KS_PATH.read_bytes(), "02_mri_trend.ks.json",
                   help="Every claim with its numbers, the controls, hypotheses, papers and open questions")
d2.download_button("Per-scan table (CSV)", (RESULTS / "mri_trend_scans.csv").read_bytes(),
                   "mri_trend_scans.csv")
d3.link_button("Code on GitHub", REPO)

# ---------- plain words ----------------------------------------------------------------------
GLOSSARY = [
    ("The scans", [
        ("MRI", "A scanner that uses a strong magnet to take pictures of the brain, slice by slice."),
        ("FLAIR", "One MRI setting. Swelling, scarring and tumor all show up bright on it, and it "
                  "can't tell them apart."),
        ("ADC", "Another MRI setting. It shows how freely water moves. Where cells pack tightly, "
                "water moves less and ADC drops. Dan's shows no trend, but IDH-mutant tumors often "
                "keep a high ADC, so that's a weak clue."),
        ("Cavity", "The space left where surgeons removed the tumor in December 2023."),
        ("Healthy side", "The matching spot on the other side of the brain, where there's no tumor. "
                         "We use it as a comparison."),
        ("1.5 T and 3 T", "How strong the scanner's magnet is. Pictures from different magnets "
                          "don't compare directly, so we flag those scans."),
        ("FET PET", "A different kind of scan, where active tumor cells often light up. Dan's "
                    "August 2026 one showed no uptake: reassuring, but not proof on its own."),
    ]),
    ("The numbers", [
        ("mL", "Millilitre. A teaspoon holds about 5 mL. The rise we found is about 1.8 mL a year."),
        ("Trend", "How much something changes per year, on average, across all the scans."),
        ("Noise", "The wobble you get from the scanner and the measuring, even when nothing in the "
                  "brain changed."),
        ("Smallest real change", "The smallest jump between two scans that is bigger than noise. "
                                 "Here it is 4.1 mL, which is why no single step stands out."),
        ("95% range", "The range of trends the data fit well. Ours is +0.4 to +3.5 mL a year. It "
                      "just misses zero, and reaches zero if the first settled scan is left out."),
        ("Normalized", "Brightness measured against healthy tissue in the same scan, so a brighter "
                       "machine doesn't look like more swelling."),
    ]),
    ("The checks", [
        ("Theil-Sen", "Our way of drawing the trend line. It takes the middle of the slopes between "
                      "every pair of scans, so one odd scan can't drag it."),
        ("Change one choice", "Redo everything with a different reasonable setting and see if the "
                              "answer survives. It did in 6 of 8."),
        ("Shuffle test", "Mix up the scan dates at random 10,000 times. If time didn't matter, "
                         "random orders would look as steep. Only 2.9% did (p = 0.029)."),
        ("Control", "A test where the right answer is \"nothing\". If the method finds change on the "
                    "healthy side too, part of what it finds may be the scans themselves."),
        ("Drop one scan", "Remove each scan in turn and redo the trend. The slope stays between +1.5 "
                          "and +2.5, but without the first settled scan zero is back in the range."),
        ("Prediction", "Saying what the next scans should show before they exist. We pushed it to "
                       "GitHub, which records when we wrote it."),
        ("Coin flip", "One new scan picks the right future only about 54% of the time, barely better "
                      "than guessing. About 8 scans together pick right 90% of the time."),
    ]),
    ("The medicine and the research", [
        ("Radiation after-effects", "Radiation can make treated tissue swell and look bright on "
                                    "FLAIR for months or years, without any tumor growth."),
        ("RANO", "Shared rules for judging whether a brain tumor has grown, used mainly in clinical trials."),
        ("PubMed and PMID", "PubMed is the main library of medical research; a PMID is a paper's "
                            "number there. We checked every quote word for word."),
        ("Validation", "Testing a method on cases where the answer is already known, to see how "
                       "often it's right."),
        ("Reproducible", "Anyone can run one command and get the same numbers. Our steps use plain "
                         "statistics, no machine learning. The brain masks and alignment came from "
                         "the data lab, and we don't know how they made them."),
    ]),
]
plate("Plate IX · plain words")
st.header("Words used on this page", anchor="words")
html("<p>Every term on the page, in a sentence or two. Open a group.</p>")
for group, items in GLOSSARY:
    with st.expander(f"{group} · {', '.join(t for t, _ in items)}"):
        html('<div class="grid g3">' + "".join(
            f'<div class="card" style="animation:none"><h4>{t}</h4><p>{d}</p></div>'
            for t, d in items) + "</div>")

html(f'<div class="foot">{DISCLAIMER} {CREDIT}<br>Made at Sundai Hack 153 with Research to the '
     'People. No scan images are shown or stored here; every number comes from the analysis '
     'outputs in <code>results/</code> and <code>runs/</code>.</div>')
