# Methods

Fill this in as you build, not at the end. A reviewer should be able to rerun the analysis from this file alone. Every number in `docs/FINDINGS.md` points at a section here.

## Research question

> One sentence. State what would count as a yes, a no, and an inconclusive result, before you look.

## Data used

| File | Folder | Version | sha256 | What it contributes |
|---|---|---|---|---|
| | | | | |

Checksums come from `otb.schema.sha256_file`. Record them so a reviewer can confirm they used the same files.

### Loading (`otb/mri.py`)

- Scan files are indexed by name, `<YYYY-MM-DD>_<contrast>.nii.gz`, with contrast in `flair`, `t1post` or `adc`. The FET PET (`fetpet`) is indexed but kept out of the per-date table.
- Every volume must sit on the bundle's grid, `GRID_SHAPE = 173 × 240 × 240` (1 mm, bundle README "All in one space"). The loader refuses anything else, so no silent resampling happens.
- The loader checks the scan folder against `manifest.csv` both ways and checks `viewer_volumes.csv` has a row for every date.
- Loader check on the real bundle (counts only): 61 files (20 FLAIR, 20 T1 post-contrast, 20 ADC, 1 FET PET). All 20 dates are complete, there are 0 manifest mismatches, the viewer dates match, and every file and both masks are on the expected grid.

### Per-scan quality

Every date carries flags, and every measurement will be reported next to them. Sources: the bundle README's "Rougher scans" and "Diffusion" sections, plus the resection date in `docs/CASE.md`.

| Flag | Meaning | Why it matters |
|---|---|---|
| `field_1p5T` | 1.5 T scanner (the rest are 3 T) | Different contrast and noise; ADC reads higher |
| `thick_slices_5mm` | 5 mm slices, resampled to 1 mm | Partial-volume blur can inflate or shrink bright regions |
| `outside_site` | Scanned outside UCSF | Different protocol |
| `low_res_flair` | Lower-resolution FLAIR | Same as thick slices, milder |
| `petmr_fatsat_flair` | PET-MRI sagittal fat-suppressed FLAIR | Reads brighter than neighbouring scans |
| `postcontrast_fatsat_flair` | FLAIR after contrast, fat-suppressed | Different contrast weighting |
| `adc_from_dti` | ADC computed from DTI, not the scanner map | Same trace ADC in principle; different processing |
| `pre_resection` | Before the 28 Dec 2023 surgery | No cavity yet, so cavity-based measures don't apply |

Six of the 20 dates carry at least one flag.

### Measurement (`otb/mri_measure.py`)

1. **Cavity.** "Envelope minus brain mask" holds the cavity, but also the ventricles and the fluid around the brain. Those come in left-right pairs; the cavity doesn't. So we keep non-brain voxels whose mirror image across the midline is solid brain (at least `CAVITY_MIRROR_ERODE_MM = 3` mm deep). Then we apply one opening and keep the largest piece. The masks are a single set in the 3 Feb 2026 space, so the cavity is a fixed anchor, not a per-date measurement.
2. **Regions.** The ROI is brain tissue within `ROI_DISTANCE_MM = 40` mm of the cavity, on the cavity's side, minus a `SURFACE_RIM_MM = 3` mm rim at the outer surface. Depth is measured from brain mask ∪ envelope, so tissue on the cavity wall is kept. The control region is the ROI's mirror image on the healthy side.
3. **Reference tissue.** This is brain on the healthy side at least `REFERENCE_DEPTH_MM = 15` mm deep, which is mostly white matter. Fluid is dropped per scan: voxels with ADC above `CSF_ADC_RATIO = 2.5` × a first-pass median. The cut-off is relative, so it scales with the scanner.
4. **Normalization.** Each scan's FLAIR and ADC are divided by their median over the reference tissue. A scanner that reads everything brighter cancels out; a unit test checks this.
5. **Numbers per scan.**
   - FLAIR-bright volume (mL) is the ROI voxels with normalized FLAIR > `FLAIR_RATIO_THRESHOLD = 1.8`. The same count on the mirror region is the control.
   - Relative ADC is the median ADC in the bright tissue ÷ the reference median. It isn't reported if fewer than 50 voxels qualify.

**Checks run on the real bundle (Step 3, before any results were written):**

| Check | Expected | Got |
|---|---|---|
| Cavity side | Right (reports: right frontotemporal) | Right |
| Cavity volume | Close to the viewer's 46.3 mL for the masks' date (the bundle README allows up to about 3 mL software difference) | 47.1 mL. Sweeping the mirror erosion from 2 to 4 mm gives 52 to 44 mL, so the anchor isn't fragile |
| All files on one grid | Same affine as the masks | Yes, all 61 |
| Healthy-side ADC reference | 700 to 800 on 3 T (bundle README); higher on the two 1.5 T dates | 692 to 787 on 3 T; 847 and 918 on the 1.5 T dates |
| Mirror region at the 1.8 cut-off | About 0 mL on every scan | At most 0.4 mL on all 20 scans |

**Choosing the cut-off.** We picked it with the control, not the outcome: 1.8 is the lowest ratio at which the healthy mirror region stays near zero on every scan. At 1.4 the mirror region shows a median of 28 mL of "bright" tissue, which is normal grey matter, so that cut-off measures protocol, not disease. At 1.6 it shows 2 mL. Results are reported at 1.6, 1.8 and 2.0.

**Agreement with the viewer's numbers.** Spearman ρ between our post-operative FLAIR-bright volume and the viewer's strict (99.5th) volume is about 0.4 over 18 scans. Both series fall after surgery through mid-2024 and then flatten. The viewer's method isn't documented, beyond the percentile names suggesting whole-image cut-offs, so we report the agreement and don't tune toward it.

## Processing steps

Number each step. For each: what goes in, what comes out, and the one-line reason for any choice.

1.
2.
3.

## Choices and thresholds

Every constant in the code appears here with its justification and what happens if you move it.

| Constant | Value | Why this value | Effect of changing it |
|---|---|---|---|
| | | | |

## Normalization

State what each measurement is normalized to and why. If measurements come from different machines, assays or assay versions, say how you made them comparable, or say plainly that you did not and kept them separate.

## Negative controls

A control states what should happen if the method works, and what actually happened.

| Control | What should happen if the method works | What happened | Passed |
|---|---|---|---|
| | | | |

Ideas that fit most analyses here:
- Shuffle labels (cell states, dates, groups) and confirm the effect disappears.
- Run the same pipeline on a part of the data where you expect no signal.
- Use a known-positive comparison where the answer is already established, and confirm the method recovers it.
- Hold out a timepoint or a block and check the result still holds.

## Sensitivity

Show the result under at least two reasonable alternative choices (a different threshold, a different normalization, a different subset). If it flips, say so in FINDINGS.md.

## What this cannot answer

Be explicit. The case's own caveats belong here: pre-treatment tissue only, two labs on different blocks, pooled peptide responses, assay changes mid-series, mixed scanner field strengths, RNA predating the diet.

## Reproduce it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-analyses.txt
# place the files listed above in data/private/ (not included in this repo)
python analyses/<name>/run.py
pytest -q
```

Outputs land in `results/` and `runs/<name>.ks.json`.
