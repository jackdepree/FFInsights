# ruff: noqa: E501
"""Half each on a pass with the average quarterback at zero (`projects/voe/half_each/RULES_2.md`,
the CEO 2026-12-29). A candidate: no run is saved and no reader uses it.

It is `half_each` with one change, to the passer job only. For each season, m is the average passer
credit a chance over all passer chances by quarterbacks; m is taken off every passer chance of that
season before shrinking, so a man with no past value, or few throws, reads as average. The two halves
of a targeted pass still add to the play. m x chances is paid to nobody. A season's m reads that
season alone, so a forecast from earlier values never sees the season it forecasts.
"""

from __future__ import annotations

import polars as pl

from pcf.experts.voe import half_each as H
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
