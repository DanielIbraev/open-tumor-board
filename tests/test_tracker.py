"""Tests for the Tracker tab: with the default settings it recomputes exactly the stored results,
every control runs, uploads are checked, and the report carries the disclaimer and credit."""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app/streamlit_app.py"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))
import tracker_core as tc  # noqa: E402

SCANS = pd.read_csv(ROOT / "results/mri_trend_scans.csv", comment="#")
SENS = pd.read_csv(ROOT / "results/mri_trend_sensitivity.csv", comment="#")
CLAIMS = {c["id"]: c["value"] for c in json.loads((ROOT / "runs/02_mri_trend.ks.json").read_text())["claims"]}


@pytest.fixture(scope="module")
def main():
    s = tc.label(tc.from_results(SCANS, "f18"), tc.View())
    return s, tc.analyse(s)


def test_defaults_reproduce_claims_c2_c7_c9(main):
    s, a = main
    c2, c7, c9 = CLAIMS["c2"], CLAIMS["c7"], CLAIMS["c9"]
    assert a["n"] == c2["n_scans"] == 12
    assert a["slope"] == pytest.approx(c2["slope_per_year"], abs=1e-3)
    assert (a["lo"], a["hi"]) == (pytest.approx(c2["slope_lo"], abs=1e-3), pytest.approx(c2["slope_hi"], abs=1e-3))
    assert a["mdc"] == pytest.approx(c2["smallest_real_change"], abs=1e-3)
    assert a["verdict"] == c2["verdict"]
    assert a["p"] == pytest.approx(c7["shuffle_p"], abs=1e-4)
    assert (a["loo_min"], a["loo_max"]) == (pytest.approx(c7["leave_one_out"][0], abs=1e-3),
                                            pytest.approx(c7["leave_one_out"][1], abs=1e-3))
    assert a["every"] == c9["every_days"] and a["k90"] == c9["scans_for_90"]
    assert a["level"] == pytest.approx(c9["level_today_ml"], abs=1e-3)
    assert f"{a['by90']:%Y-%m}" == c9["by_90"]
    assert str(tc.on_date(a["today"])) == c9["today"]


def test_used_scans_match_the_analysis_scan_set(main):
    s, _a = main
    used = set(s.loc[s["used"], "day"])
    assert used == set(SCANS.loc[SCANS["in_trend_unflagged"], "days_since_surgery"])
    rough = tc.label(tc.from_results(SCANS, "f18"), tc.View(with_rough=True))
    assert set(rough.loc[rough["used"], "day"]) == set(SCANS.loc[SCANS["in_trend"], "days_since_surgery"])


def test_robustness_matches_the_stored_sensitivity_table():
    rb = tc.robustness(SCANS).set_index("choice")
    pairs = {"looser cut-off (1.6)": ("cut-off", "1.6"), "stricter cut-off (2.0)": ("cut-off", "2.0"),
             "smaller ring (30 mm)": ("region size", "30 mm"), "bigger ring (50 mm)": ("region size", "50 mm"),
             "start at 3 months": ("settling period", "90 days"),
             "start at 8 months": ("settling period", "240 days"),
             "add the rougher scans": ("scan set", "with flagged scans"),
             "cut-off scaled per scan": ("drift check", "cut-off scaled to healthy side")}
    for name, (group, setting) in pairs.items():
        row = SENS[(SENS.group == group) & (SENS.setting == setting)].iloc[0]
        r = rb.loc[name]
        assert r.slope == pytest.approx(row.slope_per_year, abs=1e-3), name
        assert r.lo == pytest.approx(row.lo, abs=1e-3) and r.hi == pytest.approx(row.hi, abs=1e-3), name
        assert r.n == row.n_scans and r.verdict == row.verdict, name


def test_clicking_a_scan_flips_it_in_or_out(main):
    _s, base = main
    out = tc.label(tc.from_results(SCANS, "f18"), tc.View(toggled=frozenset({180})))
    a = tc.analyse(out)
    assert a["n"] == 11 and a["verdict"] == "no trend found" and a["lo"] < 0   # as the page says
    assert (out["status"] == tc.LEFT_OUT).sum() == 1
    both = tc.label(tc.from_results(SCANS, "f18"), tc.View(toggled=frozenset({180, 712})))
    assert (both["status"] == tc.ADDED).sum() == 1 and both["used"].sum() == 12   # rough scan added
    pre = tc.label(tc.from_results(SCANS, "f18"), tc.View(toggled=frozenset({-9})))
    assert pre["used"].sum() == base["n"]          # scans before surgery can't be added


