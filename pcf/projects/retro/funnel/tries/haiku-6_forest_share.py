"""Random forest on each player's share of team volume, times the shipped team forecast: a whole forecast from trees."""

import numpy as np
import polars as pl
from sklearn.ensemble import RandomForestRegressor

c = pl.col
FEATS = [
    "shipped_targets", "shipped_carries", "p_active", "p_snap", "snap_r8", "snap_last",
    "t_sh_r8", "c_sh_r8", "games_played", "years_exp", "age", "rest",
]  # fmt: skip
MODELS = {}


def _X(df, med=None):
    X = df.select(FEATS).to_numpy().astype(float)
    if med is None:
        med = np.nan_to_num(np.nanmedian(X, axis=0))
    return np.where(np.isnan(X), med, X), med


def _series(arr):
    return pl.Series(np.asarray(arr, dtype=float)).fill_nan(None)


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = now["season"][0]
    if season not in MODELS:
        h = past.filter(c("played") & (c("team_targets") > 0) & (c("team_carries") > 0))
        MODELS[season] = {}
        if h.height >= 500:
            X, med = _X(h)
            for y in ("targets", "carries"):
                share = (h[y] / h[f"team_{y}"]).to_numpy()
                m = RandomForestRegressor(
                    n_estimators=60, min_samples_leaf=200, max_depth=6, random_state=0, n_jobs=2
                )
                MODELS[season][y] = (m.fit(X, share), med)
    out = now.select("gsis_id", "game_id")
    for y in ("targets", "carries"):
        if MODELS[season]:
            m, med = MODELS[season][y]
            pred = m.predict(_X(now, med)[0]) * now[f"team_{y}_fc"].to_numpy()
        else:
            pred = now[f"shipped_{y}"].to_numpy()
        out = out.with_columns(_series(pred).alias(f"{y}_pred"))
    return out
