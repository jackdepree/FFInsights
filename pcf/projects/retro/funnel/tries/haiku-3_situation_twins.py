"""Situation twins: past player-weeks against a similar defence, team volume and venue set the typical miss."""

import numpy as np
import polars as pl
from scipy.spatial import cKDTree

c = pl.col
LOOK = ["o_a_targets_r", "o_a_carries_r", "team_targets_fc", "team_carries_fc", "home", "rest"]
K = 100
BANK = {}


def _bank(past: pl.DataFrame, season: int) -> None:
    h = past.filter(c("played") & c("shipped_targets").is_not_null())
    X = h.select([c(x).cast(pl.Float64).fill_null(0).fill_nan(0) for x in LOOK]).to_numpy()
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
    mean, scale = X.mean(axis=0), X.std(axis=0) + 1e-9
    X = np.clip((X - mean) / scale, -10, 10)
    mean, scale = 0.0, 1.0
    miss = h.select(
        (c("targets").fill_null(0) - c("shipped_targets").fill_null(0)).cast(pl.Float64).alias("mt"),
        (c("carries").fill_null(0) - c("shipped_carries").fill_null(0)).cast(pl.Float64).alias("mc"),
    ).to_numpy()
    BANK[season] = (cKDTree((X - mean) / scale), mean, scale, miss)


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = int(now["season"].max())
    if season not in BANK:
        _bank(past, season)
    tree, mean, scale, miss = BANK[season]
    base = now.select("gsis_id", "game_id")
    t = now["shipped_targets"].fill_null(0).to_numpy().astype(float)
    k = now["shipped_carries"].fill_null(0).to_numpy().astype(float)
    if len(miss) == 0:
        return base.with_columns(t_twin=pl.Series(t), c_twin=pl.Series(k))
    Q =now.select([c(x).cast(pl.Float64).fill_null(0).fill_nan(0) for x in LOOK]).to_numpy()
    Q = np.nan_to_num(Q, nan=0.0, posinf=0.0, neginf=0.0)
    _, nb = tree.query(np.clip((Q - mean) / scale, -10, 10), k=min(K, len(miss)))
    near = miss[nb].mean(axis=1)
    return base.with_columns(
        t_twin=pl.Series(np.clip(t + near[:, 0], 0, None)),
        c_twin=pl.Series(np.clip(k + near[:, 1], 0, None)),
    )
