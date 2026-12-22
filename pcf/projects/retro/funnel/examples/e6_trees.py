"""A different model: boosted trees on the shipped forecast's misses (a whole forecast)."""

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

c = pl.col
FEATS = [
    "shipped_targets", "shipped_carries", "p_active", "p_snap", "snap_r8", "snap_last",
    "t_sh_r8", "c_sh_r8", "games_played", "years_exp", "age", "rest",
]  # fmt: skip
MODELS = {}  # refit once a season, on the games before it


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = now["season"][0]
    if season not in MODELS:
        h = past.filter(c("played") & c("shipped_targets").is_not_null())
        MODELS[season] = {}
        if h.height >= 500:
            X = h.select(FEATS).to_numpy().astype(float)
            for y in ("targets", "carries"):
                m = HistGradientBoostingRegressor(
                    max_iter=60, learning_rate=0.05, max_leaf_nodes=7, min_samples_leaf=200, random_state=0
                )
                MODELS[season][y] = m.fit(X, (h[y] - h[f"shipped_{y}"]).to_numpy())
    X = now.select(FEATS).to_numpy().astype(float)
    out = now.select("gsis_id", "game_id")
    for y in ("targets", "carries"):
        miss = MODELS[season][y].predict(X) if MODELS[season] else np.zeros(now.height)
        # rows with no shipped forecast (before 2017) are left empty: the scorer fills them
        out = out.with_columns((now[f"shipped_{y}"] + pl.Series(miss)).alias(f"{y}_pred"))
    return out
