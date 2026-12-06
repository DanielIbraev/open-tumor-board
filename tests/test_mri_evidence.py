"""Offline tests for the literature check in analyses/02_mri_trend/evidence.py. No network."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mri_evidence", ROOT / "analyses/02_mri_trend/evidence.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)

CANDS = [
    ("h2", "111", "SUPPORT", "real quote", "kept"),
    ("h2", "222", "REFUTE", "altered quote", "snippet missing"),
    ("h3", "333", "PARTIAL", "any", "PMID missing"),
]
CHECKS = {
    ("111", "real quote"): {"exists": True, "verified": True, "title": "T", "design": "REVIEW"},
    ("222", "altered quote"): {"exists": True, "verified": False, "title": "U"},
    ("333", "any"): {"exists": False, "verified": False},
}


def test_only_verified_citations_are_kept():
    kept, dropped = ev.keep_verified(CANDS, CHECKS)
    assert [e.reference for e in kept["h2"]] == ["PMID:111"]
    assert kept["h2"][0].verified and kept["h2"][0].design == "REVIEW"
    assert "h3" not in kept
    assert {d["pmid"]: d["reason"] for d in dropped} == {
        "222": "snippet not in abstract", "333": "PMID not found"}


def test_unchecked_candidate_is_dropped():
    kept, dropped = ev.keep_verified(CANDS[:1], {})
    assert kept == {} and dropped[0]["reason"] == "PMID not found"


def test_table_marks_verification():
    t = ev.evidence_table(CANDS, CHECKS)
    assert t.set_index("pmid").verified.to_dict() == {"111": True, "222": False, "333": False}


def test_curated_list_is_well_formed():
    labels = {"SUPPORT", "REFUTE", "PARTIAL", "NO_EVIDENCE"}
    for hyp, pmid, label, snippet, reading in ev.CANDIDATES:
        assert hyp in {"h2", "h3"} and pmid.isdigit() and label in labels
        assert len(snippet) > 20 and reading
