# Methods

A reviewer should be able to rerun the analysis from this file alone. Every number in `docs/FINDINGS.md` points at a section here and at a `Claim` in `runs/02_mri_trend.ks.json`.

## Research question

Across 20 aligned MRI scans from different machines, does the bright FLAIR volume or the relative ADC near the surgical cavity change by more than the measurement can resolve? Before looking, we set the calls: a trend whose 95% interval excludes zero is "rising" or "falling", one whose interval includes zero is "no trend found", and the healthy-side mirror region has to read near zero for any of it to count.

## Data used

All from the MRI bundle (`2 Imaging/nifti`), kept in `data/private/` and never committed. The run pins them with two combined sha256 digests (one over the 61 scan files, one over the two masks), recorded in the run JSON. The digests are built from per-file hashes so the file names, which carry scan dates, stay out of the output.

| File | What it contributes |
|---|---|
| `scans/<date>_{flair,adc,t1post}.nii.gz` | The images, one 1 mm grid |
| `masks/brainmask.nii.gz`, `masks/intracranial_envelope.nii.gz` | Brain and brain-plus-cavity, for the cavity and the regions |
| `viewer_volumes.csv` | The data lab's own per-scan volumes, as a comparison |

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

Five of the 20 dates carry at least one flag.

### Measurement (`otb/mri_measure.py`)

1. Cavity. "Envelope minus brain mask" holds the cavity, but also the ventricles and the fluid around the brain. Those come in left-right pairs; the cavity doesn't. So we keep non-brain voxels whose mirror image across the midline is solid brain (at least `CAVITY_MIRROR_ERODE_MM = 3` mm deep). Then we apply one opening and keep the largest piece. The masks are a single set in the 3 Feb 2026 space, so the cavity is a fixed anchor, not a per-date measurement.
2. Regions. The ROI is brain tissue within `ROI_DISTANCE_MM = 40` mm of the cavity, on the cavity's side, minus a `SURFACE_RIM_MM = 3` mm rim at the outer surface. Depth is measured from brain mask ∪ envelope, so tissue on the cavity wall is kept. The control region is the ROI's mirror image on the healthy side.
3. Reference tissue. This is brain on the healthy side at least `REFERENCE_DEPTH_MM = 15` mm deep, which is mostly white matter. Fluid is dropped per scan: voxels with ADC above `CSF_ADC_RATIO = 2.5` × a first-pass median. The cut-off is relative, so it scales with the scanner.
4. Normalization. Each scan's FLAIR and ADC are divided by their median over the reference tissue. A scanner that reads everything brighter cancels out; a unit test checks this.
5. Numbers per scan:
   - FLAIR-bright volume (mL) is the ROI voxels with normalized FLAIR > `FLAIR_RATIO_THRESHOLD = 1.8`. The same count on the mirror region is the control.
   - Relative ADC is the median ADC over the whole ROI, divided by the reference median, with fluid dropped by the same 2.5× rule. The figure shows this one. We also store it for the bright voxels only (`radc_bright`), which isn't reported when fewer than 50 voxels qualify.

Checks run on the real bundle in Step 3, before any results were written:

| Check | Expected | Got |
|---|---|---|
| Cavity side | Right (reports: right frontotemporal) | Right |
| Cavity volume | Close to the viewer's 46.3 mL for the masks' date (the bundle README allows up to about 3 mL software difference) | 47.1 mL. Sweeping the mirror erosion from 2 to 4 mm gives 52 to 44 mL, so the anchor isn't fragile |
| All files on one grid | Same affine as the masks | Yes, all 61 |
| Healthy-side ADC reference | 700 to 800 on 3 T (bundle README); higher on the two 1.5 T dates | 692 to 787 on 3 T; 847 and 918 on the 1.5 T dates |
| Mirror region at the 1.8 cut-off | About 0 mL on every scan | At most 0.45 mL on all 20 scans |

### Choosing the cut-off

