"""The numbers behind the Tracker tab, as small pure functions with no Streamlit in them.

The Tracker recomputes the analysis live for whatever the user picks: the measure, when the
counting starts, whether the rougher scans count, which scans to leave out, and an optional
made-up next scan. Every number comes from the analysis's own functions (otb/mri_trend.py), so
with the default choices it gives exactly the stored results (claims c2, c7, c9; tested in
tests/test_tracker.py).

Inputs are the derived per-scan table in results/ or a table the user uploads in the browser.
Never opens data/private/. Nothing here saves what it is given.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

from otb import mri_trend as mt

SURGERY = date(2023, 12, 28)          # docs/CASE.md; days_since_surgery counts from here
N_PERM = 10000                        # same shuffle count and seed as the analysis (claim c7)
SEED = 0
N_AHEAD = 30                          # look this many scans ahead, as forecast.py does
TARGET = 0.9                          # how sure we want to be when choosing a path
DISCLAIMER = "Research prototype. Not medical advice."
CREDIT = "Data: Dan S. / openastrocytoma.com"

# measure key -> (label, column near the cavity, column on the healthy side, unit)
MEASURES = {
    "f18": ("Bright tissue, cut-off 1.8 (main)", "flair_ml_t1.8", "mirror_ml_t1.8", "mL"),
    "f16": ("Bright tissue, looser cut-off 1.6", "flair_ml_t1.6", "mirror_ml_t1.6", "mL"),
    "f20": ("Bright tissue, stricter cut-off 2.0", "flair_ml_t2.0", "mirror_ml_t2.0", "mL"),
    "fsc": ("Bright tissue, cut-off scaled per scan", "flair_ml_driftcorr", "mirror_ml_driftcorr", "mL"),
    "r30": ("Bright tissue, smaller ring (30 mm)", "flair_ml_roi30", "mirror_ml_roi30", "mL"),
    "r50": ("Bright tissue, bigger ring (50 mm)", "flair_ml_roi50", "mirror_ml_roi50", "mL"),
    "adc": ("Water flow (ADC, relative to healthy side)", "radc_roi", "radc_mirror", "ratio"),
}
SETTLE_CHOICES = {90: "3 months", 180: "6 months", 240: "8 months"}

# Plain words for the quality flags otb/mri.py puts on a scan.
FLAG_TEXT = {
    "field_1p5T": "1.5 T scanner", "thick_slices_5mm": "5 mm slices", "outside_site": "other hospital",
    "pre_resection": "before surgery", "low_res_flair": "low-res FLAIR",
    "petmr_fatsat_flair": "PET-MR FLAIR", "adc_from_dti": "ADC from DTI",
    "postcontrast_fatsat_flair": "post-contrast FLAIR",
}

# Status of each scan in the current view, in the order the table legend lists them.
USED, ADDED, ROUGH, SETTLING, BEFORE, LEFT_OUT, WHAT_IF = (
    "in trend", "added by you", "rougher scan", "settling", "before surgery", "left out by you", "what-if")


def on_date(day: float, surgery: date = SURGERY) -> date:
    return surgery + timedelta(days=round(float(day)))


def plain_flags(flags: object) -> str:
    if not isinstance(flags, str) or not flags:
        return ""
    return ", ".join(FLAG_TEXT.get(f, f.replace("_", " ")) for f in flags.split(";")
                     if f and f != "pre_resection")


# ---- the series -------------------------------------------------------------------------------
def from_results(scans: pd.DataFrame, key: str) -> pd.DataFrame:
    """One measure from results/mri_trend_scans.csv as a tidy series: day, value, healthy side,
    rougher-scan flag and flag text."""
    _label, col, mirror, _unit = MEASURES[key]
    s = scans.sort_values("days_since_surgery")
    return pd.DataFrame({
        "day": s["days_since_surgery"].astype(int).to_numpy(),
        "value": s[col].astype(float).to_numpy(),
        "mirror": s[mirror].astype(float).to_numpy(),
        "flagged": s["flagged"].astype(bool).to_numpy() & ~s["pre_resection"].astype(bool).to_numpy(),
        "flags": s["flags"].map(plain_flags).to_numpy(),
    })


TEMPLATE = """# A made-up example of the table the Tracker accepts. Replace the rows with your own scans.
# One row per scan. Lines starting with # are ignored.
# date: the scan date (YYYY-MM-DD). volume_ml: the measured volume.
# rough: optional, yes for a scan taken differently (other scanner, thicker slices).
# note: optional, a few words about the scan.
date,volume_ml,rough,note
2024-01-15,12.0,no,
2024-04-15,8.5,no,
2024-07-15,6.1,no,
2024-10-15,6.6,no,
2025-01-15,5.9,yes,other hospital
2025-04-15,6.8,no,
2025-07-15,7.4,no,
2025-10-15,7.0,no,
2026-01-15,7.9,no,
"""


def from_upload(raw: bytes, surgery: date) -> pd.DataFrame:
    """A user's own table (the TEMPLATE layout) as the same tidy series. Raises ValueError with a
    plain message when the table can't be read."""
    try:
        df = pd.read_csv(io.BytesIO(raw), comment="#", skip_blank_lines=True)
    except Exception as e:  # noqa: BLE001 - any parse failure becomes one plain message
        raise ValueError(f"Couldn't read that file as a CSV table ({e}).") from e
    cols = {c.strip().lower(): c for c in df.columns}
    if "date" in cols:
        when = pd.to_datetime(df[cols["date"]], errors="coerce")
        if when.isna().any():
            raise ValueError("Some dates couldn't be read. Use YYYY-MM-DD.")
        day = (when - pd.Timestamp(surgery)).dt.days
    elif "days_since_surgery" in cols:
        day = pd.to_numeric(df[cols["days_since_surgery"]], errors="coerce")
    else:
        raise ValueError("The table needs a 'date' column (or 'days_since_surgery').")
    vcol = next((cols[c] for c in ("volume_ml", "value", "volume") if c in cols), None)
    if vcol is None:
        raise ValueError("The table needs a 'volume_ml' column.")
    value = pd.to_numeric(df[vcol], errors="coerce")
    if value.isna().any() or day.isna().any():
        raise ValueError("Every row needs a date and a number for the volume.")
    rough = (df[cols["rough"]].astype(str).str.strip().str.lower().isin(["yes", "y", "true", "1"])
             if "rough" in cols else pd.Series(False, index=df.index))
    note = df[cols["note"]].fillna("").astype(str) if "note" in cols else pd.Series("", index=df.index)
    out = pd.DataFrame({"day": day.astype(int), "value": value.astype(float), "mirror": np.nan,
                        "flagged": rough.to_numpy(bool), "flags": note.to_numpy()})
    out = out.sort_values("day").drop_duplicates("day").reset_index(drop=True)
    if len(out) < 3:
        raise ValueError("The table needs at least 3 scans.")
    return out


