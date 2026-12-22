"""Share twins: past player-weeks with a similar recent role share set the share of team targets and carries he takes, times this week's team forecast."""

import numpy as np
import polars as pl
from scipy.spatial import cKDTree

c = pl.col
LOOK = ["t_sh_r8", "c_sh_r8", "snap_r8", "snap_last", "games_played"]
K = 60


def _feat(df: pl.DataFrame) -> np.ndarray:
    X = df.select([c(x).cast(pl.Float64).fill_null(0).fill_nan(0) for x in LOOK]).to_numpy()
    return np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


def _bank(past: pl.DataFrame) -> dict:
    h = (
        past.filter(c("played") & (c("team_targets") > 0) & (c("team_carries") > 0))
        .with_columns(
            st=c("targets").fill_null(0).cast(pl.Float64) / c("team_targets").cast(pl.Float64),
            sc=c("carries").fill_null(0).cast(pl.Float64) / c("team_carries").cast(pl.Float64),
        )
        .sort(["season", "week", "gsis_id"])
    )
    out = {}
    for pos in h["pos"].drop_nulls().unique().sort().to_list():
        g = h.filter(c("pos") == pos)
        if g.height < 200:
            continue
        X = _feat(g)
        mean, scale = X.mean(axis=0), X.std(axis=0) + 1e-9
        tree = cKDTree(np.clip((X - mean) / scale, -10, 10))
        out[pos] = (tree, mean, scale, g["st"].to_numpy(), g["sc"].to_numpy())
    return out


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    # rebuilt from `past` each week, so nothing from a later week can leak in
    bank = _bank(past)
    base = now.select("gsis_id", "game_id")
    t_ship = now["shipped_targets"].fill_null(0).to_numpy().astype(float)
    c_ship = now["shipped_carries"].fill_null(0).to_numpy().astype(float)
    t_team = now["team_targets_fc"].fill_null(0).to_numpy().astype(float)
    c_team = now["team_carries_fc"].fill_null(0).to_numpy().astype(float)
    t_out, c_out = t_ship.copy(), c_ship.copy()
    X = _feat(now)
    pos = now["pos"].to_list()
    for p, (tree, mean, scale, st, sc) in bank.items():
        idx = np.array([i for i, q in enumerate(pos) if q == p], dtype=int)
        if idx.size == 0:
            continue
        _, nb = tree.query(np.clip((X[idx] - mean) / scale, -10, 10), k=min(K, len(st)))
        t_out[idx] = t_team[idx] * st[nb].mean(axis=1)
        c_out[idx] = c_team[idx] * sc[nb].mean(axis=1)
    return base.with_columns(t_share=pl.Series(t_out), c_share=pl.Series(c_out))
