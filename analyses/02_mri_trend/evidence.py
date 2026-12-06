"""Analysis 02, literature check: what published work says about the two ideas behind our result.

Runs after run.py. It reads runs/02_mri_trend.ks.json, adds two literature hypotheses (h2, h3)
with their evidence, and writes the list to results/mri_trend_evidence.csv.

Every citation goes through otb/evidence/pubmed.py: esummary confirms the PMID exists, efetch
pulls the abstract, and the quoted snippet has to appear in it word for word. A citation that
fails is dropped and counted. The searches and checks send public terms only (disease, imaging
and drug names), never anything from Dan's scans.

The SUPPORT / PARTIAL / REFUTE label is our reading of the public abstract against the
hypothesis, written into CANDIDATES by hand so a reviewer can disagree with it line by line.

Run:  python analyses/02_mri_trend/evidence.py      (needs internet; about a minute)
Out:  results/mri_trend_evidence.csv, runs/02_mri_trend.ks.json (updated in place)
Methods: docs/METHODS.md, "Literature check".
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from otb.evidence import pubmed  # noqa: E402
from otb.schema import Evidence, Hypothesis, Iteration, KnowledgeState, Provenance  # noqa: E402
from otb.tables import write_result  # noqa: E402

KS_PATH = ROOT / "runs/02_mri_trend.ks.json"
ITERATION_NAME = "literature check"
RETMAX = 8

# The searches that found the candidates. Public terms only. Two of them (scanner
# repeatability, intensity normalization) found nothing on topic; that gap is reported.
QUERIES = {
    "radiation change in white matter": "(radiation-induced OR radiotherapy) AND (white matter OR "
        "leukoencephalopathy) AND FLAIR AND glioma AND longitudinal",
    "non-enhancing growth, IDH-mutant": "(IDH-mutant OR IDH mutant) AND glioma AND (volumetric OR "
        "volume) AND (T2 OR FLAIR) AND (growth OR progression) AND non-enhancing",
    "ADC, treatment effect vs progression": "apparent diffusion coefficient AND glioma AND "
        "(treatment-related changes OR radiation necrosis OR pseudoprogression) AND (progression) "
        "AND (diagnostic OR differentiation)",
    "FLAIR volume repeatability": "(repeatability OR reproducibility OR test-retest) AND (FLAIR OR "
        "T2) AND (hyperintensity OR lesion) AND volume AND (scanner OR multicenter)",
    "RANO 2.0": "RANO 2.0[ti] AND Wen PY[au]",
    "pseudoprogression, IDH-mutant": "pseudoprogression AND (IDH-mutant OR IDH mutation) AND "
        "(glioma OR astrocytoma)",
    "FLAIR segmentation variability": "(interobserver OR inter-rater OR variability) AND glioma "
        "AND (FLAIR OR T2) AND volume AND segmentation",
    "intensity normalization across scanners": "intensity normalization AND (multi-site OR "
        "multicenter OR scanner) AND brain MRI AND (FLAIR OR T2-weighted)",
    "ADC in lower-grade glioma": "(apparent diffusion coefficient OR ADC) AND (lower-grade OR "
        "low-grade) AND (IDH) AND glioma AND (progression OR transformation)",
}

H2 = ("A slow rise in bright FLAIR near a treated cavity, with flat ADC, can come from "
      "treatment-related change rather than tumor growth.")
H3 = ("Following volume across the whole series catches slow change in a non-enhancing "
      "IDH-mutant glioma better than comparing two scans at a time.")

# (hypothesis, PMID, label, verbatim snippet, our one-line reading)
CANDIDATES = [
    ("h2", "39126664", "SUPPORT",
     "CNS radiotoxicity is common and progressive in glioma patients.",
     "Radiation white-matter change on T2/FLAIR kept developing over 3 years in grade 2-3 glioma."),
    ("h2", "39126664", "SUPPORT",
     "XRT was associated with persistent RIL increases in the contralesional hemisphere",
     "After photon radiotherapy the untreated side kept changing too, which bears on our "
     "failed healthy-side control."),
    ("h2", "40814426", "PARTIAL",
     "FLAIR hyperintensity changes on MRI are highly variable in the first 1.5 years post-RT in "
     "low-grade glioma, but after 1.5 years, FLAIR volumes stabilize and decrease",
     "FLAIR swings for about 18 months after radiotherapy, then settles. If Dan's radiation "
     "ended around mid-2024, most of our trend window sits inside that period."),
    ("h2", "37774317", "PARTIAL",
     "Since the incidence of pseudoprogression is high in the 12 weeks after radiotherapy",
     "RANO 2.0 treats the first 12 weeks after radiotherapy as the main pseudoprogression "
     "window. Our first trended scans may fall inside it."),
    ("h2", "37774317", "PARTIAL",
     "the postradiotherapy magnetic resonance imaging (MRI), rather than the postsurgical MRI, "
     "will be used as the baseline for comparison with subsequent scans",
     "RANO 2.0 measures change from the scan after radiation. Our trend starts six months after "
     "surgery, which may be close to when radiation ended."),
    ("h2", "42762381", "PARTIAL",
     "Pseudoprogression is context-dependent-its definition, timing, and morphology differ "
     "across chemoradiotherapy, IDH-mutant glioma, stereotactic radiosurgery, and immunotherapy, "
     "so no single rule fits all settings.",
     "No fixed time window applies across treatments, and this course included immunotherapy."),
    ("h2", "42535136", "SUPPORT",
     "identifies the potential limitations of the response assessment criteria to differentiate "
     "treatment effect from true tumor progression",
     "One IDH-mutant astrocytoma on an IDH inhibitor looked like progression on MRI but was "
     "not on re-resection."),
    ("h3", "34751786", "SUPPORT",
     "3D volumetric measurements are better for determining response assessment in LGGs due to "
     "more stable measures of tumor growth rates",
     "In the ivosidenib phase I trial, volume beat 2D measurement for steadiness and reader "
     "agreement."),
    ("h3", "39011735", "SUPPORT",
     "Volumetric assessments should be considered, when available, especially for low-grade "
     "gliomas",
     "The neuroradiology review of RANO 2.0 recommends volume for lower-grade tumors."),
    ("h3", "37774317", "PARTIAL",
     "The primary measurement remains the maximum cross-sectional area of tumor "
     "(two-dimensional) but volumetric measurements are an option.",
     "RANO 2.0 still uses 2D as the main measure and allows volume."),
    ("h3", "42430039", "SUPPORT",
     "treatment failure should be judged by trajectory rather than a single scan.",
     "A 2026 review of grade 2 IDH-mutant glioma says to judge the trend, not one scan."),
    ("h3", "41841145", "PARTIAL",
     "T2-FLAIR-derived volumes varied significantly between AI platforms (P < .001), with "
     "discordances largely due to over-segmentation beyond the tumor region.",
     "FLAIR volumes depend on the tool that draws them, which fits our gap with the viewer."),
]

GAPS = [
    "No paper on the ADC trend in the non-enhancing region after treatment of IDH-mutant "
    "astrocytoma, so flat ADC has no published benchmark here.",
    "No paper on how much FLAIR volume drifts when the same patient is scanned over years on "
    "changing 3 T protocols; the repeatability and normalization searches came back off topic.",
    "Most of the papers are on grade 2-3 tumors. Dan's is grade 4, and his course included "
    "immunotherapy and Optune, which these series did not study.",
    "The radiation end date is not in the case summary, so we can't place our trend window "
    "exactly against the post-radiation periods these papers describe.",
]


def keep_verified(candidates: list[tuple], checks: dict[tuple, dict]
                  ) -> tuple[dict[str, list[Evidence]], list[dict]]:
    """Split candidates into verified Evidence per hypothesis and a list of dropped ones.

    `checks` maps (pmid, snippet) to the dict pubmed.verify returns. A candidate is kept only
    when the PMID exists and the snippet is in its abstract word for word.
    """
    kept: dict[str, list[Evidence]] = {}
    dropped = []
    for hyp, pmid, label, snippet, _reading in candidates:
        c = checks.get((pmid, snippet), {})
        if c.get("exists") and c.get("verified"):
            kept.setdefault(hyp, []).append(Evidence(
                reference=f"PMID:{pmid}", title=c.get("title", ""), supports=label,
                design=c.get("design", "OTHER"), snippet=snippet, verified=True))
        else:
            dropped.append({"hypothesis": hyp, "pmid": pmid,
                            "reason": "PMID not found" if not c.get("exists")
                            else "snippet not in abstract"})
    return kept, dropped


def evidence_table(candidates: list[tuple], checks: dict[tuple, dict]) -> pd.DataFrame:
    rows = []
    for hyp, pmid, label, snippet, reading in candidates:
        c = checks.get((pmid, snippet), {})
        rows.append({"hypothesis": hyp, "pmid": pmid, "year": c.get("year", ""),
                     "design": c.get("design", ""), "supports": label,
                     "verified": bool(c.get("exists") and c.get("verified")),
                     "title": c.get("title", ""), "snippet": snippet, "our_reading": reading})
    return pd.DataFrame(rows).sort_values(["hypothesis", "pmid", "snippet"]).reset_index(drop=True)


def main() -> None:
    ks = KnowledgeState.load(KS_PATH)
    prov: list[Provenance] = []

    seen: set[str] = set()
    for name, q in QUERIES.items():
        try:
            ids = pubmed.search(q, retmax=RETMAX)
            seen.update(ids)
            prov.append(Provenance(step="esearch", detail=f"{name}: {q} -> {len(ids)} PMIDs"))
        except Exception as e:  # record the failure, keep going
            prov.append(Provenance(step="esearch", detail=f"{name}: {q}", status=f"failed: {e}"))

    checks: dict[tuple, dict] = {}
    for _hyp, pmid, _label, snippet, _r in CANDIDATES:
        key = (pmid, snippet)
        if key in checks:
            continue
        try:
            checks[key] = pubmed.verify(pmid, snippet)
            ok = checks[key].get("verified")
            prov.append(Provenance(step="esummary+efetch",
                                   detail=f"PMID:{pmid} snippet {'found' if ok else 'NOT found'}",
                                   status="ok" if ok else "dropped"))
        except Exception as e:
            checks[key] = {"pmid": pmid, "exists": False, "verified": False}
            prov.append(Provenance(step="esummary+efetch", detail=f"PMID:{pmid}",
                                   status=f"failed: {e}"))

    kept, dropped = keep_verified(CANDIDATES, checks)
    table = evidence_table(CANDIDATES, checks)

    # idempotent: replace anything a previous literature check added
    ks.hypotheses = [h for h in ks.hypotheses if h.id not in ("h2", "h3")]
    ks.iterations = [i for i in ks.iterations if i.name != ITERATION_NAME]
    ks.hypotheses += [
        Hypothesis(id="h2", statement=H2, status="inconclusive",
                   based_on_claims=["c2", "c3", "c4", "c8"], evidence=kept.get("h2", []),
                   test_that_would_decide="Whether the rise levels off on the next scans, and a "
                   "radiologist's read with perfusion or spectroscopy if they think it needed."),
        Hypothesis(id="h3", statement=H3, status="supported",
                   based_on_claims=["c2", "c3", "c6"], evidence=kept.get("h3", []),
                   test_that_would_decide="Already the direction of RANO 2.0 and the ivosidenib "
                   "trial; FLAIR volumes still depend on the tool that draws them."),
    ]
    n_papers = table.loc[table.verified, "pmid"].nunique()
    ks.iterations.append(Iteration(
        n=len(ks.iterations) + 1, name=ITERATION_NAME,
        summary=(f"{len(QUERIES)} PubMed searches returned {len(seen)} records. "
                 f"{len(CANDIDATES)} quotes from {table.pmid.nunique()} papers were checked; "
                 f"{len(CANDIDATES) - len(dropped)} passed ({n_papers} papers) and "
                 f"{len(dropped)} were dropped. Gaps: " + " ".join(GAPS)),
        provenance=prov))

    write_result(table, "mri_trend_evidence.csv")
    ks.save(KS_PATH)
    print(table[["hypothesis", "pmid", "year", "design", "supports", "verified"]].to_string(index=False))
    print(f"searched {len(seen)} records, checked {len(CANDIDATES)}, dropped {len(dropped)}: {dropped}")
    print("Research prototype. Not medical advice. Data: Dan S. / openastrocytoma.com")


if __name__ == "__main__":
    main()
