# ruff: noqa: E501
"""H369 (CREDIT_DEEPER_RULES.md, D): what a top receiver gives beyond his targets, in four parts.
`plant` never shows a real answer: it shuffles which games he missed, then adds a known effect.
`real` was first run 2026-12-26, after the CEO's 25%."""

import glob
import sys

import numpy as np
import pandas as pd

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
CH = ["pull on coverage", "comfort", "chains", "blocking"]


def games():
    """A row a game: each kind of play's count and points, who started, was the top receiver in."""
    out = []
    ids = pd.read_parquet(f"{D}players/players.parquet", columns=["gsis_id", "pfr_id"]).dropna()
    for s in range(2012, 2025):
        p = pd.read_parquet(glob.glob(f"{D}pbp/season={s}/*.parquet")[0], columns=["game_id", "season_type", "week", "posteam", "defteam", "play_type", "epa", "down", "yards_gained", "two_point_attempt", "aborted_play", "passer_player_id", "receiver_player_id", "rusher_player_id", "qb_scramble"])
        p = p[(p.season_type == "REG") & p.play_type.isin(["pass", "run"]) & p.epa.notna() & (p.two_point_attempt.fillna(0) == 0) & p.down.notna()]
        r = pd.read_parquet(glob.glob(f"{D}rosters/season={s}/*.parquet")[0], columns=["gsis_id", "position"]).dropna()
        wr = set(r[r.position == "WR"].gsis_id)
        t = p[p.receiver_player_id.isin(wr)].groupby(["posteam", "receiver_player_id"]).size().reset_index(name="n").sort_values("n").groupby("posteam").tail(1).set_index("posteam").receiver_player_id
        me = p.receiver_player_id == p.posteam.map(t)
        tg, late, scr = p.receiver_player_id.notna(), p.down >= 3, p.qb_scramble.fillna(0) == 1
        run = p.passer_player_id.isna() & ~scr
        kind = np.select([scr | (~tg & ~run), tg & late, me, tg, run & (p.yards_gained >= 10)], ["comfort", "chains", "own", "mates", "long"], "short")
        g = p.assign(kind=kind).groupby(["game_id", "week", "posteam", "defteam", "kind"]).epa.agg(["sum", "size"]).unstack("kind", fill_value=0)
        g.columns = [f"{a}_{b}" for a, b in g.columns]
        g = g.reset_index()
        q = p[p.passer_player_id.notna()].groupby(["game_id", "posteam", "passer_player_id"]).size().reset_index(name="n").sort_values("n").groupby(["game_id", "posteam"]).tail(1)
        g = g.merge(q[["game_id", "posteam", "passer_player_id"]], on=["game_id", "posteam"])
        sn = pd.read_parquet(glob.glob(f"{D}snap_counts/season={s}/*.parquet")[0], columns=["game_id", "pfr_player_id", "offense_snaps"])
        sn = sn[sn.offense_snaps > 0].merge(ids, left_on="pfr_player_id", right_on="pfr_id")
        on = set(zip(sn.game_id, sn.gsis_id, strict=True))
        g["inn"] = [(a, t[b]) in on for a, b in zip(g.game_id, g.posteam, strict=True)]
        g["season"] = s
        out.append(g)
    g = pd.concat(out, ignore_index=True).fillna(0).sort_values(["season", "posteam", "week"])
    k = g.groupby(["season", "posteam"]).inn
    g["before"] = g.inn & (k.shift(-1) == False)  # noqa: E712
    return g


