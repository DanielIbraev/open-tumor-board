<p align="center">
  <img src="assets/banner.svg" alt="open-tumor-board: 20 brain scans turned into numbers you can trust, with error bars" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11-22D3EE?style=flat-square&labelColor=0B1020" alt="Python 3.11">
  <img src="https://img.shields.io/badge/patient%20data-never%20committed-34D399?style=flat-square&labelColor=0B1020" alt="Patient data never committed">
  <img src="https://img.shields.io/badge/status-in%20progress-FBBF24?style=flat-square&labelColor=0B1020" alt="Status: in progress">
  <img src="https://img.shields.io/badge/Sundai%20Hack-152-A78BFA?style=flat-square&labelColor=0B1020" alt="Sundai Hack 152">
</p>

> [!WARNING]
> **Research prototype. Not medical advice.** Findings are questions for the doctors, passed to the family through the organizers. Data: **Dan S. / [openastrocytoma.com](https://openastrocytoma.com)**

## The idea in 30 seconds

**Dan** has a brain tumor. It was operated on in 2023 and treated since. Every few months he gets a brain scan (MRI), and a radiologist looks at it **by eye** and writes "no change" or "change". He made his data public so people like us could help.

**The problem:** his 20 scans came from **different machines with different settings**. Bright spots can look bigger or smaller just because of the machine, not the tumor.

**What we build:** a tool that measures every scan the same way, in actual numbers, and then **tells you how big a change has to be before it's real and not machine noise.**

<p align="center">
  <img src="assets/how-it-works.svg" alt="How it works: 20 scans, line them up, measure, try to break it, answer with error bars" width="100%">
</p>

## What we measure

| We measure | In plain English | Color in every chart |
|---|---|---|
| **Swelling volume** (FLAIR) | How much bright, "irritated" tissue surrounds the spot where the tumor was removed, in mL | 🔵 cyan |
| **Tissue density** (ADC) | How tightly packed the cells there are. Tumor cells pack tightly, swelling doesn't | 🟣 violet |
| **Scan quality** | Was this an older, blurrier, or different machine? Those scans get an amber ring | 🟡 amber |

## How we keep it honest

We don't just show a chart. We **try to break our own result**:

- **Mirror test:** the healthy side of the brain shouldn't "change". If our tool says it does, the tool is measuring the machine, not the tumor.
- **Shuffle test:** scramble the scan order. Any "trend" should disappear.
- **Other settings:** rerun with different brightness cut-offs. The answer should stay the same.
- **Check against humans:** compare with the radiologists' 20 written reports and the data lab's own numbers.

If a test fails, we say so. A reported failure is worth more than a pretty chart.

## What the final result will look like

<p align="center">
  <img src="assets/mockup-result.svg" alt="Mockup of the final chart. Illustrative shape only, not results." width="100%">
</p>

<sub>Mockup with made-up shapes. The real chart comes from the analysis.</sub>

## Progress

- [x] Repo, privacy guards, tests
- [x] Question chosen ([`docs/CASE.md`](docs/CASE.md))
- [x] Data mapped without peeking at patient values ([`docs/DATA_SHAPES.md`](docs/DATA_SHAPES.md))
- [x] Scan loader + tests on fake data
- [ ] Measure swelling volume and density on all 20 scans
- [ ] Mirror, shuffle and cut-off tests
- [ ] Write-up: methods, findings, open questions for the doctors
- [ ] Interactive page for the demo

<details>
<summary><b>📖 Glossary (for non-medical readers)</b></summary>

| Word | Meaning |
|---|---|
| **Astrocytoma** | A type of brain tumor. Dan's is "IDH-mutant, grade 4" |
| **MRI** | A brain scan made with magnets, no radiation |
| **FLAIR** | An MRI setting where swelling and tumor show up bright |
| **ADC** | An MRI map of how freely water moves. Low = tightly packed cells |
| **Resection cavity** | The hole left where the tumor was surgically removed |
| **1.5 T vs 3 T** | Magnet strength. Different machines make the same brain look slightly different |
| **Negative control** | A test where we *know* the answer should be "nothing", to catch a broken tool |
| **Sensitivity check** | Rerunning with different settings to see if the answer holds |

</details>

<details>
<summary><b>🛠 Run it yourself</b></summary>

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-analyses.txt
cp scripts/check_no_private.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# put the files listed in docs/CASE.md into data/private/ (not in this repo)
python analyses/02_mri_trend/run.py
pytest -q
```

The data is published by the patient at [openastrocytoma.com](https://openastrocytoma.com). It is **not** in this repo.

</details>

<details>
<summary><b>🗂 What's in this repo</b></summary>

```
otb/            core code: data loaders, result format, evidence checker
analyses/       one folder per question (ours: 02_mri_trend)
tests/          tests that run on fake data only
docs/           the case, methods, findings, open questions, style guide
assets/         banner, diagrams, mockups (illustrations, no patient data)
scripts/        guard that blocks patient files from ever being committed
```

</details>

<details>
<summary><b>🔒 Data rules we follow</b></summary>

- MRI files and genetic data are **never** uploaded. A pre-commit check blocks them.
- Only summary numbers and charts are shared, never scan images.
- Nothing about the patient is sent to any AI or web service.
- Results go to the family through the organizers. We never contact his doctors.

Details: [`docs/DATA_TERMS.md`](docs/DATA_TERMS.md)

</details>

---

<p align="center">
  <sub>Data: <b>Dan S. / <a href="https://openastrocytoma.com">openastrocytoma.com</a></b> · Built by <a href="https://github.com/DanielIbraev">Daniel Ibraev</a> at Sundai Hack 152 with Research to the People · Structure inspired by <a href="https://openscientist.io">OpenScientist</a></sub>
</p>
