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

## Does it hold up (c5, c6)

The rise holds at the stricter cut-off 2.0 (+1.6 mL a year) and when the flagged scans are added back (+2.1). At the loose cut-off 1.6, grey matter starts to count and the interval spans zero.

The data lab's own whole-brain volumes rank the scans loosely like ours (Spearman 0.41), but their slow trend goes the other way (strict: −1.3 mL a year, interval includes zero; broad: −2.9, interval below zero). We think their cut-offs may be set per scan, which would hide a slow rise, but the bundle doesn't say. This is the first question for the data lab.

## Controls

| Control | Result |
|---|---|
| Mirror region on the healthy side, volume | Passed: at most 0.45 mL on every post-op scan |
| Mirror region on the healthy side, trend | Failed: +0.20 mL a year, interval excludes zero |
| Healthy-side relative ADC | Passed: median 1.002, no trend |

## What did not work

- The first cavity mask counted the ventricles and came out at 146 mL. Comparing each side of the brain with its mirror fixed it (47.1 mL).
- The first cut-off, 1.4, called 28 mL of normal grey matter "bright" on the healthy side. We moved to 1.8, chosen with the mirror control, before looking at any trend.
- The healthy-side trend control failed. We kept it in and report it.

## What this does not say

It doesn't say the tumor is growing. Bright FLAIR near a treated cavity is swelling, scarring, radiation change or tumor, and this method can't tell them apart. ADC, which tends to fall where cells pack tightly, hasn't moved. The reports call every scan stable, and the August 2026 FET PET showed no uptake. The rise is a measurement for the radiologists to look at, phrased as a question in `docs/OPEN_QUESTIONS.md`.
