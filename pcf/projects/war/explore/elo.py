# ruff: noqa: E501, E702, E731, I001
"""I802: a player-level Elo (the CEO, 2026-12-14). A Kalman filter over plays in date order, TrueSkill
with a bell-curve outcome: each play's EPA beyond the situation moves the ratings of the 22 players on
it and of both team-season units (the control), each by how uncertain his rating is. Pass and run
ratings apart. Callers run seal() first; seasons 2016-2024 only.
"""

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression

from common import SIT, c

P0 = {"QB": 0.04, "RB": 0.01, "WR": 0.012, "TE": 0.01, "OL": 0.008, "DL": 0.01, "LB": 0.008, "DB": 0.008}  # prior sd, EPA a play (the fake league's sizes)
TEAM0 = 0.08
MIX = 0.58  # a game's share of pass plays, for one number a player


def prep(plays, on):
    """Plays in date order with the situation's expected EPA (fit on earlier seasons; 2016 on itself)."""
    p = plays.sort("season", "week", "game_id", "play_id").with_columns(k=(c("play_type") == "run").cast(pl.Int64))
    X = p.select([c(s).fill_null(0).fill_nan(0) for s in SIT] + [c("k")]).to_numpy().astype(float)
    y = p["epa"].to_numpy(); s = p["season"].to_numpy()
    base = np.zeros(len(y))
    for yr in range(2016, 2025):
        tr = s < yr if yr > 2016 else s == 2016
        base[s == yr] = LinearRegression().fit(X[tr], y[tr]).predict(X[s == yr])
    p = p.with_columns(r=pl.Series(y - base)).with_row_index("i")
    ents = on.select("pid", "side", "grp").unique(["pid", "side"]).with_row_index("e")
    o = on.join(ents.select("pid", "side", "e"), on=["pid", "side"]).join(p.select("row", "i"), on="row").select("i", "e", sgn=pl.when(c("side") == "o").then(1.0).otherwise(-1.0))
    nE = ents.height
    tu = pl.concat([p.select("i", t="posteam", s="season", sd=pl.lit("o")), p.select("i", t="defteam", s="season", sd=pl.lit("d"))])
    tid = tu.select("t", "s", "sd").unique().with_row_index("tu")
    tu = tu.join(tid, on=["t", "s", "sd"]).select("i", e=c("tu").cast(pl.UInt32) + nE, sgn=pl.when(c("sd") == "o").then(1.0).otherwise(-1.0))
    allr = pl.concat([o.with_columns(c("e").cast(pl.UInt32)), tu]).sort("i")
    ptr = np.searchsorted(allr["i"].to_numpy(), np.arange(p.height + 1))
    p0 = np.concatenate([ents["grp"].replace_strict(P0, default=0.01).to_numpy() ** 2, np.full(tid.height, TEAM0 ** 2)])
    return dict(p=p, ents=ents, nE=nE, tid=tid, ent=allr["e"].to_numpy().astype(np.int64), sgn=allr["sgn"].to_numpy(), ptr=ptr, p0=p0,
                r=p["r"].to_numpy(), k=p["k"].to_numpy(), season=p["season"].to_numpy(), game=p["game_id"].to_numpy(), sig2=float(np.var(y - base)))


def run(E, mode="reset", drift=0.5, r=None, seasons=None, game_shares=None):
    """mode reset: every rating starts at 0 each season (for carry tests); carry: ratings carry, variance grows by drift x prior.
    game_shares: per game, per (team, side), the players' shares; returns the forecast inputs before each game."""
    n = len(E["p0"]); mu = np.zeros((n, 2)); P = np.tile(E["p0"][:, None], (1, 2))
    r = E["r"] if r is None else r
    out, fc = [], []
    cur, pre_mu = None, None
    ent, sgn, ptr, kk, ss, gg = E["ent"], E["sgn"], E["ptr"], E["k"], E["season"], E["game"]
    last_game = None
    for i in range(len(r)):
        s = ss[i]
        if seasons is not None and s not in seasons:
            continue
        if s != cur:
            if cur is not None:
                out.append((cur, mu.copy()))
            if mode == "reset" or cur is None:
                mu[:] = 0; P[:] = E["p0"][:, None]
            else:
                P += drift * E["p0"][:, None]; P = np.minimum(P, E["p0"][:, None] * 2)
            cur, pre_mu = s, mu.copy()
        if game_shares is not None and gg[i] != last_game:
            last_game = gg[i]
            for key, (ix, sh) in game_shares.get(gg[i], {}).items():
                fc.append((gg[i], *key, float((sh * (MIX * mu[ix, 0] + (1 - MIX) * mu[ix, 1])).sum()), float((sh * (MIX * pre_mu[ix, 0] + (1 - MIX) * pre_mu[ix, 1])).sum())))
        a, b = ptr[i], ptr[i + 1]; ix = ent[a:b]; sg = sgn[a:b]; k = kk[i]
        Pv = P[ix, k]; S = Pv.sum() + E["sig2"]
        x = r[i] - (sg * mu[ix, k]).sum()
        mu[ix, k] += sg * Pv / S * x
        P[ix, k] = Pv - Pv * Pv / S
    out.append((cur, mu.copy()))
    return out, fc
