# ruff: noqa: E501
"""Plays, definitions and the who-does-the-gain-follow estimator (RULES.md). Needs PCF_DATA_DIR."""
import glob
import os

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"]
YEARS = range(2016, 2025)
FAST = 2.5
c = pl.col
FRANCHISE = {"OAK": "LV", "SD": "LAC", "STL": "LA"}


def one(kind, y):
    assert y <= 2024, "the vault"
    return glob.glob(f"{D}/raw/nflverse/{kind}/season={y}/*.parquet")[0]


def dropbacks(years=YEARS):
    """Regular-season dropbacks with their targeted receiver's position, FTN flags and pressure."""
    out = []
    cols = ["season", "season_type", "game_id", "play_id", "posteam", "down", "ydstogo", "yardline_100", "score_differential", "half_seconds_remaining",
            "qb_dropback", "two_point_attempt", "epa", "air_yards", "yards_after_catch", "xyac_mean_yardage", "complete_pass", "passer_player_id", "receiver_player_id"]
    for y in years:
        p = pl.read_parquet(one("pbp", y), columns=cols).filter((c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("two_point_attempt").fill_null(0) == 0) & c("epa").is_not_null())
        p = p.with_columns(c("play_id", "season").cast(pl.Int64), c("posteam").replace(FRANCHISE))
        pos = pl.read_parquet(one("rosters", y), columns=["gsis_id", "position"]).drop_nulls().sort("gsis_id", "position").unique("gsis_id", keep="first", maintain_order=True)
        p = p.join(pos.rename({"position": "rpos"}), left_on="receiver_player_id", right_on="gsis_id", how="left")
        pa = pl.read_parquet(one("participation", y), columns=["nflverse_game_id", "play_id", "time_to_throw", "was_pressure"]).with_columns(c("play_id").cast(pl.Int64), c("was_pressure").cast(pl.Float64), c("time_to_throw").cast(pl.Float64))
        p = p.join(pa.unique(["nflverse_game_id", "play_id"]), left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "play_id"], how="left")
        if y >= 2022:
            f = pl.read_parquet(one("ftn_charting", y), columns=["nflverse_game_id", "nflverse_play_id", "read_thrown", "is_screen_pass"]).with_columns(c("nflverse_play_id").cast(pl.Int64))
            p = p.join(f.unique(["nflverse_game_id", "nflverse_play_id"]), left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "nflverse_play_id"], how="left")
        else:
            p = p.with_columns(read_thrown=pl.lit(None, pl.String), is_screen_pass=pl.lit(None, pl.Boolean))
        out.append(p)
    d = pl.concat(out, how="vertical_relaxed").sort("game_id", "play_id")
    return d.with_columns(back=c("rpos").is_in(["RB", "FB"]).fill_null(False), screen=c("is_screen_pass").fill_null(False),
                          fast=((c("was_pressure") == 1) & (c("time_to_throw") <= FAST)).fill_null(False))


KINDS = {
    "screen": c("back") & c("screen") & (c("season") >= 2022),
    "D1": c("back") & ~c("screen") & (c("air_yards") >= 0) & (c("air_yards") <= 5),
    "D2": c("back") & ~c("screen") & (c("read_thrown") == "CHK") & (c("season") >= 2022),
    "D3": c("back") & ~c("screen") & (c("air_yards") <= 5) & (c("season") >= 2022),
}


def residual(x, col):
    """col minus what the situation expects, by least squares on these plays."""
    down = np.clip(x["down"].fill_null(1).to_numpy().astype(int), 1, 4) - 1
    togo = np.digitize(x["ydstogo"].to_numpy(), [3, 7, 11])
    yl = x["yardline_100"].to_numpy().astype(float)
    season = x["season"].to_numpy()
    X = [np.eye(16)[down * 4 + togo], (season[:, None] == np.unique(season)[None, 1:]).astype(float)]
    for edge in (10, 20, 40, 70):
        X.append(np.minimum(yl, edge)[:, None] / 100)
    X.append(yl[:, None] / 100)
    X.append(x["half_seconds_remaining"].fill_null(900).to_numpy()[:, None] / 1800)
    X.append((x["half_seconds_remaining"].fill_null(900).to_numpy() < 120)[:, None].astype(float))
    sd = x["score_differential"].fill_null(0).to_numpy().astype(float)
    X.append(np.clip(sd, -21, 21)[:, None] / 21)
    X = np.hstack(X)
    y = x[col].to_numpy().astype(float)
    return y - X @ np.linalg.lstsq(X, y, rcond=None)[0]


SUBSETS = [(), (0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2)]  # 0 team, 1 back, 2 quarterback


