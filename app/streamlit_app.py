"""The demo page for analysis 02, in one scroll: what we did, what we found, whether it holds,
what could explain it, and what we'd ask Dan's doctors.

Reads results/, runs/*.ks.json, docs/ and assets/ only. Never opens data/private/. Every number
in the animated widgets is computed in Python with the analysis's own functions (app/widgets.py);
the browser only draws and animates between those answers.

Run:  streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import base64
import hmac
import importlib
import os
import json
import re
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

# Streamlit reloads edited modules under app/ only. After a git pull on Streamlit Cloud, the
# server would keep the old analysis code from otb/ in memory, so reload it on every run
# (it's small and has no side effects). widgets.mt is the same module object, updated in place.
importlib.reload(otb.mri_trend)

RESULTS = ROOT / "results"
KS_PATH = ROOT / "runs/02_mri_trend.ks.json"
DISCLAIMER = "Research prototype. Not medical advice."
CREDIT = "Data: Dan S. / openastrocytoma.com"
REPO = "https://github.com/DanielIbraev/open-tumor-board"

# docs/STYLE.md
PARCHMENT, FOXING, INK, INK_SOFT, RULE = "#EFE6D2", "#E3D5B8", "#2B231C", "#5E5044", "#B8A684"
OXBLOOD, INDIGO, OCHRE, VERDIGRIS, PLUM = "#9B3A2E", "#2F4868", "#B5852A", "#4C7A5C", "#6E3F66"
SERIF = "'IM Fell English', 'Iowan Old Style', Palatino, 'Palatino Linotype', Georgia, serif"

st.set_page_config(page_title="open-tumor-board · Dan's MRI trend", page_icon="🧠",
                   layout="wide", initial_sidebar_state="collapsed")

st.markdown(f"""
<style>
html, body, [class*="css"], .stMarkdown, .stCaption, h1, h2, h3, h4, p, li, td, th, label,
button, summary {{ font-family: {SERIF} !important; }}
.stMarkdown p, .stMarkdown li {{ font-size: 1.08rem; line-height: 1.6; }}
/* page width: wide enough for the charts, with even margins; prose kept to a readable line length */
.block-container, [data-testid="stMainBlockContainer"] {{ max-width: 1180px !important; margin: 0 auto;
  padding: 2.4rem 2.5rem 3rem !important; }}
@media (max-width: 700px) {{ .block-container, [data-testid="stMainBlockContainer"] {{ padding: 1.6rem 1rem 2.5rem !important; }} }}
.stMarkdown > div > p, .lede, .note {{ max-width: 50rem; }}
.card p {{ max-width: none; }}
h2 {{ color: {INK}; border-bottom: 1px solid {RULE}; padding-bottom: .3rem; margin-top: 2.6rem; }}
.plate {{ font-variant: small-caps; letter-spacing: .18em; color: {INK_SOFT}; font-size: .85rem; margin: 2.2rem 0 -.9rem; }}
.lede {{ font-size: 1.3rem !important; line-height: 1.5 !important; margin: .6rem 0 1rem; }}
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
.foot {{ color: {INK_SOFT}; font-style: italic; font-size: .9rem; border-top: 1px solid {RULE};
         padding-top: .7rem; margin-top: 2.8rem; text-align: center; }}
/* cards rise in as they scroll into view, where the browser supports scroll-driven animation */
@supports (animation-timeline: view()) {{
  .card {{ animation: rise linear both; animation-timeline: view(); animation-range: entry 0% cover 22%; }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(18px); }} to {{ opacity: 1; transform: none; }} }}
}}
@media (prefers-reduced-motion: reduce) {{ .card {{ animation: none !important; }} }}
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


def html(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def plate(label: str) -> None:
    html(f'<p class="plate">{label}</p>')


def pm(pmid: str) -> str:
    return f'<a href="https://pubmed.ncbi.nlm.nih.gov/{pmid}/" target="_blank">PMID {pmid}</a>'


def question_cards(md: str) -> list[tuple[str, list[list[str]]]]:
    """Split docs/OPEN_QUESTIONS.md into (section, rows) from its markdown tables."""
    out = []
    for block in re.split(r"^## ", md, flags=re.M)[1:]:
        title, *lines = block.splitlines()
        rows = [[c.strip() for c in ln.strip().strip("|").split("|")]
                for ln in lines if ln.startswith("|") and not ln.startswith("|---")]
        out.append((title.strip(), rows[1:]))
    return out


def inline_md(s: str) -> str:
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"PMID (\d+)", lambda m: pm(m.group(1)), s)