We picked it with the control, not the outcome: 1.8 is the lowest ratio at which the healthy mirror region stays near zero on every scan. At 1.4 the mirror region shows a median of 28 mL of "bright" tissue, which is normal grey matter, so that cut-off measures protocol, not disease. At 1.6 it shows 2 mL. Results are reported at 1.6, 1.8 and 2.0.

### Agreement with the viewer's numbers

Spearman ρ between our post-operative bright FLAIR volume and the viewer's strict (99.5th) volume is 0.41 over 18 scans (0.31 against the broad one). Both fall steeply after surgery. After that they part: ours drifts up slowly and the viewer's drifts down slowly (see the trend section). The bundle doesn't say how the viewer's cut-offs are set. If they are percentiles of each scan's own brain, a fixed share of voxels counts as bright on every scan, which would hide a slow rise. We report the gap and don't tune toward either series.

### Trend and the smallest real change (`otb/mri_trend.py`)

1. Time is days since the 28 Dec 2023 surgery. No calendar dates go into the outputs.
2. Scans in the first `SETTLE_DAYS = 180` days are shown but not trended. Surgery, then radiation with temozolomide, swell and scar the area for months, and the steep early fall in the figure is that settling. Six months is our choice, and it is an open question for the radiologists.
3. The main scan set is the settled scans with no quality flag: 12 scans over 1.9 years. The sensitivity set adds the 3 flagged settled scans (15 scans, 2.4 years).
4. The trend is the Theil-Sen slope (the median of all pairwise slopes), with its 95% interval from `scipy.stats.theilslopes`. With 12 points, one odd scan can't drag it the way it drags a least-squares line.
5. The smallest real change (MDC95) is 1.96 × 1.4826 × the median absolute deviation of the differences between consecutive scans. A difference between two scans carries the error of both, so this is the 95% bar for one scan-to-scan step. Real change between scans also lands in the differences, so the bar is, if anything, too high.
6. `change_vs_noise` is the whole drift over the window (slope × years) divided by that bar. Below 1, the drift is smaller than one comparison of two scans can reliably show, so it shows clearly only across the series. A single pair can still pass the bar by chance plus drift: in the main series 5 of 66 pairs do, all of them pairs with the first settled scan.

| Constant | Value | Why | If you move it |
|---|---|---|---|
| `ROI_DISTANCE_MM` | 40 | Covers the cavity wall and the tissue around it on one side | Bigger mixes in more distant tissue |
| `REFERENCE_DEPTH_MM` | 15 | Deep enough to be mostly white matter | Shallower adds grey matter and noise |
| `CSF_ADC_RATIO` | 2.5 | Fluid ADC runs about 3× tissue | Lower starts dropping tissue |
| `FLAIR_RATIO_THRESHOLD` | 1.8 (also 1.6, 2.0) | Lowest cut-off where the mirror reads near 0 mL | See "Choosing the cut-off" |
| `SETTLE_DAYS` | 180 | Leaves out early surgical and radiation change | Shorter pulls the trend down, since early scans are high |

## Negative controls

| Control | What should happen if the method works | What happened | Passed |
|---|---|---|---|
| Mirror region, volume | Near 0 mL on every post-op scan | At most 0.45 mL, median 0.13 mL | Yes |
| Mirror region, trend | No trend | Rising, +0.20 mL a year (95% +0.05 to +0.31), about 11% of the rate near the cavity | No |
| Healthy-side relative ADC | Close to 1.0, no trend | Median 1.002, no trend found | Yes |
| Shuffled scan order | Shuffled trends centre on zero; a real rise sits outside most of them | Middle 95% of shuffles from −1.69 to +1.69 mL a year, centred on zero; the real order (+1.83) is steeper than 97% of them | Yes |

The failed control matters. The healthy side should not drift at all, and it drifts up a little. Its rise is small in millilitres but steady: shuffling its scan order gives a trend that steep only 0.1% of the time. So we checked whether the scans as a whole read brighter over time (next section). They don't. The healthy side's rise sits in its brightest few voxels, and we can't say what those are from the data we have. It is about a ninth of the rise near the cavity, so it can't explain the whole rise.

