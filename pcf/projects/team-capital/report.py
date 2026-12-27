"""RESULTS.md's tables: calibration and range coverage for A and B, and the strange deals.

    PYTHONPATH=src uv run python projects/team-capital/report.py
"""

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R

from pcf.experts.team_capital import data as D
from pcf.experts.team_capital import panel as P

c = pl.col


def main() -> None:
    a = pl.read_parquet(R.OUT / "a_scored.parquet")
    for q, x in a.group_by("quantity", maintain_order=True):
        x = x.with_columns(inside=(c("y") >= c("q10") - 1e-9) & (c("y") <= c("q90") + 1e-9))
        print(q[0], "coverage", round(x["inside"].mean(), 3), "width",
              round((x["q90"] - x["q10"]).mean(), 3), "bias", round((x["y"] - x["mean"]).mean(), 4),
              "aging bias", round((x["y"] - x["aging"]).mean(), 4))  # fmt: skip
        print(" by season", [(s[0], round(g["inside"].mean(), 2)) for s, g in x.sort("season").group_by("season", maintain_order=True)])  # fmt: skip
        print(" by pos", [(s[0], round(g["inside"].mean(), 2)) for s, g in x.sort("pos").group_by("pos", maintain_order=True)])  # fmt: skip
        bins = x.with_columns(bin=(c("mean") * 5).floor().clip(0, 4)).group_by("bin").agg(
            n=pl.len(), forecast=c("mean").mean(), actual=c("y").mean(), aging=c("aging").mean()
        )  # fmt: skip
        for r in bins.sort("bin").iter_rows():
            print(" ", r)

    b = pl.read_parquet(R.PCF / "data" / "outputs" / "team-capital" / "v1" / "b_ship.parquet")
    b = b.filter(c("Y") >= 2020)
    bins = b.with_columns(bin=c("star").cut([1, 2, 4, 8])).group_by("bin").agg(
        n=pl.len(), forecast=c("star").mean(), actual=c("y").mean(),
        abs_miss=(c("y") - c("star")).abs().mean(),
    )  # fmt: skip
    print("B calibration")
    for r in bins.sort("forecast").iter_rows():
        print(" ", r)

    view = R.gateway().view(R.END, "offseason_events", P.INPUTS)
    names = D.deals(view).filter("veteran").sort("apy").unique(["gsis_id", "season"], keep="last")
    j = b.join(names.select("gsis_id", "player", "team", Y="season"), on=["gsis_id", "Y"], how="left")
    j = j.with_columns(gap=c("y") - c("star"))
    for label, desc in (("paid far above the fair price", True), ("paid far below", False)):
        print(label)
        for r in j.filter(c("Y") >= 2022).sort("gap", descending=desc).head(7).iter_rows(named=True):
            print(f"  {r['player']} | {r['group']} | {r['team']} | {r['signed_on']} | paid {r['y']:.1f} | fair {r['star']:.1f}")
    print("biggest misses all years, share of squared error in the top 2%:",
          round(float(np.sort((j['gap'] ** 2).to_numpy())[::-1][: j.height // 50].sum() / (j['gap'] ** 2).sum()), 2))  # fmt: skip


if __name__ == "__main__":
    main()
