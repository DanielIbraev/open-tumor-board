# Inputs: running this on another patient's scans

Research prototype. Not medical advice. Data for Dan's case: Dan S. / openastrocytoma.com.

There are two ways in. The first takes five minutes and needs only a table. The second runs the
whole measurement from the MRI files and needs the files prepared the way the case's data lab
prepared Dan's.

## 1. A table of volumes, in the Tracker tab

If the volumes are already measured (by a radiology report, a viewer or another tool), open the
**Tracker** tab, choose **Your table** under *Data*, set the surgery date and upload a CSV:

| column | required | what it holds |
|---|---|---|
| `date` | yes | scan date, `YYYY-MM-DD` (or `days_since_surgery` instead) |
| `volume_ml` | yes | the volume measured on that scan, in mL |
| `rough` | no | `yes` for a scan taken differently: another scanner, thicker slices, a PET-MR |
| `note` | no | a few words about the scan |

The Tracker has a template to download. Every row must use the same measurement. A change of method shows up
as a trend of its own. The table stays in the browser
session and is never saved. The trend, the checks and the next-scans estimate are the same
functions as the main analysis (`otb/mri_trend.py`). The healthy-side check and the
"change one choice" panel need the full pipeline, since a table has one measure only.

## 2. The full pipeline, from MRI files

`analyses/02_mri_trend/run.py` reads three things from `data/private/imaging/nifti/`. That folder
is gitignored. Raw MRI files never go in the repository.

| input | what it is | read by |
|---|---|---|
| `scans/YYYY-MM-DD_<contrast>.nii.gz` | one file per scan date and contrast: `flair`, `t1post`, `adc` (and optionally `fetpet`). All on one 1 mm grid of 173 × 240 × 240 voxels, aligned to each other | `otb.mri.index_scans`, `scan_sessions` |
| `masks/brainmask.nii.gz`, `masks/intracranial_envelope.nii.gz` | the brain, and the space inside the skull, on the same grid. Cavity = envelope minus brain | `otb.mri.load_masks`, `otb.mri_measure.regions` |
| `viewer_volumes.csv` | optional. The data lab's own FLAIR volumes per date, used only for the agreement check. Columns: `date`, `flair_signal_ml_broad_96th`, `flair_signal_ml_strict_99_5th`, `cavity_ml` | `otb.mri.read_table` |

The alignment and the masks are the hard part, and we didn't do them: the data lab supplied them
for Dan. For another patient, someone has to register every scan to one space and draw (or
compute) the brain mask before this pipeline can run.

Patient-specific settings to change, each a named constant:

- `RESECTION_DATE` in `otb/mri.py` and `SURGERY` in `analyses/02_mri_trend/forecast.py` and
  `app/tracker_core.py`: day 0.
- `QUALITY_FLAGS` in `otb/mri.py`: which scan dates are rougher, and why.
- `GRID_SHAPE` in `otb/mri.py`, if the grid differs.
- `TREATMENTS` in `analyses/02_mri_trend/run.py` and `app/widgets.py`: the markers on the charts.

Then:

```bash
python analyses/02_mri_trend/run.py
python analyses/02_mri_trend/evidence.py
python analyses/02_mri_trend/forecast.py
```

This writes `results/mri_trend_scans.csv`, one row per scan with every measure and its quality
flags. The Tracker reads that file, so it follows the new patient with no code change beyond
the constants above. The walkthrough tab is written about Dan, so its text would need rewriting.
`evidence.py` searches PubMed on public terms only and can be skipped for a first look.

Before sharing anything, keep to `docs/DATA_TERMS.md`: derived numbers only, never the scans.