### Drift check

If the scanner or the processing slowly made ordinary tissue read brighter, the plain cut-off would count more voxels on both sides over time. To test that, we take the median normalized FLAIR of the mirror region on each scan. That median has no trend: −0.006 a year (95% −0.021 to +0.006), around 1.012. As a correction anyway, we scale each scan's cut-off by its mirror median divided by the typical post-op mirror median, then recount (`drift_corrected` in `run.py`). Near the cavity the rise stays at +2.1 mL a year (95% +1.4 to +3.5). On the healthy side the scaled cut-off doesn't remove the small rise (+0.22), which is how we know it lives in the bright tail, not in the overall level.

### Shuffle test (`otb/mri_trend.shuffle_test`)

The scan days stay fixed and the measured values are shuffled among them 10,000 times (seed 0). Each shuffle gets the same Theil-Sen slope. The p value is the share of shuffles at least as steep as the real order, either direction. This assumes the scans are interchangeable when nothing is changing. Scans close in time may be a little more alike than that, which would make p slightly too small.

| Series | Real slope (mL a year) | p |
|---|---|---|
| Near the cavity | +1.83 | 0.029 |
| Near the cavity, drift-corrected cut-off | +2.13 | 0.008 |
| Healthy side | +0.20 | 0.001 |

## Sensitivity

Each row changes one thing from the main analysis (cut-off 1.8, 40 mm region, trend from 180 days, unflagged scans). Figure 2 (`results/mri_trend_sensitivity.png`) draws all of them, and `results/mri_trend_sensitivity.csv` has the numbers.

| Choice changed | Bright FLAIR trend (mL a year, 95%) | Call |
|---|---|---|
| Main analysis | +1.8 (+0.4 to +3.5) | rising |
| Cut-off 1.6 | +1.4 (−3.1 to +5.5) | no trend found |
| Cut-off 2.0 | +1.6 (+0.3 to +2.5) | rising |
| Region 30 mm | +1.7 (+0.3 to +3.3) | rising |
| Region 50 mm | +1.8 (+0.6 to +3.5) | rising |
| Trend from 90 days (13 scans) | +1.7 (+0.4 to +2.9) | rising |
| Trend from 240 days (10 scans) | +1.7 (−0.02 to +3.6) | no trend found |
| Flagged scans added (15 scans) | +2.1 (+1.1 to +3.3) | rising |
| Cut-off scaled to the healthy side | +2.1 (+1.4 to +3.5) | rising |
| Each scan dropped once | +1.5 to +2.5 (range of 12 slopes) | slope positive every time; without the first settled scan the interval reaches zero (−0.02 to +2.86) |

The slope barely moves, between +1.4 and +2.1 in every row. What changes is the width of the interval. At the loose 1.6 cut-off ordinary grey matter starts to count as bright (the mirror region reads a median of 2.1 mL there, up to 6.8 mL), the smallest real change nearly triples to 11 mL, and the interval spans zero. Starting at 240 days leaves 10 scans, and the interval just touches zero. One scan matters more than the rest: without the first settled scan (June 2024, the lowest) the interval reaches zero, so the result leans on it. `app/widgets.py` (`without_first_scan`) computes this.

## Literature check (`analyses/02_mri_trend/evidence.py`)

Our result rests on two ideas, and we checked both against published work. h2: a slow rise in bright FLAIR near a treated cavity, with flat ADC, can come from treatment change instead of tumor. h3: following volume across the whole series catches slow change better than comparing two scans at a time. h1, that the region is stable, is about Dan's scans only, so it gets no papers.

We ran 9 PubMed searches on public terms only (disease, imaging and drug names). They returned 53 records. We read the abstracts that were on topic and picked one or two sentences from each that bear on h2 or h3. Each quote then went through `otb/evidence/pubmed.py`. esummary confirms the PMID exists, efetch pulls the abstract, and the quote has to appear in it word for word, ignoring case and spacing. A quote that fails is dropped and counted. All 12 quotes from 9 papers passed. To make sure the check can fail, we gave it an altered quote and a made-up PMID, and it rejected both. `tests/test_mri_evidence.py` tests the dropping logic offline.

