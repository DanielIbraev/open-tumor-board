<p align="center">
  <img src="assets/banner.svg" alt="An engraved drawing of a brain with lettered lobes, the title open-tumor-board, and twenty dots for twenty scans" width="100%">
</p>

> [!WARNING]
> **Research prototype, not medical advice.** Anything we find goes to Dan's family through the hack organizers, as a question for his doctors. Data: **Dan S. / [openastrocytoma.com](https://openastrocytoma.com)**

## What this is

Dan has a brain tumor. Surgeons took out most of it in December 2023, and he's been through several treatments since. Every few months he gets an MRI, and a radiologist looks at it and writes up whether anything changed. So far, no.

He put all of his data online so people could work on it. We took one of the questions he asked.

**The question.** His 20 scans came from several different machines with different settings. A brighter scan might mean the tissue changed, or it might just mean a different machine. We measure every scan the same way and work out how big a change has to be before you can believe it.

<p align="center">
  <img src="assets/how-it-works.svg" alt="Five engraved figures: twenty scans, one grid, measuring, a balance comparing the two sides of the brain, and a small chart" width="100%">
</p>

## What we measure

| Measurement | What it means | Colour |
|---|---|---|
| **Swelling** (FLAIR) | How much bright, irritated tissue sits around the spot where the tumor was removed, in millilitres | oxblood |
| **Density** (ADC) | How tightly packed the cells are. Tumor packs tight; plain swelling doesn't | indigo |
| **Scan quality** | Older machine, thick slices or unusual settings. These scans get a ring and a warning | ochre |

## How we try to break it

A chart on its own proves nothing, so we test it on cases where we already know what should happen.

- **The healthy side.** We run the same measurement on the mirror-image spot in the healthy half of the brain. It should read about zero every time. If it doesn't, we're measuring the machine, not Dan.
- **Different cut-offs.** We rerun everything with stricter and looser settings. The story shouldn't change.
- **The radiologists.** We compare against the 20 written reports and the numbers the data lab already published.

This already caught real mistakes. The first version found a cavity three times too big, because it counted the brain's normal fluid spaces. The mirror test also showed our first brightness cut-off was picking up ordinary grey matter. Both are fixed, and the details are in [`docs/METHODS.md`](docs/METHODS.md).

## Where it stands

- [x] Repo, privacy guards, tests
- [x] Question picked and written down ([`docs/CASE.md`](docs/CASE.md))
- [x] Scan loader, tested on fake data
- [x] Measurements, tested on fake "phantom" brains with known answers
- [x] Checked on all 20 real scans: the cavity lands on the right side at 47 mL (the data lab says 46), and the healthy side reads 0.4 mL or less on every scan
- [ ] Full run with error bars and charts
- [ ] Shuffle test, and side-by-side results at other cut-offs
- [ ] Write-up and questions for his doctors
- [ ] A page to click through at the demo

## What the result will look like

<p align="center">
  <img src="assets/mockup-result.svg" alt="A mock-up of the final chart with a made-up shape, stamped MOCK-UP NOT RESULTS" width="100%">
</p>

<details>
<summary><b>Words you'll run into</b></summary>

| Word | Meaning |
|---|---|
| **Astrocytoma** | A kind of brain tumor. Dan's is "IDH-mutant, grade 4" |
| **MRI** | A brain scan made with magnets |
| **FLAIR** | An MRI setting where swelling shows up bright |
| **ADC** | An MRI map of how freely water moves. Low means tightly packed cells |
| **Cavity** | The hole left where the tumor was removed |
| **1.5 T / 3 T** | Magnet strength. Different machines make the same brain look a bit different |
| **Negative control** | A test where the right answer is "nothing happened", to catch a broken tool |

</details>

<details>
<summary><b>Run it yourself</b></summary>

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-analyses.txt
cp scripts/check_no_private.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# put the files listed in docs/CASE.md into data/private/ (they are not in this repo)
pytest -q
```

The data is published by Dan at [openastrocytoma.com](https://openastrocytoma.com).

</details>

<details>
<summary><b>What's in the repo</b></summary>

```
otb/mri.py           finds and loads the scans, flags the rough ones
otb/mri_measure.py   the measurements (cavity, swelling, density, mirror side)
tests/               runs on fake data and fake brains only
docs/                the question, the method, the style guide
assets/              the plates, drawn by assets/src/make_art.py
scripts/             the guard that stops patient files from being committed
```

</details>

<details>
<summary><b>How we handle Dan's data</b></summary>

- MRI files and genetic data never go on GitHub. A check runs before every commit and blocks them.
- We only publish summary numbers and charts, never scan images.
- Nothing about Dan gets sent to an AI service or any other website.
- We don't contact his doctors. Results go to the family through the organizers.

Full terms: [`docs/DATA_TERMS.md`](docs/DATA_TERMS.md)

</details>

---

<p align="center">
  <sub>Data: <b>Dan S. / <a href="https://openastrocytoma.com">openastrocytoma.com</a></b> · Made by <a href="https://github.com/DanielIbraev">Daniel Ibraev</a> at Sundai Hack 152 with Research to the People</sub>
</p>
