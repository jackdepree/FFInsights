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

    def vals(self, near: bool, grp: bool, pooled: bool) -> dict[str, pl.DataFrame]:
        key = (near, grp, pooled)
        if key not in self._cache:
            t = self.raw[(near, grp)]
            self._cache[key] = {j: V.value(t[j], V.K[j], pooled).select("gsis_id", "season", "v") for j in t}
        return self._cache[key]

    def sums(self, near: bool, grp: bool, pooled: bool, unit: bool, extra: dict | None = None) -> pl.DataFrame:
        v = dict(self.vals(near, grp, pooled))
        if unit:
            v["pm"] = self.pm.select("gsis_id", "season", v="pm")
        if extra:
            v.update(extra)
        return rct.sums_of(self.on, v)


RUNGS = {  # name: (near, group rate, pooled, unit term, offense columns, defense columns)
    "R1 jobs only": (False, False, False, False),
    "R2 + unit term": (False, False, False, True),
    "R3 nearer jobs, over the group, pooled": (True, True, True, True),
}


def cols_for(unit: bool, extra: list[str] | None = None) -> dict[str, list[str]]:
    return {"offense": [*OFF, *(["pm"] if unit else []), *(extra or [])], "defense": list(DEF)}
