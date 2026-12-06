"""Tests for otb.mri_trend on made-up series with known answers."""
import numpy as np
import pytest

from otb import mri_trend as mt


def test_mdc_recovers_known_noise():
    rng = np.random.default_rng(0)
    y = 10 + rng.normal(0, 1.0, 4000)              # per-scan error SD = 1
    # one difference has SD sqrt(2), so MDC95 should be about 1.96 * sqrt(2) = 2.77
    assert mt.smallest_real_change(y) == pytest.approx(1.96 * np.sqrt(2), rel=0.05)


def test_mdc_ignores_slow_trend():
    rng = np.random.default_rng(1)
    t = np.arange(400)
    flat = 10 + rng.normal(0, 1.0, 400)
    assert mt.smallest_real_change(flat + 0.01 * t) == pytest.approx(mt.smallest_real_change(flat), rel=0.05)


def test_mdc_needs_four_points():
    assert np.isnan(mt.smallest_real_change(np.array([1.0, 2.0, np.nan])))


def test_theil_sen_slope_per_year():
    days = np.arange(0, 3 * 365, 60)
    y = 5 + 2.0 * days / 365.25                     # +2 mL per year
    r = mt.theil_sen(days, y)
    assert r["slope_per_year"] == pytest.approx(2.0)
    assert r["lo"] <= 2.0 <= r["hi"]


def test_verdicts():
    assert mt.verdict({"slope_per_year": 0.0, "lo": -0.5, "hi": 0.5}) == "no trend found"
    assert mt.verdict({"slope_per_year": 5.0, "lo": 4.0, "hi": 6.0}) == "rising"
    assert mt.verdict({"slope_per_year": -5, "lo": -6, "hi": -4}) == "falling"
    assert mt.verdict({"slope_per_year": np.nan, "lo": np.nan, "hi": np.nan}) == "too few scans"


def test_change_vs_noise():
    tr = {"slope_per_year": -2.0, "lo": -3.0, "hi": -1.0}
    assert mt.change_vs_noise(tr, mdc=4.0, years=1.0) == pytest.approx(0.5)
    assert np.isnan(mt.change_vs_noise(tr, mdc=float("nan"), years=1.0))


def test_fast_theil_sen_matches_scipy():
    rng = np.random.default_rng(3)
    days = np.sort(rng.uniform(0, 900, 12))
    y = rng.normal(5, 1, 12)
    fast = mt._pairwise_median_slopes(days / 365.25, y[None, :])[0]
    assert fast == pytest.approx(mt.theil_sen(days, y)["slope_per_year"])


def test_shuffle_finds_real_trend_and_ignores_noise():
    rng = np.random.default_rng(4)
    days = np.arange(12) * 60.0
    trend = 5 + 3.0 * days / 365.25 + rng.normal(0, 0.3, 12)
    noise = 5 + rng.normal(0, 1.0, 12)
    assert mt.shuffle_test(days, trend, 2000)["p"] < 0.01
    assert mt.shuffle_test(days, noise, 2000)["p"] > 0.05


def test_shuffle_is_deterministic():
    days = np.arange(10) * 30.0
    y = np.array([3, 1, 4, 1, 5, 9, 2, 6, 5, 3], float)
    assert mt.shuffle_test(days, y, 500, seed=1)["p"] == mt.shuffle_test(days, y, 500, seed=1)["p"]


def test_leave_one_out_flags_the_outlier():
    days = np.arange(10) * 60.0
    y = np.full(10, 5.0) + 0.01 * np.arange(10)
    y[-1] = 30.0                                  # one wild last scan
    loo = mt.leave_one_out(days, y)
    assert loo["argmin"] == 9                     # dropping it flattens the slope most
    assert loo["min"] <= loo["max"]
