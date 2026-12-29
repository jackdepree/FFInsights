# ruff: noqa: E501
"""Half each on a pass with the average quarterback at zero (`projects/voe/half_each/RULES_2.md`,
the CEO 2026-12-29: "Yes you may merge"). VOE's job_values version 4. Readers pin their version, so WAR stays on 3.

    python -m pcf.experts.voe.half_each_zero   # publishes the history as a new run

It is `half_each` with one change, to the passer job only. For each season, m is the average passer
credit a chance over all passer chances by quarterbacks; m is taken off every passer chance of that
season before shrinking, so a man with no past value, or few throws, reads as average. The two halves
of a targeted pass still add to the play. m x chances is paid to nobody. A season's m reads that
season alone, so a forecast from earlier values never sees the season it forecasts.
"""

from __future__ import annotations

import polars as pl

from pcf.config import get_config
from pcf.experts.voe import absence as A
from pcf.experts.voe import data as D
from pcf.experts.voe import half_each as H
from pcf.experts.voe import run as R
from pcf.experts.voe import values as V

c = pl.col


def average(p: pl.DataFrame, info: pl.DataFrame, col: str = "sresid") -> pl.DataFrame:
    """season, m, chances: the average half-each passer credit a chance, over quarterbacks' chances."""
    qbs = info.filter(c("group") == "QB").select(passer_player_id="gsis_id", season="season")
    x = H.credit(p, col).join(qbs, on=["passer_player_id", "season"], how="semi")
    return x.group_by("season").agg(m=c("qb_credit").mean(), chances=pl.len()).sort("season")


def passer_table(p: pl.DataFrame, info: pl.DataFrame, col: str = "sresid") -> pl.DataFrame:
    """The passer's raw (x, n) per player-season: version 4's, less the season's m a chance."""
    m = average(p, info, col).select("season", "m")
    t = H.pass_tables(p, col)["qb"].join(m, on="season", how="left", maintain_order="left")
    assert t["m"].null_count() == 0, "a season with passers and no quarterback average"
    return t.select("gsis_id", "season", x=c("x") - c("m") * c("n"), n="n")


class Inputs(H.Inputs):
    """The first try's inputs with the passer's table centred. Receivers are untouched."""

    def __init__(self, p: pl.DataFrame, on_field: pl.DataFrame):
        super().__init__(p, on_field)
        qb = passer_table(p, V.player_info(self.on))
        for (near, _), tables in self.raw.items():
            if not near:
                tables["qb"] = qb


def main() -> None:
    """Version 4's history as a new run. The published outcomes cache is read, never written."""
    from pcf.core import tracking

    d = D.load()
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    table = H.history(Inputs(p, d["on_field"]), d["known"])
    with tracking.attempt(R.PROJECT, train_end=table["train_end"].max(), name="voe-retro v4 half each, average QB at zero",
                          params={"pass_share": H.SHARE, "passer_zero": "season QB average", "seasons": "2016-2024"}) as run:  # fmt: skip
        folder = get_config().zone("outputs") / R.PROJECT / run.info.run_id
        folder.mkdir(parents=True, exist_ok=True)
        table.write_parquet(folder / "history.parquet")
        A.table(d["known"]).write_parquet(folder / "team_absence_retro.parquet")
        print(f"history: {folder / 'history.parquet'} ({table.height:,} rows); run {run.info.run_id}")


if __name__ == "__main__":
    main()
