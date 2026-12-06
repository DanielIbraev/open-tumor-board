"""Tests for the demo page: it runs on the committed results/ alone, and its animated widgets
show exactly the numbers the analysis wrote."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app/streamlit_app.py"
sys.path.insert(0, str(ROOT / "app"))
import widgets  # noqa: E402

testing = pytest.importorskip("streamlit.testing.v1")
SCANS = pd.read_csv(ROOT / "results/mri_trend_scans.csv", comment="#")
SENS = pd.read_csv(ROOT / "results/mri_trend_sensitivity.csv", comment="#")
KS = json.loads((ROOT / "runs/02_mri_trend.ks.json").read_text())


def test_page_runs_without_errors():
    at = testing.AppTest.from_file(str(APP), default_timeout=90)
    at.run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Research prototype. Not medical advice." in text
    assert "Dan S. / openastrocytoma.com" in text


def test_explorer_matches_the_stored_sensitivity_table():
    trends = widgets.payload(SCANS)["trends"]
    expect = {"f18|180|0": ("cut-off", "1.8"), "f16|180|0": ("cut-off", "1.6"),
              "f20|180|0": ("cut-off", "2.0"), "r30|180|0": ("region size", "30 mm"),
              "r50|180|0": ("region size", "50 mm"), "f18|90|0": ("settling period", "90 days"),
              "f18|240|0": ("settling period", "240 days"),
              "f18|180|1": ("scan set", "with flagged scans"),
              "fsc|180|0": ("drift check", "cut-off scaled to healthy side")}
    for key, (group, setting) in expect.items():
        row = SENS[(SENS.group == group) & (SENS.setting == setting)].iloc[0]
        t = trends[key]
        assert t["slope"] == pytest.approx(row.slope_per_year, abs=1e-3), key
        assert t["lo"] == pytest.approx(row.lo, abs=1e-3) and t["hi"] == pytest.approx(row.hi, abs=1e-3)
        assert t["n"] == row.n_scans and t["verdict"] == row.verdict


def test_explorer_adc_matches_claim_c4():
    c4 = next(c for c in KS["claims"] if c["id"] == "c4")["value"]
    assert widgets.payload(SCANS)["trends"]["adc|180|0"]["slope"] == pytest.approx(c4["slope_per_year"], abs=1e-3)


def test_checks_shuffle_matches_the_analysis():
    c7 = next(c for c in KS["claims"] if c["id"] == "c7")["value"]
    d = widgets.checks_payload(SCANS, SENS)
    assert d["shuffle"]["p"] == pytest.approx(c7["shuffle_p"], abs=1e-4)
    assert sum(d["shuffle"]["counts"]) == d["shuffle"]["n_perm"] == 10000
    assert len(d["alts"]) == 8


def test_widgets_inline_their_data():
    assert "/*__DATA__*/null" not in widgets.explorer_html(SCANS)
    assert "/*__DATA__*/null" not in widgets.checks_html(SCANS, SENS)


def test_page_never_touches_private_data():
    for f in (APP, ROOT / "app/story.py", ROOT / "app/tracker.py", ROOT / "app/tracker_core.py",
              ROOT / "app/widgets.py", ROOT / "app/explorer.html", ROOT / "app/checks.html"):
        assert "data/private" not in f.read_text().replace("Never opens data/private/", ""), f


def test_password_gate_when_a_password_is_set():
    at = testing.AppTest.from_file(str(APP), default_timeout=90)
    at.secrets["password"] = "test-only-gate"
    at.run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Research prototype. Not medical advice." in text
    assert not at.header and "In one minute" not in text
    at.text_input[0].input("wrong")
    at.button[0].click().run()
    assert at.error and not at.header
    at.text_input[0].input("test-only-gate")
    at.button[0].click().run()
    assert not at.exception
    assert "In one minute" in [h.value for h in at.header]


def test_forecast_chart_matches_the_forecast_table_and_claim_c9():
    c9 = next(c for c in KS["claims"] if c["id"] == "c9")["value"]
    fc = pd.read_csv(ROOT / "results/mri_trend_forecast.csv", comment="#")
    d = widgets.forecast_payload(SCANS, fc, c9)
    assert d["line"]["slope"] == pytest.approx(c9["slope_per_year"], abs=1e-3)
    assert d["rows"][0]["acc"] == pytest.approx(c9["one_scan_accuracy"], abs=1e-3)
    first_90 = next(r for r in d["rows"] if r["acc"] >= 0.9)
    assert first_90["k"] == d["k90"] == c9["scans_for_90"] and first_90["month"] == c9["by_90"]
    first_80 = next(r for r in d["rows"] if r["acc"] >= 0.8)
    assert first_80["k"] == c9["scans_for_80"]
    assert all(p["day"] >= 180 for p in d["points"]) and sum(p["flagged"] for p in d["points"]) == 3
    assert "/*__DATA__*/null" not in widgets.forecast_html(SCANS, fc, c9)


def test_without_first_scan_agrees_with_leave_one_out_and_is_stated_honestly():
    """The page says the main range reaches zero without the first settled scan. Check that this
    matches the analysis's own leave-one-out bounds and that the other two measures still rise."""
    c7 = next(c for c in KS["claims"] if c["id"] == "c7")["value"]
    d = widgets.without_first_scan(SCANS)
    assert d["main"]["first_day"] == 180 and d["main"]["n"] == 11
    assert c7["leave_one_out"][0] - 0.01 <= d["main"]["slope"] <= c7["leave_one_out"][1] + 0.01
    assert d["main"]["verdict"] == "no trend found" and d["main"]["lo"] < 0
    assert d["drift"]["verdict"] == "rising" and d["all"]["verdict"] == "rising"


def test_page_survives_a_stale_widgets_module(monkeypatch):
    """Streamlit Cloud can keep an older app/widgets.py in memory after a git pull. Plant a copy
    without the newest function and check the page reloads the real one instead of crashing."""
    import types
    stale = types.ModuleType("widgets")
    stale.__file__ = str(ROOT / "app/widgets.py")
    stale.__spec__ = sys.modules["widgets"].__spec__
    monkeypatch.setitem(sys.modules, "widgets", stale)
    at = testing.AppTest.from_file(str(APP), default_timeout=90)
    at.run()
    assert not at.exception