OUTPUTS = [RESULTS / "mri_trend_scans.csv", RESULTS / "mri_trend_sensitivity.csv",
           RESULTS / "mri_trend_evidence.csv", RESULTS / "mri_trend_forecast.csv", KS_PATH]
scans, sens, ev, ks = load(max(p.stat().st_mtime for p in OUTPUTS))
claims = {c["id"]: c for c in ks["claims"]}
c2, c7, c9 = claims["c2"]["value"], claims["c7"]["value"], claims["c9"]["value"]
alts = sens[~sens["main"] & ~sens["group"].isin(["healthy side", "drop one scan"])]
n_rise = int((alts["verdict"] == "rising").sum())

# ---------- optional password ------------------------------------------------------------------
# Off unless a password is set: `password = "..."` in the Streamlit Cloud app's Secrets, or the
# OTB_PASSWORD environment variable locally. The password never goes in the repo.
def demo_password() -> str | None:
    try:
        if "password" in st.secrets:
            return str(st.secrets["password"])
    except Exception:  # no secrets file at all
        pass
    return os.environ.get("OTB_PASSWORD") or None


def gate(password: str) -> None:
    """Stop the page until the right password is entered (kept for this browser session)."""
    if st.session_state.get("unlocked"):
        return
    html('<p class="plate">Sundai Hack 153 · open-tumor-board</p>')
    st.markdown("## Dan's MRI trend")
    st.markdown("This page is shared for review. Enter the password you were given.")
    with st.form("unlock"):
        given = st.text_input("Password", type="password")
        if st.form_submit_button("Open"):
            if hmac.compare_digest(given.encode(), password.encode()):
                st.session_state.unlocked = True
                st.rerun()
            st.error("That password doesn't match.")
    html(f'<div class="foot">{DISCLAIMER} {CREDIT}</div>')
    st.stop()


_pw = demo_password()
if _pw:
    gate(_pw)

with st.sidebar:
    st.markdown("**On this page**")
    for anchor, name in [("minute", "In one minute"), ("stable", "Why the reports say stable"),
                         ("real", "Is the rise real?"), ("why", "What could explain it"),
                         ("ask", "What we'd ask"), ("next", "What happens next"),
                         ("helps", "Who this helps"), ("how", "How it works"),
                         ("words", "Words used on this page")]:
        st.markdown(f"[{name}](#{anchor})")
    st.caption(f"{DISCLAIMER} {CREDIT}")


# ---------- opening --------------------------------------------------------------------------
html(svg_img(ROOT / "assets/banner.svg", "An engraved brain with a scan plane sweeping through it "
             "and twenty dots for twenty scans"))
html('<p class="lede">Dan has a brain tumor and has published all of his data. We measured his 20 '
     'brain scans the same way and found a slow change that no comparison of two scans can '
     'show. Here is what it is, how sure we are, and what we would ask his doctors.</p>')
html(f'<div class="note"><b>{DISCLAIMER}</b> Nothing here is a diagnosis. Results go to Dan\'s '
     f'family through the organizers, as questions for his doctors. {CREDIT}</div>')

# ---------- in one minute --------------------------------------------------------------------
plate("Plate I · in one minute")
st.header("In one minute", anchor="minute")
html(f"""<div class="grid g3">
<div class="card"><div class="num">what we did</div><h4>Measured every scan the same way</h4>
<p>20 scans, three years, several machines. Each one is measured against healthy tissue from the
same scan, so a brighter machine doesn't look like a change.</p></div>
<div class="card"><div class="num">what we found</div><h4>A slow rise near the surgery site</h4>
<p class="big">+{c2['slope_per_year']:.1f} mL a year</p>
<p class="k">95% range {c2['slope_lo']:+.1f} to {c2['slope_hi']:+.1f}, since mid-2024</p>
<p>Too small to see between two scans. Water movement (<abbr title="apparent diffusion coefficient:
how freely water moves; it drops where cells pack tightly">ADC</abbr>) hasn't changed.</p></div>
<div class="card"><div class="num">what it means</div><h4>A question, not a diagnosis</h4>
<p>It could be radiation after-effects, the scanners, or tumor. We list what points each way and
what would settle it, for his doctors.</p></div>
</div>""")

# ---------- the explorer ---------------------------------------------------------------------
plate("Plate II · seeing it")
st.header("Why every report says stable", anchor="stable")
html("Bright tissue on <abbr title='a common MRI setting where swelling, scarring and tumor all "
     "look bright'>FLAIR</abbr> near the cavity left by surgery, on every scan. Click through the "
     "three steps.")
