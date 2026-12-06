# ruff: noqa: E501
"""The ladder (rule k; decision 0072 call 4): each rung changes one thing from the one below."""

from __future__ import annotations

import polars as pl

from pcf.experts.voe import rct
from pcf.experts.voe import values as V

c = pl.col
OFF = ["qb", "back", "receiver"]
DEF = ["rush", "cover", "run_d"]


class Inputs:
    """Everything the rungs read, built once: plays with outcomes, the on-field map, tables."""

    def __init__(self, p: pl.DataFrame, on_field: pl.DataFrame):
        self.p = p
        self.on = V.on_with_plays(p, on_field)
        self.info = V.player_info(self.on)
        self.tr = rct.team_rates(p)
        self.pm = V.plus_minus(self.on)
        self.raw = {  # (near, by_group) -> raw (x, n) tables
            (near, grp): V.job_tables(p, self.on, self.info, near=near, by_group=grp)
            for near in (False, True) for grp in (False, True)}  # fmt: skip
        self._cache: dict = {}
        seen = self.info.select("gsis_id", "season", v=pl.lit(1.0))
        self.known = rct.roster_sum(self.on, seen).select("team", "season", "side", known="roster")

    def vals(self, near: bool, grp: bool, pooled: bool) -> dict[str, pl.DataFrame]:
        key = (near, grp, pooled)
        if key not in self._cache:
            t = self.raw[(near, grp)]
            self._cache[key] = {
                j: V.value(t[j], V.K[j], pooled).select("gsis_id", "season", "v") for j in t
            }
        return self._cache[key]

    def sums(
        self, near: bool, grp: bool, pooled: bool, unit: bool, extra: dict | None = None
    ) -> pl.DataFrame:
        v = dict(self.vals(near, grp, pooled))
        if unit:
            v["pm"] = self.pm.select("gsis_id", "season", v="pm")
        if extra:
            v.update(extra)
        return rct.sums_of(self.on, v).join(self.known, on=["team", "season", "side"], how="left")


Cfg = tuple  # (near jobs, over the group's rate, pooled, unit term)


def compose(inp: Inputs, off: Cfg, de: Cfg) -> tuple[pl.DataFrame, dict[str, list[str]]]:
    """Offense's rows from one configuration and defense's from another (each side climbs on its own)."""
    so, sd = inp.sums(*off), inp.sums(*de)
    cols = {"offense": cols_for(off[3])["offense"], "defense": list(DEF)}
    both_ = pl.concat(
        [so.filter(c("side") == "offense"), sd.filter(c("side") == "defense")],
        how="diagonal_relaxed",
    )
    return both_.with_columns(c("season").cast(pl.Int32)).with_columns(
        pl.col(pl.Float64).fill_null(0.0)
    ), cols


RUNGS = {  # name: (near jobs, over the group's rate, pooled, unit term)
    "R1 jobs only": (False, False, False, False),
    "R2a + unit term": (False, False, False, True),
    "R2b + nearer offensive jobs": (True, False, False, False),
    "R2c + defense over the group": (False, True, False, False),
    "R2d + pooled three seasons": (False, False, True, False),
    "R3 all additions": (True, True, True, True),
}
SHIPPED = "R4 shipped"  # what beat jobs only on its own: offense on pooled jobs, defense over the position group
OFF_CFG = (False, False, True, False)
DEF_CFG = (False, True, False, False)
SHIP_COLS = {
    "offense": list(OFF),
    "defense": ["rush", "run_d"],
}  # coverage ties without it (I482): the simpler sum ships


UNIT_SHIPS = True  # decision 0075: the CEO keeps the offensive unit term in the sums (published `shipped = true`); the ladder's own rungs above stay as first run


def ship_vals(inp: Inputs) -> dict[str, pl.DataFrame]:
    """The shipped columns' player values: offense's three jobs (pooled), defense's three (over the group)."""
    o, d = inp.vals(*OFF_CFG[:3]), inp.vals(*DEF_CFG[:3])
    return {**{k: o[k] for k in OFF}, **{k: d[k] for k in DEF}}


def cols_for(unit: bool, extra: list[str] | None = None) -> dict[str, list[str]]:
    return {"offense": [*OFF, *(["pm"] if unit else []), *(extra or [])], "defense": list(DEF)}
