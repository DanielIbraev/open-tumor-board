# Open questions

These go to the family through the organizers. Nothing here is advice. Each question says what data would settle it.

Research prototype. Not medical advice. Data: Dan S. / openastrocytoma.com

## For the care team, through the organizers

| Question | Why it matters | What would settle it |
|---|---|---|
| Is a slow rise in bright FLAIR near the cavity of about 1.8 mL a year since mid-2024, with no change in ADC, what you'd expect after this treatment course? | It's too small to see from one scan to the next, and no report has found progression, but it shows across the series. In one series of low-grade gliomas, FLAIR swung for about 18 months after radiation before settling (PMID 40814426), and much of our window may fall inside that | A radiologist's view of `results/mri_trend.png` |
| Is six months after surgery a reasonable point to start the trend? | Earlier scans carry surgery and radiation change and are left out. RANO 2.0 measures change from the scan after radiation, not after surgery (PMID 37774317). If radiation ended in the first half of 2024, our six-month start is at or a few months after that point and may be too early | The radiation end date, so the trend can start from the post-radiation scan, and the radiologist's view |
| Can the 2026 PET-MR and 1.5 T scans be matched on the usual 3 T protocol? | The flagged scans are where the method is least sure, and the two latest ADC readings are both flagged | A repeat scan or the protocol details |
| Was the radiation photon or proton? | After photon radiation, one series found white-matter change on the untreated side kept growing through three years of follow-up (PMID 39126664). That could explain our failed healthy-side control without anything wrong with the scans | The radiation record |

## For the data lab or the organizers

| Question | Why it matters | What would settle it |
|---|---|---|
| How are the viewer's broad (96th) and strict (99.5th) cut-offs set: per scan, or fixed from one reference scan? | The viewer's slow trend goes down while ours goes up. Per-scan percentiles would hide a slow rise | The thresholding code or a one-line description |
| Did the 3 T protocol, the image sharpening or the alignment change between 2024 and 2026? | The healthy side's brightest few voxels slowly grow (+0.2 mL a year, shuffle p = 0.001) while its overall brightness stays flat, which can happen when images get sharper. It could also be real radiation change (see the photon or proton question above) | Scanner, protocol and reconstruction settings per date |
| Is there a tumor or FLAIR outline on any scan we could check our region against? | We count everything bright near the cavity, which mixes scarring, swelling and any tumor | One expert segmentation |

## Things we could not check

| Limitation | What we did instead |
|---|---|
| What the bright tissue is | Reported ADC next to it, and kept the claim to volume |
| Published benchmarks | We found none for ADC near a treated cavity over years, for FLAIR drift across years of 3 T protocol changes, or for grade 4 IDH-mutant astrocytoma specifically (`docs/METHODS.md`, "Literature check") |
| Exact treatment dates | Marked them mid-month and labelled them approximate |
| The FET PET | Left it out; the case notes no uptake in August 2026 |
