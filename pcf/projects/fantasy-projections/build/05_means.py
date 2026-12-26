"""Every model's walk-forward point forecasts, saved one file each. Heavy: the nets, one walk at a
time over three worker processes.

    uv run python projects/fantasy-projections/build/05_means.py NAME [NAME ...]
"""

import sys
import time
from concurrent.futures import ProcessPoolExecutor

import polars as pl

from common import CACHE, READ, load, save
from pcf.baselines import scored
from pcf.baselines.averages import LastSeason, RollingAverage, SeasonAverage
from pcf.baselines.lasso import FEATURES, Lasso
from pcf.products.fantasy_projections import inputs, sources, walk
from pcf.validation import backtest

c = pl.col
KEYS = ["gsis_id", "game_id"]
BOX = {"box_lasso": Lasso, "rolling4": RollingAverage, "season_avg": SeasonAverage,
       "last_season": LastSeason}
FITTED = {"expert": inputs.EXPERT, "vacated": inputs.VACATED, "takeover": inputs.WHO_TAKES_OVER}


def box() -> None:
    gw = sources.gateway(READ)
    for name, cls in BOX.items():
        v = scored(cls, "half")
        sat = type(f"{v.__name__}Sat", (v,), {"run": "saturday"})
        bt = backtest.run(sat(), gateway=gw, seasons=[2019, 2020, 2021, 2022, 2023, 2024])
        save(bt.history.select(*KEYS, "mean"), f"mean_{name}")
        if name == "box_lasso":
            save(bt.features.select(*KEYS, *FEATURES).unique(KEYS), "box_features")


def main(names: list[str]) -> None:
    f = load("frame")
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name in names:
            start = time.time()
            if name == "box":
                box()
            else:  # <inputs>_<lasso|net>
                cols, kind = name.rsplit("_", 1)
                save(walk.walk(f, FITTED[cols], kind, pool=pool), f"mean_{name}")
            print(f"{name}: {time.time() - start:.0f} s -> {CACHE}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