The label on each quote (SUPPORT, PARTIAL or REFUTE) is our own reading of the abstract. Each one sits next to the quote and a one-line reason in `results/mri_trend_evidence.csv`, so a reviewer can disagree with any line. The study design comes from PubMed's own publication types. PubMed tags the case report and the retrospective series only as "Journal Article", so they show as OTHER.

Some questions found nothing we could use, and we report them as gaps. No paper follows ADC in the non-enhancing region after treatment of IDH-mutant astrocytoma. No paper measures how FLAIR volume drifts when one patient is scanned for years on changing 3 T protocols. Most of the papers we did find are on grade 2 and 3 tumors, while Dan's is grade 4 and his treatment included immunotherapy and Optune. And the case summary doesn't give the date radiation ended, so we can't line our trend window up exactly with the post-radiation periods these papers describe.

PubMed changes over time, so a search run later can return different records. The quotes are fixed in the script, and every rerun checks each one again.

## Next scans (`analyses/02_mri_trend/forecast.py`)

The two leading explanations predict different futures. Radiation after-effects should level off: published volumetric series see FLAIR changes settle about 1.5 years after radiation (PMID 40814426), and white-matter change after photon radiation kept progressing through three years of follow-up in one series (PMID 39126664). A continuing process keeps rising. So we write down, before the scans exist, how long it takes to tell those two paths apart.

- Both paths start at today's level: the trend line read at the latest scan (4 Nov 2026), 7.9 mL. One keeps rising at the measured +1.83 mL a year; the other stays flat.
- Per-scan noise comes from the smallest real change: MDC95 = 1.96 × √2 × SD, so SD = 4.09 / 2.77 = 1.48 mL.
- Scans arrive at the usual interval, the median gap between post-settling scans: 56 days.
- After k scans, choosing whichever path sits closer to them is right with probability Φ(D / 2SD), where D is the root-sum-square of the gaps between the paths at those k scans (`otb.mri_trend.tell_apart`).

Result (claim c9, `results/mri_trend_forecast.csv`): one more scan picks the right path 54% of the time, barely better than a coin. Six more scans reach 80%, eight reach 90%, which at this pace is around January 2028. If the true slope is at the slow end of its 95% range (+0.41) it takes 22 scans; at the fast end (+3.51), 5.

Assumptions, each of which makes this an estimate of when rather than a promise: the noise stays the same, future scans stay on the matched 3 T protocol, the starting level is known, and the course follows one of the two simple paths rather than bending in between. The two flagged 2026 scans (8.2 and 9.8 mL) both sit above the line; if the data lab can match them to the usual protocol (open question 3), they count now instead of waiting.

## What this cannot answer

- What the bright tissue is. FLAIR is bright in swelling, scarring, radiation change and tumor alike. We measure how much, not what.
- Anything about the 1.5 T and PET-MR scans beyond their flag. They are normalized like the others, but their contrast differs in ways one ratio can't fix.
- Exact treatment timing. The case gives months, so the markers on the figure are approximate.
- Tumor activity. The August 2026 FET PET showed no uptake (`docs/CASE.md`). We didn't use the PET.

## Reproduce it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-analyses.txt
# place the files listed above in data/private/ (not included in this repo)
python analyses/02_mri_trend/run.py
python analyses/02_mri_trend/evidence.py   # needs internet; run after run.py
python analyses/02_mri_trend/forecast.py   # no data needed; run last
pytest -q
```

Outputs land in `results/` (`mri_trend_scans.csv`, `mri_trend_summary.csv`, `mri_trend.png`, `mri_trend_evidence.csv`, `mri_trend_forecast.csv`) and `runs/02_mri_trend.ks.json`. `run.py` rewrites the knowledge state from scratch, so rerun `evidence.py` and then `forecast.py` after it. The run takes under a minute on a laptop.
