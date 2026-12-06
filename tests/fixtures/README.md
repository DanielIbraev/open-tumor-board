Synthetic fixtures only. Invent numbers with the same column names as the real files. Never copy real rows here: this folder is committed.

## mri/

`manifest.csv` and `viewer_volumes.csv` copy only the column names of the real bundle files. Every row is invented (dates in 2030, made-up numbers). The tiny NIfTI volumes the MRI tests use are generated inside the tests at run time and never written to the repo, because the guards block `.nii.gz` files.
