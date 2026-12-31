"""After the results, not in RULES.md: the OLB weight rule lets off-ball linebackers into "edge"
(Barr, Bradham, Collins). Rerun movers and all men without them two ways. `python .../sensitivity.py`."""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import analyze  # noqa: E402
import core  # noqa: E402

c = pl.col


def main() -> None:
    men, games = core.load()
    rate = c("pfr") / c("snaps")
    for name, keep in (
        ("no OLB at all", c("position") != "OLB"),
        ("OLB only with 5%+ PFR pressures a pass snap that season (2017: 4%+ hit-or-sack)", (c("position") != "OLB") | (rate >= 0.05) | (c("pfr").is_null() & (c("hs") / c("snaps") >= 0.04))),
    ):
        # the filter is on the rating season only; the next season's row stays whatever it shows
        r = core.rated(men, games, list(range(core.FIRST, 2024)))
        ok = men.filter(keep).select("gsis_id", "season")
        r = core.rated(men.join(ok, on=["gsis_id", "season"], how="semi"), games, list(range(core.FIRST, 2024)))
        p = core.pairs(men.filter((c("season") >= 2018)), r)
        preds, _w = core.predictions(p, core.DEV)
        print(f"\n# {name}")
        analyze.show("movers", preds.filter(c("mover")), ["y_hs", "y_pfr"])
        analyze.show("all men", preds, ["y_hs", "y_pfr"])


if __name__ == "__main__":
    main()
