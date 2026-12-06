"""Smoke test for the demo page: it runs on the committed results/ alone and shows the main answer."""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app/streamlit_app.py"

testing = pytest.importorskip("streamlit.testing.v1")


def _run():
    at = testing.AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    return at


def test_page_runs_without_errors():
    at = _run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Research prototype. Not medical advice." in text
    assert "Dan S. / openastrocytoma.com" in text


def test_default_choices_reproduce_the_main_result():
    at = _run()
    verdict = next(m.value for m in at.markdown if "With these choices" in m.value)
    assert "rising" in verdict and "+1.83 mL a year" in verdict and "over 12 scans" in verdict


def test_page_never_touches_private_data():
    src = APP.read_text()
    assert "data/private" not in src.replace("Never opens data/private/", "")
