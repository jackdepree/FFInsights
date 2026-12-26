# ruff: noqa: E501
"""H367: a starter's season value against what his offense loses without him (rules: H367_RULES.md)."""

import glob
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/pbp/season="
COL = ["season", "season_type", "game_id", "posteam", "defteam", "play_type", "epa", "two_point_attempt", "aborted_play", "passer_player_id", "rusher_player_id", "receiver_player_id"]


def one(s):
    p = pd.read_parquet(glob.glob(f"{D}{s}/*.parquet")[0], columns=COL)
    return p[(p.season_type == "REG") & p.play_type.isin(["pass", "run"]) & p.epa.notna() & (p.two_point_attempt.fillna(0) == 0)]


with ThreadPoolExecutor(4) as ex:
    P = pd.concat(ex.map(one, range(2009, 2025)), ignore_index=True)
P["ps"] = P.passer_player_id.notna()
P["tg"] = P.ps & P.receiver_player_id.notna()
qb = P[P.ps].groupby(["season", "passer_player_id"]).size()
qb = set(qb[qb >= 25].index)
P["rn"] = ~P.ps & (P.aborted_play.fillna(0) == 0) & pd.Series([(a, b) in qb for a, b in zip(P.season, P.rusher_player_id, strict=True)], index=P.index)
P["q"] = P.passer_player_id.where(P.ps, P.rusher_player_id)
st = P[P.ps].groupby(["season", "game_id", "posteam", "q"]).size().rename("db").reset_index().sort_values(["db", "q"]).groupby(["game_id", "posteam"]).tail(1)
off = P.groupby(["season", "game_id", "posteam", "defteam"]).epa.sum().rename("off").reset_index()
off["dm"] = off.groupby(["season", "defteam"]).off.transform("sum")
off["dn"] = off.groupby(["season", "defteam"]).off.transform("size")
off["adj"] = off.off - (off.dm - off.off) / (off.dn - 1) + off.groupby("season").off.transform("mean")


def table(pw, rw):
    """Every start: the starter's passing and running value over replacement, and the offense."""
    u = P[P.ps | P.rn].copy()
    u["w"] = np.where(u.tg, pw, np.where(u.rn, rw, 1.0)) * u.epa
    r = u.groupby(["season", "q"]).w.agg(["mean", "size"])
    rep = r[r["size"] >= 50]["mean"].groupby("season").quantile(0.25)
    u["w"] -= u.season.map(rep)
    u["wp"], u["wr"] = u.w * u.ps, u.w * u.rn
    g = u.groupby(["game_id", "posteam"])[["wp", "wr"]]  # everyone who played quarterback that day
    return st.merge(g.sum().reset_index(), on=["game_id", "posteam"]).merge(off[["game_id", "posteam", "adj"]], on=["game_id", "posteam"])


def pieces(t, splits=20, seed=0, sim=None):
    """Per team-season: instruments (half A), predicted gap and actual gap (half B less backups)."""
    rg = np.random.default_rng(seed)
    out = []
    for _, d in t.groupby(["season", "posteam"]):
        n = d.q.value_counts()
        m = d.q == n.index[0]
        if n.iloc[0] < 6 or m.all():
            continue
        v, a = d[["wp", "wr"]].to_numpy(), d.adj.to_numpy().copy()
        if sim is not None:
            a = sim * v.sum(1) + rg.normal(0, 7.5, len(a)) + rg.normal(0, 4)
        s, b = np.flatnonzero(m), np.flatnonzero(~m)
        Z = np.zeros((2, 2))
        y, e = np.zeros(2), np.zeros(2)
        for _ in range(splits):
            k = rg.permutation(s)
            A, B = k[: len(k) // 2], k[len(k) // 2 :]
            w = len(B) * len(b) / (len(B) + len(b)) / splits
            i, x = v[A].mean(0), v[B].mean(0) - v[b].mean(0)
            Z += w * np.outer(i, x)
            y += w * i * (a[B].mean() - a[b].mean())
            e += w * np.array([i.sum() * x.sum(), i.sum() * (a[B].mean() - a[b].mean())])
        w = len(s) * len(b) / (len(s) + len(b))
        out.append(np.r_[e, Z.ravel(), y, w * (v[s].sum(1).mean() - v[b].sum(1).mean()), w * (a[s].mean() - a[b].mean()), w])
    return np.array(out)


def read(M, draws=4000):
    W = np.random.default_rng(1).multinomial(len(M), np.ones(len(M)) / len(M), draws) @ M
    S = M.sum(0)
    f = lambda x: x[..., 1] / x[..., 0]  # noqa: E731
    two = lambda x: np.linalg.solve(x[..., 2:6].reshape(*x.shape[:-1], 2, 2), x[..., 6:8, None])[..., 0]  # noqa: E731
    lev = lambda x: x[..., 9] / x[..., 8]  # noqa: E731
    q = lambda x: tuple(np.quantile(x, [0.05, 0.95]))  # noqa: E731
    return (f(S), *q(f(W))), [(two(S)[k], *q(two(W)[:, k])) for k in (0, 1)], (lev(S), *q(lev(W))), S[8] / S[10], S[9] / S[10]


if __name__ == "__main__":
    F = "%.2f (%.2f to %.2f)"
    T = {}
    for lab, pw, rw in (("DECIDES, the board: pass half, run half", 0.5, 0.5), ("pass half, run full", 0.5, 1.0), ("both whole", 1.0, 1.0)):
        T[lab] = t = table(pw, rw)
        M = pieces(t)
        a, (p, r), l, pr, ac = read(M)
        print(lab, "|", len(M), "team-seasons\n   fall per point of value:", F % a, "| passing", F % p, "| running", F % r, "\n   whole season, luck left in:", F % l, "| value says %.1f points a game over his backup, the offense falls %.1f" % (pr, ac), flush=True)
    t = T["DECIDES, the board: pass half, run half"]
    for a, b in ((2009, 2016), (2017, 2024)):
        print("  ", a, b, F % read(pieces(t[t.season.between(a, b)]))[0])
    print("spread of a starter's game: offense sd %.1f" % (t.adj - t.groupby(["season", "posteam"]).adj.transform("mean")).std())
    for sh in (1.0, 0.6):
        k = [read(pieces(t, 5, s, sh), 500)[0] for s in range(8)]
        print("   made-up, true share %.1f: found %.2f" % (sh, np.mean([v[0] for v in k])), ["held" if v[2] < 1 else "failed" if v[1] > 0.8 else "unclear" for v in k])
