"""Analysis 02, next scans: what each explanation predicts, and when the scans can tell them apart.

Runs after run.py and evidence.py. It needs only the derived per-scan table in results/, so
anyone can rerun it from the public repo without the private data.

Two paths start from today's level on the trend line:
  - keeps rising at the measured slope (what continued tumor growth would look like, or a
    treatment change that hasn't settled yet);
  - levels off (what radiation after-effects are expected to do; published series see FLAIR
    settle about 1.5 years after radiation, PMID 40814426).
With the per-scan noise implied by the smallest real change, it works out how many more scans,
at the usual interval, it takes before choosing the closer path is right 80% and 90% of the time.
This is written down and committed before those scans exist, so it can be checked later.

Run:  python analyses/02_mri_trend/forecast.py
Out:  results/mri_trend_forecast.csv, runs/02_mri_trend.ks.json (claim c9, updated in place)
Methods: docs/METHODS.md, "Next scans".
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from otb import mri_trend as mt  # noqa: E402
from otb.schema import Claim, Iteration, KnowledgeState, Provenance  # noqa: E402
from otb.tables import write_result  # noqa: E402

KS_PATH = ROOT / "runs/02_mri_trend.ks.json"
SCANS = ROOT / "results/mri_trend_scans.csv"
SURGERY = date(2023, 12, 28)        # docs/CASE.md
MEASURE = "flair_ml_t1.8"           # the main analysis
N_MAX = 30                          # look up to 30 scans ahead
TARGETS = (0.8, 0.9)                # how sure we want to be when choosing a path
ITERATION_NAME = "next scans"


def forecast(scans: pd.DataFrame) -> dict:
    """Everything the page and the knowledge state need, from the derived per-scan table."""
    clean = scans[scans.in_trend_unflagged]
    days, vals = clean.days_since_surgery.to_numpy(float), clean[MEASURE].to_numpy(float)
    line = mt.trend_line(days, vals)
    trend = mt.theil_sen(days, vals)
    mdc = mt.smallest_real_change(vals)
    sd = mt.noise_sd_from_mdc(mdc)
    post = scans[scans.days_since_surgery >= mt.SETTLE_DAYS].days_since_surgery.to_numpy(float)
    every = float(np.median(np.diff(post)))
    today = float(scans.days_since_surgery.max())          # the latest scan, flagged or not
    level = mt.line_at(line, today)
    paths = {}
    for name, slope in (("main", trend["slope_per_year"]), ("slow", trend["lo"]), ("fast", trend["hi"])):
        rows = mt.tell_apart(slope, sd, every, N_MAX)
        paths[name] = {"slope": slope, "rows": rows,
                       **{f"k{int(t * 100)}": mt.scans_needed(rows, t) for t in TARGETS}}
    return {"line": line, "trend": trend, "mdc": mdc, "noise_sd": sd, "every_days": every,
            "today_day": today, "level_today": level, "paths": paths}


def on_date(day: float) -> date:
    return SURGERY + timedelta(days=round(day))


def table(f: dict) -> pd.DataFrame:
    rows = []
    for r in f["paths"]["main"]["rows"]:
        day = f["today_day"] + r["days_ahead"]
        rising = f["level_today"] + f["trend"]["slope_per_year"] * r["days_ahead"] / 365.25
        rows.append({"scans_ahead": r["k"], "days_since_surgery": round(day),
                     "month": on_date(day).strftime("%Y-%m"),
                     "if_rising_ml": round(rising, 3), "if_level_ml": round(f["level_today"], 3),
                     "one_scan_range_ml": round(1.96 * f["noise_sd"], 3),
                     "chance_right_main": round(r["accuracy"], 4),
                     "chance_right_slow": round(f["paths"]["slow"]["rows"][r["k"] - 1]["accuracy"], 4),
                     "chance_right_fast": round(f["paths"]["fast"]["rows"][r["k"] - 1]["accuracy"], 4)})
    return pd.DataFrame(rows)


def main() -> None:
    scans = pd.read_csv(SCANS, comment="#")
    f = forecast(scans)
    main_p = f["paths"]["main"]
    k90 = main_p["k90"]
    by = on_date(f["today_day"] + k90 * f["every_days"]) if k90 else None
    one = main_p["rows"][0]["accuracy"]

    ks = KnowledgeState.load(KS_PATH)
    ks.claims = [c for c in ks.claims if c.id != "c9"]
    ks.iterations = [i for i in ks.iterations if i.name != ITERATION_NAME]
    ks.claims.append(Claim(
        id="c9",
        statement=(f"If the rise keeps going at +{f['trend']['slope_per_year']:.2f} mL a year, it "
                   f"and a levelling-off can be told apart with 90% confidence after about {k90} "
                   f"more scans at the usual {f['every_days']:.0f}-day interval (around "
                   f"{by:%B %Y}). One more scan alone picks the right path {one:.0%} of the time."),
        value={"slope_per_year": round(f["trend"]["slope_per_year"], 3),
               "noise_sd_ml": round(f["noise_sd"], 3), "every_days": f["every_days"],
               "level_today_ml": round(f["level_today"], 3), "today": str(on_date(f["today_day"])),
               "scans_for_80": main_p["k80"], "scans_for_90": k90,
               "by_90": by.strftime("%Y-%m") if by else None, "one_scan_accuracy": round(one, 3),
               "scans_for_90_slow_end": f["paths"]["slow"]["k90"],
               "scans_for_90_fast_end": f["paths"]["fast"]["k90"]},
        method="docs/METHODS.md, Next scans: two paths from today's level, Gaussian noise from the MDC.",
        caveats=["Assumes the noise is the same on future scans and scans stay on the 3 T protocol.",
                 "At the slow end of the 95% range the paths take far longer to separate.",
                 "Picks between two simple paths; a real course could bend in between."],
        provenance=[Provenance(step="forecast", detail="analyses/02_mri_trend/forecast.py")]))
    ks.iterations.append(Iteration(
        n=len(ks.iterations) + 1, name=ITERATION_NAME,
        summary=(f"Prediction written before the scans exist: about {k90} more scans (to around "
                 f"{by:%B %Y}) to tell a continuing rise from a levelling-off at 90%. "
                 f"Slow end of the range: {f['paths']['slow']['k90']} scans; fast end: "
                 f"{f['paths']['fast']['k90']}."),
        provenance=[Provenance(step="forecast", detail="analyses/02_mri_trend/forecast.py")]))
    write_result(table(f), "mri_trend_forecast.csv")
    ks.save(KS_PATH)
    print(ks.claims[-1].statement)
    print("Research prototype. Not medical advice. Data: Dan S. / openastrocytoma.com")


if __name__ == "__main__":
    main()
