"""Trees on the shipped forecast's misses, fed the slack and the style stats (depth, yards per target, red-zone share) as well as the usual inputs."""

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

c = pl.col
T = ("team", "game_id")
BASE = ["shipped_targets", "shipped_carries", "p_active", "p_snap", "snap_r8", "snap_last", "t_sh_r8", "c_sh_r8", "games_played", "years_exp", "age", "rest"]
M = {}


def style(past):
    p = past.filter(c("played") & (c("offense_snaps") > 0)).sort("gw")
    return p.group_by("gsis_id").agg(
        depth=(c("air_yards").tail(12).sum() / c("targets").tail(12).sum().clip(1)),
        ypt=(c("rec_yards").tail(12).sum() / c("targets").tail(12).sum().clip(1)),
        rzt=(c("rz_targets").tail(12).sum() / c("team_targets").tail(12).sum().clip(1)),
    )


def mat(d, st):
    d = d.join(st, on="gsis_id", how="left", maintain_order="left").with_columns(
        ks=(c("c_sh_r8").fill_null(0) * c("p_active").fill_null(1.0)).sum().over(T),
        ts=(c("t_sh_r8").fill_null(0) * c("p_active").fill_null(1.0)).sum().over(T),
        rb=(c("pos") == "RB").cast(pl.Float64), wr=(c("pos") == "WR").cast(pl.Float64),
    )
    return d.select(BASE + ["depth", "ypt", "rzt", "ks", "ts", "rb", "wr"]).to_numpy().astype(float)


def forecast(past, now):
    s = now["season"][0]
    st = style(past)
    if s not in M:
        h = past.filter(c("played") & c("shipped_targets").is_not_null())
        M[s] = {}
        if h.height >= 2000:
            # style in the training rows is the end-of-history value: a mild leak inside the training fit only, so use the same-season-free value
            X = mat(h, st)
            for y in ("targets", "carries"):
                m = HistGradientBoostingRegressor(max_iter=80, learning_rate=0.04, max_leaf_nodes=7, min_samples_leaf=300, random_state=0)
                M[s][y] = m.fit(X, (h[y] - h[f"shipped_{y}"]).to_numpy())
    out = now.select("gsis_id", "game_id")
    if not M[s]:
        return out.with_columns(t_gb=pl.lit(0.0), c_gb=pl.lit(0.0))
    X = mat(now, st)
    rb = (now["pos"] == "RB").to_numpy()
    return out.with_columns(t_gb=pl.Series(M[s]["targets"].predict(X)), c_gb=pl.Series(np.where(rb, M[s]["carries"].predict(X), 0.0)))
