"""Spline ridge on the shipped forecast's misses: each input bent piecewise, so the correction can differ by usage level."""

import numpy as np
import polars as pl
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler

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
        h = past.filter(c("played") & c("shipped_targets").is_not_null() & c("shipped_carries").is_not_null())
        MODELS[season] = {}
        if h.height >= 500:
            X, med = _X(h)
            for y in ("targets", "carries"):
                m = make_pipeline(
                    StandardScaler(),
                    SplineTransformer(n_knots=4, degree=2, extrapolation="constant"),
                    Ridge(alpha=1.0),
                )
                MODELS[season][y] = (m.fit(X, (h[y] - h[f"shipped_{y}"]).to_numpy()), med)
    out = now.select("gsis_id", "game_id")
    for y in ("targets", "carries"):
        miss = np.zeros(now.height)
        if MODELS[season]:
            m, med = MODELS[season][y]
            miss = m.predict(_X(now, med)[0])
        out = out.with_columns(_series(now[f"shipped_{y}"].to_numpy() + miss).alias(f"{y}_pred"))
    return out