def test_what_if_scan_is_drawn_but_only_counted_when_asked(main):
    _s, a = main
    shown = tc.label(tc.from_results(SCANS, "f18"), tc.View(what_if=(1098, 12.0)))
    assert tc.analyse(shown)["slope"] == pytest.approx(a["slope"])
    counted = tc.label(tc.from_results(SCANS, "f18"), tc.View(what_if=(1098, 12.0), what_if_counts=True))
    b = tc.analyse(counted)
    assert b["n"] == 13 and b["slope"] > a["slope"]
    assert b["today"] == a["today"]          # the made-up scan doesn't move "today"
    wp = tc.which_path(a, 1098, 12.0)
    assert wp["closer"] == "keeps rising" and wp["rising"] == pytest.approx(8.211, abs=1e-3)


def test_step_table_compares_with_previous_and_lowest(main):
    s, a = main
    st_ = tc.step_table(s, a["mdc"])
    used = st_[st_["status"] == tc.USED]
    assert pd.isna(used["d_prev"].iloc[0]) and used["d_prev"].iloc[1] == pytest.approx(4.893 - 2.048)
    assert not st_["step_beyond_noise"].any()     # no single step leaves the noise (Plate II)


def test_upload_reads_the_template_and_rejects_bad_tables():
    s = tc.from_upload(tc.TEMPLATE.encode(), date(2023, 12, 1))
    assert len(s) == 9 and s["flagged"].sum() == 1 and s["day"].is_monotonic_increasing
    a = tc.analyse(tc.label(s, tc.View(surgery=date(2023, 12, 1))), surgery=date(2023, 12, 1))
    assert a["n"] == 6 and "slope" in a
    for bad, msg in [(b"when,ml\n1,2\n", "date"), (b"date,volume_ml\nnot-a-date,3\n", "dates"),
                     (b"date,volume_ml\n2024-01-01,1\n2024-02-01,2\n", "at least 3")]:
        with pytest.raises(ValueError, match=msg):
            tc.from_upload(bad, date(2023, 12, 1))


def test_report_carries_disclaimer_credit_and_every_scan(main):
    s, a = main
    md = tc.report_markdown("Dan S. (shared case)", tc.MEASURES["f18"][0], "mL", tc.View(), a,
                            tc.step_table(s, a["mdc"]), date(2026, 12, 6))
    assert tc.DISCLAIMER in md and tc.CREDIT in md
    assert "+1.83 mL a year" in md and "January 2028" in md
    assert md.count("\n| 20") == (s["day"] >= -10**6).sum()
    page = tc.report_html(md, "<div>chart</div>")
    assert page.startswith("<!DOCTYPE html>") and "<table>" in page and "<div>chart</div>" in page
    assert tc.DISCLAIMER in re.sub("<[^>]+>", "", page)


testing = pytest.importorskip("streamlit.testing.v1")


def _kpis(at) -> str:
    m = next(m.value for m in at.markdown if 'class="tk-kpis"' in m.value)
    return " ".join(re.sub("<[^>]+>", " ", m).split())


def _answer(at) -> str:
    m = next(m.value for m in at.markdown if 'class="tk-answer' in m.value)
    return " ".join(re.sub("<[^>]+>", " ", m).split())


def test_tracker_tab_runs_and_every_control_works():
    at = testing.AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    at.switch_page("tracker.py").run()
    assert not at.exception
    assert "+1.83 mL/yr" in _kpis(at) and "8 scans" in _kpis(at) and "p = 0.029" in _kpis(at)
    assert _answer(at).startswith("Rising") and "Jan 2028" in _answer(at)
    text = " ".join(m.value for m in at.markdown)
    assert tc.DISCLAIMER in text and tc.CREDIT in text
    for key in tc.MEASURES:
        at.selectbox(key="measure").set_value(key).run()
        assert not at.exception, key
    at.selectbox(key="measure").set_value("f18").run()
    for settle in tc.SETTLE_CHOICES:
        at.segmented_control(key="settle").set_value(settle).run()
        assert not at.exception, settle
    at.segmented_control(key="settle").set_value(180).run()
    at.multiselect(key="toggled_Dan S.").select(180).run()          # what a click on that dot does
    assert not at.exception and _answer(at).startswith("No clear trend")
    at.multiselect(key="toggled_Dan S.").unselect(180).run()
    assert _answer(at).startswith("Rising")
    for sec in ("Next scans", "Checks", "Report", "Your data", "Scans"):
        at.segmented_control(key="section").set_value(sec).run()
        assert not at.exception, sec
    at.segmented_control(key="section").set_value("Next scans").run()
    at.toggle(key="wi_on").set_value(True).run()
    at.toggle(key="wi_count").set_value(True).run()
    assert not at.exception and "made-up scan" in " ".join(m.value for m in at.markdown)
    at.segmented_control(key="section").set_value("Checks").run()     # the made-up scan stays on
    assert not at.exception and "made-up scan" in " ".join(m.value for m in at.markdown)
    at.toggle(key="rough").set_value(True).run()
    at.segmented_control(key="src").set_value("Your table").run()
    assert not at.exception and "made-up example" in at.info[0].value


