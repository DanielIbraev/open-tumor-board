# CLAUDE.md: open-tumor-board (Sundai Hack 152, Dan S. astrocytoma case)

Read this file, then `docs/CASE.md`, `docs/METHODS.md` and `docs/DATA_TERMS.md` before doing anything.

## What we are building

A reproducible analysis of one of the case's published hack-day problems, delivered as:
1. Code that runs end to end from the shared data with one command.
2. A `KnowledgeState` JSON per analysis: question, claims with the numbers behind them, hypotheses with a status, negative controls, open questions, and provenance for every step (`otb/schema.py`).
3. A short method write-up and a figure set a clinician or data lab can check.
4. A Streamlit page that shows the result and the controls that back it.

The organizers asked for a reproducible analysis with method, evidence and open questions. Strong work may go into a research publication, and 5 to 10 projects get shortlisted for grant consideration. Optimize for a reviewer who will rerun this next week, not for a flashy demo.

Design follows OpenScientist (openscientist.io, Berkeley Lab / C-BRAIN, Nature Medicine 2026, Mahdi Moqri is a co-author): one question, iterations, an auditable knowledge state, hypotheses with status, verified citations, negative controls.

Research prototype. Not medical advice. Every output is a hypothesis for the care team.

## HARD DATA RULES (from the case README and DATA_NOTES; never break these)

The data terms, quoted in `docs/DATA_TERMS.md`:
- "Never repost raw reads or any MRI files, including the NIfTI files here" (a genome is identifying; original MRI files carry identifiers). Derived results are fine.
- Credit "Dan S. / openastrocytoma.com" on published results.
- Not medical advice. Share findings with the family through the organizers. Do not contact the care team.
- Do not seek more about the patient or his family than the shared folder holds.

How that becomes rules for you:
1. Raw data lives in `data/private/` only. It is gitignored and you are denied read access to imaging, sequencing, single-cell, video and clinical-note files in `.claude/settings.json`. Do not read, cat, head, grep or summarize those through any tool, including Bash.
2. You may read the column headers and shapes of tabular files through `otb.tables.headers_only` and `describe_shape`. That is how you write loaders without seeing patient values.
3. Only derived, aggregate output goes in `results/`: counts, group means, curves, figures, model outputs. No per-note text, no variant-level tables with genomic coordinates, no imaging slices.
4. Nothing patient-level ever goes to an API. Claude, PubMed, ClinicalTrials.gov and any MCP server get only public strings: gene names, variant names like IDH1 R132H that are already public on openastrocytoma.com, drug names, disease terms.
5. The clinical notes (`Clinical-notes_*.pdf`, `*.jsonl`) and the thyroid folder are off limits to you entirely. If an analysis needs a fact from a note, Dan reads it and types the single fact into `docs/CASE.md`.
6. Before every commit: `pytest -q` and `bash scripts/check_no_private.sh`. Step 0 installs that script as a pre-commit hook. Never pass `--no-verify`, never `git add -f`.
7. Every figure, table and page carries "Research prototype. Not medical advice." and the data credit.
8. No secrets in code. `.env` locally, Streamlit secrets in the cloud.

## Scope: pick ONE problem

The case publishes four problems. Ours is the one in `docs/CASE.md` under "Our problem". Do not start a second one until the first is reproducible, written up and pushed.

Recommended order if we need to choose or fall back:
- `analyses/01_tumor_fuel` (starter, 1 to 2 hours, CPU only): do the ketone-use versus glycolysis gene comparison by cell type against the patient's own normal brain cells in the same sample, plus the lab trends. Small, finishable, and a clean yes or no.
- `analyses/02_mri_trend` (CPU, needs nibabel): FLAIR volume and ADC normalized to contralateral normal-appearing white matter across 20 aligned scans, with per-scan quality reported next to every number.
- `analyses/03_immune_cold` (CPU half only): antigen-presentation and interferon genes by tumor cell state. Leave the GPU model to a team with a GPU.

## What makes this reviewable (do all of these)

- One command reproduces everything: `make all` or `python analyses/<name>/run.py`.
- Every number in the write-up traces to a `Claim` in the KnowledgeState with its method and provenance.
- At least one negative control per analysis, recorded as a `NegativeControl`. State what should happen if the method works, and what actually happened. A failed control that you report honestly is worth more than a clean result with no control.
- Sensitivity: show the result holds when a threshold or normalization choice changes.
- Known data caveats from DATA_NOTES are carried into the output, not ignored. The big ones: all tumor tissue is pre-treatment (Dec 2023); the two labs sequenced different blocks and disagree on some genes by up to 47-fold; immune responses were measured on peptide pools, so a result belongs to a pool and not one peptide; the Northstar methylation assay changed on 11 Jun 2025 and scores either side are not comparable; lab units change over time; the 1.5 T and 3 T scans are not directly comparable.
- Open questions are part of the deliverable. Phrase them for the care team or the data lab, and say what data would settle each one.

