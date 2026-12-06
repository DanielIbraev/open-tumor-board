# The case, in the organizers' own terms

Source: the shared folder's `README.md` (version 4 Dec 2026) and `DATA_NOTES.md` (version 3 Dec 2026), plus openastrocytoma.com. Everything here comes from material the patient published himself.

## One paragraph

Dan S., 49. A seizure in December 2023 led to a right frontotemporal mass, subtotally resected on 28 Dec 2023. Diagnosis: astrocytoma, IDH-mutant (IDH1 R132H), CNS WHO grade 4, MGMT promoter methylated, with ATRX and TP53 mutations and a focal CCND2 amplification. Treatment so far: chemoradiation (60 Gy with temozolomide), then 10 cycles of adjuvant temozolomide to May 2025; ivosidenib since April 2024; Optune tumor treating fields since June 2024; an 18-peptide personalized vaccine from CeGaT since April 2025; pembrolizumab since April 2026; a ketogenic diet; and an investigational radiofrequency device (AutEM), four sessions since October 2026. Status: no progression on any MRI, and the Aug 2026 FET PET showed no uptake. A second, genetically distinct cancer (papillary thyroid, BRAF V600E) was found in 2024 and treated in Jan 2025.

## What he is asking for, in his words

From his talk to the hack: he is in a race against time and hopes to live long enough for the technology to find a treatment. He is open-sourcing his data so people working with frontier models can look for new targets and treatments, both for him and for other patients, and so more patients publish their data. He says he has had to make treatment decisions on very little data, and that the data exists but needs to be public and in one place.

## What the organizers are judging

- Build a reproducible analysis.
- Share your method, your evidence and your open questions.
- Strong work contributes to a paper. Research to the People will review work on this case.
- They will shortlist 5 to 10 people or projects for grant consideration.

## The four published hack-day problems

| Problem | Why it matters | What a good evening demo shows |
|---|---|---|
| MRI over time | Radiology reads these by eye. A measured trend gives numbers across 20 scans from different machines | FLAIR volume and ADC normalized to normal white matter over time with uncertainty, plus maps of what changed between consecutive scans |
| Vaccine target audit | The vaccine works only if its targets are in every tumor cell, switched on, and shown to T cells on his HLA types | One table, target by target, with a plain flag on weak targets |
| Immune-cold 2023 tumor and CellGemma | The 2023 tumor shows little to the immune system, which limits the vaccine and pembrolizumab | Antigen-display genes by tumor state, plus a go/no-go on whether CellGemma passes interferon controls on his cells |
| Starter (1 to 2 hours): tumor fuel | The ketogenic diet assumes tumor cells cannot burn ketones | Ketone-use genes by cell type against his own normal brain cells, his lipid and glucose trends on the diet, and a one-line answer |

The folder notes that in the vaccine and CellGemma problems the NPC-like, OPC-like and Dividing tumor states deserve extra weight, because stem-like and dividing cells tend to grow when IDH-mutant tumors recur. All findings are hypotheses for the care team.

## Our problem

**Chosen problem:** MRI over time (`analyses/02_mri_trend`).

**Research question (one sentence):** Across the 20 aligned brain MRIs (Dec 2023 to Nov 2026), does the volume of FLAIR-bright tissue around the resection cavity, or its tissue density (ADC normalized to contralateral normal-appearing white matter), show a measurable trend once per-scan quality (field strength, slice thickness, protocol) is accounted for?

**Files used (folder and file name only):**
- `5 Imaging/MRI NIfTI (aligned, face removed)/scans/<date>_flair.nii.gz`, `<date>_adc.nii.gz`, `<date>_t1post.nii.gz` (20 dates)
- `5 Imaging/MRI NIfTI (aligned, face removed)/masks/brainmask.nii.gz`, `intracranial_envelope.nii.gz`
- `5 Imaging/MRI NIfTI (aligned, face removed)/manifest.csv`, `viewer_volumes.csv`, `README_MRI_bundle.md`
- `5 Imaging/*_MR-Brain_report_*.pdf` (radiology reports, used as the reader's baseline)
- `Timeline_Dan-S_2023-12_to_2026-12.csv` (treatment dates for context only)

**What a negative result looks like:** FLAIR volume and normalized ADC stay within the scan-to-scan uncertainty band (estimated from threshold sensitivity and the rough 1.5 T and thick-slice scans), with no change larger than measurement noise. That would agree with the radiology reports' "no progression".

**Why this is useful even if the answer is "no":** It turns 20 by-eye reads into numbers with error bars. It states how big a change has to be before it beats scanner and protocol noise on these machines, which is the threshold Dan's doctors would need for future scans.

## Caveats that must appear in any output

- All tumor tissue is from Dec 2023, before any treatment. Every tumor assay is a baseline, not today's tumor.
- The two labs sequenced different blocks (B3 and B4) and disagree on some genes by up to 47-fold. Compare variants by position and allele, never by annotation, and expect pipeline differences as well as block differences.
- Vaccine responses were measured on peptide pools. A result belongs to a pool, not to one peptide.
- ctDNA is of limited value in astrocytoma. Treat it as context. The Northstar methylation assay changed on 11 Jun 2025, so scores either side of that date are not comparable. Some ctDNA assays in the folder track the thyroid cancer, not the brain tumor.
- Lab units change over time (Free T4 in pg/mL, ng/dL or pmol/L; WBC in cells/uL versus K/uL, a factor of 1000). Check the unit column before plotting. The printed H/L flags are only what the source lab printed, and 38 values fall outside their range without one.
- Imaging comes from 1.5 T and 3 T scanners with different slice thicknesses. Report per-scan quality next to every number, since thick-slice and 1.5 T scans can mimic change.
- The single-cell RNA predates the ketogenic diet, so it cannot measure fuel use today.
- Stray RNA from normal brain cells can inflate a tumor-cell signal. Check for it.