frame(explorer(scans, stamp("explorer.html")), 1010)
st.caption(f"Every number here comes from `results/mri_trend_scans.csv`, computed with the "
           f"analysis's own code. {DISCLAIMER} {CREDIT}")

# ---------- is it real -----------------------------------------------------------------------
plate("Plate III · trying to break it")
st.header("Is the rise real?", anchor="real")
html("We tried to make it go away, four ways. It mostly survived. One check failed, and we "
     "report it.")
frame(checks(scans, sens, stamp("checks.html")), 730)

plain = {
    "mirror region: volume": ("Healthy side reads near zero",
                              "The same measurement on the mirror spot in the healthy half finds almost nothing: 0.45 mL at most."),
    "mirror region: trend": ("Healthy side stays flat",
                             "It doesn't. It creeps up at about a ninth of the rate near the cavity. Its overall brightness is flat, so the scans aren't simply getting brighter. It may be image processing, or real radiation change on the healthy side."),
    "relative ADC on the healthy side": ("Healthy-side water movement stays normal",
                                         "ADC on the healthy side sits at 1.00, as it should, with no trend."),
    "shuffled scan order": ("Random orders give no trend",
                            f"Shuffled orders centre on zero. The real order is steeper than {100 - c7['shuffle_p'] * 100:.0f}% of them."),
}
cards = []
for nc in ks["negative_controls"]:
    title, body = plain.get(nc["name"], (nc["name"], nc["observed"]))
    mark = (f'<span class="mark" style="background:{VERDIGRIS}">✓</span>' if nc["passed"]
            else f'<span class="mark" style="background:{PLUM}">✗</span>')
    cards.append(f'<div class="card"><h4>{mark}{title}</h4><p>{body}</p></div>')
html('<h4 style="margin-top:1rem;font-size:1.2rem">Tests where the right answer is "nothing happened"</h4>'
     f'<div class="grid g2">{"".join(cards)}</div>')
html(f"Dropping any single scan gives {c7['leave_one_out'][0]:+.1f} to {c7['leave_one_out'][1]:+.1f} mL "
     f"a year, so no one scan carries the result. Across the {len(alts)} alternatives, "
     f"{n_rise} still find a rise and all slopes stay between {alts.slope_per_year.min():+.1f} and "
     f"{alts.slope_per_year.max():+.1f}.")

# ---------- what could explain it ------------------------------------------------------------
plate("Plate IV · compare the explanations")
st.header("What could explain it", anchor="why")
html("Three explanations, side by side, with what points each way. None is confirmed, and they "
     "can mix. The papers behind each point were checked word for word on PubMed.")
html(f"""<div class="grid g3">
<div class="card"><div class="num">explanation 1</div><h4>After-effects of treatment</h4>
<p><span class="chip" style="background:{VERDIGRIS}">for</span></p><ul>
<li>FLAIR can swing for about 18 months after radiation ({pm('40814426')}). Radiation probably ended around mid-2024, near where our trend starts.</li>
<li>Radiation change in white matter can keep growing for three years ({pm('39126664')}).</li>
<li>ADC, which drops where cells pack tightly, hasn't moved.</li></ul>
<p class="k">Would settle it: the radiation end date and type, and whether the next scans level off.</p></div>
<div class="card"><div class="num">explanation 2</div><h4>The scans themselves</h4>
<p><span class="chip" style="background:{VERDIGRIS}">for</span></p><ul>
<li>The healthy side creeps up too, about a ninth as fast.</li>
<li>The data lab's own whole-brain numbers slope down, not up.</li></ul>
<p><span class="chip" style="background:{PLUM}">against</span></p><ul>
<li>Overall brightness is flat. Correcting each scan for it makes the rise a little steeper (+2.1 mL a year).</li></ul>
<p class="k">Would settle it: the scanner and processing settings for each date.</p></div>
<div class="card"><div class="num">explanation 3</div><h4>Tumor</h4>
<p><span class="chip" style="background:{VERDIGRIS}">for</span></p><ul>
<li>The rise holds in {n_rise} of {len(alts)} alternatives and against 10,000 shuffles.</li></ul>
<p><span class="chip" style="background:{PLUM}">against</span></p><ul>
<li>ADC is flat.</li><li>Every radiology report so far found no progression.</li>
<li>The August 2026 FET PET showed no uptake.</li></ul>
<p class="k">Would settle it: a radiologist's read, with perfusion imaging if they think it's needed.</p></div>
</div>""")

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
html("These go to the family through the organizers. Each one says what would settle it.")
for title, rows in question_cards((ROOT / "docs/OPEN_QUESTIONS.md").read_text()):
    if not title.lower().startswith("for "):
        continue
    who = "his care team" if "care team" in title else "the data lab"
    st.markdown(f"#### For {who}")
    html("".join(
        f'<div class="card"><div class="num">question {i}</div><h4>{inline_md(q)}</h4>'
        f'<p>{inline_md(why)}.</p><p class="k">Would settle it: {inline_md(settle)}</p></div>'
        for i, (q, why, settle) in enumerate(rows, 1)))

