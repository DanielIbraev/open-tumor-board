"""Analysis 02: did anything change near the surgical cavity across 20 MRI scans?

Every scan is measured the same way (otb/mri_measure.py), at three FLAIR cut-offs so the
choice of cut-off shows up as a band, not a hidden decision. The trend is a Theil-Sen slope
over the settled post-operative scans, judged against the smallest scan-to-scan change the
measurement can resolve. The mirror region on the healthy side is the negative control.

Run:  python analyses/02_mri_trend/run.py
Out:  results/mri_trend_scans.csv, results/mri_trend_summary.csv, results/mri_trend.png,
      runs/02_mri_trend.ks.json
Methods: docs/METHODS.md, "Measurement" and "Trend and the smallest real change".
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from otb import mri, mri_measure as mm, mri_trend as mt  # noqa: E402
from otb.schema import (Claim, Hypothesis, InputFile, Iteration,  # noqa: E402
                        KnowledgeState, NegativeControl, OpenQuestion, Provenance)
from otb.tables import days_since, write_result  # noqa: E402

# --- constants (docs/METHODS.md) ----------------------------------------------------
THRESHOLDS = (1.6, 1.8, 2.0)          # FLAIR / reference; 1.8 is the main one
ROI_SIZES = (30, 40, 50)              # mm around the cavity; 40 is the main one
SETTLE_OPTIONS = (90, 180, 240)       # days after surgery before scans are trended
N_PERM = 10000                        # shuffles for the shuffle test
SEED = 0
MAIN = mm.FLAIR_RATIO_THRESHOLD
DAYS_PER_MONTH = 30.44

NIFTI = ROOT / "data/private/imaging/nifti"
RESULTS = ROOT / "results"
RUNS = ROOT / "runs"

# Public treatment timeline from docs/CASE.md. Month precision only, so each marker sits
# mid-month and is drawn as approximate.
TREATMENTS = [
    ("ivosidenib", "2024-04-15"),
    ("Optune", "2024-06-15"),
    ("vaccine", "2025-04-15"),
    ("temozolomide ends", "2025-05-15"),
    ("pembrolizumab", "2026-04-15"),
    ("AutEM", "2026-10-15"),
]

DISCLAIMER = "Research prototype. Not medical advice."
CREDIT = "Data: Dan S. / openastrocytoma.com"


def folder_digest(paths: list[Path]) -> str:
    """One sha256 over the sorted per-file sha256s, so the inputs are pinned without
    listing every file name (the names carry scan dates)."""
    h = hashlib.sha256()
    for p in sorted(paths):
        fh = hashlib.sha256()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                fh.update(chunk)
        h.update(fh.hexdigest().encode())
    return h.hexdigest()


def measure_all(sessions: pd.DataFrame, regs: dict[int, dict[str, np.ndarray]]) -> pd.DataFrame:
    """Every number per scan. The main region size gets all cut-offs; the other sizes get
    the main cut-off only. The reference tissue doesn't depend on region size."""
    reg = regs[mm.ROI_DISTANCE_MM]
    rows = []
    for s in sessions.itertuples():
        if not s.complete:
            continue
        flair = mri.load_volume(s.flair)
        adc = mri.load_volume(s.adc)
        out = mm.measure_scan(flair, adc, reg, MAIN)
        fn = flair / mm.reference_median(flair, reg["reference"], adc)
        for t in THRESHOLDS:
            out[f"flair_ml_t{t:.1f}"] = mm.bright_volume_ml(fn, reg["roi"], t)
            out[f"mirror_ml_t{t:.1f}"] = mm.bright_volume_ml(fn, reg["roi_mirror"], t)
        # untouched normalized FLAIR inside each region, for the drift check
        out["fn_med_roi"] = float(np.median(fn[reg["roi"]]))
        out["fn_med_mirror"] = float(np.median(fn[reg["roi_mirror"]]))
        out["_roi_vals"] = np.sort(fn[reg["roi"]])
        out["_mir_vals"] = np.sort(fn[reg["roi_mirror"]])
        for size, other in regs.items():
            if size == mm.ROI_DISTANCE_MM:
                continue
            out[f"flair_ml_roi{size}"] = mm.bright_volume_ml(fn, other["roi"], MAIN)
            out[f"mirror_ml_roi{size}"] = mm.bright_volume_ml(fn, other["roi_mirror"], MAIN)
        out.update(date=s.date, flags=s.flags, n_flags=s.n_flags, pre_resection=s.pre_resection)
        rows.append(out)
        print(f"  measured scan {len(rows):2d}")
    return pd.DataFrame(rows)


def drift_corrected(raw: pd.DataFrame) -> pd.DataFrame:
    """Bright volume with each scan's cut-off scaled by how bright its healthy-side mirror
    region is relative to the typical post-op scan.

    If the scans slowly read brighter in ordinary tissue (a protocol or processing drift),
    the plain cut-off counts more voxels over time on both sides. Scaling the cut-off by
    the mirror region's median cancels that, at the price of using the mirror region as
    the reference instead of the deep white matter. See METHODS.md 'Drift check'.
    """
    df = raw.copy()
    post = ~df["pre_resection"]
    typical = float(np.median(df.loc[post, "fn_med_mirror"]))
    cut = MAIN * df["fn_med_mirror"] / typical
    count_above = lambda vals, c: len(vals) - np.searchsorted(vals, c, side="right")  # noqa: E731
    df["cutoff_drift_corrected"] = cut
    df["flair_ml_driftcorr"] = [count_above(v, c) * mm.VOXEL_ML for v, c in zip(df["_roi_vals"], cut)]
    df["mirror_ml_driftcorr"] = [count_above(v, c) * mm.VOXEL_ML for v, c in zip(df["_mir_vals"], cut)]
    return df.drop(columns=["_roi_vals", "_mir_vals"])


