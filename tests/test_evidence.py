"""Offline tests for the evidence layer. No network."""
from __future__ import annotations

from otb.evidence import pubmed


def test_snippet_verbatim_check():
    abstract = ("Vorasidenib significantly improved  progression-free survival "
                "in patients with grade 2 IDH-mutant glioma.")
    assert pubmed.snippet_in("significantly improved progression-free survival", abstract)
    assert pubmed.snippet_in("SIGNIFICANTLY IMPROVED progression-free survival.", abstract)
    assert not pubmed.snippet_in("improved overall survival", abstract)
    assert not pubmed.snippet_in("", abstract)


def test_design_grading():
    assert pubmed.grade(["Randomized Controlled Trial", "Journal Article"]) == "RCT"
    assert pubmed.grade(["Case Reports"]) == "CASE_REPORT"
    assert pubmed.grade(["Review"]) == "REVIEW"
    assert pubmed.grade(["Practice Guideline"]) == "GUIDELINE"
    assert pubmed.grade(["Journal Article"]) == "OTHER"


def test_schema_roundtrip(tmp_path):
    from otb.schema import KnowledgeState, Claim, Provenance, OpenQuestion
    ks = KnowledgeState(run_id="t1", analysis="01_tumor_fuel", question="Q?")
    ks.claims.append(Claim(id="c1", statement="x", value={"n": 1}, method="m",
                           provenance=[Provenance(step="load")]))
    ks.open_questions.append(OpenQuestion(question="q", why_it_matters="w"))
    p = ks.save(tmp_path / "ks.json")
    back = KnowledgeState.load(p)
    assert back.claims[0].value["n"] == 1
    assert back.open_questions[0].question == "q"
