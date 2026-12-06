# Findings

Research prototype. Not medical advice. Data: Dan S. / openastrocytoma.com

Each claim below has its number, its uncertainty and its limits, and points at a section of `docs/METHODS.md` and a `Claim` id in `runs/02_mri_trend.ks.json`. The figure is `results/mri_trend.png`.

## Headline

Within 40 mm of the cavity, bright FLAIR tissue has crept up by about 1.8 mL a year since mid-2024 (95% interval 0.4 to 3.5), too slowly to show between any two scans, while ADC in the same area hasn't changed. The healthy side drifts up too, at about a ninth of that rate, so part of the rise may come from the scans themselves.

## The cavity (c1)

The hole left by surgery measures 47.1 mL from the shared masks. The data lab's viewer gives 46.3 mL for the masks' scan and a median of 43.1 mL across all scans. It sits on the right, matching the reports.

## Bright FLAIR near the cavity (c2, c3)

After the steep fall in the first six months (surgery and radiation settling), the 12 clean scans from month 6 to month 29 show a slow rise: +1.8 mL a year around a median of 5.2 mL. The 95% interval, +0.4 to +3.5, doesn't include zero.

A single scan-to-scan change has to pass 4.1 mL before it stands out from measurement noise. The whole rise over 1.9 years is about 3.5 mL, a bit under that bar. That's why a reader comparing each new scan with the last would call them stable, and also why it shows up when all twelve are lined up.

## Water movement near the cavity (c4)

Relative ADC sits at about 1.04 (4% above healthy tissue) with no trend: −0.002 a year, interval −0.014 to +0.010. The two highest readings, 1.07 and 1.08, are on the two flagged 2026 scans (PET-MR with ADC from DTI, and a 1.5 T scan).

## Does it hold up (c5, c6, c7, c8)

We reran the trend eight times, changing one choice each time: the cut-off, the size of the region, when the trend starts, whether flagged scans count, and a cut-off corrected for each scan's overall brightness. The slope stays between +1.4 and +2.1 mL a year in all of them. Six of the eight still call it rising. The other two widen until the interval touches zero: the loose 1.6 cut-off, where grey matter starts to count, and starting at 240 days, which leaves only 10 scans. Dropping any one scan gives slopes from +1.5 to +2.5, so no single scan carries it. Figure 2 is `results/mri_trend_sensitivity.png`.

Shuffling the order of the scans 10,000 times gives a trend as steep as the real one 2.9% of the time (p = 0.029).

The scans as a whole haven't drifted brighter. The healthy side's median brightness is flat, and with each scan's cut-off corrected for it the rise near the cavity is +2.1 mL a year (95% 1.4 to 3.5, shuffle p = 0.008).

The data lab's own whole-brain volumes rank the scans loosely like ours (Spearman 0.41), but their slow trend goes the other way (strict: −1.3 mL a year, interval includes zero; broad: −2.9, interval below zero). We think their cut-offs may be set per scan, which would hide a slow rise, but the bundle doesn't say. This is the first question for the data lab.

## Controls

| Control | Result |
|---|---|
| Mirror region on the healthy side, volume | Passed: at most 0.45 mL on every post-op scan |
| Mirror region on the healthy side, trend | Failed: +0.20 mL a year, interval excludes zero |
| Healthy-side relative ADC | Passed: median 1.002, no trend |
| Shuffled scan order | Passed: shuffled trends centre on zero, and the real one is steeper than 97% of them |

## What did not work

- The first cavity mask counted the ventricles and came out at 146 mL. Comparing each side of the brain with its mirror fixed it (47.1 mL).
- The first cut-off, 1.4, called 28 mL of normal grey matter "bright" on the healthy side. We moved to 1.8, chosen with the mirror control, before looking at any trend.
- The healthy-side trend control failed. Its rise is tiny (0.2 mL a year) but steady, shuffle p = 0.001. It isn't the scans getting brighter overall, since the healthy side's median is flat. It sits in the brightest few voxels on that side, and we can't tell what they are. It's a question for the data lab now.

## What this does not say

It doesn't say the tumor is growing. Bright FLAIR near a treated cavity is swelling, scarring, radiation change or tumor, and this method can't tell them apart. ADC, which tends to fall where cells pack tightly, hasn't moved. The reports call every scan stable, and the August 2026 FET PET showed no uptake. The rise is a measurement for the radiologists to look at, phrased as a question in `docs/OPEN_QUESTIONS.md`.