def build_table(raw: pd.DataFrame, viewer: pd.DataFrame) -> pd.DataFrame:
    df = raw.merge(viewer.rename(columns={"flair_signal_ml_strict_99_5th": "viewer_strict_ml",
                                          "flair_signal_ml_broad_96th": "viewer_broad_ml"}),
                   on="date", how="left")
    df["days_since_surgery"] = days_since(df["date"], mri.RESECTION_DATE).astype(int)
    df["months_since_surgery"] = (df["days_since_surgery"] / DAYS_PER_MONTH).round(1)
    df["flagged"] = df["flags"].str.split(";").map(
        lambda f: any(x and x != "pre_resection" for x in f))
    df["in_trend"] = (~df["pre_resection"]) & (df["days_since_surgery"] >= mt.SETTLE_DAYS)
    df["in_trend_unflagged"] = df["in_trend"] & ~df["flagged"]
    keep = ["days_since_surgery", "months_since_surgery", "pre_resection", "flagged", "flags",
            "in_trend", "in_trend_unflagged",
            "flair_ml_t1.6", "flair_ml_t1.8", "flair_ml_t2.0",
            "mirror_ml_t1.6", "mirror_ml_t1.8", "mirror_ml_t2.0",
            "radc_roi", "radc_bright", "radc_mirror", "viewer_strict_ml", "viewer_broad_ml"]
    keep += sorted(c for c in df.columns if "_roi" in c and c.startswith(("flair_ml", "mirror_ml")))
    keep += ["fn_med_roi", "fn_med_mirror", "cutoff_drift_corrected", "flair_ml_driftcorr",
             "mirror_ml_driftcorr"]
    df = df.sort_values("days_since_surgery")
    return df[keep].round(3).reset_index(drop=True)


def trend_rows(t: pd.DataFrame) -> list[dict]:
    """Slope, interval, smallest real change and verdict for each measure and scan set."""
    out = []
    for set_name, mask in [("settled, unflagged", t["in_trend_unflagged"]),
                           ("settled, all", t["in_trend"])]:
        sub = t[mask]
        years = (sub["days_since_surgery"].max() - sub["days_since_surgery"].min()) / 365.25
        for col, unit in [("flair_ml_t1.8", "mL"), ("mirror_ml_t1.8", "mL"),
                          ("flair_ml_t1.6", "mL"), ("flair_ml_t2.0", "mL"),
                          ("radc_roi", "ratio"), ("radc_mirror", "ratio"),
                          ("viewer_strict_ml", "mL"), ("viewer_broad_ml", "mL"),
                          ("fn_med_roi", "ratio"), ("fn_med_mirror", "ratio"),
                          ("flair_ml_driftcorr", "mL"), ("mirror_ml_driftcorr", "mL")]:
            tr = mt.theil_sen(sub["days_since_surgery"].to_numpy(), sub[col].to_numpy())
            mdc = mt.smallest_real_change(sub[col].to_numpy())
            out.append({"scan_set": set_name, "measure": col, "unit": unit, "n_scans": tr["n"],
                        "years": round(years, 2),
                        "median": round(float(np.nanmedian(sub[col])), 3),
                        "slope_per_year": round(tr["slope_per_year"], 3),
                        "slope_lo": round(tr["lo"], 3), "slope_hi": round(tr["hi"], 3),
                        "smallest_real_change": round(mdc, 3),
                        "change_vs_noise": round(mt.change_vs_noise(tr, mdc, years), 2),
                        "verdict": mt.verdict(tr)})
    return out