def parts(g, col):
    """One row a team, season and quarterback: the loss in points a game, by part."""
    out = []
    for key, d in g.groupby(["season", "posteam", "passer_player_id"]):
        a, b = d[d.inn & ~d.before], d[d[col]]
        if len(a) < 3 or not len(b):
            continue
        m = lambda x, c: x[c].mean()  # noqa: E731
        rate = lambda x, k: x[f"sum_{k}"].sum() / max(x[f"size_{k}"].sum(), 1)  # noqa: E731
        o = rate(b, "mates")
        out.append((key[0], key[1], len(a) * len(b) / (len(a) + len(b)), m(a, "size_mates") * (rate(a, "mates") - o) + m(a, "sum_short") - m(b, "sum_short"), m(a, "sum_comfort") - m(b, "sum_comfort"), m(a, "sum_chains") - m(b, "sum_chains"), m(a, "sum_long") - m(b, "sum_long"), m(a, "sum_own") - m(a, "size_own") * o, sum(m(a, f"sum_{k}") - m(b, f"sum_{k}") for k in ("mates", "short", "comfort", "chains", "long", "own"))))
    return np.array([r[2:] for r in out])


def judge(o, b=None, n=2000, seed=0):
    rg = np.random.default_rng(seed)

    def dr(x):
        w = rg.multinomial(len(x), np.ones(len(x)) / len(x), n) * x[:, 0]
        return (w @ x[:, 1:]) / w.sum(1, keepdims=True), (x[:, :1] * x[:, 1:]).sum(0) / x[:, 0].sum()

    B, e = dr(o)
    if b is not None:
        B2, e2 = dr(b)
        B, e = B - B2, e - e2
    order = np.array([(B[:, i] > B[:, i + 1]).mean() for i in range(3)])
    if np.quantile(B[:, :4].sum(1), 0.05) <= 0:
        return e, np.quantile(B, [0.05, 0.95], axis=0), order, "unclear"  # no loss to split
    v = "held" if (np.diff(e[:4]) < 0).all() and order[0] >= 0.9 else "failed" if (order <= 0.1).any() else "unclear"
    return e, np.quantile(B, [0.05, 0.95], axis=0), order, v


if __name__ == "__main__":
    g = games()
    g["out"] = ~g.inn
    print("teams' games without their top receiver:", int(g.out.sum()))
    if sys.argv[1] == "plant":
        for lab, eff in (("the CEO's order, 3 points in all", (1.4, 0.8, 0.5, 0.3)), ("the CEO's order, 6 points", (2.8, 1.6, 1.0, 0.6)), ("chains first, 3 points", (0.3, 0.5, 1.7, 0.5)), ("nothing", (0, 0, 0, 0))):
            E, V, W = [], [], []
            for k in range(16):
                x = g.copy()
                rg = np.random.default_rng(k)
                x["out"] = x.groupby(["season", "posteam", "passer_player_id"]).out.transform(lambda v: rg.permutation(v.to_numpy()))  # noqa: B023
                x["inn"], x["before"] = ~x.out, False
                for c, e in zip(("sum_short", "sum_comfort", "sum_chains", "sum_long"), eff, strict=True):
                    x[c] += e * x.inn
                e, q, _, v = judge(parts(x, "out"), n=600, seed=k)
                E.append(e)
                V.append(v)
                W.append(q[1] - q[0])
            print(lab, "| found", dict(zip(CH, np.round(np.mean(E, 0)[:4], 2), strict=True)), "| range width", np.round(np.mean(W, 0)[:4], 1), {v: V.count(v) for v in ("held", "unclear", "failed")}, flush=True)
    if sys.argv[1] == "real":
        a, b = parts(g, "out"), parts(g, "before")
        print("team-seasons out", len(a), "| fake date", len(b))
        for lab, r in (("loss without him, less the fake date (decides)", judge(a, b, 4000)), ("loss without him", judge(a, None, 4000)), ("the game before (fake date)", judge(b, None, 4000))):
            e, q, order, v = r
            print("\n" + lab, "|", v, "| neighbors in order", np.round(order, 2))
            for i, k in enumerate([*CH, "own early targets", "all"]):
                print(f"  {k:18s} {e[i]:+.2f} ({q[0, i]:+.2f} to {q[1, i]:+.2f})")