@dataclass
class View:
    """The user's choices."""
    settle: int = mt.SETTLE_DAYS
    with_rough: bool = False
    toggled: frozenset[int] = frozenset()         # scans the user flipped: in -> out, out -> in
    what_if: tuple[int, float] | None = None      # (day, value) of a made-up next scan
    what_if_counts: bool = False                  # put the made-up scan into the trend
    surgery: date = SURGERY                       # day 0, for turning days into dates


def label(series: pd.DataFrame, view: View) -> pd.DataFrame:
    """The series with each scan's status in this view and whether it goes into the trend."""
    s = series.copy()
    s["what_if"] = False
    if view.what_if is not None:
        d, v = view.what_if
        s = pd.concat([s, pd.DataFrame([{"day": int(d), "value": float(v), "mirror": np.nan,
                                         "flagged": False, "flags": "made up", "what_if": True}])],
                      ignore_index=True).sort_values("day", kind="stable").reset_index(drop=True)

    def default(r) -> str:
        if r.what_if:
            return WHAT_IF
        if r.day < 0:
            return BEFORE
        if r.day < view.settle:
            return SETTLING
        if r.flagged and not view.with_rough:
            return ROUGH
        return USED

    def status(r) -> str:
        d = default(r)
        if r.day in view.toggled and d not in (WHAT_IF, BEFORE):
            return LEFT_OUT if d == USED else ADDED
        return d

    s["status"] = [status(r) for r in s.itertuples()]
    s["used"] = s["status"].isin([USED, ADDED]) | ((s["status"] == WHAT_IF) & view.what_if_counts)
    s["date"] = [on_date(d, view.surgery) for d in s["day"]]
    return s


