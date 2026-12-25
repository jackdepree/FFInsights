# ruff: noqa: E501
"""I1116 on older seasons, and a separate check of the first test (rules: RECEIVERS.md). pandas."""

import glob
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/pbp/season="
COL = ["season", "season_type", "down", "ydstogo", "epa", "pass_attempt", "rush_attempt", "two_point_attempt", "complete_pass", "interception", "receiver_player_id", "rusher_player_id"]


def one(s):
    d = pd.read_parquet(glob.glob(f"{D}{s}/*.parquet")[0], columns=COL)
    d = d[(d.season_type == "REG") & d.epa.notna() & (d.two_point_attempt.fillna(0) == 0) & d.down.notna()]
    r = d[(d.rush_attempt == 1) & d.rusher_player_id.notna()].groupby("rusher_player_id").size()
    t = d[(d.pass_attempt == 1) & d.receiver_player_id.notna()].copy()
    t["y"] = t.epa - t.groupby(["down", t.ydstogo.clip(upper=12) // 3]).epa.transform("mean")
    t["it"] = t.interception.fillna(0) == 1
    inc = t[(t.complete_pass == 0) & ~t.it].groupby("down").y.mean()
    t["new"] = np.where(t.it, t.down.map(inc), t.y)
    g = t.groupby("receiver_player_id").agg(n=("y", "size"), old=("y", "sum"), new=("new", "sum"), ints=("it", "sum")).reset_index().rename(columns={"receiver_player_id": "id"})
    g["back"] = g.id.map(r).fillna(0).ge(50)
    return g.assign(season=s), len(t), t.it.sum()


with ThreadPoolExecutor(6) as ex:
    parts = list(ex.map(one, range(1999, 2025)))
A = pd.concat([p[0] for p in parts])
print("targets by season", {int(p[0].season.iloc[0]): (p[1], int(p[2])) for p in parts if p[0].season.iloc[0] % 4 == 0})
V = pd.concat([A[["id", "season", "n", "old", "new"]].assign(season=lambda x, b=b: x.season + b + 1, n=lambda x, w=w: x.n * w, old=lambda x, w=w: x.old * w, new=lambda x, w=w: x.new * w) for b, w in ((0, 1), (1, 0.5), (2, 0.25))]).groupby(["id", "season"]).sum().reset_index()
V["a"], V["b"] = V.old / (V.n + 60), V.new / (V.n + 60)
d = A[A.n >= 50].merge(V[["id", "season", "a", "b"]], on=["id", "season"])
d["y"], d["yn"] = d.old / d.n, d.new / d.n


def test(lab, years, first, y="y"):
    e = []
    for s in years:
        tr, te = d[(d.season < s) & (d.season >= first)], d[d.season == s]
        q = {}
        for v in ("a", "b"):
            X = lambda z: np.column_stack([np.ones(len(z)), z.back, z[v]]).astype(float)  # noqa: B023, E731
            w = np.sqrt(tr.n.to_numpy())
            h = np.linalg.lstsq(X(tr) * w[:, None], tr[y].to_numpy() * w, rcond=None)[0]
            q[v] = te.n.to_numpy() * (te[y].to_numpy() - X(te) @ h) ** 2
        e.append(pd.DataFrame({"id": te.id.to_numpy(), "d": q["a"] - q["b"], "t": q["a"]}))
    M = pd.concat(e).groupby("id")[["d", "t"]].sum().to_numpy()
    W = np.random.default_rng(3).multinomial(len(M), np.ones(len(M)) / len(M), 4000) @ M
    lo, hi = np.quantile(W[:, 0] / W[:, 1], [0.05, 0.95])
    z = d[d.season.isin(list(years))]
    print(f"{lab}: {100 * M[:, 0].sum() / M[:, 1].sum():+.2f}% ({100 * lo:+.2f} to {100 * hi:+.2f}) | {len(z)} pairs | r old {z.a.corr(z[y]):.3f} new {z.b.corr(z[y]):.3f}")


# interceptions name the receiver in some seasons only: a season counts if 300+ do and incompletions are there
ok = {int(p[0].season.iloc[0]): (p[1], int(p[2])) for p in parts}
print("all seasons (targets, interceptions with a receiver named)", ok)
good = {s for s, (t, i) in ok.items() if i >= 300 and t >= 14000}
print("complete seasons", sorted(good))
test("AS WRITTEN 2003-2015, broken by missing names", range(2003, 2016), 2000)
use = [s for s in range(2000, 2016) if {s, s - 1, s - 2, s - 3} & set(range(1999, 2016)) <= good]
keep = d.copy()
d = keep[keep.season.isin(use) | (keep.season >= 2016)]
print("forecast seasons with complete inputs, before 2016:", use)
old = [s for s in use if len([u for u in use if u < s]) >= 1]
test(f"COMPLETE SEASONS ONLY {old}", old, 1999)
test("  scored the new way", old, 1999, "yn")
test("2016-2017, not in either test before", [2016, 2017], 1999)
test("2018-2024, to check the first test", range(2018, 2025), 2017)
test("all complete seasons together", [*old, *range(2016, 2025)], 1999)
A = A[A.season.isin(good)]
z = d.merge(A.assign(season=A.season + 1, ir=A.ints / A.n)[["id", "season", "ir", "n"]].rename(columns={"n": "pn"}), on=["id", "season"])
z = z[z.pn >= 50]
print("interceptions a target, does a receiver repeat it?", round((z.ints / z.n).corr(z.ir), 3), len(z))
