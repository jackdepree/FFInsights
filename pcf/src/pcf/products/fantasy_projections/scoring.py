"""Scoring a stat line at read time. Every format comes from one forecast (brief, "Outputs").

The presets take points per catch, yard and touchdown from the shared chance scoring; passing
points, turnovers and two-point tries follow nflverse's fantasy points.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import polars as pl

from pcf.baselines.common import CHANCE_SCORING

c = pl.col
# The stat line's quantities, in the order they're stored.
STATS = (
    "rec",
    "rec_yds",
    "rush_yds",
    "pass_yds",
    "td",
    "pass_td",
    "int",
    "fum",
    "two",
)


@dataclass(frozen=True)
class LineScoring:
    """Points per unit of each stat in the line."""

    rec: float
    rec_yds: float
    rush_yds: float
    pass_yds: float = 0.04
    td: float = 6.0
    pass_td: float = 4.0
    int: float = -2.0
    fum: float = -2.0
    two: float = 2.0

    def points(self, prefix: str) -> pl.Expr:
        """The points of the line whose columns are `prefix` + each stat."""
        return pl.sum_horizontal(c(prefix + s) * w for s, w in asdict(self).items())


def preset(name: str) -> LineScoring:
    per_catch, per_yard, per_td = CHANCE_SCORING[name]
    return LineScoring(rec=per_catch, rec_yds=per_yard, rush_yds=per_yard, td=per_td)


FORMATS = ("half", "ppr", "standard")