# ---------- what happens next ----------------------------------------------------------------
plate("Plate VI · what happens next")
st.header("What happens next", anchor="next")
html("The three explanations predict different futures, so Dan's next scans will test them. We "
     "wrote down what to expect before those scans exist, so nobody can bend the story afterwards.")
frame(forecast(scans, stamp("forecast.html")), 900)
st.caption(f"From `results/mri_trend_forecast.csv` and claim c9, made by "
           f"`analyses/02_mri_trend/forecast.py`. If the true rise is at the slow end of its range, it "
           f"takes about {c9['scans_for_90_slow_end']} scans; at the fast end, "
           f"{c9['scans_for_90_fast_end']}. {DISCLAIMER} {CREDIT}")

st.markdown("#### What each answer would change")
html("Each answer to the questions above moves the plan one way or another.")
NEXT = [
    ("When did radiation end, and was it photon or proton?",
     "If it ended around mid-2024, the trend starts near the scan doctors use as the new baseline, "
     "and the after-effects window closes around mid-2027. Photon radiation can change the healthy "
     "side for three years, which would explain our failed check.",
     "Rerun with the exact date. One command."),
    ("Can the two 2026 scans be matched to the others?",
     f"Both already sit above the line ({c9['level_today_ml']:.1f} mL is the line's level now). "
     "If they can be used, two points join the trend today instead of in four months.",
     "The fastest way to more certainty."),
    ("Did the scanner settings or processing change?",
     "If yes, we correct for it and see if the rise shrinks. If no, the scans explanation loses "
     "ground.",
     "A table of settings per date from the data lab."),
    ("Does an expert outline match ours?",
     "If it agrees on two or three scans, the measurement is checked on Dan's own images. If not, "
     "we fix the region and rerun.",
     "Two or three outlines from a neuroradiologist."),
    ("Would his radiologist want perfusion imaging?",
     "That's their call. Perfusion is the usual tool for telling treatment change from "
     "tumor. We hand them a measured trend to look at.",
     "Their judgment."),
]
html('<div class="grid g2">' + "".join(
    f'<div class="card"><div class="num">if we learn</div><h4>{q}</h4><p>{a}</p>'
    f'<p class="k">{k}</p></div>' for q, a, k in NEXT) + "</div>")

st.markdown("#### What it becomes")
html("""<div class="grid g3">
<div class="card"><div class="num">step 1 · first 2 months</div><h4>Know the ruler's error</h4>
<p>A neuroradiologist outlines the bright area on a few of Dan's scans, and we compare. We also
measure how much the number moves when nothing changed, on public scans taken close together.</p></div>
<div class="card"><div class="num">step 2 · months 2 to 5</div><h4>Test it where the answer is known</h4>
<p>Run the same code on public sets of brain-tumor scans where experts already judged what happened:
LUMIERE (91 patients) and UCSF-ALPTDG (298 patients). Does a slow rise with flat ADC mean
something different in people whose change turned out to be treatment, not tumor?</p></div>
<div class="card"><div class="num">step 3 · ongoing</div><h4>Keep Dan's tracker running</h4>
<p>Each new scan goes in and the forecast updates. In early 2028 we check whether our prediction
came true, and publish either way.</p></div>
</div>""")
html(f'<p>That becomes two papers: a case report on Dan\'s scans, and a short methods paper on '
     f'tracking slow change across scans from different machines. The full plan, with the standards '
     f'it follows, is in <a href="{REPO}/blob/main/docs/RESEARCH_PLAN.md" target="_blank">'
     f'docs/RESEARCH_PLAN.md</a>.</p>')

