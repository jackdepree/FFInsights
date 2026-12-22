"""Usage profiles: KMeans groups 8-game usage windows; each group's average next-game target and carry share is the forecast."""

import numpy as np
import polars as pl
from sklearn.cluster import KMeans

c = pl.col
N = 8
K = 8
MODELS = {}  # per season: (mean, scale, kmeans, cluster mean of next-game shares), fit from earlier games only


def windows(past: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played")).with_columns(
        t_sh=c("targets") / c("team_targets").clip(1),
        c_sh=c("carries") / c("team_carries").clip(1),
    )
    g = p.group_by("gsis_id", maintain_order=True).agg(
        *[pl.col(x).fill_null(0).tail(N) for x in ("t_sh", "c_sh", "snap_share")],
    )
    return g.filter(c("t_sh").list.len() == N)


def pairs(past: pl.DataFrame):
    # each player's 8 games before a game, paired with that game's shares
    p = past.filter(c("played")).with_columns(
        t_sh=(c("targets") / c("team_targets").clip(1)).fill_null(0),
        c_sh=(c("carries") / c("team_carries").clip(1)).fill_null(0),
        snap_share=c("snap_share").fill_null(0),
    )
    xs, ys = [], []
    for _, g in p.group_by("gsis_id", maintain_order=True):
        t = g["t_sh"].to_numpy()
        cs = g["c_sh"].to_numpy()
        s = g["snap_share"].to_numpy()
        for i in range(N, len(t)):
            xs.append(np.concatenate([t[i - N:i], cs[i - N:i], s[i - N:i]]))
            ys.append((t[i], cs[i]))
    return np.array(xs, float), np.array(ys, float)


def fit(past: pl.DataFrame):
    X, Y = pairs(past)
    if len(X) < 200:
        return None
    mean, scale = X.mean(0), X.std(0) + 1e-9
    km = KMeans(n_clusters=K, n_init=10, random_state=0).fit((X - mean) / scale)
    means = np.array([Y[km.labels_ == k].mean(0) for k in range(K)])
    return mean, scale, km, means


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = now["season"][0]
    if season not in MODELS:
        MODELS[season] = fit(past)
    m = MODELS[season]
    if m is None:
        return now.select("gsis_id", "game_id")
    mean, scale, km, means = m
    w = windows(past)
    X = np.hstack([np.array(w[x].to_list(), float) for x in ("t_sh", "c_sh", "snap_share")])
    lab = km.predict((X - mean) / scale)
    pred = w.select("gsis_id").with_columns(
        t_share=pl.Series(means[lab, 0]), c_share=pl.Series(means[lab, 1]))
    r = now.join(pred, on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_km=(c("t_share") * c("team_targets_fc")),
        c_km=(c("c_share") * c("team_carries_fc")),
    )
