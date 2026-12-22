"""Lookalikes: what the 100 most similar past player-games did against the shipped forecast."""

import numpy as np
import polars as pl
from scipy.spatial import cKDTree

c = pl.col
LOOK = ["shipped_targets", "shipped_carries", "snap_r8", "snap_last", "games_played"]
BANK = {}  # one tree per season, from the games before it


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = now["season"][0]
    if season not in BANK:
        h = past.filter(c("played") & c("shipped_targets").is_not_null())
        if h.height < 500:
            BANK[season] = None
        else:
            X = h.select(LOOK).fill_null(0).to_numpy().astype(float)
            mean, scale = X.mean(0), X.std(0) + 1e-9
            miss = h.select(
                c("targets") - c("shipped_targets"), c("carries") - c("shipped_carries")
            ).to_numpy()
            BANK[season] = cKDTree((X - mean) / scale), mean, scale, miss
    keys = now.select("gsis_id", "game_id")
    if BANK[season] is None:
        return keys.with_columns(t_like=pl.lit(0.0), c_like=pl.lit(0.0))
    tree, mean, scale, miss = BANK[season]
    Q = (now.select(LOOK).fill_null(0).to_numpy().astype(float) - mean) / scale
    _, i = tree.query(Q, k=100)
    near = miss[i].mean(axis=1)
    return keys.with_columns(t_like=pl.Series(near[:, 0]), c_like=pl.Series(near[:, 1]))
