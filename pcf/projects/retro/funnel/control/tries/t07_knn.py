"""Lookalikes: the 60 past player-weeks most like this one (role, snaps, age, position) and how far they beat or missed the shipped forecast."""

import numpy as np
import polars as pl
from sklearn.neighbors import KNeighborsRegressor

c = pl.col
FE = ["t_sh_r8", "c_sh_r8", "snap_r8", "snap_hat", "snap_last", "age", "years_exp", "games_played"]
M = {}


def X(d):
    x = d.select(FE).fill_null(0).to_numpy().astype(float)
    x[:, 7] = np.minimum(x[:, 7], 40)
    pos = np.stack([(d["pos"] == k).to_numpy() for k in ("RB", "WR", "TE")], 1).astype(float) * 3
    return np.hstack([x, pos])


def forecast(past, now):
    s = now["season"][0]
    if s not in M:
        h = past.filter(c("played") & c("shipped_targets").is_not_null())
        M[s] = None
        if h.height > 2000:
            A = X(h)
            mu, sd = A.mean(0), A.std(0) + 1e-9
            Y = np.stack([(h["targets"] - h["shipped_targets"]).to_numpy(), (h["carries"] - h["shipped_carries"]).to_numpy()], 1)
            M[s] = (KNeighborsRegressor(60).fit((A - mu) / sd, Y), mu, sd)
    out = now.select("gsis_id", "game_id")
    if M[s] is None:
        return out.with_columns(t_knn=pl.lit(0.0), c_knn=pl.lit(0.0))
    m, mu, sd = M[s]
    P = m.predict((X(now) - mu) / sd)
    rb = (now["pos"] == "RB").to_numpy()
    return out.with_columns(t_knn=pl.Series(P[:, 0]), c_knn=pl.Series(np.where(rb, P[:, 1], 0.0)))
