# Data shapes

Column names, dtypes and row counts of the tabular files used. No values. Produced with `otb.tables.headers_only` and `describe_shape` so loaders can be written without reading patient data.

Problem: MRI over time (`analyses/02_mri_trend`). Files live in `data/private/` (gitignored).

| File | Rows | Columns (dtype) |
|---|---|---|
| `imaging/nifti/manifest.csv` | 61 | `file` (str), `scan_date` (str), `image` (str), `site_or_note` (str), `brain_and_cavity_unchanged_by_face_removal` (str) |
| `imaging/nifti/viewer_volumes.csv` | 20 | `date` (str), `flair_signal_ml_broad_96th` (float), `flair_signal_ml_strict_99_5th` (float), `cavity_ml` (float) |
| `Timeline_Dan-S_2023-12_to_2026-12.csv` | 90 | `date` (str), `end_date` (str), `date_precision` (str), `cancer` (str), `category` (str), `event` (str), `details` (str), `source` (str) |

## Imaging (not tabular, shapes from the bundle README)

- `imaging/nifti/scans/<date>_{flair,t1post,adc}.nii.gz`: 20 dates × 3 contrasts, plus `2026-08-10_fetpet.nii.gz` (61 files, matching the manifest's 61 rows).
- All on one 1 mm grid, 173 × 240 × 240 voxels, in the space of the 3 Feb 2026 FLAIR.
- ADC in 10⁻⁶ mm²/s. FLAIR and T1 intensities are as scanned, not normalized across dates.
- `imaging/nifti/masks/`: `brainmask`, `intracranial_envelope` (cavity filled), `kept_region_face_removal`.
- The viewer's two FLAIR columns suggest percentile cut-offs (96th and 99.5th); confirm against the bundle README before relying on that.