## Stack

Python 3.11, pandas, numpy, pydantic v2, requests, matplotlib, plotly, streamlit, pytest.
Per analysis, from `requirements-analyses.txt`: scanpy and anndata for single cell, nibabel and scipy for imaging.
Evidence: NCBI E-utilities through `otb/evidence/pubmed.py`. Optionally BioMCP for trials and variant knowledge bases, public strings only.

## Layout

```
CLAUDE.md  GAMEPLAN.md  README.md  Makefile  requirements*.txt
.claude/settings.json          # deny rules on raw data
scripts/check_no_private.sh    # pre-commit guard
otb/schema.py                  # KnowledgeState, Claim, Hypothesis, NegativeControl, OpenQuestion
otb/tables.py                  # headers_only, describe_shape, days_since, write_result, unit_check
otb/evidence/pubmed.py         # search, esummary verification, verbatim snippet check, design grading
analyses/<name>/run.py         # one script per problem, writes results/ + runs/<name>.ks.json
app/streamlit_app.py           # reads results/ only
results/                       # derived output, committable
data/private/  runs/private/   # gitignored, never read by Claude
docs/                          # CASE.md, METHODS.md, DATA_TERMS.md, FINDINGS.md, OPEN_QUESTIONS.md
tests/                         # test_privacy.py, test_evidence.py, plus a test per analysis
```

## Build order (STOP after each step, show me the diff and test output, wait for "go")

0. `git init`, install the hook (`cp scripts/check_no_private.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit`), venv, `pip install -r requirements.txt`, `pytest -q`. Confirm `.gitignore` and `.claude/settings.json` are in place and `git status` is clean of data paths. Commit.
1. I download the chosen problem's files into `data/private/`. You run `otb.tables.headers_only` and `describe_shape` on the tabular ones and write what you learn into `docs/DATA_SHAPES.md`. Headers and dtypes only, no values.
2. Write the loader for that analysis with a test on a small synthetic fixture in `tests/fixtures/`. The fixture is invented numbers with the same column names, never a copy of real rows.
3. Write the core computation as pure functions with unit tests. The function that turns data into a number must be testable without the real data.
4. `analyses/<name>/run.py`: load from `data/private/`, compute, write a derived table and a figure to `results/`, build the KnowledgeState and save it to `runs/<name>.ks.json`. Keep the script deterministic, with a seed if anything samples.
5. Negative control and sensitivity, added as `NegativeControl` entries and a second figure.
6. `docs/METHODS.md`: every choice, threshold and normalization, with the reason. `docs/FINDINGS.md`: claims in plain language with their numbers. `docs/OPEN_QUESTIONS.md`: questions for the care team and the data lab, each with the data that would settle it.
7. Evidence pass: for each hypothesis, search PubMed on public terms, verify every PMID with esummary, check each snippet appears verbatim, grade the design, and drop anything that fails. Record counts of dropped claims.
8. `app/streamlit_app.py` reading `results/` only. Deploy to Streamlit Community Cloud.
9. README, data credit, "Built at Sundai Hack 152", the Sundai project page and the lunch video.

## Coding rules

- Small pure functions, type hints, docstrings that say what the method assumes.
- Every threshold is a named constant at the top of the module, with a comment pointing at the METHODS.md section that justifies it.
- Every external call: timeout, one retry, provenance entry.
- Never invent a PMID, a gene name, a trial ID or a number. If a lookup fails, record the failure.
- Deterministic output: seed anything random, sort before writing.
- Working and reproducible beats clever.

## Team workflow (2 people, 2 Claude Codes, 1 repo)

- Dan owns `otb/`, `analyses/`, `tests/`, `docs/METHODS.md`. Teammate owns `app/`, `README.md`, `docs/FINDINGS.md` styling, the project page and the video.
- The contract between them is `results/` plus the KnowledgeState JSON. The app reads those and nothing else, so the two halves never block each other.
- `git pull --rebase` before each step, commit after each step, push every 30 to 45 minutes, never force-push.
- Each person keeps their own `.env`. Share keys by text, never in the repo or Discord.

## First instruction to give Claude Code

"Read CLAUDE.md, docs/CASE.md, docs/METHODS.md and docs/DATA_TERMS.md fully. Do Step 0 only. Show me `git status`, the .gitignore and .claude/settings.json contents, and the pytest output. Confirm no data paths are tracked, then stop and wait for 'go'."
