# Research plan: from one finding to a result others can use

Research prototype. Not medical advice. Data: Dan S. / openastrocytoma.com

This is the "so what". The analysis found a slow rise too small to see from one scan to the next, and it can't say what causes it. This page sets out what would answer that, what we predict will happen, and what the work becomes if it's funded.

## 1. What reviewers look for

We read the event's own rules and the standards reviewers in this field use. Here's what they ask for, and where we stand.

| Who asks | What they want | Where we stand |
|---|---|---|
| Sundai and Research to the People (event slides) | A reproducible analysis; method, evidence and open questions. Strong work may join a paper; 5 to 10 projects shortlisted for grants of up to $10K. Write to team@sundai.club by 18 Dec 2026 | Done: one command per step, `docs/METHODS.md`, `docs/FINDINGS.md`, `docs/OPEN_QUESTIONS.md` |
| NIH-style grant review (Simplified Review Framework, 2025) | Importance of the question; rigor and feasibility, meaning work likely to give unbiased, reproducible, robust results on a realistic timeline; the right expertise | Rigor: controls, sensitivity, shuffle test, verified citations. Feasibility: the plan below runs on public data. Expertise: the gap is a neuroradiologist, so Aim 1 brings one in |
| Quantitative imaging (QIBA, Raunig et al. 2015) | A number used to track a patient needs a known repeatability (how much it moves when nothing changed), bias against a reference, and reproducibility across scanners | Partly. We estimate noise from the series itself (the 4.1 mL smallest real change), which is an upper bound. We have no same-day repeat scans and no expert outline yet. That's Aim 1 |
| Case reports (CARE checklist, 13 items) | A timeline; the diagnostic reasoning, including other explanations considered; follow-up and outcomes, positive and negative | Mostly. Timeline on the chart; three explanations weighed side by side; the failed control reported. Follow-up is the prediction below |
| Reproducible computing (Sandve et al. 2013, "Ten Simple Rules") | Every result traceable to the code and data that made it; scripted steps; fixed random seeds; versions recorded | Done: scripts only, seed 0, every number is a claim in `runs/02_mri_trend.ks.json` with its provenance, 45+ tests |

What separates research from a demo, across all of these: a question that could have come out "no", a measurement whose error is known, controls that could fail (one did), a prediction written down before the data that tests it, and someone else able to get the same numbers.

## 2. The prediction, written before the scans exist

The explanations predict different futures. Published volumetric series see FLAIR changes after radiation settle about 1.5 years later (PMID 40814426), and white-matter change after photon radiation kept progressing through three years of follow-up in one series (PMID 39126664). A 2026 review says to judge these tumors by their trajectory, not a single scan (PMID 42430039).

| If it's mostly... | The next scans should... |
|---|---|
| Radiation after-effects | Level off at some point. FLAIR change settled after about 1.5 years in one series (PMID 40814426), but photon change kept progressing through three years in another (PMID 39126664), so the leveling may come later than today |
| The scans themselves | Move with protocol changes, and the healthy side keeps creeping too |
| Something that keeps going | Keep rising at about 1.8 mL a year |

How long until we can tell (claim c9, `docs/METHODS.md`, "Next scans"): one more scan picks the right path only 54% of the time, so a single scan going up or down means very little either way. At Dan's usual pace of a scan every 8 weeks, six more scans reach 80% and eight reach 90%, around January 2028. At the slower 12-week pace of the last two scans, six reach 90%, around March 2028. The model treats both paths as fixed lines and the noise as known, so these are estimates of when, not promises. Each new scan goes into `analyses/02_mri_trend/run.py` and the forecast updates.

This prediction was pushed to GitHub on 6 Dec 2026, and the pushed commit records when we wrote it.

## 3. How each open question changes the plan

These are the questions in `docs/OPEN_QUESTIONS.md`, with what each answer would mean. They go to the family through the organizers; nothing here is advice.

