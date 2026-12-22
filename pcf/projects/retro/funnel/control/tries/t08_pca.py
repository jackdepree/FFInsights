"""Compression: a player's last-12-game style (depth, yards per target, red-zone and goal-line share, per-snap rates) squeezed to 4 principal components."""

import numpy as np
import polars as pl
from sklearn.decomposition import PCA

c = pl.col
M = {}


def feats(past):
    p = past.filter(c("played") & (c("offense_snaps") > 0)).sort("gw")
    return p.group_by("gsis_id").agg(
        t=(c("targets").tail(12).sum() / c("offense_snaps").tail(12).sum()),
        k=(c("carries").tail(12).sum() / c("offense_snaps").tail(12).sum()),
        depth=(c("air_yards").tail(12).sum() / c("targets").tail(12).sum().clip(1)),
        ypt=(c("rec_yards").tail(12).sum() / c("targets").tail(12).sum().clip(1)),
        ypc=(c("rush_yards").tail(12).sum() / c("carries").tail(12).sum().clip(1)),
        rzt=(c("rz_targets").tail(12).sum() / c("team_targets").tail(12).sum().clip(1)),
        rzc=(c("rz_carries").tail(12).sum() / c("team_carries").tail(12).sum().clip(1)),
        glc=(c("gl_carries").tail(12).sum() / c("team_carries").tail(12).sum().clip(1)),
    )


def forecast(past, now):
    s = now["season"][0]
    f = feats(past)
    cols = [x for x in f.columns if x != "gsis_id"]
    if s not in M:
        h = f.drop_nulls()
        A = h.select(cols).to_numpy().astype(float)
        mu, sd = A.mean(0), A.std(0) + 1e-9
        M[s] = (PCA(4, random_state=0).fit((A - mu) / sd), mu, sd) if len(A) > 200 else None
    out = now.select("gsis_id", "game_id")
    if M[s] is None:
        return out.with_columns([pl.lit(0.0).alias(f"pc{i}") for i in range(4)])
    p, mu, sd = M[s]
    r = now.select("gsis_id").join(f, on="gsis_id", how="left", maintain_order="left")
    A = r.select(cols).fill_null(0).to_numpy().astype(float)
    Z = p.transform((A - mu) / sd)
    return out.with_columns([pl.Series(f"pc{i}", Z[:, i]) for i in range(4)])