def sensitivity(t: pd.DataFrame) -> tuple[pd.DataFrame, dict, dict]:
    """The main trend redone under every reasonable alternative choice, plus the shuffle
    test and leave-one-out. Returns (table, shuffle results, leave-one-out result)."""
    post = t[~t["pre_resection"] & ~t["flagged"]]
    main_set = post[post["days_since_surgery"] >= mt.SETTLE_DAYS]
    rows = []

    def add(group, setting, sub, col, main=False):
        tr = mt.theil_sen(sub["days_since_surgery"].to_numpy(), sub[col].to_numpy())
        rows.append({"group": group, "setting": setting, "n_scans": tr["n"],
                     "slope_per_year": round(tr["slope_per_year"], 3), "lo": round(tr["lo"], 3),
                     "hi": round(tr["hi"], 3), "verdict": mt.verdict(tr), "main": main})

    for c in THRESHOLDS:
        add("cut-off", f"{c:.1f}", main_set, f"flair_ml_t{c:.1f}", c == MAIN)
    for size in ROI_SIZES:
        col = "flair_ml_t1.8" if size == mm.ROI_DISTANCE_MM else f"flair_ml_roi{size}"
        add("region size", f"{size} mm", main_set, col, size == mm.ROI_DISTANCE_MM)
    for d in SETTLE_OPTIONS:
        add("settling period", f"{d} days", post[post["days_since_surgery"] >= d], "flair_ml_t1.8",
            d == mt.SETTLE_DAYS)
    add("scan set", "unflagged", main_set, "flair_ml_t1.8", True)
    add("scan set", "with flagged scans", t[t["in_trend"]], "flair_ml_t1.8")
    add("drift check", "cut-off scaled to healthy side", main_set, "flair_ml_driftcorr")
    add("healthy side", "mirror, plain cut-off", main_set, "mirror_ml_t1.8")
    add("healthy side", "mirror, scaled cut-off", main_set, "mirror_ml_driftcorr")

    days = main_set["days_since_surgery"].to_numpy()
    loo = mt.leave_one_out(days, main_set["flair_ml_t1.8"].to_numpy())
    rows.append({"group": "drop one scan", "setting": f"each of {len(days)} in turn",
                 "n_scans": len(days) - 1, "slope_per_year": round(float(np.median(loo["slopes"])), 3),
                 "lo": round(loo["min"], 3), "hi": round(loo["max"], 3),
                 "verdict": "rising" if loo["min"] > 0 else ("falling" if loo["max"] < 0 else "mixed"),
                 "main": False})
    shuffles = {name: mt.shuffle_test(days, main_set[col].to_numpy(), N_PERM, SEED)
                for name, col in (("near cavity", "flair_ml_t1.8"), ("healthy side", "mirror_ml_t1.8"),
                                  ("near cavity, drift-corrected", "flair_ml_driftcorr"))}
    return pd.DataFrame(rows), shuffles, loo


# --- figure ---------------------------------------------------------------------------
PAPER, INK, INK_SOFT, RULE = "#EFE6D2", "#2B231C", "#5E5044", "#B8A684"
OXBLOOD, INDIGO, OCHRE = "#9B3A2E", "#2F4868", "#B5852A"
SERIF = ["IM Fell English", "Iowan Old Style", "Palatino", "Georgia", "DejaVu Serif"]


