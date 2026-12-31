"""Calibration of the crew effect's 80% range: how often a stadium-season's observed lean falls
inside the effect's range widened by that season's own sampling noise (rung 3, the champion).

    uv run --no-sync python projects/scorekeeper/build/coverage.py
"""

import polars as pl

from pcf.core.seal import seal
from pcf.experts.scorekeeper import crew, data
from pcf.experts.scorekeeper.columns import LINKED

c = pl.col


def main() -> None:
    seal()
    cells = data.cells()
    eff = crew.walk(cells, LINKED, list(range(2009, data.LAST + 1)), rungs=(3,))
    seen = crew.by_stadium(crew.observed(cells.filter(c("column").is_in(LINKED))))
    j = seen.with_columns(c("season").cast(pl.Int32)).join(
        eff, on=["column", "stadium_id", "season"], suffix="_e"
    )
    half = 1.2816 * (c("var") + c("var_e")).sqrt()
    j = j.with_columns(inside=(c("C") - c("e")).abs() <= half)
    for label, first in (("2009-2024", 2009), ("2021-2024", 2021)):
        t = j.filter(c("season") >= first).group_by("column")
        print(label, dict(t.agg(c("inside").mean().round(3)).sort("column").iter_rows()))


if __name__ == "__main__":
    main()
