# ruff: noqa: E501
"""Retro 14 rehearsal (W10): re-run the three results the next two builds lean on, against numbers written first
(`retro14_expected.txt`). They live on `pcf/outcome-distributions`, so this reads that branch's code from a copy.

Set up (from the repository root; OD_TREE is any empty folder outside the repo):
  git archive pcf/outcome-distributions pcf/projects/fantasy-projections/explore pcf/projects/outcome-distributions/explore | tar -x -C $OD_TREE
  copy the exploration's cache (fp/*.parquet and base_*.parquet) to $OD_TREE/pcf/data/interim/od_explore
Run from pcf/:  OD_TREE=<that folder> PYTHONIOENCODING=utf-8 uv run python projects/retro/explore/retro14_rehearsal.py > projects/retro/explore/retro14_rehearsal.txt

The cached frames and ECR bar are the exploration's own: this re-runs the range and tie stages, not the data build.
Seasons 2020-2021 are scored on every player who played (the yardstick's ECR rows start in 2022), so each is shown
beside 2022-2024 on the same kind of rows.
"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["OD_TREE"]) / "pcf" / "projects" / "outcome-distributions" / "explore"))
import od  # noqa: E402
import polars as pl  # noqa: E402
import ties  # noqa: E402

main08 = importlib.import_module("08_main")
step3 = importlib.import_module("03_ties")
c, KEYS = pl.col, od.KEYS


def scored(f: pl.DataFrame, seasons: list[int], rows: pl.DataFrame, label: str) -> None:
    """B: quantile lines on the projection against position-and-tier offsets (I1028)."""
    od.TEST = seasons
    lines = od.qr_walk(f, seasons=seasons)
    steps = od.ranges(f.select(*KEYS, "mean"), f, seasons=seasons)
    a, b = (x.join(rows, on=KEYS, how="semi") for x in (lines, steps))
    b = b.join(a.select(KEYS), on=KEYS, how="semi")
    od.record(f"I1028 {label}", a, b)
    print(f"   score {a['loss'].mean():.4f} against {b['loss'].mean():.4f}")


def tied(f: pl.DataFrame, seasons: list[int], rows: pl.DataFrame, label: str) -> None:
    """A: the QB tied to his top one or two receivers (I1014)."""
    od.TEST = seasons
    z, grids = ties.marginals(f, mean="mean_open")
    roles = ties.depth_roles(f)
    pairs = ties.pair_table(z, roles)
    weeks = sorted(z.filter(c("season").is_in(seasons))["week_id"].unique().to_list())
    keep = rows.join(f.filter(c("season").is_in(seasons)).select(KEYS), on=KEYS, how="semi")
    step3.tie_test(f"I1014 {label}", z, grids, roles, pairs,
                   {k: step3.TEAMMATES[k] for k in step3.HEADLINE}, keep, weeks, oracle=False)


def bar_against_r1(f: pl.DataFrame) -> None:
    """C: R1 against the ECR bar, both with the same smooth ranges, with and without I1025's shape columns."""
    od.TEST = [2022, 2023, 2024]
    x = main08.with_shape_cols(f)
    info = x.select(*KEYS, "position", "season", "week_id", *main08.SHAPE_COLS)
    bar = pl.read_parquet(od.CACHE / "base_bar.parquet").select(*KEYS, "mean", "y", "q10", "q50", "q90")
    r1 = pl.read_parquet(od.CACHE / "base_r1.parquet").select(*KEYS, "mean", "y", "q10", "q50", "q90")
    for label, cols in (("lines with I1025's shape columns", main08.SHAPE_COLS), ("plain I1028 lines", ())):
        got = {}
        for name, b in (("r1", r1), ("bar", bar)):
            hist = b.select(*KEYS, "mean", "y").join(info, on=KEYS, how="left")
            lines = od.qr_walk(hist, cols).select(*KEYS, n10="q10", n50="q50", n90="q90")
            own = b.join(lines, on=KEYS, how="left").with_columns(
                q10=pl.coalesce("n10", "q10"), q50=pl.coalesce("n50", "q50"), q90=pl.coalesce("n90", "q90")
            ).drop("n10", "n50", "n90")
            got[name] = od.with_loss(own.join(info.select(*KEYS, "season", "week_id"), on=KEYS, how="left"))
        od.record(f"R1 against the bar, {label}", got["r1"], got["bar"])
        print(f"   scores {got['r1']['loss'].mean():.4f} and {got['bar']['loss'].mean():.4f}")
    od.record("R1 against the bar, both old tier ranges",
              od.with_loss(r1.join(info.select(*KEYS, "season", "week_id"), on=KEYS)),
              od.with_loss(bar.join(info.select(*KEYS, "season", "week_id"), on=KEYS)))


def main() -> None:
    f = od.frame()
    yard = od.on_rows_keys()
    played = f.filter(c("y").is_not_null() & c("y").is_not_nan()).select(KEYS)
    print("== B. I1028, smooth lines against tier offsets")
    scored(f, [2022, 2023, 2024], yard, "2022-2024, yardstick rows (the reproduction)")
    scored(f, [2022, 2023, 2024], played, "2022-2024, all who played")
    scored(f, [2020, 2021], played, "2020-2021, all who played")
    print("\n== A. I1014, the QB tied to his receivers")
    tied(f, [2022, 2023, 2024], yard, "2022-2024, yardstick rows (the reproduction)")
    tied(f, [2022, 2023, 2024], played, "2022-2024, all who played")
    tied(f, [2021], played, "2021, all who played")
    tied(f, [2020], played, "2020, all who played")
    print("\n== C. R1 against the ECR bar, 2022-2024")
    bar_against_r1(f)


if __name__ == "__main__":
    main()
