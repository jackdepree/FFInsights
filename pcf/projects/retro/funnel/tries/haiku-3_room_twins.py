"""Room twins: past player-weeks at the same position with a similar own load and a similar load left by teammates likely out set the typical miss."""

import numpy as np
import polars as pl
from scipy.spatial import cKDTree

c = pl.col
LOOK = ["shipped_targets", "shipped_carries", "room_t", "room_c"]
K = 80


def _room(df: pl.DataFrame) -> pl.DataFrame:
    # expected load his teammates at the same position are likely to miss: shipped × chance they're out,
    # all before kickoff (p_active is pre-kickoff), so it is the same for past and now
    w = c("shipped_targets").fill_null(0) * (1 - c("p_active").fill_null(0.5))
    v = c("shipped_carries").fill_null(0) * (1 - c("p_active").fill_null(0.5))
    return df.with_columns(
        room_t=w.sum().over(["game_id", "team", "pos"]) - w,
        room_c=v.sum().over(["game_id", "team", "pos"]) - v,
    )


def _feat(df: pl.DataFrame) -> np.ndarray:
    X = df.select([c(x).cast(pl.Float64).fill_null(0).fill_nan(0) for x in LOOK]).to_numpy()
    return np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


def _bank(past: pl.DataFrame) -> dict:
    h = _room(past.filter(c("played") & c("shipped_targets").is_not_null())).with_columns(
        mt=(c("targets").fill_null(0) - c("shipped_targets").fill_null(0)).cast(pl.Float64),
        mc=(c("carries").fill_null(0) - c("shipped_carries").fill_null(0)).cast(pl.Float64),
    ).sort(["season", "week", "gsis_id"])
    out = {}
    for pos in h["pos"].drop_nulls().unique().sort().to_list():
        g = h.filter(c("pos") == pos)
        if g.height < 200:
            continue
        X = _feat(g)
        mean, scale = X.mean(axis=0), X.std(axis=0) + 1e-9
        tree = cKDTree(np.clip((X - mean) / scale, -10, 10))
        out[pos] = (tree, mean, scale, g[["mt", "mc"]].to_numpy())
    return out


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    bank = _bank(past)
    now2 = _room(now)
    base = now.select("gsis_id", "game_id")
    t_ship = now["shipped_targets"].fill_null(0).to_numpy().astype(float)
    c_ship = now["shipped_carries"].fill_null(0).to_numpy().astype(float)
    t_out, c_out = t_ship.copy(), c_ship.copy()
    X = _feat(now2)
    pos = now["pos"].to_list()
    for p, (tree, mean, scale, miss) in bank.items():
        idx = np.array([i for i, q in enumerate(pos) if q == p], dtype=int)
        if idx.size == 0:
            continue
        _, nb = tree.query(np.clip((X[idx] - mean) / scale, -10, 10), k=min(K, len(miss)))
        near = miss[nb].mean(axis=1)
        t_out[idx] = np.clip(t_ship[idx] + near[:, 0], 0, None)
        c_out[idx] = np.clip(c_ship[idx] + near[:, 1], 0, None)
    return base.with_columns(t_room=pl.Series(t_out), c_room=pl.Series(c_out))
