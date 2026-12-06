"""Starter analysis: can the tumor cells use ketones as fuel?

Question (from the case's own problem list): the ketogenic diet assumes tumor cells cannot
burn ketones. Compare ketone-use genes with glycolysis genes, tumor cell state by cell state,
against the patient's own normal brain cells in the same sample.

This file is a skeleton with the structure, the controls and the write-out already in place.
Fill in the loaders once you have looked at the column names with otb.tables.headers_only.

Run:  python analyses/01_tumor_fuel/run.py
Out:  results/tumor_fuel_scores.csv, results/tumor_fuel.png, runs/01_tumor_fuel.ks.json
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from otb.schema import (Claim, Iteration, KnowledgeState, NegativeControl,  # noqa: E402
                        OpenQuestion, Provenance, sha256_file)

# --- constants: every threshold here, justified in docs/METHODS.md -------------------
KETONE_GENES = ["OXCT1", "BDH1", "ACAT1", "SLC16A1"]      # SCOT, BDH1, thiolase, MCT1
GLYCOLYSIS_GENES = ["SLC2A1", "HK2", "LDHA"]              # GLUT1, hexokinase 2, LDHA
MIN_CELLS_PER_GROUP = 50        # groups smaller than this are reported but not compared
SEED = 0

PRIVATE = Path("data/private")
RESULTS = Path("results")
RUNS = Path("runs")


def load_single_cell():
    """Return (adata, cell_type_column). Fill in once you have seen the file names.

    The folder ships filtered matrices (H5 and MTX), Cell Ranger outputs and per-cell type
    annotations. Start from the shipped annotations rather than re-clustering.
    """
    raise NotImplementedError(
        "Point this at the filtered matrix in data/private/ and the shipped cell-type "
        "annotations. Use otb.tables.headers_only on the annotation CSV first."
    )


def score_gene_sets(adata, cell_type_col: str):
    """Mean expression of each gene set per cell group, with the number of cells behind it.

    Keep it simple and explainable: per-cell normalized expression, log1p, then the mean of
    the genes present. Record which genes were missing from the matrix.
    """
    raise NotImplementedError


def main() -> None:
    ks = KnowledgeState(
        run_id="01_tumor_fuel",
        analysis="01_tumor_fuel",
        question=("Do the tumor cells in the December 2023 sample express the genes needed "
                  "to use ketones as fuel, compared with the patient's own normal brain "
                  "cells in the same sample?"),
    )

    # --- iteration 1: load ----------------------------------------------------------
    # for f in PRIVATE.glob("*"):
    #     ks.inputs.append(InputFile(name=f.name, drive_folder="3 Single cell",
    #                                sha256=sha256_file(f)))
    ks.iterations.append(Iteration(
        n=1, name="load",
        summary="Loaded the filtered single-cell matrix and the shipped cell-type annotations.",
        provenance=[Provenance(step="load_single_cell", detail="data/private/ (not committed)")],
    ))

    # --- iteration 2: score ---------------------------------------------------------
    # scores = score_gene_sets(adata, cell_type_col)
    ks.iterations.append(Iteration(
        n=2, name="score",
        summary=f"Mean log-normalized expression of {len(KETONE_GENES)} ketone-use genes and "
                f"{len(GLYCOLYSIS_GENES)} glycolysis genes per cell group.",
    ))

    ks.claims.append(Claim(
        id="c1",
        statement="FILL IN: ketone-use gene expression in tumor states relative to the "
                  "patient's own normal brain cells in the same sample.",
        value={},
        method="Mean log1p CP10K expression per gene set per cell group; see METHODS.md.",
        caveats=[
            "RNA is from December 2023, before the ketogenic diet, so this measures the "
            "capacity present in the baseline tumor, not fuel use today.",
            "Gene expression is not enzyme activity or flux.",
            "Ambient RNA from normal brain cells can inflate a tumor-cell signal.",
        ],
    ))

    # --- iteration 3: controls ------------------------------------------------------
    ks.negative_controls.append(NegativeControl(
        name="shuffled cell labels",
        expectation="Any difference between tumor states and normal cells should disappear "
                    "when cell-type labels are permuted (seed fixed).",
        observed="FILL IN",
        passed=False,
    ))
    ks.negative_controls.append(NegativeControl(
        name="unrelated gene set",
        expectation="A gene set with no metabolic role should show no group difference.",
        observed="FILL IN",
        passed=False,
    ))
    ks.negative_controls.append(NegativeControl(
        name="ambient RNA check",
        expectation="If the tumor-cell signal is ambient contamination, it should track the "
                    "overall expression of the same genes in the normal cells, and should "
                    "shrink in high-count cells.",
        observed="FILL IN",
        passed=False,
    ))

    ks.open_questions.append(OpenQuestion(
        question="Is there any post-diet tissue or blood measurement that speaks to fuel use "
                 "after January 2024?",
        why_it_matters="All tumor RNA here predates the ketogenic diet, so this analysis "
                       "cannot describe the tumor's current metabolism.",
        data_needed="Any post-2024 tumor tissue, or metabolic measurements on the diet.",
    ))

    ks.consensus_answer = "FILL IN after the numbers exist. State the limits in the same sentence."

    RESULTS.mkdir(exist_ok=True)
    out = ks.save(RUNS / "01_tumor_fuel.ks.json")
    print(f"wrote {out}")
    print("Research prototype. Not medical advice. Data: Dan S. / openastrocytoma.com")


if __name__ == "__main__":
    main()
