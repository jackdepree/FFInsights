# ruff: noqa: E501
"""The team's part of a player's value (rules: TEAM_PART_RULES.md). Parts: look | movers | skill."""

import glob
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
COL = ["season", "season_type", "game_id", "posteam", "defteam", "play_type", "epa", "two_point_attempt", "aborted_play", "passer_player_id", "rusher_player_id", "receiver_player_id"]


def one(s):
    p = pd.read_parquet(glob.glob(f"{D}pbp/season={s}/*.parquet")[0], columns=COL)
    return p[(p.season_type == "REG") & p.play_type.isin(["pass", "run"]) & p.epa.notna() & (p.two_point_attempt.fillna(0) == 0)]


def load(a, b):
    with ThreadPoolExecutor(4) as ex:
        return pd.concat(ex.map(one, range(a, b + 1)), ignore_index=True)


def qb_plays(P, pw=1.0, rw=1.0):
    ps = P.passer_player_id.notna()
    n = P[ps].groupby(["season", "passer_player_id"]).size()
    ok = set(n[n >= 25].index)
    rn = ~ps & (P.aborted_play.fillna(0) == 0) & pd.Series([k in ok for k in zip(P.season, P.rusher_player_id, strict=True)], index=P.index)
    u = P[ps | rn].copy()
    u["q"] = u.passer_player_id.fillna(u.rusher_player_id)
    u["v"] = u.epa * np.where(u.passer_player_id.isna(), rw, np.where(u.receiver_player_id.notna(), pw, 1.0))
    u["v"] -= u.groupby("season").v.transform("mean")
    return u