def test_password_gate_covers_the_tracker_too():
    at = testing.AppTest.from_file(str(APP), default_timeout=90)
    at.secrets["password"] = "test-only-gate"
    at.run()
    assert not at.exception
    assert not any('class="tk-kpis"' in m.value for m in at.markdown)
    at.switch_page("tracker.py").run()
    assert not any('class="tk-kpis"' in m.value for m in at.markdown)


def test_first_tab_shows_the_qr_code_to_the_tracker():
    assert (ROOT / "assets/qr-tracker.svg").read_text().startswith("<svg")
    at = testing.AppTest.from_file(str(APP), default_timeout=90)
    at.run()
    card = next(m.value for m in at.markdown if 'class="qr"' in m.value)
    assert "Scan to open the Tracker" in card and "Password in the chat" not in card   # no password set


def _chart_payload(at) -> dict:
    el = next(e for e in at.get("bidi_component") if e.proto.component_name == "otb_trend_chart")
    return json.loads(el.proto.json)


def test_animated_chart_gets_the_same_numbers_and_follows_clicks():
    at = testing.AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    at.switch_page("tracker.py").run()
    at.button_group(key="tk_mode").set_value("Basic").run()     # clicking scans happens in Basic
    p = _chart_payload(at)
    used = [q for q in p["pts"] if q["label"] == tc.USED]
    assert len(used) == 12 and len(p["line"]) == 40 and p["paths"] and p["r90"]
    assert p["x0"] < min(q["d"] for q in p["pts"]) and p["ytop"] > max(q["v"] for q in p["pts"])
    first = next(q for q in p["pts"] if q["d"] == 180)
    assert first["c"] and first["alt"]["sh"] == "x"           # one click would take it out
    at.multiselect(key="toggled_Dan S.").select(180).run()      # what that click does
    q = _chart_payload(at)
    assert next(x for x in q["pts"] if x["d"] == 180)["label"] == tc.LEFT_OUT
    assert q["line"] != p["line"]                               # the trend the chart animates to


def _payload(at, name: str) -> dict:
    return json.loads(next(e for e in at.get("bidi_component") if e.proto.component_name == name).proto.json)


def test_3d_view_shows_each_cutoff_with_its_own_trend():
    at = testing.AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    at.switch_page("tracker.py").run()                           # 3D is what the Tracker opens on
    p = _payload(at, "otb_trend3d")
    assert [ln["short"] for ln in p["lanes"]] == ["1.6", "1.8", "2.0", "healthy"]
    main = next(ln for ln in p["lanes"] if ln["main"])
    assert main["slope"].startswith("+1.8") and sum(q["used"] for q in main["pts"]) == 12
    assert all(ln["line"] for ln in p["lanes"])
    scans = pd.read_csv(ROOT / "results/mri_trend_scans.csv", comment="#")
    for k, ln in zip(["f16", "f18", "f20"], p["lanes"]):         # the quick fit gives the full analysis's slope
        full = tc.analyse(tc.label(tc.from_results(scans, k), tc.View()))
        assert ln["slope"] == f"{full['slope']:+.1f} mL/yr"
    assert not any(e.proto.component_name == "otb_trend_chart" for e in at.get("bidi_component"))


def test_3d_brain_gets_scan_dates_only():
    at = testing.AppTest.from_file(str(APP), default_timeout=120)
    at.run()                                                     # the Finding opens on the 3D brain
    p = _payload(at, "otb_brain3d")
    assert len(p["scans"]) == 20 and all(set(s) == {"date", "r"} for s in p["scans"])
    assert any('class="qr"' in m.value for m in at.markdown)          # the QR code stays next to it


def test_3d_prefetch_points_at_the_same_three_js():
    import three_views, trend_chart
    assert trend_chart.THREE_URL == three_views.THREE and three_views.THREE in trend_chart.JS
