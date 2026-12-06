"""Trend statistics for analysis 02_mri_trend. Pure functions, no file access.

Reasoning for each choice is in docs/METHODS.md, "Trend and the smallest real change".
"""
from __future__ import annotations

import numpy as np
from scipy import stats

SETTLE_DAYS = 180     # scans earlier than this after surgery are reported, not trended
MAD_TO_SD = 1.4826    # MAD of normal data times this estimates the standard deviation
Z95 = 1.96


def smallest_real_change(values: np.ndarray) -> float:
    """Smallest scan-to-scan change (MDC95) you can trust, from successive differences.

    Each difference between two scans holds the measurement error of both, so the SD of
    the differences is sqrt(2) times the per-scan error, and a 95% threshold for one
    difference is 1.96 * SD(differences). The SD comes from the median absolute deviation,
    so one real jump doesn't inflate it much. Real change between scans is also in the
    differences, so this is an upper bound on the noise, which makes it conservative.
    """
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    if v.size < 4:
        return float("nan")
    d = np.diff(v)
    mad = np.median(np.abs(d - np.median(d)))
    return float(Z95 * MAD_TO_SD * mad)


def theil_sen(days: np.ndarray, values: np.ndarray) -> dict[str, float]:
    """Median-of-slopes trend per year with its 95% interval (scipy.stats.theilslopes)."""
    x = np.asarray(days, dtype=float) / 365.25
    y = np.asarray(values, dtype=float)
    ok = ~np.isnan(y)
    if ok.sum() < 4:
        return {"slope_per_year": float("nan"), "lo": float("nan"), "hi": float("nan"), "n": int(ok.sum())}
    res = stats.theilslopes(y[ok], x[ok], alpha=0.95)
    return {"slope_per_year": float(res.slope), "lo": float(res.low_slope),
            "hi": float(res.high_slope), "n": int(ok.sum())}


def verdict(trend: dict[str, float]) -> str:
    """'rising' or 'falling' if the 95% interval of the slope excludes zero, else 'no trend found'."""
    lo, hi = trend["lo"], trend["hi"]
    if np.isnan(lo) or np.isnan(hi):
        return "too few scans"
    if lo > 0:
        return "rising"
    if hi < 0:
        return "falling"
    return "no trend found"


def change_vs_noise(trend: dict[str, float], mdc: float, years: float) -> float:
    """Change over the whole window (slope x years) as a multiple of the smallest real change.

    Below 1 means the total drift over the window is smaller than what one scan-to-scan
    difference can resolve: a slow trend that only shows up across many scans.
    """
    if np.isnan(mdc) or mdc == 0:
        return float("nan")
    return float(abs(trend["slope_per_year"]) * years / mdc)
