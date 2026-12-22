"""Autoencoder: a seeded 2-unit tanh bottleneck squeezes each player's last 8 games of usage shares; its 2 codes are the features."""

import numpy as np
import polars as pl
from sklearn.neural_network import MLPRegressor

c = pl.col
N = 8
NETS = {}  # per season: (mean, scale, first-layer weights, first-layer bias), fit from earlier games only


def windows(past: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played")).with_columns(
        t_sh=c("targets") / c("team_targets").clip(1),
        c_sh=c("carries") / c("team_carries").clip(1),
    )
    g = p.group_by("gsis_id", maintain_order=True).agg(
        *[pl.col(x).fill_null(0).tail(N) for x in ("t_sh", "c_sh", "snap_share")],
    )
    return g.filter(c("t_sh").list.len() == N)


def matrix(w: pl.DataFrame) -> np.ndarray:
    return np.hstack([np.array(w[x].to_list(), float) for x in ("t_sh", "c_sh", "snap_share")])


def fit(w: pl.DataFrame):
    X = matrix(w)
    mean, scale = X.mean(0), X.std(0) + 1e-9
    Z = (X - mean) / scale
    net = MLPRegressor(hidden_layer_sizes=(2,), activation="tanh", max_iter=300, random_state=0)
    net.fit(Z, Z)  # reconstruct the window through the 2-unit bottleneck
    return mean, scale, net.coefs_[0], net.intercepts_[0]


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = now["season"][0]
    w = windows(past)
    if season not in NETS and w.height >= 50:
        NETS[season] = fit(w)
    if season not in NETS:
        return now.select("gsis_id", "game_id")
    mean, scale, W, b = NETS[season]
    z = np.tanh(((matrix(w) - mean) / scale) @ W + b)
    codes = w.select("gsis_id").with_columns(
        ae1=pl.Series(z[:, 0]), ae2=pl.Series(z[:, 1]))
    return now.join(codes, on="gsis_id", how="left", maintain_order="left").select(
        "gsis_id", "game_id", "ae1", "ae2")
