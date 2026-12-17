"""The `play` part `xyac` (expectation-audit, I875): PCF's own expected yards after the catch and
completion chance, each season's fit only on earlier seasons.

nflverse's `xyac_mean_yardage` and `cp` were fit by their authors on every season through 2019, so
a measure "over expected" built on them uses the future. Here season S's values come from boosted
trees fit on up to `TRAIN_SEASONS` seasons from `FIRST_SEASON` (air yards start there) to S-1.
2006 has no earlier season and stays empty.

`pcf_xyac` and `pcf_cp` are on every throw (no sack) with a depth, so a consumer filters as it
did with nflverse's columns. `pcf_cp` is kept for comparison; consumers still read nflverse's `cp`
(a tie keeps theirs; expectation-audit, step 3).

The builders are pure: rows in, rows out. Fitting is deterministic (fixed seed).
"""

from __future__ import annotations

import pickle
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

c = pl.col
FIRST_SEASON = 2006
TRAIN_SEASONS = 10
PBP_COLUMNS = [
    "game_id", "play_id", "season", "pass_attempt", "sack", "complete_pass", "air_yards",
    "yards_after_catch", "qb_hit", "pass_location", "yardline_100", "ydstogo", "down",
    "half_seconds_remaining", "score_differential", "roof",
]  # fmt: skip
XYAC_INPUTS = [
    "air_yards", "yardline_100", "ydstogo", "down", "loc_mid", "half_seconds_remaining",
    "score_differential", "roof_out",
]  # fmt: skip
CP_INPUTS = [*XYAC_INPUTS, "qb_hit"]
TREES = {"max_iter": 300, "learning_rate": 0.08, "random_state": 0}
PLAY = ["pcf_xyac", "pcf_cp"]
MODEL_VERSION = 1  # bump when the inputs or the fit settings change
CACHE_FILE = "catch.pkl"


def throws(pbp: pl.DataFrame) -> pl.DataFrame:
    """Play-by-play (`PBP_COLUMNS`) → the throws with a depth, with the models' inputs."""
    return (
        pbp.select(PBP_COLUMNS)
        .filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("air_yards").is_not_null())
        .with_columns(
            season=c("season").cast(pl.Int32),
            play_id=c("play_id").cast(pl.Int64),
            loc_mid=(c("pass_location") == "middle").cast(pl.Float64),
            roof_out=c("roof").is_in(["outdoors", "open"]).cast(pl.Float64),
        )
    )


def _x(rows: pl.DataFrame, columns: list[str]) -> np.ndarray:
    return rows.select(c(x).cast(pl.Float64) for x in columns).to_numpy()


def fit_expected(rows: pl.DataFrame) -> dict[str, Any]:
    """The two models, fit on `rows` (`throws` of earlier seasons only)."""
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

    caught = rows.filter((c("complete_pass") == 1) & c("yards_after_catch").is_not_null())
    xyac = HistGradientBoostingRegressor(**TREES)
    xyac.fit(_x(caught, XYAC_INPUTS), caught["yards_after_catch"].to_numpy().astype(float))
    cp = HistGradientBoostingClassifier(**TREES)
    cp.fit(_x(rows, CP_INPUTS), rows["complete_pass"].fill_null(0).to_numpy().astype(int))
    return {"xyac": xyac, "cp": cp, "seasons": sorted(rows["season"].unique().to_list())}


def apply_expected(rows: pl.DataFrame, models: dict[str, Any]) -> pl.DataFrame:
    """`throws` rows → game_id, play_id, season and `PLAY`."""
    return rows.select("game_id", "play_id", "season").with_columns(
        pcf_xyac=pl.Series(models["xyac"].predict(_x(rows, XYAC_INPUTS))),
        pcf_cp=pl.Series(models["cp"].predict_proba(_x(rows, CP_INPUTS))[:, 1]),
    )


def training_seasons(season: int, have: list[int]) -> list[int]:
    """Up to `TRAIN_SEASONS` seasons before `season`, from `FIRST_SEASON` on."""
    return sorted(s for s in have if FIRST_SEASON <= s < season)[-TRAIN_SEASONS:]


def check_fit(models: dict[str, Any], season: int) -> None:
    """A fitted pair was fit only on seasons before `season` (the vintage rule)."""
    late = [s for s in models["seasons"] if s >= season]
    if late:
        raise ValueError(f"expected catch models for {season} were fit on {late}")


def fitted_for(
    season: int,
    have: list[int],
    throws_of: Callable[[int], pl.DataFrame],
    cache_dir: Path,
) -> dict[str, Any] | None:
    """The models for `season`, from `cache_dir/season=<season>` or fit and cached. None when no
    earlier season exists."""
    train = training_seasons(season, have)
    if not train:
        return None
    key = f"v{MODEL_VERSION}:{season}:{','.join(map(str, train))}"
    path = cache_dir / f"season={season}" / CACHE_FILE
    if path.exists():
        with path.open("rb") as f:
            cached = pickle.load(f)  # PCF's own interim files
        if cached.get("key") == key:
            check_fit(cached["models"], season)
            return cached["models"]
    models = fit_expected(pl.concat([throws_of(s) for s in train]))
    check_fit(models, season)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("wb") as f:
        pickle.dump({"key": key, "models": models}, f)
    tmp.replace(path)
    return models
