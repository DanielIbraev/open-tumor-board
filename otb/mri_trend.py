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


def _pairwise_median_slopes(x: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Theil-Sen slope for each row of Y against the same x (vectorized, no intervals)."""
    i, j = np.triu_indices(len(x), k=1)
    dx = x[j] - x[i]
    keep = dx != 0
    return np.median((Y[:, j] - Y[:, i])[:, keep] / dx[keep], axis=1)


def shuffle_test(days: np.ndarray, values: np.ndarray, n_perm: int = 10000,
                 seed: int = 0) -> dict[str, float]:
    """How often does shuffling the scan order give a trend as steep as the real one?

    Keeps the scan days fixed and permutes the values among them, which breaks any link
    between time and value. Two-sided p = (1 + #|shuffled| >= |observed|) / (n_perm + 1).
    Assumes scans are exchangeable under no trend; neighbouring scans that are more alike
    than distant ones would make this p a little too small.
    """
    x = np.asarray(days, dtype=float) / 365.25
    y = np.asarray(values, dtype=float)
    ok = ~np.isnan(y)
    x, y = x[ok], y[ok]
    obs = float(_pairwise_median_slopes(x, y[None, :])[0])
    rng = np.random.default_rng(seed)
    perms = np.array([rng.permutation(y) for _ in range(n_perm)])
    null = _pairwise_median_slopes(x, perms)
    hits = int(np.sum(np.abs(null) >= abs(obs) - 1e-12))
    return {"observed": obs, "p": (1 + hits) / (n_perm + 1), "n_perm": n_perm,
            "null_q025": float(np.quantile(null, 0.025)), "null_q975": float(np.quantile(null, 0.975)),
            "null": null}


def leave_one_out(days: np.ndarray, values: np.ndarray) -> dict[str, float]:
    """Theil-Sen slope with each scan dropped in turn: the smallest and largest result,
    and which position (0-based, in the order given) gives each."""
    x = np.asarray(days, dtype=float) / 365.25
    y = np.asarray(values, dtype=float)
    slopes = []
    for k in range(len(y)):
        m = np.ones(len(y), bool)
        m[k] = False
        slopes.append(float(_pairwise_median_slopes(x[m], y[m][None, :])[0]))
    s = np.array(slopes)
    return {"min": float(s.min()), "max": float(s.max()),
            "argmin": int(s.argmin()), "argmax": int(s.argmax()), "slopes": s}