def share(cells, splits=20, seed=0, draws=2000):
    """cells: (unit, main 0/1, game, sum v, n). Main's half A against his half B and the others' half B.
    Returns (others/main share, its range, main's repeat, units)."""
    rg, R = np.random.default_rng(seed), []
    for u, d in enumerate(cells):
        m, g, s, n = d
        G = np.unique(g)
        if len(G) < 6:
            continue
        for _ in range(splits):
            a = np.isin(g, rg.permutation(G)[: len(G) // 2])
            A, B, O = a & m, ~a & m, ~a & ~m
            if min(n[A].sum(), n[B].sum(), n[O].sum()) < 5:
                continue
            nb, no = n[B].sum(), n[O].sum()
            R.append((u, nb * no / (nb + no), s[A].sum() / n[A].sum(), s[B].sum() / nb, s[O].sum() / no))
    R = np.array(R)
    _, i = np.unique(R[:, 0], return_inverse=True)

    def f(k):
        w = k[i] * R[:, 1]
        z = R[:, 2] - (w * R[:, 2]).sum() / w.sum()
        return (w * z * R[:, 4]).sum() / (w * z * R[:, 3]).sum(), (w * z * R[:, 3]).sum() / (w * z * z).sum()

    n = i.max() + 1
    b = np.array([f(rg.multinomial(n, np.ones(n) / n).astype(float)) for _ in range(draws)])
    e = f(np.ones(n))
    return e[0], *np.quantile(b[:, 0], [0.05, 0.95]), e[1], n


def cells(u, who):
    g = u.groupby(["season", "posteam", "game_id", who]).v.agg(["sum", "size"]).reset_index()
    out, keys = [], []
    for k, d in g.groupby(["season", "posteam"]):
        n = d.groupby(who)["size"].sum()
        out.append(((d[who] == n.idxmax()).to_numpy(), d.game_id.to_numpy(), d["sum"].to_numpy(), d["size"].to_numpy()))
        keys.append((*k, n.idxmax()))
    return out, keys


F = "%.2f (%.2f to %.2f)"


# ---------------------------------------------------------------- 2. quarterbacks who change teams
def pairs(u):
    g = u.groupby(["season", "posteam", "q"]).v.agg(["sum", "size"]).reset_index()
    main = g.sort_values("size").groupby(["season", "q"]).tail(1).rename(columns={"sum": "sum_", "size": "size_"})
    tot = g.groupby(["season", "posteam"])[["sum", "size"]].sum()
    mine = g.set_index(["season", "posteam", "q"])

    def others(s, t, q, seasons):
        a = n = 0.0
        for y in seasons:
            if (y, t) in tot.index:
                x = tot.loc[(y, t)]
                o = mine.loc[(y, t, q)] if (y, t, q) in mine.index else None
                a += x["sum"] - (0 if o is None else o["sum"])
                n += x["size"] - (0 if o is None else o["size"])
        return a, n

    nx = {(r.season, r.q): r for r in main.itertuples()}
    out = []
    for r in main.itertuples():
        y = nx.get((r.season + 1, r.q))
        if r.size_ < 150 or y is None or y.size_ < 100:
            continue
        o, no = others(r.season, r.posteam, r.q, (r.season - 1, r.season))
        w, nw = others(r.season, y.posteam, r.q, (r.season - 1, r.season))
        out.append((r.season, r.q, r.posteam, y.posteam, r.sum_, r.size_, o, no, w, nw, y.sum_ / y.size_, y.size_))
    return pd.DataFrame(out, columns=["s", "q", "old", "new", "a", "n", "o", "no", "w", "nw", "y", "ny"])


def gain(d, cols, base=("r",), draws=2000, seed=0):
    """Error removed by `cols` beside `base`, each season forecast from the others; range by quarterback."""
    e = []
    s, y, w = d.s.to_numpy(), d.y.to_numpy(), np.sqrt(d.ny.to_numpy())
    for c in (list(base), [*base, *cols]):
        X = np.c_[np.ones(len(d)), d[c].to_numpy()]
        h = np.zeros(len(d))
        for t in np.unique(s):
            k = s != t
            h[~k] = X[~k] @ np.linalg.lstsq(X[k] * w[k, None], y[k] * w[k], rcond=None)[0]
        e.append(w**2 * (y - h) ** 2)
    beta = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)[0]
    g = 100 * (1 - e[1].sum() / e[0].sum())
    if not draws:
        return g
    _, i = np.unique(d.q, return_inverse=True)
    E = np.array([np.bincount(i, x) for x in e])
    M = np.random.default_rng(seed).multinomial(E.shape[1], np.ones(E.shape[1]) / E.shape[1], draws)
    b = 100 * (1 - (M @ E[1]) / (M @ E[0]))
    return g, *np.quantile(b, [0.05, 0.95]), beta[1:]


def feats(d, K=200):
    return d.assign(r=d.a / (d.n + K), t=d.o / (d.no + K), tn=d.w / (d.nw + K))


def judge(d, seed=0, draws=2000):
    g, lo, hi, b = gain(d, ["t"], draws=draws, seed=seed)
    rg = np.random.default_rng(seed)
    beat = sum(g > gain(d.assign(t=rg.permutation(d.t)), ["t"], draws=0) for _ in range(19))
    return g, lo, hi, b, beat, "held" if lo > 0 and beat >= 18 else "failed" if hi < 2 else "unclear"


if __name__ == "__main__":
    part = sys.argv[1]
    if part == "look":
        for a, b in ((1999, 2008), (2009, 2024)):
            u = qb_plays(load(a, b))
            r = share(cells(u, "q")[0])
            print(f"quarterbacks {a}-{b}: the team's part {F % r[:3]}, his value again {r[3]:.2f}, {r[4]} team-seasons", flush=True)
    if part == "movers":
        P = load(1999, 2024)
        u = qb_plays(P)
        sd = u.v.std()
        d = feats(pairs(u))
        mv, st = d[d.old != d.new], d[d.old == d.new]
        print("plays without a passer's name on a pass:", P[(P.play_type == "pass")].groupby("season").passer_player_id.apply(lambda x: x.isna().mean()).round(3).max())
        for lab, x in (("DECIDES movers", mv), ("stayed", st)):
            g, lo, hi, b, beat, v = judge(x)
            print(f"{lab}: {len(x)} pairs, error removed {g:+.2f}% ({lo:+.2f} to {hi:+.2f}), weights own {b[0]:+.2f} team's part {b[1]:+.2f}, beats {beat} of 19: {v}", flush=True)
        g, lo, hi, b = gain(mv, ["tn"])
        print(f"new team's other quarterbacks: {g:+.2f}% ({lo:+.2f} to {hi:+.2f}), weight {b[1]:+.2f}")
        h = feats(pairs(qb_plays(P[P.season >= 2009], 0.5, 0.5)))
        h = h[h.old != h.new]
        g, lo, hi, b, beat, v = judge(h)
        print(f"half credit, 2009 on: {len(h)} movers, {g:+.2f}% ({lo:+.2f} to {hi:+.2f}), team's part {b[1]:+.2f}, beats {beat}: {v}", flush=True)
        for sh in (0.0, 0.5):
            out = []
            for k in range(20):
                rg = np.random.default_rng(100 + k)
                n = len(mv)
                S, T = 0.10 * np.sqrt(1 - sh), 0.10 * np.sqrt(sh)
                q, t = rg.normal(0, S, n), rg.normal(0, T, n)
                x = mv.assign(a=mv.n * (q + t) + rg.normal(0, sd * np.sqrt(mv.n)), o=mv.no * (t + rg.normal(0, S, n)) + rg.normal(0, sd * np.sqrt(mv.no)), y=q + rg.normal(0, T, n) + rg.normal(0, sd / np.sqrt(mv.ny)))
                out.append(judge(feats(x), k, 400))
            print(f"made-up, team part {sh:.0%}: gain {np.mean([o[0] for o in out]):+.2f}%", {v: sum(o[-1] == v for o in out) for v in ("held", "unclear", "failed")}, flush=True)
    if part == "skill":
        P = load(2009, 2024)
        pos = pd.concat([pd.read_parquet(glob.glob(f"{D}rosters/season={s}/*.parquet")[0], columns=["season", "gsis_id", "position"]) for s in range(2009, 2025)]).dropna().drop_duplicates(["season", "gsis_id"])
        off = P.groupby(["season", "game_id", "posteam", "defteam"]).epa.sum().rename("off").reset_index()
        k = off.groupby(["season", "defteam"]).off
        off["adj"] = off.off - (k.transform("sum") - off.off) / (k.transform("size") - 1)
        sn = pd.concat([pd.read_parquet(glob.glob(f"{D}snap_counts/season={s}/*.parquet")[0], columns=["game_id", "pfr_player_id", "offense_snaps"]) for s in range(2012, 2025)])
        ids = pd.read_parquet(f"{D}players/players.parquet", columns=["gsis_id", "pfr_id"]).dropna()
        sn = sn[sn.offense_snaps > 0].merge(ids, left_on="pfr_player_id", right_on="pfr_id")
        played = set(zip(sn.game_id, sn.gsis_id, strict=True))
        for lab, who, ps in (("DECIDES receivers, targets", "receiver_player_id", "WR"), ("tight ends, targets", "receiver_player_id", "TE"), ("backs, targets", "receiver_player_id", "RB"), ("backs, carries", "rusher_player_id", "RB")):
            u = P[P[who].notna()].merge(pos, left_on=["season", who], right_on=["season", "gsis_id"])
            u = u[u.position.isin([ps, "FB", "HB"] if ps == "RB" else [ps])].copy()
            u["v"] = u.epa - u.groupby("season").epa.transform("mean")
            C, keys = cells(u, who)
            r = share(C)
            print(f"{lab}: the team's part {F % r[:3]}, his value again {r[3]:.2f}, {r[4]} team-seasons", flush=True)
            # what the offense loses without him
            y = []
            for (s, t, q), c in zip(keys, C, strict=True):
                if s < 2012:
                    continue
                o = off[(off.season == s) & (off.posteam == t)]
                i = np.array([(g, q) in played for g in o.game_id])
                if i.sum() >= 6 and 1 <= (~i).sum():
                    val = c[2][c[0]].sum() / i.sum()
                    y.append((i.sum() * (~i).sum() / len(i), o.adj[i].mean() - o.adj[~i].mean(), val))
            y = np.array(y)
            M = np.random.default_rng(1).multinomial(len(y), np.ones(len(y)) / len(y), 2000) * y[:, 0]
            b = (M @ y[:, 1]) / M.sum(1)
            print(f"   without him the offense loses {np.average(y[:, 1], weights=y[:, 0]):+.2f} points a game ({np.quantile(b, 0.05):+.2f} to {np.quantile(b, 0.95):+.2f}), {len(y)} team-seasons; his value over average a game {np.average(y[:, 2], weights=y[:, 0]):+.2f}", flush=True)
            sd = u.v.std()
            for sh in (0.0, 0.5):
                z = []
                for j in range(8):
                    rg = np.random.default_rng(50 + j)
                    tot = np.sqrt(0.012)
                    X = []
                    for m, g, _, n in C:
                        t = rg.normal(0, tot * np.sqrt(sh))
                        mu = t + np.where(m, rg.normal(0, tot * np.sqrt(1 - sh)), rg.normal(0, tot * np.sqrt(1 - sh)))
                        X.append((m, g, n * mu + rg.normal(0, sd * np.sqrt(n)), n))
                    z.append(share(X, 5, j, 200)[:3])
                z = np.array(z)
                print(f"   made-up, team part {sh:.0%}: found {z[:, 0].mean():.2f}, range width {(z[:, 2] - z[:, 1]).mean():.2f}", flush=True)
