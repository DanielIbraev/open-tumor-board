# Findings

Research prototype. Not medical advice. Data: Dan S. / openastrocytoma.com

Each claim below has its number, its uncertainty and its limits, and points at a section of `docs/METHODS.md` and a `Claim` id in `runs/02_mri_trend.ks.json`. The figure is `results/mri_trend.png`.

## Headline

Within 40 mm of the cavity, bright FLAIR tissue has crept up by about 1.8 mL a year since mid-2024 (95% interval 0.4 to 3.5), too slowly to show from one scan to the next, while ADC in the same area shows no trend. The healthy side drifts up too, at about a ninth of that rate, so part of the rise may come from the scans themselves. The papers add another possibility: radiation probably ended in the first half of 2024, at or shortly before where the trend starts, and FLAIR is known to swing for about 18 months after radiation.

## The cavity (c1)

The hole left by surgery measures 47.1 mL from the shared masks. The data lab's viewer gives 46.3 mL for the masks' scan and a median of 43.1 mL across all scans. It sits on the right, matching the reports.

## Bright FLAIR near the cavity (c2, c3)

After the steep fall in the first six months (surgery and radiation settling), the 12 clean scans from month 6 to month 29 show a slow rise: +1.8 mL a year around a median of 5.2 mL. The 95% interval, +0.4 to +3.5, doesn't include zero.

A single scan-to-scan change has to pass 4.1 mL before it stands out from measurement noise. The whole rise over 1.9 years is about 3.5 mL, a bit under that bar. That fits every report finding no progression, and it's also why the rise shows up only when all twelve are lined up.

## Water movement near the cavity (c4)

Relative ADC sits at about 1.04 (4% above healthy tissue) with no trend: −0.002 a year, interval −0.014 to +0.010. The two highest readings, 1.07 and 1.08, are on the two flagged 2026 scans (PET-MR with ADC from DTI, and a 1.5 T scan).

## Does it hold up (c5, c6, c7, c8)

We reran the trend eight times, changing one choice each time: the cut-off, the size of the region, when the trend starts, whether flagged scans count, and a cut-off corrected for each scan's overall brightness. The slope stays between +1.4 and +2.1 mL a year in all of them. Six of the eight still call it rising. The other two widen until the interval touches zero: the loose 1.6 cut-off, where grey matter starts to count, and starting at 240 days, which leaves only 10 scans. Dropping any one scan gives slopes from +1.5 to +2.5. One scan matters more than the rest: without the first settled scan (June 2024, the lowest value), the main interval runs from −0.02 to +2.86 and touches zero. Without it, the drift-checked measure (+0.62 to +3.02) and the version with the flagged scans (+0.51 to +3.04) still rise, but three of the other changed choices also reach zero (cut-off 2.0: −0.21 to +2.47; 30 mm ring: −0.21 to +2.71; 50 mm ring: −0.02 to +2.96). Computed from `results/mri_trend_scans.csv` by `app/widgets.py` (`without_first_scan`), with the analysis's own trend function. Figure 2 is `results/mri_trend_sensitivity.png`.

Shuffling the order of the scans 10,000 times gives a trend as steep as the real one 2.9% of the time (p = 0.029).

The scans as a whole haven't drifted brighter. The healthy side's median brightness is flat, and with each scan's cut-off corrected for it the rise near the cavity is +2.1 mL a year (95% 1.4 to 3.5, shuffle p = 0.008).

The data lab's own whole-brain volumes rank the scans loosely like ours across all 18 post-op scans (Spearman 0.41), but that comes from both falling after surgery; across the 12 settled scans the ranks don't agree (Spearman −0.08). Their slow trend also goes the other way (strict: −1.3 mL a year, interval includes zero; broad: −2.9, interval below zero). We think their cut-offs may be set per scan, which would hide a slow rise, but the bundle doesn't say. This is the first question for the data lab.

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

## What the papers say (h2, h3)

We checked 12 quotes from 9 papers against PubMed, and all 12 passed. The full list with our reading of each is `results/mri_trend_evidence.csv`, and the method is in `docs/METHODS.md`, "Literature check".

Can treatment change explain a slow rise (h2)? Possibly, and the papers changed how we read our own window. We leave it inconclusive.

The case summary says chemoradiation came first and ten cycles of temozolomide followed, ending in May 2025. So radiation probably ended in the first half of 2024, at or a few months before where our trend starts (six months after surgery). We don't have the exact date. A series of 16 low-grade gliomas found that FLAIR volume swings for the first 18 months or so after radiation and then levels off or shrinks (PMID 40814426). RANO 2.0 measures change from the scan after radiation, not after surgery, and treats the first 12 weeks after radiation as the main window for false progression (PMID 37774317). If so, much of our trend falls inside that 18-month period. Starting the trend later, at 240 days, keeps the slope (+1.7 mL a year) but leaves only 10 scans and an interval that includes zero, so our data alone can't tell the two readings apart.

Radiation damage to white matter shows up bright on FLAIR and kept progressing through three years of follow-up in one series (PMID 39126664). In that series, photon radiation also kept changing the untreated half of the brain, which could explain our failed healthy-side control without anything wrong with the scans. We don't know whether Dan had photon or proton radiation. A 2026 review warns that no single time rule fits every treatment, and Dan's course included immunotherapy (PMID 42762381). A 2026 case report describes an IDH-mutant astrocytoma on an IDH inhibitor that looked like progression on MRI and was not on re-resection (PMID 42535136).

Is following the whole series the better method (h3)? Yes, so we mark it supported. In the phase I trial of ivosidenib, volume gave steadier growth rates and better reader agreement than 2D measurement (PMID 34751786). The RANO 2.0 review recommends volume for lower-grade tumors (PMID 39011735), though RANO 2.0 itself keeps 2D as the main measure (PMID 37774317). A 2026 review says to judge a grade 2 IDH-mutant glioma by its trajectory instead of a single scan (PMID 42430039). One caution: FLAIR volumes differed significantly between AI tools on the same scans (PMID 41841145), which fits the gap between our numbers and the viewer's.

We found nothing on how ADC behaves near a treated cavity over years, nothing on FLAIR drift across years of changing 3 T protocols, and almost nothing on grade 4 IDH-mutant astrocytoma in particular.

## What happens next (c9)

The explanations make different predictions, so the next scans can test them. Radiation after-effects should level off; a continuing process keeps rising. One more scan can't tell those apart: it picks the right one 54% of the time. At Dan's usual pace of a scan every 8 weeks, about eight more scans (around January 2028) pick the right one 90% of the time, and six get to 80%. At the slower 12-week pace of the last two scans, six scans reach 90%, around March 2028. We wrote this down on 6 Dec 2026, before those scans exist, so it can be checked. The full plan, including how the open questions change it, is in [`RESEARCH_PLAN.md`](RESEARCH_PLAN.md).

## What this does not say

It doesn't say the tumor is growing. Bright FLAIR near a treated cavity is swelling, scarring, radiation change or tumor, and this method can't tell them apart. ADC shows no trend, but that's a weak clue: IDH-mutant tumors often keep a high ADC. The case summary says no MRI has shown progression, and the August 2026 FET PET showed no uptake, which is reassuring but not proof on its own. The rise is a measurement for the radiologists to look at, phrased as a question in `docs/OPEN_QUESTIONS.md`.