| Question | If the answer is... | Then... |
|---|---|---|
| When did radiation end? | In the first half of 2024, as we estimated | The trend starts at or a few months after the post-radiation scan RANO 2.0 uses as the baseline, and the three-year mark is in the first half of 2027. Rerun with the exact date |
| | Earlier than that | The window for after-effects closes sooner, so a rise that keeps going past it would need another explanation sooner |
| Photon or proton? | Photon | One series saw white-matter change on the untreated side keep growing through three years of follow-up. That could explain our failed healthy-side check without anything wrong with the scans |
| | Proton | That pattern differs, so the healthy-side creep points more toward the scans |
| Can the 2026 PET-MR and 1.5 T scans be matched? | Yes | Two scans join the trend now instead of waiting four months. Both already sit above the line (8.2 and 9.8 mL), so this is the fastest way to more certainty |
| | No | They stay out, and the timeline above stands |
| Did the 3 T protocol or processing change over time? | Yes | Rerun with a correction per protocol. If the rise shrinks, the scans explanation gains |
| | No | The scans explanation loses ground |
| Is there an expert outline to check our region? | It agrees | The measurement is validated on this patient |
| | It disagrees | Fix the region and rerun; one command |
| Would the radiologist want perfusion imaging? | Their call | Perfusion is the standard clinical tool for treatment change versus tumor. We don't make that call; we give them a measured trend to look at |

## 4. What the work becomes (the grant plan)

One patient's question becomes a method other patients can use. Three aims, each with something to hand over.

**Aim 1: know the measurement's error (first 2 months).**
Have a neuroradiologist outline the bright region on two or three of Dan's scans and compare it with our count. Estimate repeatability on public data where the same patient was scanned close together. Deliverable: the bias and repeatability of our volume, the two numbers QIBA asks for.

**Aim 2: test the pattern where the outcome is known (months 2 to 5).**
Run the same pipeline on public longitudinal glioma scans that come with expert ratings:
- LUMIERE: 91 glioblastoma patients, 638 study dates, expert RANO ratings (Suter et al., Scientific Data 2022, CC BY 4.0).
- UCSF-ALPTDG: 298 patients with diffuse glioma, two post-treatment time points each, expert voxel-wise outlines (Fields et al., Radiology: AI 2024).

Two limits to keep in mind: LUMIERE is glioblastoma, a different tumor from Dan's, so it tests the method more than the biology; and UCSF-ALPTDG has two time points per patient, so it checks change between scans, not a long trend.

Ask whether a slow FLAIR rise with flat ADC behaves differently in patients whose change was later called treatment effect versus progression. Deliverable: the answer, either way. A clear no is publishable too.

**Aim 3: keep Dan's tracker running (ongoing).**
Each new scan updates the trend and the forecast. In early 2028 we check the prediction above against what happened. Deliverable: the prediction scored.

What the money would pay for: neuroradiologist time for the outlines in Aim 1, and time to process the public datasets and write up. The software is open and runs on a laptop.

## 5. Papers this can become

1. A case report following the CARE checklist: Dan's timeline, the measured trend, the three explanations, the failed control, and the prediction. Research to the People publishes patient-hackathon work in its own journal.
2. A short methods note: tracking slow FLAIR change across years of scans from different machines, with the controls that make it trustworthy. Aims 1 and 2 are its results.

## Sources

- Sundai Hack 153 event page and "Survival guide hack 153" slides (outcomes and rules, deadline 18 Dec 2026).
- NIH Simplified Review Framework: grants.nih.gov, NOT-OD-24-010.
- Raunig DL et al. Quantitative imaging biomarkers: a review of statistical methods for technical performance assessment. Stat Methods Med Res 2015.
- CARE checklist: equator-network.org, care-checklist.
- Sandve GK et al. Ten Simple Rules for Reproducible Computational Research. PLoS Comput Biol 2013; doi:10.1371/journal.pcbi.1003285.
- Suter Y et al. The LUMIERE dataset. Sci Data 2022; doi:10.1038/s41597-022-01881-7.
- Fields BKK et al. UCSF-ALPTDG MRI dataset. Radiol Artif Intell 2024; doi:10.1148/ryai.230182.
- PMIDs 40814426, 39126664, 42430039, 37774317: verified word for word in `results/mri_trend_evidence.csv`.
