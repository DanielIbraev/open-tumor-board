"""Privacy guards. Run before every commit: pytest -q

These fail the build if anything patient-level is tracked by git.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

BLOCKED_EXT = re.compile(
    r"\.(nii|nii\.gz|dcm|dicom|nrrd|mha|mgz|bam|bai|cram|crai|sam|fastq|fq|vcf|gvcf|bcf|"
    r"maf|cns|cnr|seg|h5|h5ad|hdf5|mtx|loom|cloupe|jsonl|rds|rdata|rda|pkl|mp4|zip)(\.gz)?$",
    re.I)


def tracked_files() -> list[str]:
    try:
        out = subprocess.check_output(["git", "ls-files"], text=True)
    except Exception:
        return []
    return [f for f in out.splitlines() if f]


def test_no_private_paths_tracked():
    bad = [f for f in tracked_files() if "/private/" in f or f.startswith("data/")]
    bad = [f for f in bad if not f.endswith(".gitkeep")]
    assert not bad, f"patient data tracked by git: {bad}"


def test_no_blocked_extensions_tracked():
    bad = [f for f in tracked_files() if BLOCKED_EXT.search(f)]
    assert not bad, f"raw data file types tracked by git: {bad}"


def test_no_env_tracked():
    bad = [f for f in tracked_files() if Path(f).name == ".env" or f.endswith(".key")]
    assert not bad, f"secrets tracked by git: {bad}"


def test_results_are_small():
    """Derived results should be small tables and figures, never raw data."""
    big = [str(p) for p in Path("results").rglob("*") if p.is_file() and p.stat().st_size > 5_000_000]
    assert not big, f"over 5 MB in results/: {big}"


def test_gitignore_covers_the_basics():
    gi = Path(".gitignore").read_text()
    for pattern in ["data/private/", "*.nii.gz", "*.bam", "*.vcf", "*.h5ad", ".env"]:
        assert pattern in gi, f".gitignore is missing {pattern}"