# ---- the analysis ------------------------------------------------------------------------------
def analyse(s: pd.DataFrame, settle: int = mt.SETTLE_DAYS, surgery: date = SURGERY) -> dict:
    """Trend, noise, checks and next scans for the scans marked `used`, with the analysis's own
    functions. Mirrors analyses/02_mri_trend/run.py and forecast.py for the same scans."""
    u = s[s["used"]]
    days, vals = u["day"].to_numpy(float), u["value"].to_numpy(float)
    out: dict = {"n": int(len(u)), "n_post": int((s["day"] >= 0).sum() - s["what_if"].sum())}
    if len(u) < 3:
        out.update(verdict="too few scans")
        return out
    tr = mt.theil_sen(days, vals)
    line = mt.trend_line(days, vals)
    mdc = mt.smallest_real_change(vals)
    sd = mt.noise_sd_from_mdc(mdc) if np.isfinite(mdc) else float("nan")
    sh = mt.shuffle_test(days, vals, n_perm=N_PERM, seed=SEED)
    loo = mt.leave_one_out(days, vals)
    order = np.argsort(days)
    first_out = mt.theil_sen(days[order][1:], vals[order][1:]) if len(u) > 3 else None
    mirror = u["mirror"].to_numpy(float)
    healthy = mt.theil_sen(days, mirror) if np.isfinite(mirror).sum() >= 3 else None

    # Next scans, as forecast.py: the usual spacing of settled scans, from the latest scan.
    real = s[~s["what_if"]]
    settled = np.sort(real.loc[real["day"] >= settle, "day"].to_numpy(float))
    every = float(np.median(np.diff(settled))) if len(settled) > 1 else 90.0
    today = float(real["day"].max())
    level = mt.line_at(line, today)
    rows = mt.tell_apart(tr["slope_per_year"], sd, every, N_AHEAD) if np.isfinite(sd) and sd > 0 else []
    k90 = mt.scans_needed(rows, TARGET) if rows else None
    out.update(
        slope=tr["slope_per_year"], lo=tr["lo"], hi=tr["hi"], verdict=mt.verdict(tr), line=line,
        mdc=mdc, noise_sd=sd, band=1.96 * sd if np.isfinite(sd) else float("nan"),
        p=sh["p"], null=sh["null"], loo_min=loo["min"], loo_max=loo["max"],
        loo_all_rising=bool(np.sum(loo["slopes"] > 0) == len(loo["slopes"])),
        first_out=first_out, first_out_verdict=mt.verdict(first_out) if first_out else None,
        first_day=int(days[order][0]), healthy=healthy,
        healthy_verdict=mt.verdict(healthy) if healthy else None,
        every=every, today=today, level=level, rows=rows, k90=k90,
        by90=on_date(today + k90 * every, surgery) if k90 else None,
        years=float((days.max() - days.min()) / 365.25),
    )
    return out


def step_table(s: pd.DataFrame, mdc: float) -> pd.DataFrame:
    """Per-scan table: change from the previous scan in the trend and from the lowest so far.

    Radiology follow-up compares each scan with the previous one and with the lowest one so far
    (the nadir). A lowest value is partly noise, so change from it runs a little high."""
    rows, prev, low = [], None, None
    for r in s.itertuples():
        d_prev = d_low = None
        if r.used:
            if prev is not None:
                d_prev = r.value - prev
            if low is not None:
                d_low = r.value - low
            prev = r.value
            low = r.value if low is None else min(low, r.value)
        rows.append({"day": int(r.day), "date": r.date, "value": r.value, "status": r.status,
                     "d_prev": d_prev, "d_low": d_low,
                     "step_beyond_noise": bool(d_prev is not None and np.isfinite(mdc) and abs(d_prev) > mdc),
                     "notes": r.flags})
    return pd.DataFrame(rows)


def which_path(a: dict, day: float, value: float) -> dict:
    """For a made-up scan: where each path puts that day, and which one it sits closer to."""
    rising = a["level"] + a["slope"] * (day - a["today"]) / 365.25
    level = a["level"]
    closer = "keeps rising" if abs(value - rising) < abs(value - level) else "levels off"
    return {"rising": rising, "level": level, "closer": closer,
            "inside_band": abs(value - mt.line_at(a["line"], day)) <= a["band"]}


