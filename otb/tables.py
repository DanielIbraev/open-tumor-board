"""Loading and summarizing tabular data without leaking anything patient-level.

Rule in this repo: raw files stay in data/private/. Code here runs locally, and only
aggregate outputs (counts, means, curves, figures) are written to results/.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

PRIVATE = Path("data/private")
RESULTS = Path("results")


def headers_only(path: str | Path, n: int = 0) -> list[str]:
    """Column names of a CSV, with no rows. Safe to show in a terminal while writing code."""
    return list(pd.read_csv(path, nrows=n).columns)


def describe_shape(path: str | Path) -> dict:
    """Row and column counts plus dtypes. No values."""
    df = pd.read_csv(path)
    return {"rows": len(df), "cols": len(df.columns),
            "dtypes": {c: str(t) for c, t in df.dtypes.items()}}


def days_since(dates: pd.Series, anchor: str) -> pd.Series:
    """Shift dates to days since an anchor date, so outputs carry no calendar dates."""
    d = pd.to_datetime(dates, errors="coerce")
    return (d - pd.Timestamp(anchor)).dt.days


def write_result(df: pd.DataFrame, name: str, credit: bool = True) -> Path:
    """Write a derived table to results/ (committable). Refuses obviously raw-looking output."""
    RESULTS.mkdir(exist_ok=True)
    p = RESULTS / name
    if len(df) > 20000:
        raise ValueError(f"{name} has {len(df)} rows. Summarize before writing to results/.")
    df.to_csv(p, index=False)
    if credit:
        with open(p, "a") as fh:
            fh.write("# Research prototype. Not medical advice. Data: Dan S. / openastrocytoma.com\n")
    return p


def unit_check(df: pd.DataFrame, value_col: str, unit_col: str) -> pd.DataFrame:
    """Count rows per unit for one analyte.

    DATA_NOTES warns that some lab tests change units over time (Free T4 in pg/mL, ng/dL or
    pmol/L; WBC in cells/uL vs K/uL, a factor of 1000). Run this before plotting anything.
    """
    return (df.groupby(unit_col)[value_col].agg(["count", "min", "max"])
              .reset_index().sort_values("count", ascending=False))
