"""Position twins: past player-weeks at the same position that look most alike set this week's miss rate."""

import numpy as np
import polars as pl
from scipy.spatial import cKDTree

c = pl.col
LOOK = ["shipped_targets", "shipped_carries", "snap_r8", "targets_r8", "carries_r8", "snap_last"]
K = 60
BANK = {}


def _bank(past: pl.DataFrame, season: int) -> None:
    h = past.filter(c("played") & c("shipped_targets").is_not_null()).with_columns(
        rt=(c("targets").fill_null(0) + 0.5) / (c("shipped_targets").fill_null(0) + 0.5),
        rc=(c("carries").fill_null(0) + 0.5) / (c("shipped_carries").fill_null(0) + 0.5),
    )
    out = {}
    for pos in h["pos"].drop_nulls().unique().to_list():
        g = h.filter(c("pos") == pos)
        if g.height < 200:
            continue
        X = g.select([c(x).cast(pl.Float64).fill_null(0) for x in LOOK]).to_numpy()
        mean, scale = X.mean(axis=0), X.std(axis=0) + 1e-9
        out[pos] = (cKDTree((X - mean) / scale), mean, scale, g["rt"].to_numpy(), g["rc"].to_numpy())
    BANK[season] = out


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = int(now["season"].max())
    if season not in BANK:
        _bank(past, season)
    bank = BANK[season]
    X = now.select([c(x).cast(pl.Float64).fill_null(0) for x in LOOK]).to_numpy()
    t = now["shipped_targets"].fill_null(0).to_numpy().astype(float)
    k = now["shipped_carries"].fill_null(0).to_numpy().astype(float)
    rt, rc = np.ones(now.height), np.ones(now.height)
    pos = now["pos"].to_list()
    for p in set(pos):
        if p not in bank:
            continue
        tree, mean, scale, bt, bc = bank[p]
        idx = np.array([i for i, q in enumerate(pos) if q == p])
        _, nb = tree.query((X[idx] - mean) / scale, k=min(K, len(bt)))
        rt[idx] = bt[nb].mean(axis=1)
        rc[idx] = bc[nb].mean(axis=1)
    return now.select("gsis_id", "game_id").with_columns(
        t_twin=pl.Series(t * rt),
        c_twin=pl.Series(k * rc),
    )