def robustness(scans: pd.DataFrame) -> pd.DataFrame:
    """The main trend and one change at a time, recomputed live: the same eight alternatives as
    the stored sensitivity table, plus the water-flow measure for reference."""
    combos = [("main", "f18", mt.SETTLE_DAYS, False), ("looser cut-off (1.6)", "f16", 180, False),
              ("stricter cut-off (2.0)", "f20", 180, False), ("smaller ring (30 mm)", "r30", 180, False),
              ("bigger ring (50 mm)", "r50", 180, False), ("start at 3 months", "f18", 90, False),
              ("start at 8 months", "f18", 240, False), ("add the rougher scans", "f18", 180, True),
              ("cut-off scaled per scan", "fsc", 180, False)]
    rows = []
    for name, key, settle, rough in combos:
        s = label(from_results(scans, key), View(settle=settle, with_rough=rough))
        u = s[s["used"]]
        tr = mt.theil_sen(u["day"].to_numpy(float), u["value"].to_numpy(float))
        rows.append({"choice": name, "slope": tr["slope_per_year"], "lo": tr["lo"], "hi": tr["hi"],
                     "n": tr["n"], "verdict": mt.verdict(tr)})
    return pd.DataFrame(rows)


# ---- the report --------------------------------------------------------------------------------
def fmt(x: float | None, nd: int = 1, sign: bool = False) -> str:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def report_markdown(name: str, measure: str, unit: str, view: View, a: dict, steps: pd.DataFrame,
                    made: date) -> str:
    """A one-page summary to take to an appointment. Plain words, every number with its range."""
    u = "mL" if unit == "mL" else ""
    per = f"{u} a year".strip()
    st_by_day = dict(zip(steps["day"], steps["status"]))
    hand = ", ".join(f"{on_date(d, view.surgery)} ({st_by_day.get(d, 'changed')})" for d in sorted(view.toggled))
    lines = [f"# MRI trend summary: {name}", "",
             f"**{DISCLAIMER}** A question for the care team, not a diagnosis. {CREDIT if name.startswith('Dan') else ''}".rstrip(),
             "", f"Made {made:%d %b %Y} with open-tumor-board (Tracker).", "",
             "## Settings", "",
             f"- Measure: {measure}",
             f"- Counting starts {view.settle} days after surgery",
             f"- Rougher scans: {'counted' if view.with_rough else 'left out'}",
             f"- Scans changed by hand: {hand or 'none'}",
             ""]
    if "slope" not in a:
        lines += ["Too few scans in the trend to say anything. Add scans or change the settings."]
        return "\n".join(lines)
    lines += ["## What the scans show", "",
              f"- Trend: **{fmt(a['slope'], 2, True)} {per}** (95% range {fmt(a['lo'], 2, True)} to "
              f"{fmt(a['hi'], 2, True)}), from {a['n']} scans over {a['years']:.1f} years. Verdict: **{a['verdict']}**.",
              f"- Smallest real change between two scans (anything smaller can be noise): {fmt(a['mdc'], 2)} {u}. "
              f"Over the whole window the trend adds up to about {fmt(abs(a['slope']) * a['years'], 1)} {u}.",
              f"- Shuffle check: {a['p'] * 100:.1f} in 100 random orderings of these values give a trend as steep.",
              f"- Dropping any one scan: the trend runs from {fmt(a['loo_min'], 2, True)} to {fmt(a['loo_max'], 2, True)} {per}."]
    if a.get("first_out"):
        fo = a["first_out"]
        lines.append(f"- Without the first scan in the trend ({on_date(a['first_day'], view.surgery)}): {fmt(fo['slope_per_year'], 2, True)} "
                     f"(range {fmt(fo['lo'], 2, True)} to {fmt(fo['hi'], 2, True)}), {a['first_out_verdict']}.")
    if a.get("healthy"):
        h = a["healthy"]
        share = abs(h["slope_per_year"] / a["slope"]) if a["slope"] else float("nan")
        lines.append(f"- Same measure on the healthy side: {fmt(h['slope_per_year'], 2, True)} {per} "
                     f"({a['healthy_verdict']}), about {share:.0%} of the rate near the cavity. A scanner "
                     "change would tend to move both sides.")
    if a.get("k90"):
        lines.append(f"- Next scans: at the usual {a['every']:.0f}-day spacing, about {a['k90']} more scans "
                     f"(around {a['by90']:%B %Y}) to tell a continuing rise from a levelling-off, right 90% of the time.")
    lines += ["", "## Scans", "", f"| Date | Day | Value ({unit}) | Status | Change from previous | Notes |",
              "|---|---:|---:|---|---:|---|"]
    for r in steps.itertuples():
        lines.append(f"| {r.date} | {r.day} | {r.value:.2f} | {r.status} | "
                     f"{'' if pd.isna(r.d_prev) else fmt(r.d_prev, 2, True)} | {r.notes} |")
    ask = ("The trend is slow and only shows across many scans. Ask the care team which explanation "
           "they think fits: after-effects of radiation, a change in scanners or settings, or the "
           "tumor itself, and what the next scans would need to show to tell them apart."
           if a["verdict"] in ("rising", "falling") else
           "With these settings the scans show no clear trend. Ask the care team whether future scans "
           "can be taken the same way (same scanner and settings), so a slow change would show up.")
    lines += ["", "## A question to ask", "", ask, "",
              "## How this was made", "",
              "Theil-Sen trend (a median of the slopes between every pair of scans) with its 95% range; "
              "smallest real change from the spread of scan-to-scan differences; a shuffle test that breaks "
              "any link between time and value; leave-one-out. Method: docs/METHODS.md in "
              "https://github.com/DanielIbraev/open-tumor-board", "",
              f"{DISCLAIMER} {CREDIT if name.startswith('Dan') else ''}".rstrip()]
    return "\n".join(lines)


