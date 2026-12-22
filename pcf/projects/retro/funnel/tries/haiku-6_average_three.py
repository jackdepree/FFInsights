"""Equal average of three kinds of model: forest share times team forecast, kernel miss correction, Poisson counts."""

import numpy as np
import polars as pl
from sklearn.ensemble import RandomForestRegressor
from sklearn.kernel_approximation import Nystroem
from sklearn.linear_model import PoissonRegressor, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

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
        h2 = h.filter(c("shipped_targets").is_not_null() & c("shipped_carries").is_not_null())
        MODELS[season] = {}
        if h.height >= 500:
            X, med = _X(h)
            Xk, medk = _X(h2)
            for y in ("targets", "carries"):
                share = (h[y] / h[f"team_{y}"]).to_numpy()
                rf = RandomForestRegressor(
                    n_estimators=60, min_samples_leaf=200, max_depth=6, random_state=0, n_jobs=2
                ).fit(X, share)
                kr = None  # no shipped forecast before 2017, so no misses to learn from yet
                if h2.height >= 500:
                    kr = make_pipeline(
                        StandardScaler(), Nystroem(gamma=0.2, n_components=150, random_state=0), Ridge(alpha=10.0)
                    ).fit(Xk, (h2[y] - h2[f"shipped_{y}"]).to_numpy())
                po = make_pipeline(StandardScaler(), PoissonRegressor(alpha=1e-3, max_iter=500)).fit(
                    X, h[y].to_numpy()
                )
                MODELS[season][y] = (rf, kr, po, med, medk)
    out = now.select("gsis_id", "game_id")
    for y in ("targets", "carries"):
        if MODELS[season]:
            rf, kr, po, med, medk = MODELS[season][y]  # kr may be None before 2017
            p1 = rf.predict(_X(now, med)[0]) * now[f"team_{y}_fc"].to_numpy()
            p2 = now[f"shipped_{y}"].to_numpy()
            if kr is not None:
                p2 = p2 + kr.predict(_X(now, medk)[0])
            p3 = po.predict(_X(now, med)[0])
            pred = np.mean([p1, p2, p3], axis=0)
        else:
            pred = now[f"shipped_{y}"].to_numpy()
        out = out.with_columns(_series(pred).alias(f"{y}_pred"))
    return out
