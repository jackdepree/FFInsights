"""Gaussian mixture of usage types: each type's average miss, shrunk toward the overall miss, is the correction."""

import numpy as np
import polars as pl
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

c = pl.col
FEATS = [
    "shipped_targets", "shipped_carries", "p_active", "p_snap", "snap_r8", "snap_last",
    "t_sh_r8", "c_sh_r8", "games_played", "years_exp", "age", "rest",
]  # fmt: skip
MODELS = {}
K = 200.0  # shrink each type's mean miss toward the overall mean, as K pseudo-rows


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
            sc = StandardScaler().fit(X)
            gmm = GaussianMixture(n_components=4, covariance_type="diag", random_state=0).fit(sc.transform(X))
            lab = gmm.predict(sc.transform(X))
            for y in ("targets", "carries"):
                miss = (h[y] - h[f"shipped_{y}"]).to_numpy()
                g = miss.mean()
                means = np.array(
                    [(miss[lab == k].sum() + K * g) / ((lab == k).sum() + K) for k in range(4)]
                )
                MODELS[season][y] = (sc, gmm, means, med)
    out = now.select("gsis_id", "game_id")
    for y in ("targets", "carries"):
        miss = np.zeros(now.height)
        if MODELS[season]:
            sc, gmm, means, med = MODELS[season][y]
            Xn = sc.transform(_X(now, med)[0])
            miss = means[gmm.predict(Xn)]
        out = out.with_columns(_series(now[f"shipped_{y}"].to_numpy() + miss).alias(f"{y}_pred"))
    return out
