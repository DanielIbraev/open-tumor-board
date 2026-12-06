# Open questions

These go to the family through the organizers. Nothing here is advice. Each question says what data would settle it.

Research prototype. Not medical advice. Data: Dan S. / openastrocytoma.com

## For the care team, through the organizers

| Question | Why it matters | What would settle it |
|---|---|---|
| Is a slow rise in bright FLAIR near the cavity of about 1.8 mL a year since mid-2024, with no change in ADC, what you'd expect after this treatment course? | It's too small to see between any two scans, and the reports call the scans stable, but it shows across the series | A radiologist's view of `results/mri_trend.png` |
| Is six months after surgery a reasonable point to start the trend? | Earlier scans carry surgery and radiation change and are left out | The radiation end date and the radiologist's view |
| Can the 2026 PET-MR and 1.5 T scans be matched on the usual 3 T protocol? | The flagged scans are where the method is least sure, and the two latest ADC readings are both flagged | A repeat scan or the protocol details |

## For the data lab or the organizers

| Question | Why it matters | What would settle it |
|---|---|---|
| How are the viewer's broad (96th) and strict (99.5th) cut-offs set: per scan, or fixed from one reference scan? | The viewer's slow trend goes down while ours goes up. Per-scan percentiles would hide a slow rise | The thresholding code or a one-line description |
| Did the 3 T protocol, the image sharpening or the alignment change between 2024 and 2026? | The healthy side's brightest few voxels slowly grow (+0.2 mL a year, shuffle p = 0.001) while its overall brightness stays flat, which can happen when images get sharper | Scanner, protocol and reconstruction settings per date |
| Is there a tumor or FLAIR outline on any scan we could check our region against? | We count everything bright near the cavity, which mixes scarring, swelling and any tumor | One expert segmentation |

## Things we could not check

| Limitation | What we did instead |
|---|---|
| What the bright tissue is | Reported ADC next to it, and kept the claim to volume |
| Exact treatment dates | Marked them mid-month and labelled them approximate |
| The FET PET | Left it out; the case notes no uptake in August 2026 |