def md_to_html(md: str) -> str:
    """The small Markdown subset report_markdown writes (headings, bullets, tables, bold, italics
    and paragraphs) as HTML, so the report needs no extra package."""
    import html as h
    import re

    def inline(s: str) -> str:
        s = h.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)\*(?!\w)", r"<i>\1</i>", s)
        return re.sub(r"(https?://[^\s<]+)", r'<a href="\1">\1</a>', s)

    out, lst, tbl = [], False, []

    def flush() -> None:
        nonlocal lst, tbl
        if lst:
            out.append("</ul>")
            lst = False
        if tbl:
            head, *body = [r for r in tbl if not set(r.replace("|", "").strip()) <= set("-: ")]
            cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells(head))
                       + "</tr></thead><tbody>" + "".join(
                           "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(r)) + "</tr>" for r in body)
                       + "</tbody></table>")
            tbl = []

    for line in md.splitlines():
        if line.startswith("|"):
            tbl.append(line)
            continue
        if line.startswith("- "):
            if tbl:
                flush()
            if not lst:
                out.append("<ul>")
                lst = True
            out.append(f"<li>{inline(line[2:])}</li>")
            continue
        flush()
        if line.startswith("## "):
            out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    flush()
    return "\n".join(out)


REPORT_CSS = """body{font-family:Inter,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#2B231C;
max-width:820px;margin:2rem auto;padding:0 1.2rem;line-height:1.5}h1{font-size:1.6rem;margin-bottom:.2rem}
h2{font-size:1.1rem;border-bottom:1px solid #E4DCCB;padding-bottom:.25rem;margin-top:1.6rem}
table{border-collapse:collapse;width:100%;font-size:.88rem}th,td{border-bottom:1px solid #E4DCCB;
padding:.3rem .4rem;text-align:left}th{font-weight:600}p:first-of-type{color:#9B3A2E}
@media print{.chart{break-inside:avoid}a{color:inherit}}"""


def report_html(md: str, chart: str = "") -> str:
    """The report as one HTML file, with the chart (an interactive plotly snippet) after the
    first section if one is given."""
    body = md_to_html(md)
    if chart:
        body = body.replace("<h2>Settings</h2>", f'<div class="chart">{chart}</div>\n<h2>Settings</h2>', 1)
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>MRI trend summary</title>'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><style>{REPORT_CSS}</style>'
            f"</head><body>{body}</body></html>")