# ---------- who this helps -------------------------------------------------------------------
plate("Plate VII · why it's useful")
st.header("Who this helps", anchor="helps")
html("""<div class="grid g2">
<div class="card"><h4>Dan and his family</h4><p>One clear question, with numbers and what would
settle it, to bring to the next appointment. Dan has said he's had to make decisions on very little
data; this turns his own scans into data.</p></div>
<div class="card"><h4>His radiologists</h4><p>A measured trend across all 20 scans to set next to
their reads, with its uncertainty, and the check that failed shown up front.</p></div>
<div class="card"><h4>The data lab</h4><p>Two concrete questions about how their volumes are made,
which matter for anyone using their viewer.</p></div>
<div class="card"><h4>Other patients</h4><p>The same method runs on anyone's aligned scans with one
command, and the code is open. More patients publishing data only helps if tools like this exist.</p></div>
</div>""")

# ---------- how it works ---------------------------------------------------------------------
plate("Plate VIII · how it works")
st.header("How it works", anchor="how")
html(svg_img(ROOT / "assets/how-it-works.svg", "Five engraved figures: twenty scans, one grid, "
             "dividers measuring, a balance, and a small chart"))
html("""<div class="grid g3">
<div class="card"><div class="num">1 · line up</div><p>All 20 scans sit on one grid, so the same
spot means the same place in the brain every time.</p></div>
<div class="card"><div class="num">2 · measure fairly</div><p>Brightness is judged against healthy
white matter in the same scan. A brighter machine doesn't read as more swelling.</p></div>
<div class="card"><div class="num">3 · trend with honest error</div><p>A slope that one odd scan
can't drag around, judged against the smallest change the measurement can resolve.</p></div>
</div>""")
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
        ("ADC", "Another MRI setting. It shows how freely water moves. Where cells pack tightly, as "
                "in a growing tumor, water moves less and ADC drops."),
        ("Cavity", "The space left where surgeons removed the tumor in December 2023."),
        ("Healthy side", "The matching spot on the other side of the brain, where there's no tumor. "
                         "We use it as a comparison."),
        ("1.5 T and 3 T", "How strong the scanner's magnet is. Pictures from different magnets "
                          "don't compare directly, so we flag those scans."),
        ("FET PET", "A different kind of scan that lights up active tumor cells. Dan's August 2026 "
                    "one showed none."),
    ]),
    ("The numbers", [
        ("mL", "Millilitre. A teaspoon holds about 5 mL. The rise we found is about 1.8 mL a year."),
        ("Trend", "How much something changes per year, on average, across all the scans."),
        ("Noise", "The wobble you get from the scanner and the measuring, even when nothing in the "
                  "brain changed."),
        ("Smallest real change", "The smallest jump between two scans that is bigger than noise. "
                                 "Here it is 4.1 mL, which is why one scan at a time looks stable."),
        ("95% range", "The span the true trend very likely sits in. Ours is +0.4 to +3.5 mL a year. "
                      "It doesn't include zero, so \"no change at all\" is unlikely."),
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
        ("Drop one scan", "Remove each scan in turn and redo the trend. It stays between +1.5 and "
                          "+2.5, so no single scan carries the result."),
        ("Prediction", "Saying what the next scans should show before they exist. The date it went "
                       "into the code history proves we didn't change it afterwards."),
        ("Coin flip", "One new scan picks the right future only about 54% of the time, barely better "
                      "than guessing. About 8 scans together get to 90%."),
    ]),
    ("The medicine and the research", [
        ("Radiation after-effects", "Radiation can make treated tissue swell and look bright on "
                                    "FLAIR for months or years, without any tumor growth."),
        ("RANO", "The standard rules doctors use to decide whether a brain tumor has grown."),
        ("PubMed and PMID", "PubMed is the main library of medical research; a PMID is a paper's "
                            "number there. We checked every quote word for word."),
        ("Validation", "Testing a method on cases where the answer is already known, to see how "
                       "often it's right."),
        ("Reproducible", "Anyone can run one command and get the same numbers. There's no machine "
                         "learning here, only plain statistics, so every step can be checked."),
    ]),
]
plate("Plate IX · plain words")
st.header("Words used on this page", anchor="words")
html("<p>Every term on the page, in one or two sentences.</p>")
for group, items in GLOSSARY:
    st.markdown(f"#### {group}")
    html('<div class="grid g3">' + "".join(
        f'<div class="card"><h4>{t}</h4><p>{d}</p></div>' for t, d in items) + "</div>")

html(f'<div class="foot">{DISCLAIMER} {CREDIT}<br>Made at Sundai Hack 153 with Research to the '
     'People. No scan images are shown or stored here; every number comes from the analysis '
     'outputs in <code>results/</code> and <code>runs/</code>.</div>')