def figure(t: pd.DataFrame, summary: pd.DataFrame, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "serif", "font.serif": SERIF, "font.size": 10.5,
                         "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK,
                         "ytick.color": INK, "svg.hashsalt": "otb", "axes.linewidth": 0.9})
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7.6), sharex=True,
                                 gridspec_kw={"height_ratios": [1.25, 1], "hspace": 0.12})
    fig.patch.set_facecolor(PAPER)
    x = t["months_since_surgery"].to_numpy()
    flag = t["flagged"].to_numpy()
    pre = t["pre_resection"].to_numpy()
    post = ~pre

    for ax in (a1, a2):
        ax.set_facecolor(PAPER)
        ax.grid(True, color=RULE, lw=0.5, alpha=0.6)
        ax.spines[["top", "right"]].set_visible(False)
        for name, d in TREATMENTS:
            m = (pd.Timestamp(d) - pd.Timestamp(mri.RESECTION_DATE)).days / DAYS_PER_MONTH
            ax.axvline(m, color=INK_SOFT, lw=0.7, ls=(0, (2, 3)), zorder=0)
        ax.axvline(0, color=INK, lw=1.0, zorder=0)
        ax.axvspan(-2, mt.SETTLE_DAYS / DAYS_PER_MONTH, color="#E3D5B8", lw=0, zorder=-1)

    ymax = float(np.nanmax(t["flair_ml_t1.6"])) * 1.18
    for name, d in TREATMENTS:
        m = (pd.Timestamp(d) - pd.Timestamp(mri.RESECTION_DATE)).days / DAYS_PER_MONTH
        a1.text(m + 0.25, ymax * 0.985, name, rotation=90, va="top", ha="left",
                fontsize=8.5, style="italic", color=INK_SOFT)
    a1.text(0.25, ymax * 0.985, "surgery", rotation=90, va="top", ha="left",
            fontsize=8.5, style="italic", color=INK)
    # top: bright FLAIR volume near the cavity, band = cut-off 2.0 to 1.6
    lo, mid, hi = t["flair_ml_t2.0"], t["flair_ml_t1.8"], t["flair_ml_t1.6"]
    a1.vlines(x, lo, hi, color=OXBLOOD, lw=2.2, alpha=0.45)
    a1.plot(x[post], mid[post], color=OXBLOOD, lw=1.0, alpha=0.7)
    a1.scatter(x[post], mid[post], s=34, color=OXBLOOD, zorder=3)
    a1.scatter(x[pre], mid[pre], s=34, facecolor=PAPER, edgecolor=OXBLOOD, lw=1.3, zorder=3)
    a1.scatter(x[flag], mid[flag], s=150, facecolor="none", edgecolor=OCHRE, lw=1.4, zorder=4)
    a1.plot(x, t["mirror_ml_t1.8"], color=INK_SOFT, lw=1.0, ls="--", marker="o", ms=2.5)
    a1.set_ylim(0, ymax)
    a1.set_ylabel("bright FLAIR near the cavity (mL)")

    s = summary[(summary["scan_set"] == "settled, unflagged")].set_index("measure")
    f = s.loc["flair_ml_t1.8"]
    tr = t[t["in_trend_unflagged"]]
    xx = np.array([tr["months_since_surgery"].min(), tr["months_since_surgery"].max()])
    yy = (np.nanmedian(tr["flair_ml_t1.8"]) + f["slope_per_year"] / 12
          * (xx - np.median(tr["months_since_surgery"])))
    a1.plot(xx, yy, color=INK, lw=1.1, ls=(0, (6, 3)))
    a1.set_title(f"trend {f['slope_per_year']:+.1f} mL a year (95%: {f['slope_lo']:+.1f} to "
                 f"{f['slope_hi']:+.1f})  ·  one scan-to-scan change must pass "
                 f"{f['smallest_real_change']:.1f} mL to count",
                 loc="right", fontsize=9, color=INK, pad=4)

    # bottom: relative ADC of the region near the cavity
    a2.axhline(1.0, color=INK, lw=0.8)
    a2.plot(x[post], t["radc_roi"][post], color=INDIGO, lw=1.0, alpha=0.7)
    a2.scatter(x[post], t["radc_roi"][post], s=30, color=INDIGO, zorder=3)
    a2.scatter(x[pre], t["radc_roi"][pre], s=30, facecolor=PAPER, edgecolor=INDIGO, lw=1.3, zorder=3)
    a2.scatter(x[flag], t["radc_roi"][flag], s=140, facecolor="none", edgecolor=OCHRE, lw=1.4, zorder=4)
    a2.plot(x, t["radc_mirror"], color=INK_SOFT, lw=1.0, ls="--", marker="o", ms=2.5)
    r = s.loc["radc_roi"]
    a2.set_title(f"trend {r['slope_per_year']:+.3f} a year (95%: {r['slope_lo']:+.3f} to "
                 f"{r['slope_hi']:+.3f}): {r['verdict']}", loc="right", fontsize=9, color=INK, pad=4)
    vals = np.concatenate([t["radc_roi"].to_numpy(), t["radc_mirror"].to_numpy()])
    a2.set_ylim(float(np.nanmin(vals)) - 0.008, float(np.nanmax(vals)) + 0.02)
    import matplotlib.transforms as mtrans
    a2.text(mt.SETTLE_DAYS / DAYS_PER_MONTH / 2 - 1.0, 0.95, "settling,\nnot trended",
            transform=mtrans.blended_transform_factory(a2.transData, a2.transAxes),
            ha="center", va="top", fontsize=8.5, style="italic", color=INK_SOFT)
    a2.set_ylabel("water movement (ADC)\nrelative to healthy tissue")
    a2.set_xlabel("months since surgery")
    a2.set_xlim(-1.5, float(x.max()) + 1.5)

    from matplotlib.lines import Line2D
    handles = [
        Line2D([], [], color=OXBLOOD, marker="o", lw=1, label="bright FLAIR, cut-off 1.8 (bar: 1.6 to 2.0)"),
        Line2D([], [], color=INDIGO, marker="o", lw=1, label="relative ADC near the cavity"),
        Line2D([], [], color=INK_SOFT, ls="--", marker="o", ms=3, lw=1, label="mirror spot, healthy side"),
        Line2D([], [], color=OCHRE, marker="o", mfc="none", ls="none", ms=10, label="lower-quality scan"),
        Line2D([], [], color=OXBLOOD, marker="o", mfc=PAPER, ls="none", label="before surgery"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8.8,
               bbox_to_anchor=(0.5, 0.035))
    fig.suptitle("Fig. 1. The region around the surgical cavity, scan by scan",
                 x=0.07, ha="left", fontsize=14, fontweight="bold", color=INK, y=0.975)
    fig.text(0.07, 0.925, "Each scan measured the same way against its own healthy tissue. "
             "Dotted lines mark treatment starts (month only).",
             fontsize=9.5, style="italic", color=INK_SOFT)
    fig.text(0.5, 0.008, f"{DISCLAIMER} · {CREDIT}", ha="center", fontsize=8.5, color=INK_SOFT)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.9, bottom=0.17)
    fig.savefig(path, dpi=160, facecolor=PAPER, metadata={"Software": None})
    plt.close(fig)


