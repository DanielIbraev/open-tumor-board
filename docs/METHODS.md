# Methods

Fill this in as you build, not at the end. A reviewer should be able to rerun the analysis from this file alone. Every number in `docs/FINDINGS.md` points at a section here.

## Research question

> One sentence. State what would count as a yes, a no, and an inconclusive result, before you look.

## Data used

| File | Folder | Version | sha256 | What it contributes |
|---|---|---|---|---|
| | | | | |

Checksums come from `otb.schema.sha256_file`. Record them so a reviewer can confirm they used the same files.

## Processing steps

Number each step. For each: what goes in, what comes out, and the one-line reason for any choice.

1.
2.
3.

## Choices and thresholds

Every constant in the code appears here with its justification and what happens if you move it.

| Constant | Value | Why this value | Effect of changing it |
|---|---|---|---|
| | | | |

## Normalization

State what each measurement is normalized to and why. If measurements come from different machines, assays or assay versions, say how you made them comparable, or say plainly that you did not and kept them separate.

## Negative controls

A control states what should happen if the method works, and what actually happened.

| Control | What should happen if the method works | What happened | Passed |
|---|---|---|---|
| | | | |

Ideas that fit most analyses here:
- Shuffle labels (cell states, dates, groups) and confirm the effect disappears.
- Run the same pipeline on a part of the data where you expect no signal.
- Use a known-positive comparison where the answer is already established, and confirm the method recovers it.
- Hold out a timepoint or a block and check the result still holds.

## Sensitivity

Show the result under at least two reasonable alternative choices (a different threshold, a different normalization, a different subset). If it flips, say so in FINDINGS.md.

## What this cannot answer

Be explicit. The case's own caveats belong here: pre-treatment tissue only, two labs on different blocks, pooled peptide responses, assay changes mid-series, mixed scanner field strengths, RNA predating the diet.

## Reproduce it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-analyses.txt
# place the files listed above in data/private/ (not included in this repo)
python analyses/<name>/run.py
pytest -q
```

Outputs land in `results/` and `runs/<name>.ks.json`.
