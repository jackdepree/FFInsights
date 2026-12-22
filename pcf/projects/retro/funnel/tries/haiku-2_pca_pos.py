"""Per-position compression: each position's last 8 games of usage shares, reduced to 2 principal components."""

import numpy as np
import polars as pl

c = pl.col
N = 8
AXES = {}  # per season: {pos: (mean, scale, axes)}, fit from earlier games only
POS = ("RB", "WR", "TE")


def windows(past: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played")).with_columns(
        t_sh=c("targets") / c("team_targets").clip(1),
        c_sh=c("carries") / c("team_carries").clip(1),
    )
    g = p.group_by("gsis_id", maintain_order=True).agg(
        pl.col("pos").last(),
        *[pl.col(x).fill_null(0).tail(N) for x in ("t_sh", "c_sh", "snap_share")],
    )
    return g.filter(c("t_sh").list.len() == N)


def matrix(w: pl.DataFrame) -> np.ndarray:
    return np.hstack([np.array(w[x].to_list(), float) for x in ("t_sh", "c_sh", "snap_share")])


def fit(w: pl.DataFrame) -> dict:
    out = {}
    for pos in POS:
        sub = w.filter(c("pos") == pos)
        if sub.height < 20:
            continue
        X = matrix(sub)
        mean, scale = X.mean(0), X.std(0) + 1e-9
        _, _, vt = np.linalg.svd((X - mean) / scale, full_matrices=False)
        out[pos] = (mean, scale, vt[:2])
    return out


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = now["season"][0]
    w = windows(past)
    if season not in AXES:
        AXES[season] = fit(w)
    parts = []
    for pos, (mean, scale, axes) in AXES[season].items():
        sub = w.filter(c("pos") == pos)
        if sub.height == 0:
            continue
        z = ((matrix(sub) - mean) / scale) @ axes.T
        parts.append(sub.select("gsis_id").with_columns(
            pc1=pl.Series(z[:, 0]), pc2=pl.Series(z[:, 1])))
    if not parts:
        return now.select("gsis_id", "game_id")
    z = pl.concat(parts)
    r = now.join(z, on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_pc1=c("pc1"), t_pc2=c("pc2"),
        c_pc1=c("pc1"), c_pc2=c("pc2"),
    )