def figure_sensitivity(sens: pd.DataFrame, shuffles: dict, path: Path) -> None:
    """Fig. 2: the trend under every alternative choice, and the shuffle test."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "serif", "font.serif": SERIF, "font.size": 10.5,
                         "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK,
                         "ytick.color": INK, "axes.linewidth": 0.9, "hatch.color": INK_SOFT,
                         "hatch.linewidth": 0.6})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 6.4),
                                 gridspec_kw={"width_ratios": [1.45, 1], "wspace": 0.42})
    fig.patch.set_facecolor(PAPER)
    for ax in (a1, a2):
        ax.set_facecolor(PAPER)
        ax.spines[["top", "right"]].set_visible(False)

    # left: every alternative, one row each, grouped
    y, ticks, labels, group_y = 0, [], [], []
    for group, g in sens.groupby("group", sort=False):
        group_y.append((y, group))
        y += 1
        for r in g.itertuples():
            col = INK_SOFT if group == "healthy side" else OXBLOOD
            style = "--" if group == "drop one scan" else "-"
            a1.plot([r.lo, r.hi], [y, y], color=col, lw=2.2 if r.main else 1.4, ls=style,
                    solid_capstyle="butt")
            a1.scatter([r.slope_per_year], [y], s=46 if r.main else 30, color=col, zorder=3,
                       edgecolor=INK if r.main else col, lw=1.0)
            ticks.append(y)
            labels.append(f"{r.setting}  (n={r.n_scans})")
            y += 1
        y += 0.4
    for gy, name in group_y:
        a1.text(-0.02, gy, name, transform=a1.get_yaxis_transform(), ha="right", va="center",
                fontsize=10, style="italic", fontweight="bold", color=INK)
    a1.set_yticks(ticks, labels, fontsize=9.2)
    a1.set_ylim(y - 0.4, -0.8)
    a1.axvline(0, color=INK, lw=0.9)
    a1.grid(True, axis="x", color=RULE, lw=0.5, alpha=0.7)
    a1.set_xlabel("trend in bright FLAIR (mL per year), with 95% interval")
    a1.set_title("Same trend, other reasonable choices", loc="left", fontsize=11.5,
                 fontweight="bold", color=INK)
    a1.text(0.0, -0.2, "Thick line: the main analysis. Dashed: the range when each scan is "
            "dropped once (not an interval).", transform=a1.transAxes, fontsize=8.6,
            style="italic", color=INK_SOFT)

    # right: the shuffle test, near the cavity and on the healthy side
    sh = shuffles["near cavity"]
    a2.hist(sh["null"], bins=50, color=PAPER, edgecolor=INK_SOFT, hatch="////", lw=0.5)
    top = a2.get_ylim()[1]
    a2.set_ylim(0, top * 1.55)
    a2.axvline(sh["observed"], color=OXBLOOD, lw=2.2)
    a2.text(sh["observed"] - 0.08, top * 1.12, f"real order\n{sh['observed']:+.1f} mL/yr",
            color=OXBLOOD, fontsize=9.5, va="top", ha="right")
    a2.set_xlabel("trend after shuffling the scan order (mL per year)")
    a2.set_ylabel("shuffles")
    a2.set_title("Shuffle test", loc="left", fontsize=11.5, fontweight="bold", color=INK)
    hs = shuffles["healthy side"]
    dch = shuffles["near cavity, drift-corrected"]
    a2.text(0.02, 0.98, f"{sh['n_perm']:,} shuffles. As steep by chance:\n"
            f"near the cavity  p = {sh['p']:.3f}\ndrift-corrected  p = {dch['p']:.3f}\n"
            f"healthy side  p = {hs['p']:.3f}", transform=a2.transAxes, va="top", fontsize=9.1,
            color=INK, bbox=dict(boxstyle="square,pad=0.45", fc=PAPER, ec=INK, lw=0.8))

    fig.suptitle("Fig. 2. Does the slow rise survive other choices?", x=0.03, ha="left",
                 fontsize=14, fontweight="bold", color=INK, y=0.975)
    fig.text(0.03, 0.915, "Settled scans only. Each row reruns the trend with one choice changed.",
             fontsize=9.5, style="italic", color=INK_SOFT)
    fig.text(0.5, 0.012, f"{DISCLAIMER} · {CREDIT}", ha="center", fontsize=8.5, color=INK_SOFT)
    fig.subplots_adjust(left=0.27, right=0.975, top=0.84, bottom=0.2)
    fig.savefig(path, dpi=160, facecolor=PAPER, metadata={"Software": None})
    plt.close(fig)


# --- main -------------------------------------------------------------------------------
def main() -> None:
    ks = KnowledgeState(
        run_id="02_mri_trend", analysis="02_mri_trend",
        question=("Across 20 aligned MRI scans from different machines, does the bright FLAIR "
                  "volume or the relative ADC near the surgical cavity change by more than "
                  "the measurement itself can resolve?"))

    index = mri.index_scans(NIFTI / "scans")
    sessions = mri.scan_sessions(index)
    files = [Path(p) for p in index["path"]]
    masks_dir = NIFTI / "masks"
    ks.inputs = [
        InputFile(name=f"scans/*.nii.gz ({len(files)} files, combined digest)",
                  drive_folder="2 Imaging/nifti", sha256=folder_digest(files)),
        InputFile(name="masks/brainmask.nii.gz + intracranial_envelope.nii.gz (combined digest)",
                  drive_folder="2 Imaging/nifti",
                  sha256=folder_digest([masks_dir / f"{n}.nii.gz" for n in mri.MASK_NAMES])),
    ]
    ks.iterations.append(Iteration(
        n=1, name="load",
        summary=f"Indexed {len(files)} NIfTI files on one 1 mm grid: "
                f"{int(sessions['complete'].sum())} dates with FLAIR, T1 post-contrast and ADC.",
        provenance=[Provenance(step="otb.mri.scan_sessions", detail="data/private (not committed)")]))

    masks = mri.load_masks(masks_dir)
    regs = {size: mm.regions(masks["brainmask"], masks["intracranial_envelope"], size)
            for size in ROI_SIZES}
    reg = regs[mm.ROI_DISTANCE_MM]
    cav_ml = float(reg["cavity"].sum() * mm.VOXEL_ML)
    ks.iterations.append(Iteration(
        n=2, name="regions",
        summary=f"Cavity {cav_ml:.1f} mL on the {'right' if bool(reg['cavity_on_right']) else 'left'} "
                f"side; region within {mm.ROI_DISTANCE_MM} mm of it, its mirror image on the "
                f"healthy side, and deep healthy-side reference tissue.",
        provenance=[Provenance(step="otb.mri_measure.regions",
                               detail=f"roi_mm={mm.ROI_DISTANCE_MM}, reference_depth_mm="
                                      f"{mm.REFERENCE_DEPTH_MM}")]))

    print("measuring scans")
    raw = drift_corrected(measure_all(sessions, regs))
    viewer = mri.read_table(NIFTI / "viewer_volumes.csv", mri.VIEWER_COLUMNS)
    table = build_table(raw, viewer)
    summary = pd.DataFrame(trend_rows(table))

    # agreement with the data lab's own viewer volumes (rank correlation, post-op scans)
    merged = raw[["date", "flair_ml_t1.8", "pre_resection"]].merge(viewer, on="date")
    merged = merged[~merged["pre_resection"]]
    rho_strict = stats.spearmanr(merged["flair_ml_t1.8"], merged["flair_signal_ml_strict_99_5th"])
    rho_broad = stats.spearmanr(merged["flair_ml_t1.8"], merged["flair_signal_ml_broad_96th"])
    viewer_cavity = float(np.median(merged["cavity_ml"]))

    write_result(table, "mri_trend_scans.csv")
    write_result(summary, "mri_trend_summary.csv")
    figure(table, summary, RESULTS / "mri_trend.png")
    sens, shuffles, loo = sensitivity(table)
    write_result(sens, "mri_trend_sensitivity.csv")
    figure_sensitivity(sens, shuffles, RESULTS / "mri_trend_sensitivity.png")
    ks.iterations.append(Iteration(
        n=3, name="measure and trend",
        summary=f"Measured {len(table)} scans at cut-offs {THRESHOLDS}; Theil-Sen trend over "
                f"scans at least {mt.SETTLE_DAYS} days after surgery.",
        provenance=[Provenance(step="otb.mri_measure.measure_scan"),
                    Provenance(step="otb.mri_trend.theil_sen + smallest_real_change"),
                    Provenance(step="write", detail="results/mri_trend_scans.csv, "
                               "results/mri_trend_summary.csv, results/mri_trend.png")]))

    # --- claims -----------------------------------------------------------------------
    s = summary[summary["scan_set"] == "settled, unflagged"].set_index("measure")
    sa = summary[summary["scan_set"] == "settled, all"].set_index("measure")
    f, r, fm = s.loc["flair_ml_t1.8"], s.loc["radc_roi"], s.loc["mirror_ml_t1.8"]
    common_caveats = [
        "1.5 T and 3 T scans are not directly comparable; each scan is normalized to its own "
        "healthy tissue, which removes overall gain but not every contrast difference.",
        "Bright FLAIR near a treated cavity can be swelling, scarring, radiation change or "
        "tumor. This measures the volume, not the cause.",
        "Treatment dates are month-level, so markers are approximate.",
    ]
    v = s.loc["viewer_strict_ml"]
    ratio = fm["slope_per_year"] / f["slope_per_year"] if f["slope_per_year"] else float("nan")
    ks.claims += [
        Claim(id="c1", statement=f"The surgical cavity measures {cav_ml:.1f} mL from the shared "
              f"masks; the data lab's viewer gives a median of {viewer_cavity:.1f} mL.",
              value={"cavity_ml": round(cav_ml, 1), "viewer_cavity_ml_median": round(viewer_cavity, 1)},
              method="Asymmetry cavity, METHODS.md 'Measurement' step 1."),
        Claim(id="c2", statement=f"Over {f['n_scans']} settled, unflagged scans ({f['years']} years) "
              f"the bright FLAIR volume near the cavity is {f['verdict']}: "
              f"{f['slope_per_year']:+.2f} mL per year (95% interval {f['slope_lo']:+.2f} to "
              f"{f['slope_hi']:+.2f}), around a median of {f['median']:.1f} mL.",
              value=f.to_dict(), method="Theil-Sen, METHODS.md 'Trend and the smallest real change'.",
              caveats=common_caveats),
        Claim(id="c3", statement=f"A single scan-to-scan change has to exceed "
              f"{f['smallest_real_change']:.1f} mL to stand out from measurement noise. The whole "
              f"drift over the window is {f['change_vs_noise']:.1f} times that, so one comparison of two "
              f"scans can't reliably show it; it shows across the series.",
              value={"mdc95_ml": f["smallest_real_change"], "change_vs_noise": f["change_vs_noise"]},
              method="1.96 x 1.4826 x MAD of successive differences.",
              caveats=["Real change between scans is included in the differences, so this is "
                       "an upper bound on noise."]),
        Claim(id="c4", statement=f"Relative ADC near the cavity: median {r['median']:.3f}, "
              f"{r['verdict']} ({r['slope_per_year']:+.3f} per year, 95% {r['slope_lo']:+.3f} to "
              f"{r['slope_hi']:+.3f}).",
              value=r.to_dict(), method="Median ADC over region / healthy reference median.",
              caveats=common_caveats),
        Claim(id="c5", statement=f"The FLAIR result holds with the lower-quality scans added "
              f"({sa.loc['flair_ml_t1.8', 'verdict']}, {sa.loc['flair_ml_t1.8', 'slope_per_year']:+.2f} "
              f"mL/yr) and at cut-off 2.0 ({s.loc['flair_ml_t2.0', 'verdict']}, "
              f"{s.loc['flair_ml_t2.0', 'slope_per_year']:+.2f} mL/yr). At the looser cut-off 1.6 the "
              f"interval is wider and includes zero ({s.loc['flair_ml_t1.6', 'verdict']}).",
              value={"all_scans": sa.loc["flair_ml_t1.8"].to_dict(),
                     "t1.6": s.loc["flair_ml_t1.6"].to_dict(),
                     "t2.0": s.loc["flair_ml_t2.0"].to_dict()},
              method="Same trend method, different scan set or cut-off."),
        Claim(id="c6", statement=f"The data lab's own whole-brain strict FLAIR volume, over the same "
              f"scans, is {v['verdict']} ({v['slope_per_year']:+.2f} mL/yr, 95% "
              f"{v['slope_lo']:+.2f} to {v['slope_hi']:+.2f}). Per scan, the two rank the scans "
              f"loosely alike across all post-op scans (Spearman {rho_strict.statistic:.2f}, "
              f"n={len(merged)}), mostly because both fall after surgery.",
              value={"viewer_strict_trend": v.to_dict(),
                     "rho_strict": round(float(rho_strict.statistic), 3),
                     "p_strict": round(float(rho_strict.pvalue), 4),
                     "rho_broad": round(float(rho_broad.statistic), 3), "n": len(merged)},
              method="Same Theil-Sen trend on viewer_volumes.csv; Spearman per scan.",
              caveats=["The viewer measures the whole brain with percentile cut-offs; we "
                       "measure 40 mm around the cavity against healthy tissue, so the "
                       "numbers differ by design."]),
    ]

    post = table[~table["pre_resection"]]
    mirror_max = float(post["mirror_ml_t1.8"].max())
    ks.negative_controls += [
        NegativeControl(
            name="mirror region: volume",
            expectation="Near 0 mL of bright FLAIR on every post-op scan (at most 1 mL).",
            observed=f"Max {mirror_max:.2f} mL, median {post['mirror_ml_t1.8'].median():.2f} mL.",
            passed=bool(mirror_max <= 1.0)),
        NegativeControl(
            name="mirror region: trend",
            expectation="No trend on the healthy side.",
            observed=f"{fm['verdict']}: {fm['slope_per_year']:+.2f} mL/yr (95% {fm['slope_lo']:+.2f} "
                     f"to {fm['slope_hi']:+.2f}), about {ratio:.0%} of the slope near the cavity. "
                     f"The mirror region's overall brightness is flat (claim c8), so this is not "
                     f"the whole scan getting brighter; it sits in the brightest voxels.",
            passed=bool(fm["verdict"] == "no trend found")),
        NegativeControl(
            name="relative ADC on the healthy side",
            expectation="Close to 1.0 with no trend, since it is healthy tissue against healthy tissue.",
            observed=f"Median {s.loc['radc_mirror', 'median']:.3f}, {s.loc['radc_mirror', 'verdict']}.",
            passed=bool(abs(s.loc["radc_mirror", "median"] - 1) < 0.05
                        and s.loc["radc_mirror", "verdict"] == "no trend found")),
    ]

    sh, hs = shuffles["near cavity"], shuffles["healthy side"]
    rising_rows = sens[~sens["group"].isin(["healthy side", "drop one scan"]) & ~sens["main"]]
    n_rise = int((rising_rows["verdict"] == "rising").sum())
    alt = rising_rows[rising_rows["verdict"] != "rising"]
    ks.iterations.append(Iteration(
        n=4, name="sensitivity and shuffle",
        summary=f"Reran the trend at cut-offs {THRESHOLDS}, region sizes {ROI_SIZES} mm, settling "
                f"periods {SETTLE_OPTIONS} days, with and without flagged scans, dropping each scan "
                f"once, and against {N_PERM} shuffles of the scan order (seed {SEED}).",
        provenance=[Provenance(step="otb.mri_trend.shuffle_test + leave_one_out"),
                    Provenance(step="write", detail="results/mri_trend_sensitivity.csv, "
                               "results/mri_trend_sensitivity.png")]))
    ks.claims.append(Claim(
        id="c7", statement=f"The rise holds ('rising') in {n_rise} of {len(rising_rows)} alternative "
              f"choices, each changing one thing from the main analysis; the exceptions are " + (", ".join(f"{a.group} {a.setting} ({a.verdict})"
              for a in alt.itertuples()) or "none") + f". Dropping any one scan leaves the slope "
              f"between {loo['min']:+.2f} and {loo['max']:+.2f} mL/yr. Shuffling the scan order "
              f"gives a trend as steep as the real one in {sh['p']:.1%} of {N_PERM:,} shuffles "
              f"(p = {sh['p']:.3f}).",
        value={"sensitivity": sens.to_dict(orient="records"),
               "shuffle_p": round(sh["p"], 4), "shuffle_null_95": [round(sh["null_q025"], 3),
                                                                   round(sh["null_q975"], 3)],
               "healthy_side_shuffle_p": round(hs["p"], 4),
               "leave_one_out": [round(loo["min"], 3), round(loo["max"], 3)]},
        method="Theil-Sen per setting; permutation of values over fixed scan days; METHODS.md "
               "'Sensitivity' and 'Shuffle test'.",
        caveats=["The shuffle test assumes scans are exchangeable when nothing changes. Scans "
                 "close in time may be more alike, which would make p a little too small."]))
    dm, dc = s.loc["fn_med_mirror"], s.loc["flair_ml_driftcorr"]
    dch = shuffles["near cavity, drift-corrected"]
    ks.claims.append(Claim(
        id="c8", statement=f"The scans have not drifted brighter overall: the median normalized "
              f"FLAIR of the healthy-side mirror region shows {dm['verdict']} "
              f"({dm['slope_per_year']:+.3f} per year, 95% {dm['slope_lo']:+.3f} to "
              f"{dm['slope_hi']:+.3f}). With each scan's cut-off scaled by that median, the rise "
              f"near the cavity is {dc['slope_per_year']:+.2f} mL/yr (95% {dc['slope_lo']:+.2f} to "
              f"{dc['slope_hi']:+.2f}, shuffle p = {dch['p']:.3f}). The healthy side's small rise "
              f"is in its brightest voxels, not in its overall level.",
        value={"mirror_median_trend": dm.to_dict(), "drift_corrected_trend": dc.to_dict(),
               "drift_corrected_shuffle_p": round(dch["p"], 4)},
        method="Cut-off x (mirror median / typical post-op mirror median); METHODS.md 'Drift check'.",
        caveats=["A change confined to the brightest voxels (sharper images, small bright spots on "
                 "the healthy side) would not show in the median and is not corrected."]))
    ks.negative_controls.append(NegativeControl(
        name="shuffled scan order",
        expectation="Shuffled series have no time order, so their trends should centre on zero; "
                    "a real rise should sit outside most of them.",
        observed=f"Shuffled trends: middle 95% from {sh['null_q025']:+.2f} to {sh['null_q975']:+.2f} "
                 f"mL/yr, centred on zero. Real order {sh['observed']:+.2f} mL/yr, p = {sh['p']:.3f}. "
                 f"Healthy side p = {hs['p']:.3f}.",
        passed=bool(abs(float(np.median(sh["null"]))) < 0.25 * abs(sh["observed"]))))
    stable = f["verdict"] == "no trend found" and r["verdict"] == "no trend found"
    ks.hypotheses.append(Hypothesis(
        id="h1", statement="The region around the cavity has been stable since the post-treatment "
                           "changes settled.",
        status="supported" if stable else "inconclusive",
        based_on_claims=["c2", "c3", "c4", "c5", "c6", "c7"],
        test_that_would_decide="A radiologist's read of whether a slow rise of a couple of mL a "
                               "year in bright FLAIR, with flat ADC, fits expected treatment "
                               "change; and the next scans on the same 3 T protocol."))

    ks.open_questions += [
        OpenQuestion(question="Would the radiology team read our 'settling' cut-off of six "
                              "months after surgery as reasonable for this case?",
                     why_it_matters="Scans before it carry surgery and radiation changes and are "
                                    "left out of the trend.",
                     data_needed="The radiation end date and the radiologist's view."),
        OpenQuestion(question="Can the 2026 PET-MR and 1.5 T scans be repeated or matched on the "
                              "usual 3 T protocol?",
                     why_it_matters="Lower-quality scans are where the method is least sure.",
                     data_needed="Protocol details or a repeat scan on the standard machine."),
        OpenQuestion(question="How are the viewer's broad (96th) and strict (99.5th) cut-offs "
                              "defined: percentiles of the whole brain on each scan, or fixed "
                              "from one reference scan?",
                     why_it_matters="The viewer's volume drifts down while ours, near the cavity, "
                                    "drifts up. A per-scan percentile cut-off partly cancels real "
                                    "change, which could explain the gap.",
                     data_needed="The viewer's thresholding code or a one-line description."),
        OpenQuestion(question="Does the data lab have a tumor-specific segmentation we could "
                              "check the 40 mm region against?",
                     why_it_matters="We measure everything bright near the cavity, which mixes "
                                    "scarring, swelling and any tumor.",
                     data_needed="A segmentation or a radiologist's outline on one scan."),
    ]
    ks.open_questions.insert(0, OpenQuestion(
        question=f"Is a slow rise in bright FLAIR near the cavity of about "
                 f"{f['slope_per_year']:.1f} mL a year, with no change in ADC, what you would "
                 f"expect after this treatment course?",
        why_it_matters="It is too small to see from one scan to the next, and no report has "
                       "found progression, but it shows up across the series.",
        data_needed="A radiologist's view, and whether the 3 T protocol changed over 2024 to 2026."))
    ks.consensus_answer = (
        f"Bright FLAIR within 40 mm of the cavity is {f['verdict']} slowly "
        f"({f['slope_per_year']:+.1f} mL/yr, 95% {f['slope_lo']:+.1f} to {f['slope_hi']:+.1f}), "
        f"a drift smaller than one scan-to-scan difference can resolve "
        f"({f['smallest_real_change']:.1f} mL). Relative ADC: {r['verdict']}. The healthy "
        f"side reads {mirror_max:.2f} mL at most but drifts up too, at about {ratio:.0%} of the rate. "
        f"The rise holds in {n_rise} of {len(rising_rows)} alternative choices and against "
        f"{N_PERM:,} shuffles of the scan order (p = {sh['p']:.3f}). "
        "This is a measurement for the care team to weigh, not a diagnosis.")

    out = ks.save(RUNS / "02_mri_trend.ks.json")
    print(summary.to_string(index=False))
    print(sens.to_string(index=False))
    print({k: (round(v["observed"], 3), round(v["p"], 4)) for k, v in shuffles.items()})
    print(f"rho strict {rho_strict.statistic:.2f}  broad {rho_broad.statistic:.2f}  n={len(merged)}")
    print(f"cavity {cav_ml:.1f} mL (viewer median {viewer_cavity:.1f})  mirror max {mirror_max:.2f}")
    print(f"wrote {out}")
    print(f"{DISCLAIMER} {CREDIT}")


if __name__ == "__main__":
    main()
