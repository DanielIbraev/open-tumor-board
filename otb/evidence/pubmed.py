"""OpenEvidence-style evidence layer on free NCBI E-utilities.

retrieve -> verify the PMID exists -> fetch the abstract -> check the quoted snippet is
verbatim in it -> label SUPPORT/REFUTE (done by an LLM elsewhere, on PUBLIC abstracts only)
-> grade study design from PubMed publication types.

Only public query strings go out (gene, variant, drug, disease names). Never patient dates,
values, sample IDs or note text.
"""
from __future__ import annotations

import os
import re
import time
import xml.etree.ElementTree as ET

import requests

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
_LAST = [0.0]


def _get(endpoint: str, params: dict, timeout: int = 20) -> requests.Response:
    params = {**params, "tool": "open-tumor-board", "email": os.getenv("NCBI_EMAIL", "")}
    if os.getenv("NCBI_API_KEY"):
        params["api_key"] = os.environ["NCBI_API_KEY"]
    wait = 0.11 if os.getenv("NCBI_API_KEY") else 0.35   # 10/s with key, 3/s without
    delta = time.time() - _LAST[0]
    if delta < wait:
        time.sleep(wait - delta)
    for attempt in range(2):
        try:
            r = requests.get(f"{EUTILS}/{endpoint}", params=params, timeout=timeout)
            _LAST[0] = time.time()
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == 1:
                raise
            time.sleep(1.0)
    raise RuntimeError("unreachable")


def search(query: str, retmax: int = 20) -> list[str]:
    """PubMed search. Returns PMIDs."""
    r = _get("esearch.fcgi", {"db": "pubmed", "term": query, "retmax": retmax, "retmode": "json"})
    return r.json()["esearchresult"].get("idlist", [])


def summaries(pmids: list[str]) -> dict[str, dict]:
    """esummary: confirms each PMID exists; returns title, journal, year, pubtypes."""
    if not pmids:
        return {}
    r = _get("esummary.fcgi", {"db": "pubmed", "id": ",".join(pmids), "retmode": "json"})
    res = r.json().get("result", {})
    out = {}
    for pid in pmids:
        doc = res.get(pid)
        if doc and "error" not in doc:
            out[pid] = {
                "title": doc.get("title", ""),
                "journal": doc.get("fulljournalname", ""),
                "year": (doc.get("pubdate", "") or "")[:4],
                "pubtypes": doc.get("pubtype", []),
            }
    return out


def abstracts(pmids: list[str]) -> dict[str, str]:
    if not pmids:
        return {}
    r = _get("efetch.fcgi", {"db": "pubmed", "id": ",".join(pmids), "retmode": "xml"})
    root = ET.fromstring(r.content)
    out = {}
    for art in root.findall(".//PubmedArticle"):
        pid = art.findtext(".//PMID")
        parts = [("".join(t.itertext())).strip() for t in art.findall(".//Abstract/AbstractText")]
        out[pid] = " ".join(p for p in parts if p)
    return out


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip(" .")


def snippet_in(snippet: str, text: str) -> bool:
    """True if the snippet appears verbatim (case and whitespace insensitive)."""
    return bool(snippet) and _norm(snippet) in _norm(text)


def grade(pubtypes: list[str]) -> str:
    """Map PubMed publication types to a coarse study-design badge."""
    pt = {p.lower() for p in pubtypes}
    if "practice guideline" in pt or "guideline" in pt:
        return "GUIDELINE"
    if "randomized controlled trial" in pt:
        return "RCT"
    if pt & {"clinical trial, phase i", "clinical trial, phase ii", "clinical trial"}:
        return "PHASE_1_2"
    if "case reports" in pt:
        return "CASE_REPORT"
    if pt & {"review", "systematic review", "meta-analysis"}:
        return "REVIEW"
    if "observational study" in pt:
        return "RETROSPECTIVE"
    return "OTHER"


def verify(pmid: str, snippet: str) -> dict:
    """Full check for one citation. Drop any claim whose citation fails."""
    meta = summaries([pmid]).get(pmid)
    if not meta:
        return {"pmid": pmid, "exists": False, "verified": False}
    text = abstracts([pmid]).get(pmid, "")
    return {
        "pmid": pmid, "exists": True, "title": meta["title"], "year": meta["year"],
        "design": grade(meta["pubtypes"]), "verified": snippet_in(snippet, text),
    }
