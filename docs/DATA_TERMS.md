# Data terms

From the case README in the shared folder ("Dan S. — research data (Sundai)", version 4 Dec 2026), quoted:

> Research and publication use is welcome; credit "Dan S. / openastrocytoma.com". **Never repost raw reads or any MRI files, including the NIfTI files here** (a genome is identifying; the original MRI files carry identifiers); derived results are fine. Not medical advice: share findings with the family through the organizers, and don't contact Dan's doctors. Don't seek more about Dan or his family than is shared here.

From DATA_NOTES.md:

> The NIfTI files have the face removed and no identifiers in their headers; still, don't repost them publicly. The original DICOM files (not in this folder) contain Dan's name, date of birth and medical record number in their headers. Derived images and measurements are fine to share.

The Sundai event page adds: all patient data from both cases must be handled according to the agreed privacy and data-use requirements.

## What this repo does about it

| Term | How we comply |
|---|---|
| Never repost raw reads | `.gitignore` and the pre-commit hook block `.bam`, `.cram`, `.fastq`, `.vcf`, `.maf`, `.h5`, `.h5ad`, `.mtx`, `.loom`, `.cloupe` |
| Never repost any MRI files, NIfTI included | Same guards block `.nii`, `.nii.gz`, `.dcm`, `.nrrd`, `.mha`, `.mgz`. Figures and volume measurements are derived results and are fine |
| Derived results are fine | `results/` holds aggregate tables and figures only, each under 5 MB, each carrying the credit line |
| Credit | `otb.tables.write_result` appends the credit to every derived table; the README, app footer and every figure carry it |
| Not medical advice | Banner on every page, figure and document. Findings are phrased as hypotheses and open questions |
| Share findings through the organizers | We post results in the repo and hand them to the organizers. No direct contact with the care team |
| Don't seek more about the patient or family | No searching for the patient or family beyond the shared folder and openastrocytoma.com. The thyroid folder and the clinical notes are not read by Claude |

## Three questions to confirm with the organizers today

Log the answer, who said it and when, in the table below.

1. May derived aggregates (volume curves, group means, figures) appear in a public GitHub repo and a deployed app? (The README says derived results are fine; confirm it covers a public deploy.)
2. May public identifiers already on openastrocytoma.com, such as IDH1 R132H, be sent to third-party APIs for literature and trial lookup?
3. Where should the write-up go: a PR into a case repo, a document to the organizers, or both?

| Question | Answer | Who | When |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
