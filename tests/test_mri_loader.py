"""Tests for otb.mri on synthetic data only. No real scan is read."""
from pathlib import Path

import nibabel as nib
import numpy as np
import pandas as pd
import pytest

from otb import mri

FIX = Path(__file__).parent / "fixtures" / "mri"
SMALL = (4, 5, 6)


def _write_nifti(path: Path, data: np.ndarray) -> None:
    nib.save(nib.Nifti1Image(data, affine=np.eye(4)), str(path))


@pytest.fixture
def bundle(tmp_path: Path) -> Path:
    """A fake bundle: 2 dates x 3 contrasts, one with t1post missing, plus junk files."""
    scans = tmp_path / "scans"
    scans.mkdir()
    rng = np.random.default_rng(0)
    for date in ("2030-01-01", "2030-06-01"):
        for c in ("flair", "adc", "t1post"):
            if date == "2030-06-01" and c == "t1post":
                continue
            _write_nifti(scans / f"{date}_{c}.nii.gz", rng.random(SMALL).astype(np.float32))
    _write_nifti(scans / "2030-06-01_fetpet.nii.gz", np.zeros(SMALL, np.float32))
    (scans / "notes.txt").write_text("not a scan")
    masks = tmp_path / "masks"
    masks.mkdir()
    for name in mri.MASK_NAMES:
        m = np.zeros(SMALL, np.uint8)
        m[1:3, 1:4, 1:5] = 1
        _write_nifti(masks / f"{name}.nii.gz", m)
    return tmp_path


def test_parse_scan_filename():
    assert mri.parse_scan_filename("2030-01-01_flair.nii.gz") == ("2030-01-01", "flair")
    assert mri.parse_scan_filename("2030-01-01_fetpet.nii.gz") == ("2030-01-01", "fetpet")
    assert mri.parse_scan_filename("2030-01-01_dwi.nii.gz") is None
    assert mri.parse_scan_filename("flair.nii.gz") is None


def test_index_skips_junk_and_sorts(bundle):
    idx = mri.index_scans(bundle / "scans")
    assert len(idx) == 6                      # 5 core + 1 fetpet, notes.txt ignored
    assert list(idx.columns) == ["date", "contrast", "path"]
    assert idx["date"].is_monotonic_increasing


def test_sessions_completeness(bundle):
    s = mri.scan_sessions(mri.index_scans(bundle / "scans"))
    assert list(s["date"]) == ["2030-01-01", "2030-06-01"]
    assert list(s["complete"]) == [True, False]   # second date lacks t1post
    assert "fetpet" not in s.columns


def test_quality_flags():
    assert "field_1p5T" in mri.quality_flags("2026-11-04")
    assert "pre_resection" in mri.quality_flags("2023-12-19")
    assert "pre_resection" not in mri.quality_flags("2023-12-30")
    assert mri.quality_flags("2030-01-01") == ()


def test_read_table_checks_columns():
    df = mri.read_table(FIX / "manifest.csv", mri.MANIFEST_COLUMNS)
    assert len(df) == 6
    mri.read_table(FIX / "viewer_volumes.csv", mri.VIEWER_COLUMNS)
    with pytest.raises(ValueError, match="missing columns"):
        mri.read_table(FIX / "viewer_volumes.csv", mri.MANIFEST_COLUMNS)


def test_manifest_mismatches(bundle):
    idx = mri.index_scans(bundle / "scans")
    man = pd.read_csv(FIX / "manifest.csv")
    mm = mri.manifest_mismatches(idx, man)
    assert mm["missing_on_disk"] == ["2030-06-01_t1post.nii.gz"]
    assert mm["not_in_manifest"] == ["2030-06-01_fetpet.nii.gz"]


def test_load_volume_and_shape_guard(bundle):
    p = bundle / "scans" / "2030-01-01_flair.nii.gz"
    assert mri.volume_shape(p) == SMALL
    v = mri.load_volume(p, expected_shape=SMALL)
    assert v.dtype == np.float32 and v.shape == SMALL
    with pytest.raises(ValueError, match="expected"):
        mri.load_volume(p)                     # default is the real 173x240x240 grid


def test_load_masks_are_boolean(bundle):
    masks = mri.load_masks(bundle / "masks", expected_shape=SMALL)
    assert set(masks) == set(mri.MASK_NAMES)
    assert all(m.dtype == bool and m.sum() == 24 for m in masks.values())
