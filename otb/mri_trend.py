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


# ---- next scans: two paths and how long until they can be told apart --------------------------
# docs/METHODS.md, "Next scans". Assumes Gaussian per-scan noise of known size, the trend's
# starting level known, and scans at a steady interval. All three are simplifications, so the
# answer is an estimate of when, not a promise.

def noise_sd_from_mdc(mdc: float) -> float:
    """Per-scan noise SD implied by the smallest real change: MDC95 = 1.96 * sqrt(2) * SD."""
    return float(mdc / (Z95 * np.sqrt(2.0)))


def trend_line(days: np.ndarray, values: np.ndarray) -> dict[str, float]:
    """Theil-Sen slope (per year) and intercept, so the line can be read at any day."""
    x = np.asarray(days, dtype=float) / 365.25
    y = np.asarray(values, dtype=float)
    ok = ~np.isnan(y)
    res = stats.theilslopes(y[ok], x[ok], alpha=0.95)
    return {"slope_per_year": float(res.slope), "intercept": float(res.intercept)}


def line_at(line: dict[str, float], day: float) -> float:
    return float(line["intercept"] + line["slope_per_year"] * day / 365.25)


def tell_apart(slope_per_year: float, noise_sd: float, every_days: float,
               n_max: int = 24) -> list[dict[str, float]]:
    """For k = 1..n_max future scans: how far apart the two paths are, and how often picking
    the path that fits the k scans better gets the right answer.

    Path A keeps rising at `slope_per_year`; path B stays at today's level. Both start from
    the same level today, so scan i sits `slope * i * every_days` apart on the two paths. With
    Gaussian noise of known SD, choosing the closer path is right with probability
    Phi(D / (2 * SD)), where D is the root-sum-square of those gaps.
    """
    out = []
    gaps_sq = 0.0
    for k in range(1, n_max + 1):
        gap = slope_per_year * k * every_days / 365.25
        gaps_sq += gap * gap
        acc = float(stats.norm.cdf(np.sqrt(gaps_sq) / (2.0 * noise_sd))) if noise_sd > 0 else 1.0
        out.append({"k": k, "days_ahead": k * every_days, "gap_ml": gap, "accuracy": acc})
    return out


def scans_needed(rows: list[dict[str, float]], target: float = 0.9) -> int | None:
    """Fewest future scans at which `tell_apart` reaches `target` accuracy, or None."""
    for r in rows:
        if r["accuracy"] >= target:
            return int(r["k"])
    return None
