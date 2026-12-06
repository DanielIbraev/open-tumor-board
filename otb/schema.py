"""Knowledge state for a reproducible case analysis, after OpenScientist's design.

One research question per analysis -> iterations -> claims and hypotheses with a status
-> verified evidence -> negative controls -> open questions -> provenance for every number.

Everything here is case-agnostic. Case details live in docs/ and analyses/.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "uncommitted"


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Provenance(BaseModel):
    """One external call or one computation step."""
    step: str                      # e.g. "esummary", "mhcflurry.predict", "ccf_estimate"
    at: str = Field(default_factory=now)
    detail: str = ""               # URL without keys, function name, parameters
    status: str = "ok"


class InputFile(BaseModel):
    """A data file used. Name and checksum only; the file itself never leaves data/private/."""
    name: str                      # file name as in the shared Drive
    drive_folder: str              # e.g. "1 Genomics/ctDNA"
    sha256: str
    version: str = ""              # e.g. "v1.0" from table_version


class Evidence(BaseModel):
    reference: str                 # "PMID:12345678" or "NCT01234567" or "DOI:..."
    title: str = ""
    supports: Literal["SUPPORT", "REFUTE", "PARTIAL", "NO_EVIDENCE"]
    design: Literal["RCT", "PHASE_1_2", "PROSPECTIVE", "RETROSPECTIVE", "CASE_REPORT",
                    "PRECLINICAL", "REVIEW", "GUIDELINE", "OTHER"] = "OTHER"
    snippet: str = ""              # verbatim from the abstract
    verified: bool = False         # reference resolved AND snippet found verbatim


class Claim(BaseModel):
    """A finding computed from the data, with the numbers behind it."""
    id: str
    statement: str
    value: dict = {}               # e.g. {"ccf": 0.97, "ci": [0.82, 1.0]}
    method: str                    # one line, points to METHODS.md section
    caveats: list[str] = []
    provenance: list[Provenance] = []


class Hypothesis(BaseModel):
    id: str
    statement: str
    status: Literal["proposed", "supported", "refuted", "inconclusive"] = "proposed"
    based_on_claims: list[str] = []
    evidence: list[Evidence] = []
    test_that_would_decide: str = ""   # what experiment or measurement would settle it


class NegativeControl(BaseModel):
    name: str                      # e.g. "shuffled peptides", "non-vaccine PASS variants"
    expectation: str               # what should happen if the method works
    observed: str
    passed: bool


class OpenQuestion(BaseModel):
    question: str                  # phrased for the care team or the data lab
    why_it_matters: str
    data_needed: str = ""          # e.g. "raw RNA reads (after the event)"


class Iteration(BaseModel):
    n: int
    name: str
    summary: str
    provenance: list[Provenance] = []


class Feedback(BaseModel):
    at: str = Field(default_factory=now)
    who: str = "co-investigator"
    action: str
    detail: str


class KnowledgeState(BaseModel):
    run_id: str
    analysis: str                  # "02_vaccine_audit"
    question: str
    created_at: str = Field(default_factory=now)
    code_version: str = Field(default_factory=git_sha)
    data_credit: str = "Data: Dan S. / openastrocytoma.com"
    inputs: list[InputFile] = []
    claims: list[Claim] = []
    hypotheses: list[Hypothesis] = []
    negative_controls: list[NegativeControl] = []
    open_questions: list[OpenQuestion] = []
    iterations: list[Iteration] = []
    feedback: list[Feedback] = []
    consensus_answer: str = ""

    def save(self, path: str | Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.model_dump_json(indent=2))
        return p

    @classmethod
    def load(cls, path: str | Path) -> "KnowledgeState":
        return cls.model_validate(json.loads(Path(path).read_text()))
