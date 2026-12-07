<p align="center">
  <img src="assets/banner.svg" alt="An engraved drawing of a brain with lettered lobes, a scan plane sweeping through it, the title Parallax, and twenty dots for twenty scans" width="100%">
</p>

> [!WARNING]
> Research prototype, not medical advice. Anything we find goes to Dan's family through the hack organizers, as a question for his doctors. Data: Dan S. / [openastrocytoma.com](https://openastrocytoma.com)

## What this is

**Parallax** is how astronomers spot a tiny shift: compare views taken at different times. We do the same with one patient's 20 brain MRIs.


Dan has a brain tumor. Surgeons removed most of it in December 2023, and he has had several treatments since. Every few months he gets an MRI, a radiologist compares it with earlier scans, and so far no report has found progression.

He shared his data publicly so other people could work on it. We took one of the questions he asked: his 20 scans came from different machines with different settings, so is a change between two scans real, or is it the machine? We measure every scan the same way, against healthy tissue from the same scan, and work out how big a change has to be before you can believe it.

## What we found

<p align="center">
  <img src="assets/result.svg" alt="Chart of bright FLAIR volume near the surgical cavity across 20 scans: high after surgery, low by six months, then rising slowly at about 1.8 mL a year. A ledger of five checks sits beside it." width="100%">
</p>

Around the hole left by surgery, the amount of tissue that looks bright on FLAIR (the setting where swelling and scarring show up) fell fast for six months after the operation. Since then it has crept up by about 1.8 mL a year. The uncertainty runs from 0.4 to 3.5 mL a year. That misses zero, but only just: leave out the first settled scan and it reaches zero.

That rise is too slow to see from one scan to the next. A single scan-to-scan change has to pass 4.1 mL before it stands out from the noise, and no step between neighbouring settled scans does, which fits every report finding no progression. The rise only shows when all twelve settled scans are lined up.

Water movement in the same area (ADC) shows no trend. That's a weak clue: ADC tends to drop where cells pack tightly, but IDH-mutant tumors like Dan's often keep a high ADC anyway.

This doesn't say the tumor is growing. Bright FLAIR near a treated cavity can be swelling, scar, radiation damage or tumor, and this method can't tell which. It's a measured question for the radiologists, and the full wording is in [`docs/OPEN_QUESTIONS.md`](docs/OPEN_QUESTIONS.md).

## What happens next

The explanations predict different futures, so the coming scans can test them. If it's radiation after-effects, the rise should level off; if it's something that keeps going, it keeps rising. One more scan can't tell those apart (it picks right 54% of the time). About eight more, at Dan's usual pace of one every 8 weeks, pick the right one 90% of the time, around January 2028 (at the slower 12-week pace of the last two scans, six scans, around March 2028). That assumes the two simple paths are the real choices. We wrote that down before those scans exist. The plan, and how each open question would change it, is in [`docs/RESEARCH_PLAN.md`](docs/RESEARCH_PLAN.md).

## What the papers say

We checked 12 quotes from 9 PubMed papers, each one confirmed word for word against its abstract ([`results/mri_trend_evidence.csv`](results/mri_trend_evidence.csv)). Two of them changed how we read our own result. In a series of low-grade gliomas, FLAIR swung for about 18 months after radiation before it settled (PMID 40814426), and RANO 2.0 measures change from the scan after radiation, not after surgery (PMID 37774317). Dan's radiation probably ended in the first half of 2024 (we don't have the date), at or a few months before where our trend starts, so part of the rise may be the brain still settling after radiation. Another paper found that photon radiation kept changing the untreated side of the brain through three years of follow-up (PMID 39126664), which could explain our failed healthy-side check. The papers also back the method: volume is steadier than flat 2D measurement (PMID 34751786), and a 2026 review says to judge these tumors by their trajectory rather than a single scan (PMID 42430039). Both points went onto the list of questions for the care team.

## How it works

<p align="center">
  <img src="assets/how-it-works.svg" alt="Five engraved figures: twenty scans, one grid, dividers measuring, a balance comparing the two sides of the brain, and a small chart" width="100%">
</p>

| Measure | What it means | Colour |
|---|---|---|
| Bright tissue (FLAIR) | Millilitres of bright tissue within 40 mm of the cavity | oxblood |
| Density (ADC) | How freely water moves there, compared with healthy tissue. Tightly packed cells slow it and swelling speeds it up, but it's a weak clue in IDH-mutant tumors | indigo |
| Scan quality | Older machine, thick slices or unusual settings. These scans get an ochre ring | ochre |

## Checking our own work

<p align="center">
  <img src="results/mri_trend_sensitivity.png" alt="Figure 2: the trend redone under eight alternative choices, all between +1.4 and +2.1 mL a year, and a histogram of 10,000 shuffled scan orders with the real trend in the far tail" width="100%">
</p>

We reran the trend eight times, each time changing one choice: the brightness cut-off, the size of the region, when the trend starts, whether the lower-quality scans count, and a cut-off corrected for each scan's overall brightness. The slope stays between 1.4 and 2.1 mL a year every time. In two of the eight the uncertainty widens enough to include zero. Dropping any single scan keeps the slope between 1.5 and 2.5 mL a year, but one scan matters more than the rest: without the first settled scan (June 2024, the lowest), the main range reaches zero. The drift-checked measure and the version with the lower-quality scans still rise without it. The next scans decide it.

Then we shuffled the order of the scans 10,000 times. A shuffled order gives a trend as steep as the real one 2.9% of the time.

