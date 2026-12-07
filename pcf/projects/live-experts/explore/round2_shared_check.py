"""Decision 0088's check: the rows of a run that builds each expert's features once, against rows of
the same models made one process each, at the same moment on the same data.

Run from pcf/: PYTHONPATH=src .venv/Scripts/python.exe projects/live-experts/explore/round2_shared_check.py SHARED ALONE [ALONE ...]
(run folder names under data/logs/ledger/jobs/)
"""

# ruff: noqa: E501
from __future__ import annotations

import sys

import polars as pl

from pcf.core.seal import seal
from pcf.validation import live

c = pl.col
VALUES = ("mean", "q10", "q50", "q90", "p_nonzero", "if_nonzero_mean", "alpha", "p_one")


def outputs(run: str) -> dict[str, live.Output]:
    root = live.work_folder(run)
    return {o.model: o for folder in root.iterdir() for o in live.load_outputs(folder)}


def main(shared: str, alone: list[str]) -> None:
    seal()
    new = outputs(shared)
    for run in alone:
        for model, old in outputs(run).items():
            if model not in new:
                continue
            a = new[model].rows
            # a replay holds many moments: keep the shared run's
            b = old.rows.filter(c("as_of").is_in(a["as_of"].unique().implode()))
            if b.is_empty():
                continue
            j = a.join(b, on=[*old.keys, "as_of"], how="inner", suffix="_alone")
            gaps = [(j[v] - j[f"{v}_alone"]).abs().max() or 0.0 for v in VALUES if v in a.columns]
            print(f"{model:36s} rows {a.height:5d} / {b.height:5d}, matched {j.height:5d}, largest gap {max(gaps):.2e}  ({run})")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
