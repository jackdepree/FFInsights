"""Compression: his last 8 games' usage (targets, carries, snap share) as 3 principal components."""

import numpy as np
import polars as pl

c = pl.col
N = 8
AXES = {}  # the components, refit once a season from earlier games only


def windows(past: pl.DataFrame) -> pl.DataFrame:
    g = past.filter(c("played")).group_by("gsis_id", maintain_order=True).agg(
        pl.col(x).tail(N) for x in ("targets", "carries", "snap_share")
    )
    return g.filter(c("targets").list.len() == N)


def matrix(w: pl.DataFrame) -> np.ndarray:
    return np.hstack([np.array(w[x].to_list(), float) for x in ("targets", "carries", "snap_share")])


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = now["season"][0]
    w = windows(past)
    if season not in AXES:
        X = matrix(w)
        mean, scale = X.mean(0), X.std(0) + 1e-9
        _, _, vt = np.linalg.svd((X - mean) / scale, full_matrices=False)
        AXES[season] = mean, scale, vt[:3]
    mean, scale, axes = AXES[season]
    z = ((matrix(w) - mean) / scale) @ axes.T
    z = w.select("gsis_id").with_columns(pc1=pl.Series(z[:, 0]), pc2=pl.Series(z[:, 1]), pc3=pl.Series(z[:, 2]))
    return now.join(z, on="gsis_id", how="left", maintain_order="left").select(
        "gsis_id", "game_id", "pc1", "pc2", "pc3"
    )