We also ran the same measurement on the mirror-image spot in the healthy half of the brain, where nothing should be happening. It reads near zero on every scan (0.45 mL at most), but it creeps up too, at about a ninth of the rate near the cavity. We count that as a failed check. The healthy side's overall brightness is flat, so the scans aren't simply getting brighter; the creep is in its brightest few voxels. Whether the image processing changed is one of our questions for the data lab.

The data lab's own whole-brain numbers fall after surgery like ours, but across the settled scans the two don't line up, and their slow trend goes down. We don't know how their cut-offs are set, and that's on the list of questions too.

The method caught two of our own mistakes on the way. The first version found a cavity three times too big because it counted the brain's normal fluid spaces. The healthy-side check also showed that our first brightness cut-off was counting normal grey matter. Both fixes are written up in [`docs/METHODS.md`](docs/METHODS.md), and all the numbers are in [`docs/FINDINGS.md`](docs/FINDINGS.md).

## Where it stands

- [x] Repo, privacy guards, tests
- [x] Question picked and written down ([`docs/CASE.md`](docs/CASE.md))
- [x] Scan loader, tested on fake data
- [x] Measurements, tested on fake brains with known answers
- [x] Full run on all 20 scans: table, figure, trend, controls ([`results/`](results/), [`runs/02_mri_trend.ks.json`](runs/02_mri_trend.ks.json))
- [x] Methods, findings and open questions written up
- [x] Shuffle test, drift check and the sensitivity figure
- [x] Literature check: 12 quotes from 9 papers, all verified ([`docs/METHODS.md`](docs/METHODS.md#literature-check-analyses02_mri_trendevidencepy))
- [x] A demo page you can click through, with a live chart that recomputes the trend when you change a choice ([`app/streamlit_app.py`](app/streamlit_app.py))
- [x] Demo page hosted on Streamlit Community Cloud (password, shared with reviewers)
- [x] A Tracker tab that runs the same analysis as a tool: pick the measure, start date and scans, add a made-up next scan, see the checks, and download a one-page report. It also takes another patient's table of volumes ([`app/tracker.py`](app/tracker.py), [`docs/INPUTS.md`](docs/INPUTS.md))
- [x] A written prediction for the next scans, and a research plan ([`docs/RESEARCH_PLAN.md`](docs/RESEARCH_PLAN.md))
- [ ] Expert check of our region on two or three scans
- [ ] Validation on public longitudinal glioma datasets

<details>
<summary>Words you'll run into</summary>

| Word | Meaning |
|---|---|
| Astrocytoma | A kind of brain tumor. Dan's is "IDH-mutant, grade 4" |
| MRI | A brain scan made with magnets |
| FLAIR | An MRI setting where swelling, scarring and tumor all show up bright |
| ADC | An MRI map of how freely water moves. Low means tightly packed cells |
| Cavity | The hole left where the tumor was removed |
| 1.5 T / 3 T | Magnet strength. Different machines make the same brain look a bit different |
| Negative control | A test where the right answer is "nothing happened", to catch a broken tool |

</details>

<details>
<summary>Run it yourself</summary>

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-analyses.txt
cp scripts/check_no_private.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# put the MRI bundle listed in docs/CASE.md into data/private/ (it is not in this repo)
pytest -q
python analyses/02_mri_trend/run.py      # under a minute; writes results/ and runs/
python analyses/02_mri_trend/evidence.py # needs internet; rechecks every citation
python analyses/02_mri_trend/forecast.py # what the next scans should show, and when we'll know
python assets/src/make_art.py            # redraws the three plates
streamlit run app/streamlit_app.py       # the demo page and the Tracker, from results/ only
```

The data is published by Dan at [openastrocytoma.com](https://openastrocytoma.com).

</details>

<details>
<summary>What's in the repo</summary>

```
analyses/02_mri_trend/run.py   the whole analysis, one command
analyses/02_mri_trend/evidence.py  the literature check, every quote verified on PubMed
otb/mri.py                     finds and loads the scans, flags the rough ones
otb/mri_measure.py             cavity, swelling, density, mirror side
otb/mri_trend.py               trend, smallest real change, verdict
otb/evidence/pubmed.py         PubMed search and the word-for-word quote check
app/streamlit_app.py           the demo page: password, then two tabs; reads results/ and runs/ only
app/story.py                   tab 1, the walkthrough of the finding
app/tracker.py, tracker_core.py  tab 2, the Tracker (live recompute, report export, upload)
results/                       the derived table, trend summary and figure
runs/02_mri_trend.ks.json      every claim with its numbers, controls, open questions
tests/                         fake data and fake brains only
docs/                          question, method, findings, open questions, style guide
assets/                        the plates, drawn by assets/src/make_art.py
scripts/                       the guard that stops patient files being committed
```

</details>

<details>
<summary>How we handle Dan's data</summary>

- MRI files and genetic data never go on GitHub. A check runs before every commit and blocks them.
- We only publish summary numbers and charts, never scan images.
- Nothing about Dan gets sent to an AI service or any other website.
- We don't contact his doctors. Results go to the family through the organizers.

Full terms: [`docs/DATA_TERMS.md`](docs/DATA_TERMS.md)

</details>

---

<p align="center">
  <sub>Data: Dan S. / <a href="https://openastrocytoma.com">openastrocytoma.com</a> · Made by <a href="https://github.com/DanielIbraev">Daniel Ibraev</a> at Sundai Hack 153 with Research to the People</sub>
</p>
