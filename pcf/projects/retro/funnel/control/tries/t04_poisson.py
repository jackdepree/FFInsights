"""Count model: a Poisson (log-link) regression for targets and carries, since counts are skewed and multiplicative."""

import numpy as np
import polars as pl
from sklearn.linear_model import PoissonRegressor

c = pl.col
MODELS = {}
FE = ["t_sh_r8", "c_sh_r8", "snap_r8", "snap_hat", "p_snap", "team_targets_fc", "team_carries_fc", "targets_r8", "carries_r8", "age", "years_exp"]


def X(d):
    x = d.select(FE).fill_null(0).to_numpy().astype(float)
    pos = np.stack([(d["pos"] == k).to_numpy() for k in ("RB", "WR", "TE")], 1).astype(float)
    s = np.log1p(np.abs(d.select("shipped_targets", "shipped_carries").fill_null(0).to_numpy()))
    return np.hstack([np.log1p(np.abs(x)), pos, s, x[:, :2]])


def forecast(past, now):
    s = now["season"][0]
    if s not in MODELS:
        h = past.filter(c("played") & c("shipped_targets").is_not_null())
        MODELS[s] = {}
        if h.height > 500:
            A = X(h)
            mu, sd = A.mean(0), A.std(0) + 1e-9
            for y in ("targets", "carries"):
                m = PoissonRegressor(alpha=1e-3, max_iter=300).fit((A - mu) / sd, h[y].to_numpy())
                MODELS[s][y] = (m, mu, sd)
    out = now.select("gsis_id", "game_id").with_columns(targets_pred=pl.lit(None, pl.Float64), carries_pred=pl.lit(None, pl.Float64))
    A = X(now)
    for y in ("targets", "carries"):
        if MODELS[s]:
            m, mu, sd = MODELS[s][y]
            out = out.with_columns(pl.Series(f"{y}_pred", m.predict((A - mu) / sd)))
    return out