class Follow:
    """r_i r_j on same team / back / quarterback, pairs of plays in different games, seasons |diff| <= 1."""

    def __init__(self, team, back, qb, game, season):
        keys = [np.unique(a, return_inverse=True)[1] for a in (team, back, qb)]
        g = np.unique(game, return_inverse=True)[1]
        s = np.unique(season, return_inverse=True)[1]
        stack = np.stack([*keys, g, s], 1)
        cells, self.cell = np.unique(stack, axis=0, return_inverse=True)
        self.team_of_cell = cells[:, 0]
        self.n_team = keys[0].max() + 1
        S = s.max() + 1
        self.codes = []
        for K in SUBSETS:
            ident = np.zeros(len(cells), np.int64)
            for k in K:
                ident = ident * (cells[:, k].max() + 1) + cells[:, k]
            ident = np.unique(ident, return_inverse=True)[1]
            ks_val = ident * (S + 1) + cells[:, 4]
            u, ks = np.unique(ks_val, return_inverse=True)
            j = np.searchsorted(u, u + 1)
            has = (j < len(u)) & (u[np.minimum(j, len(u) - 1)] == u + 1)
            ksg = np.unique(ks_val * (g.max() + 1) + cells[:, 3], return_inverse=True)[1]
            self.codes.append((ks, ksg, np.flatnonzero(has), j[has], len(u), ksg.max() + 1))
        self.sizes = len(cells)

    def sums(self, r, w=None):
        w = np.ones(len(r)) if w is None else w
        return np.bincount(self.cell, w, self.sizes), np.bincount(self.cell, w * r, self.sizes)

    def solve(self, n, s):
        N, Sv = {}, {}
        for K, (ks, ksg, a, b, m, mg) in zip(SUBSETS, self.codes):
            tn, ts = np.bincount(ks, n, m), np.bincount(ks, s, m)
            gn, gs = np.bincount(ksg, n, mg), np.bincount(ksg, s, mg)
            N[K] = tn @ tn - gn @ gn + 2 * (tn[a] @ tn[b])
            Sv[K] = ts @ ts - gs @ gs + 2 * (ts[a] @ ts[b])
        cols = [(), (0,), (1,), (2,)]
        XX = np.array([[N[tuple(sorted(set(p) | set(q)))] for q in cols] for p in cols])
        Xy = np.array([Sv[p] for p in cols])
        return np.linalg.solve(XX, Xy)[1:]  # variance following team, back, quarterback

    def jackknife(self, n, s):
        """(estimate, covariance) leaving one team out at a time."""
        est = self.solve(n, s)
        drop = np.array([self.solve(np.where(self.team_of_cell == t, 0, n), np.where(self.team_of_cell == t, 0, s)) for t in range(self.n_team)])
        k = self.n_team
        d = drop - drop.mean(0)
        return est, (k - 1) / k * d.T @ d, drop


Z = 1.696  # t, 31 degrees of freedom, 90%


def decide(est, cov, owner):
    """D, H, their ranges and the call (RULES.md)."""
    others = [i for i in range(3) if i != owner]
    out = {}
    for name, w in (("D", -0.5), ("H", -1.0)):
        a = np.zeros(3)
        a[owner] = 1
        a[others] = w
        v, se = a @ est, np.sqrt(a @ cov @ a)
        out[name] = (v, v - Z * se, v + Z * se)
    held = out["D"][1] > 0 and est[owner] == est.max()
    failed = out["H"][2] < 0
    out["call"] = "held" if held else "failed" if failed else "unclear"
    return out


def shares(est, cov, draws=20000, seed=1):
    x = np.clip(np.random.default_rng(seed).multivariate_normal(est, cov, draws), 0, None)
    x = x[x.sum(1) > 0] / x[x.sum(1) > 0].sum(1, keepdims=True)
    p = np.clip(est, 0, None)
    return p / p.sum() if p.sum() > 0 else p * np.nan, np.quantile(x, 0.05, 0), np.quantile(x, 0.95, 0)


def setup(d, kind, outcome="epa"):
    x = d.filter(KINDS[kind])
    if outcome == "yac":
        x = x.filter((c("complete_pass") == 1) & c("yards_after_catch").is_not_null() & c("xyac_mean_yardage").is_not_null()).with_columns(yac=c("yards_after_catch") - c("xyac_mean_yardage"))
    x = x.drop_nulls(["receiver_player_id", "passer_player_id", "down", "yardline_100"])
    r = residual(x, outcome)
    F = Follow(x["posteam"].to_numpy(), x["receiver_player_id"].to_numpy(), x["passer_player_id"].to_numpy(), x["game_id"].to_numpy(), x["season"].to_numpy())
    return x, r, F


def busy_weights(x):
    w = x.select(a=pl.len().over("receiver_player_id"), b=pl.len().over("passer_player_id"))
    return 1 / np.sqrt(w["a"].to_numpy() * w["b"].to_numpy())
