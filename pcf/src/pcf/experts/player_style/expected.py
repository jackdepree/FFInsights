"""Expected yards after the catch and completion probability, refit on earlier seasons only
(W27; decision 0093, call 5). nflverse's `xyac_mean_yardage` and `cp` are fit on every season, so a
measure "over expected" built on them carries a small look-ahead. Here season S's expected values
come from a small boosted model fit on seasons 2009 to S-1 (plays: air yards, pass location, down,
distance, field position, QB hit), so season S's own plays and later ones never train it. The
first two seasons (2009, 2010) have no earlier fit: their expected values are empty and the
over-expected measures start in 2011.
"""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.player_style import data as D

c = pl.col
FIRST_FIT = 2011  # the first season with two seasons of earlier plays behind it
FEATS = ["air_yards", "yardline_100", "ydstogo", "down", "qb_hit", "loc"]
COLS = ["game_id", "play_id", "season", "season_type", "pass_attempt", "sack", "complete_pass",
        "yards_after_catch", "air_yards", "yardline_100", "ydstogo", "down", "qb_hit", "pass_location"]  # fmt: skip


def inputs(season: int) -> pl.DataFrame:
    """The season's regular-season pass attempts (no sacks) with the model's features."""
    v = Gateway(TableSource(seasons=[season])).view(END_OF_TIME, "retrospective", D.INPUTS)
    p = v.table("play", seasons=[season]).select(COLS)
    p = p.filter((c("season_type") == "REG") & (c("pass_attempt") == 1) & (c("sack") == 0))
    loc = pl.when(c("pass_location") == "left").then(0.0).when(c("pass_location") == "middle").then(1.0).when(c("pass_location") == "right").then(2.0)
    return p.with_columns(c("play_id").cast(pl.Int64), loc=loc, **{k: c(k).cast(pl.Float64) for k in ("air_yards", "yardline_100", "ydstogo", "down", "qb_hit")})


def season_inputs(refresh: bool = False) -> dict[int, pl.DataFrame]:
    out = {}
    for s in D.SEASONS:
        f = D.cache_dir() / f"exp_inputs_{s}.parquet"
        if refresh or not f.exists():
            inputs(s).write_parquet(f)
        out[s] = pl.read_parquet(f)
    return out


def fit_predict(train: pl.DataFrame, test: pl.DataFrame, seed: int = 0) -> pl.DataFrame:
    """Completion probability on every attempt of `test`, expected yards after the catch on every
    attempt, both from models fit on `train` only."""
    kw = dict(max_iter=120, max_depth=4, learning_rate=0.1, min_samples_leaf=50, early_stopping=False, random_state=seed)
    cp = HistGradientBoostingClassifier(**kw).fit(train.select(FEATS).to_numpy(), train["complete_pass"].fill_null(0).to_numpy())
    caught = train.filter((c("complete_pass") == 1) & c("yards_after_catch").is_not_null())
    ya = HistGradientBoostingRegressor(**kw).fit(caught.select(FEATS).to_numpy(), caught["yards_after_catch"].to_numpy())
    x = test.select(FEATS).to_numpy()
    return test.select("game_id", "play_id").with_columns(cp_refit=pl.Series(cp.predict_proba(x)[:, 1]), xyac_refit=pl.Series(ya.predict(x)))


def walk(refresh: bool = False) -> None:
    """Fit and save season S's expected values for every S from `FIRST_FIT` (cached)."""
    data = None
    for s in D.SEASONS:
        f = D.cache_dir() / f"expected_{s}.parquet"
        if s < FIRST_FIT or (f.exists() and not refresh):
            continue
        data = data or season_inputs(refresh)
        train = pl.concat([data[t] for t in D.SEASONS if t < s])
        fit_predict(train, data[s]).write_parquet(f)


def season_expected(season: int) -> pl.DataFrame | None:
    f = D.cache_dir() / f"expected_{season}.parquet"
    if season < FIRST_FIT:
        return None
    if not f.exists():
        walk()
    return pl.read_parquet(f)
