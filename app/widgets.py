"""Data for the animated widgets on the demo page (the trend explorer and the checks).

Every number the explorer shows is computed here, in Python, with the analysis's own functions
(otb/mri_trend.py), from results/mri_trend_scans.csv. The browser only draws and animates
between precomputed answers, so the page can't drift from the analysis.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from otb import mri_trend as mt

HERE = Path(__file__).resolve().parent
DAYS_PER_MONTH = 30.44

# series key -> (column near the cavity, column on the healthy side)
SERIES = {
    "f16": ("flair_ml_t1.6", "mirror_ml_t1.6"),
    "f18": ("flair_ml_t1.8", "mirror_ml_t1.8"),
    "f20": ("flair_ml_t2.0", "mirror_ml_t2.0"),
    "fsc": ("flair_ml_driftcorr", "mirror_ml_driftcorr"),
    "r30": ("flair_ml_roi30", "mirror_ml_roi30"),
    "r50": ("flair_ml_roi50", "mirror_ml_roi50"),
    "adc": ("radc_roi", "radc_mirror"),
}
SETTLE = (90, 180, 240)
MAIN_KEY = "f18|180|0"

# Public timeline from docs/CASE.md, months since surgery, month precision.
TREATMENTS = [("ivosidenib", 3.6), ("Optune", 5.6), ("vaccine", 15.6), ("TMZ ends", 16.6),
              ("pembrolizumab", 27.6), ("AutEM", 33.6)]


def _num(x: float) -> float | None:
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 4)


def trend_for(post: pd.DataFrame, col: str, settle: int, with_flagged: bool) -> dict:
    """Theil-Sen trend over the chosen scans, plus the line and the uncertainty fan to draw."""
    keep = (post["days_since_surgery"] >= settle) & (with_flagged | ~post["flagged"])
    t = post[keep]
    days = t["days_since_surgery"].to_numpy(float)
    vals = t[col].to_numpy(float)
    tr = mt.theil_sen(days, vals)
    years = days / 365.25
    xm, ym = float(np.median(years)), float(np.median(vals))
    x0, x1 = float(years.min()), float(years.max())

    def line(slope: float) -> list[float]:
        to_m = 365.25 / DAYS_PER_MONTH
        return [x0 * to_m, ym + slope * (x0 - xm), x1 * to_m, ym + slope * (x1 - xm)]

    return {"slope": _num(tr["slope_per_year"]), "lo": _num(tr["lo"]), "hi": _num(tr["hi"]),
            "n": int(tr["n"]), "verdict": mt.verdict(tr),
            "mdc": _num(mt.smallest_real_change(vals)),
            "line": [_num(v) for v in line(tr["slope_per_year"])],
            "fan_lo": [_num(v) for v in line(tr["lo"])],
            "fan_hi": [_num(v) for v in line(tr["hi"])]}


def payload(scans: pd.DataFrame) -> dict:
    """Everything the explorer needs, as plain JSON."""
    post = scans[~scans["pre_resection"]].sort_values("days_since_surgery").reset_index(drop=True)
    points = {"month": [round(float(m), 2) for m in post["months_since_surgery"]],
              "days": [int(d) for d in post["days_since_surgery"]],
              "flagged": [bool(f) for f in post["flagged"]],
              "viewer": [_num(v) for v in post["viewer_strict_ml"]]}
    series = {k: {"near": [_num(v) for v in post[a]], "mirror": [_num(v) for v in post[b]]}
              for k, (a, b) in SERIES.items()}
    trends = {f"{k}|{s}|{int(f)}": trend_for(post, a, s, f)
              for k, (a, _b) in SERIES.items() for s in SETTLE for f in (False, True)}
    return {"points": points, "series": series, "trends": trends, "main": MAIN_KEY,
            "treatments": TREATMENTS}


def _fill(name: str, data: dict) -> str:
    return (HERE / name).read_text().replace("/*__DATA__*/null", json.dumps(data))


def explorer_html(scans: pd.DataFrame) -> str:
    """The trend explorer with its data inlined."""
    return _fill("explorer.html", payload(scans))


# Short, plain names for the rows of the robustness strip.
PLAIN = {("cut-off", "1.6"): "looser cut-off (1.6)", ("cut-off", "2.0"): "stricter cut-off (2.0)",
         ("region size", "30 mm"): "smaller ring (30 mm)", ("region size", "50 mm"): "bigger ring (50 mm)",
         ("settling period", "90 days"): "start at 3 months", ("settling period", "240 days"): "start at 8 months",
         ("scan set", "with flagged scans"): "add the rougher scans",
         ("drift check", "cut-off scaled to healthy side"): "cut-off scaled per scan"}


def checks_payload(scans: pd.DataFrame, sens: pd.DataFrame, n_perm: int = 10000, seed: int = 0) -> dict:
    """The eight one-choice alternatives and the shuffle test, recomputed from results/.

    The shuffle uses the analysis's own function, count and seed, so it gives the same p.
    """
    post = scans[~scans["pre_resection"]]
    t = post[(post["days_since_surgery"] >= mt.SETTLE_DAYS) & ~post["flagged"]]
    sh = mt.shuffle_test(t["days_since_surgery"].to_numpy(float), t["flair_ml_t1.8"].to_numpy(float),
                         n_perm=n_perm, seed=seed)
    null = np.asarray(sh["null"], float)
    edges = np.linspace(-4.0, 4.0, 41)
    counts, _ = np.histogram(np.clip(null, -3.999, 3.999), bins=edges)
    main = sens[sens["main"]].iloc[0]
    alt = sens[~sens["main"] & ~sens["group"].isin(["healthy side", "drop one scan"])]
    return {
        "main": {"slope": float(main.slope_per_year), "lo": float(main.lo), "hi": float(main.hi)},
        "alts": [{"label": PLAIN.get((r.group, r.setting), f"{r.group}: {r.setting}"),
                  "slope": float(r.slope_per_year),
                  "lo": float(r.lo), "hi": float(r.hi), "n": int(r.n_scans), "verdict": r.verdict}
                 for r in alt.itertuples()],
        "shuffle": {"edges": [round(float(e), 3) for e in edges], "counts": [int(c) for c in counts],
                    "observed": round(float(sh["observed"]), 3), "p": round(float(sh["p"]), 4),
                    "n_perm": n_perm,
                    "share_steeper": round(float(np.mean(np.abs(null) >= abs(sh["observed"]))), 4)},
    }


def checks_html(scans: pd.DataFrame, sens: pd.DataFrame) -> str:
    """The robustness strip and the shuffle histogram with their data inlined."""
    return _fill("checks.html", checks_payload(scans, sens))


def without_first_scan(scans: pd.DataFrame) -> dict:
    """The trend with the first settled scan left out, for the main measure and two others.

    The main trend leans on that scan (it is the lowest settled value), so the page says what
    happens without it. Same Theil-Sen and verdict as the analysis, from results/ only."""
    post = scans[~scans["pre_resection"].astype(bool)]
    out = {}
    for key, col, mask in [("main", "flair_ml_t1.8", "in_trend_unflagged"),
                           ("drift", "flair_ml_driftcorr", "in_trend_unflagged"),
                           ("all", "flair_ml_t1.8", "in_trend")]:
        t = post[post[mask].astype(bool)].sort_values("days_since_surgery")
        first = int(t["days_since_surgery"].iloc[0])
        t = t.iloc[1:]
        tr = mt.theil_sen(t["days_since_surgery"].to_numpy(float), t[col].to_numpy(float))
        out[key] = {"n": int(tr["n"]), "slope": _num(tr["slope_per_year"]), "lo": _num(tr["lo"]),
                    "hi": _num(tr["hi"]), "verdict": mt.verdict(tr), "first_day": first}
    return out


def forecast_payload(scans: pd.DataFrame, fc: pd.DataFrame, c9: dict) -> dict:
    """The next-scans chart: the settled scans, the trend line through the clean ones, and the two
    paths from results/mri_trend_forecast.csv. Accuracy and dates come from that table and claim c9,
    so the chart can't drift from analyses/02_mri_trend/forecast.py."""
    post = scans[~scans["pre_resection"] & (scans["days_since_surgery"] >= mt.SETTLE_DAYS)]
    clean = post[post["in_trend_unflagged"]]
    line = mt.trend_line(clean["days_since_surgery"].to_numpy(float),
                         clean["flair_ml_t1.8"].to_numpy(float))
    return {
        "points": [{"day": int(d), "ml": _num(v), "flagged": bool(f)}
                   for d, v, f in zip(post["days_since_surgery"], post["flair_ml_t1.8"], post["flagged"])],
        "line": {"slope": _num(line["slope_per_year"]), "intercept": _num(line["intercept"])},
        "today": int(post["days_since_surgery"].max()),
        "level": _num(c9["level_today_ml"]), "band": _num(float(fc["one_scan_range_ml"].iloc[0])),
        "rows": [{"k": int(r.scans_ahead), "day": int(r.days_since_surgery), "month": r.month,
                  "rising": _num(r.if_rising_ml), "acc": _num(r.chance_right_main)}
                 for r in fc.itertuples()],
        "k80": c9["scans_for_80"], "k90": c9["scans_for_90"], "by90": c9["by_90"],
        "slow90": c9["scans_for_90_slow_end"], "fast90": c9["scans_for_90_fast_end"],
    }


def forecast_html(scans: pd.DataFrame, fc: pd.DataFrame, c9: dict) -> str:
    """The next-scans chart with its data inlined."""
    return _fill("forecast.html", forecast_payload(scans, fc, c9))
