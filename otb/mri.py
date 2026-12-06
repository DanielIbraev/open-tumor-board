"""Loading the aligned MRI bundle (analysis 02_mri_trend).

What this module assumes, from the bundle's README_MRI_bundle.md:
- every scan file is named `<YYYY-MM-DD>_<contrast>.nii.gz` with contrast in
  flair / t1post / adc, plus one `fetpet` file;
- every file sits on one 1 mm grid of 173 x 240 x 240 voxels, so scans overlay voxel
  for voxel and no registration is done here;
- intensities are as scanned (not normalized across dates); ADC is in 1e-6 mm^2/s.

Nothing here prints or returns patient values. Loaders return paths, shapes, flags and
arrays for local computation; only aggregates ever leave the machine.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

# --- constants (justified in docs/METHODS.md, "Data used" and "Per-scan quality") ---
GRID_SHAPE: tuple[int, int, int] = (173, 240, 240)   # bundle README, "All in one space"
CONTRASTS: tuple[str, ...] = ("flair", "t1post", "adc")
EXTRA_CONTRASTS: tuple[str, ...] = ("fetpet",)
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_(flair|t1post|adc|fetpet)\.nii\.gz$")
RESECTION_DATE = "2023-12-28"   # docs/CASE.md: subtotal resection on 28 Dec 2023

MANIFEST_COLUMNS = ["file", "scan_date", "image", "site_or_note",
                    "brain_and_cavity_unchanged_by_face_removal"]
VIEWER_COLUMNS = ["date", "flair_signal_ml_broad_96th",
                  "flair_signal_ml_strict_99_5th", "cavity_ml"]
MASK_NAMES = ("brainmask", "intracranial_envelope")

# Per-scan quality caveats, as listed in the bundle README ("Rougher scans", "Diffusion").
QUALITY_FLAGS: dict[str, tuple[str, ...]] = {
    "2023-12-19": ("field_1p5T", "thick_slices_5mm", "outside_site"),
    "2024-01-26": ("low_res_flair",),
    "2025-12-09": ("low_res_flair",),
    "2026-08-10": ("petmr_fatsat_flair", "adc_from_dti"),
    "2026-11-04": ("field_1p5T", "postcontrast_fatsat_flair"),
}


def parse_scan_filename(name: str) -> tuple[str, str] | None:
    """Return (date, contrast) for a bundle scan file name, or None if it doesn't match."""
    m = FILENAME_RE.match(name)
    return (m.group(1), m.group(2)) if m else None


def index_scans(scans_dir: str | Path) -> pd.DataFrame:
    """One row per scan file: date, contrast, path. Sorted by date then contrast.

    Files that don't follow the naming pattern are ignored (and counted by the caller
    if it cares, by comparing against the manifest).
    """
    rows = []
    for p in sorted(Path(scans_dir).iterdir()):
        parsed = parse_scan_filename(p.name)
        if parsed:
            rows.append({"date": parsed[0], "contrast": parsed[1], "path": str(p)})
    df = pd.DataFrame(rows, columns=["date", "contrast", "path"])
    return df.sort_values(["date", "contrast"]).reset_index(drop=True)


def quality_flags(date: str) -> tuple[str, ...]:
    """Caveats for one scan date: the bundle's listed issues, plus pre_resection."""
    flags = list(QUALITY_FLAGS.get(date, ()))
    if date < RESECTION_DATE:          # ISO dates compare correctly as strings
        flags.append("pre_resection")
    return tuple(flags)


def scan_sessions(index: pd.DataFrame) -> pd.DataFrame:
    """One row per date with a path per contrast, completeness and quality flags.

    `complete` means FLAIR, T1 post-contrast and ADC are all present. `pre_resection`
    scans have no cavity yet, so cavity-based measurements don't apply to them.
    """
    core = index[index["contrast"].isin(CONTRASTS)]
    wide = core.pivot(index="date", columns="contrast", values="path")
    wide = wide.reindex(columns=list(CONTRASTS))
    wide.columns.name = None
    wide = wide.reset_index()
    wide["complete"] = wide[list(CONTRASTS)].notna().all(axis=1)
    wide["flags"] = wide["date"].map(lambda d: ";".join(quality_flags(d)))
    wide["n_flags"] = wide["date"].map(lambda d: len(quality_flags(d)))
    wide["pre_resection"] = wide["date"] < RESECTION_DATE
    return wide.sort_values("date").reset_index(drop=True)


def read_table(path: str | Path, required: list[str]) -> pd.DataFrame:
    """Read a CSV and fail loudly if any required column is missing."""
    df = pd.read_csv(path)
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"{Path(path).name}: missing columns {missing}")
    return df


def manifest_mismatches(index: pd.DataFrame, manifest: pd.DataFrame) -> dict[str, list[str]]:
    """File names listed in the manifest but not found on disk, and the reverse."""
    on_disk = {Path(p).name for p in index["path"]}
    listed = {Path(str(f)).name for f in manifest["file"]}
    return {"missing_on_disk": sorted(listed - on_disk),
            "not_in_manifest": sorted(on_disk - listed)}


def volume_shape(path: str | Path) -> tuple[int, ...]:
    """Grid shape from the NIfTI header only (no voxel data is read)."""
    import nibabel as nib
    return tuple(int(n) for n in nib.load(str(path)).shape)


def load_volume(path: str | Path, expected_shape: tuple[int, ...] = GRID_SHAPE) -> np.ndarray:
    """Voxel array as float32. Raises if the file isn't on the expected grid."""
    import nibabel as nib
    img = nib.load(str(path))
    if tuple(img.shape) != tuple(expected_shape):
        raise ValueError(f"{Path(path).name}: shape {img.shape}, expected {expected_shape}")
    return np.asarray(img.dataobj, dtype=np.float32)


def load_masks(masks_dir: str | Path,
               expected_shape: tuple[int, ...] = GRID_SHAPE) -> dict[str, np.ndarray]:
    """Brain mask and intracranial envelope as boolean arrays (voxel > 0)."""
    return {name: load_volume(Path(masks_dir) / f"{name}.nii.gz", expected_shape) > 0
            for name in MASK_NAMES}
