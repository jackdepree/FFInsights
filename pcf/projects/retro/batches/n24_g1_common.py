# ruff: noqa: E501
"""N24 group 1: shared pieces. Bets: N24_g1_bets.md (committed first). Run from pcf/ with PYTHONPATH=src and
PCF_DATA_DIR pointing at the main checkout's data (reads only; caches go to the scratch folder)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from n17_common import Out  # noqa: E402,F401  (imports seal())
from pcf.composites.player_opportunity import build as B  # noqa: E402
from pcf.composites.player_opportunity import frame as F  # noqa: E402
from pcf.composites.player_opportunity import model as M  # noqa: E402
from pcf.composites.player_opportunity import ros as R  # noqa: E402

c = pl.col
KEYS = B.KEYS
TEST = list(range(2019, 2025))
EARLY = [2017, 2018]
SEED = 20261218
COPIES = 19
SIDES = ("targets", "carries")
SCRATCH = Path(os.environ.get("N24_SCRATCH", HERE / "_scratch_n24"))
SCRATCH.mkdir(exist_ok=True)
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731


def rows() -> pl.DataFrame:
    return pl.read_parquet(F.cache_dir() / "rows_ros.parquet")


def r2_r3(d: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The one shared R2 fit and its MinT reconciliation (ros3.py's walk), cached in the scratch folder."""
    p2, p3 = SCRATCH / "r2.parquet", SCRATCH / "r3.parquet"
    if p2.exists() and p3.exists():
        return pl.read_parquet(p2), pl.read_parquet(p3)
    picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
    r2 = pl.concat([R.rung(d, 2, picks, [2016], 2014, team="_sat"), R.rung(d, 2, picks, list(range(2017, 2025)), 2016, team="_sat")])
    g4 = c("game_id").str.slice(0, 4).cast(pl.Int32)
    r3 = pl.concat([R.reconcile_walk(d, r2.filter(g4 == 2016), [2016], "_sat", "mint", train_from=2014),
                    R.reconcile_walk(d, r2.filter(g4 >= 2017), list(range(2017, 2025)), "_sat", "mint")])
    r2.write_parquet(p2)
    r3.write_parquet(p3)
    return r2, r3


def stack(d: pl.DataFrame, extra: pl.DataFrame, y: str, feats: list[str], test=TEST, train_from=2016) -> pl.DataFrame:
    """Walk-forward by-position least squares of ros_y on `feats` (columns of d or of `extra`, joined on KEYS)."""
    j = d.join(extra, on=KEYS, how="left")
    for f in feats:
        j = j.with_columns(c(f).fill_null(c(f).median()))
    w = M.walk(j, f"ros_{y}", feats, test, train_from, train_where=c("ros_ok"))
    return w.select(*KEYS, pred=c("pred"))


def gain(a: pl.DataFrame, b: pl.DataFrame, d: pl.DataFrame, truth: str, seasons=TEST, seed=SEED):
    """Share of b's squared error that a removes on ros_ok rows of `seasons`; 90% (team-seasons); per season."""
    j = a.select(*KEYS, a=c("pred")).join(b.select(*KEYS, b=c("pred")), on=KEYS)
    j = j.join(d.select(*KEYS, "season", "team_season", "ros_ok", truth), on=KEYS)
    j = j.filter(c("ros_ok") & c("season").is_in(seasons)).drop_nulls(["a", "b", truth])
    ea, eb = ((j["a"] - j[truth]) ** 2).to_numpy(), ((j["b"] - j[truth]) ** 2).to_numpy()
    g, lo, hi = M.gain(ea, eb, j["team_season"].to_numpy(), seed)
    return g, lo, hi, M.by_season(ea, eb, j["season"].to_numpy()), ea, eb, j["team_season"].to_numpy()


def txt(g) -> str:
    return f"{pct(g[0])} (90% {pct(g[1])} to {pct(g[2])})"


def seas(by: dict) -> str:
    return " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in sorted(by.items()))


def pos_of(w, d):
    return w
