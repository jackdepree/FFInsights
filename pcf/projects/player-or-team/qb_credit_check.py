# ruff: noqa: E501
"""Separate rebuild of QB_CREDIT_RULES.md's deciding numbers. pandas, sparse least squares."""

import glob
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.linalg import lsqr

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
COL = ["season", "season_type", "game_id", "play_id", "posteam", "defteam", "epa", "wpa", "down", "ydstogo", "yardline_100", "play_type", "qb_scramble", "qb_dropback", "two_point_attempt", "aborted_play", "air_yards", "cpoe", "passer_player_id", "rusher_player_id", "receiver_player_id"]


def one(s):
    p = pd.read_parquet(glob.glob(f"{D}pbp/season={s}/*.parquet")[0], columns=COL)
    p = p[(p.season_type == "REG") & p.epa.notna() & p.down.notna() & p.play_type.isin(["run", "pass"]) & (p.two_point_attempt.fillna(0) == 0)].copy()
    r = pd.read_parquet(glob.glob(f"{D}rosters/season={s}/*.parquet")[0], columns=["gsis_id", "position"]).dropna().drop_duplicates("gsis_id")
    p["pos"] = p.rusher_player_id.map(r.set_index("gsis_id").position)
    p["cell"] = p.down.astype(int).astype(str) + "_" + (p.ydstogo.clip(1, 12) // 2).astype(int).astype(str) + "_" + (p.yardline_100 // 20).astype(int).astype(str)
    p["scr"] = p.qb_scramble.fillna(0) == 1
    return p


with ThreadPoolExecutor(4) as ex:
    P = pd.concat(ex.map(one, range(2006, 2025)), ignore_index=True)
P["ts"], P["ds"] = P.posteam + P.season.astype(str), P.defteam + P.season.astype(str)


def out(v, d, keys):
    k, off = [], 0
    for q in keys:
        f = pd.factorize(d[q])[0] + off
        off = f.max() + 1
        k.append(f)
    n = len(d)
    X = sparse.csr_matrix((np.ones(n * len(k)), (np.tile(np.arange(n), len(k)), np.concatenate(k))))
    return v - X @ lsqr(X, v, atol=1e-8, btol=1e-8, iter_lim=400)[0]


def coef(d, y, x, keys, extra=()):
    Z = np.column_stack([out(d[c].to_numpy(float), d, keys) for c in (y, x, *extra)])
    return np.linalg.lstsq(Z[:, 1:], Z[:, 0], rcond=None)[0][0]


r = P[(P.season >= 2016) & (P.play_type == "run") & ~P.scr & P.pos.isin(["QB", "RB", "FB", "HB"]) & (P.ydstogo > 1)].copy()
r["x"], r["wp"] = (r.pos == "QB") * 1.0, 100 * r.wpa
a = r[r.aborted_play.fillna(0) == 0]
print("I1244: all %+.3f | fumbled snaps out %+.3f, win chance %+.3f" % (coef(r, "epa", "x", ["ts", "cell"]), coef(a, "epa", "x", ["ts", "cell"]), coef(a, "wp", "x", ["ts", "cell"])))
print("points a fumbled snap", r[r.aborted_play == 1].epa.mean().round(2), int((r.aborted_play == 1).sum()))

t = P[(P.season >= 2009) & (P.play_type == "pass") & P.passer_player_id.notna()].copy()
w = np.select([t.receiver_player_id.isna(), t.air_yards.isna(), t.air_yards < 2, t.air_yards < 10, t.air_yards < 20], [1, 0.5, 0.15, 0.45, 0.5], 0.65)
g = []
for who, least, ww, half in (("passer_player_id", 200, w, np.where(t.receiver_player_id.isna(), 1, 0.5)), ("receiver_player_id", 50, 1 - w, 0.5)):
    q = t.assign(a=t.epa * half, b=t.epa * ww).groupby([who, "season"]).agg(a=("a", "mean"), b=("b", "mean"), y=("epa", "mean"), n=("epa", "size")).reset_index()
    q = q[q.n >= least]
    q[["a", "b", "y"]] -= q.groupby("season")[["a", "b", "y"]].transform("mean")
    d = q.merge(q.assign(season=q.season - 1)[[who, "season", "y", "n"]], on=[who, "season"], suffixes=("", "2"))
    e = np.zeros(2)
    for s in range(2012, 2024):
        tr, te = d[d.season < s], d[d.season == s]
        for i, c in enumerate("ab"):
            h = np.polyfit(tr[c], tr.y2, 1, w=np.sqrt(tr.n2))
            e[i] += (te.n2 * (te.y2 - np.polyval(h, te[c])) ** 2).sum()
    g.append(100 * (1 - e[1] / e[0]))
print("H364: quarterbacks %+.2f%%, receivers %+.2f%%, average %+.2f%%" % (*g, np.mean(g)))

P["q"] = np.where(P.play_type == "pass", P.passer_player_id, P.rusher_player_id)
P["run"] = (P.play_type == "run") * 1.0
b = P[(P.play_type == "pass") & P.q.notna()].groupby(["season", "q"]).size()
u = P.set_index(["season", "q"])
u = u[u.index.isin(b[b >= 30].index)].reset_index()
u["ps"] = 1 - u.run
G = u.groupby(["season", "q", "game_id", "posteam"]).agg(n=("run", "size"), r=("run", "sum"), db=("ps", "sum"), cs=("cpoe", "sum"), cn=("cpoe", "count")).reset_index()
T = G.groupby(["season", "q"])[["n", "r", "cs", "cn"]].sum().reset_index()
T = pd.concat([T, T.assign(season=T.season + 1)]).groupby(["season", "q"]).sum().reset_index()
G = G.sort_values("db").groupby(["game_id", "posteam"]).tail(1).merge(T, on=["season", "q"], suffixes=("", "_"))
G = G[G.n_ - G.n >= 100]
G["sc"], G["acc"] = (G.r_ - G.r) / (G.n_ - G.n), (G.cs_ - G.cs) / (G.cn_ - G.cn)
P["e"] = P.epa - P.groupby(["season", "cell"]).epa.transform("mean")
x = P.merge(G[["game_id", "posteam", "q", "sc", "acc"]].rename(columns={"q": "st"}), on=["game_id", "posteam"])
o = (x.run == 1) & (x.q == x.st)
x["own"], x["backs"], x["pas"] = x.e * o, x.e * ((x.run == 1) & ~o), x.e * (x.run == 0)
h = x.groupby(["season", "game_id", "posteam"]).agg(own=("own", "sum"), backs=("backs", "sum"), pas=("pas", "sum"), sc=("sc", "first"), acc=("acc", "first")).reset_index().dropna()
h["ts"], h["win"], h["yr"] = h.posteam + h.season.astype(str), h.posteam + ((h.season - 2006) // 2).astype(str), h.season.astype(str)
gap = h.sc.quantile(0.9) - h.sc.quantile(0.1)
for lab, k in (("same season", ["ts"]), ("neighboring", ["win", "yr"])):
    print("H365", lab, {y: round(gap * coef(h, y, "sc", k, ("acc",)), 2) for y in ("own", "backs", "pas")}, len(h))

m = pd.concat([pd.read_parquet(glob.glob(f"{D}participation/season={s}/*.parquet")[0], columns=["nflverse_game_id", "play_id", "defense_man_zone_type", "offense_personnel"]) for s in range(2018, 2025)]).rename(columns={"nflverse_game_id": "game_id"})
v = P[((P.play_type == "pass") | P.scr)].merge(m[m.defense_man_zone_type.isin(["MAN_COVERAGE", "ZONE_COVERAGE"])], on=["game_id", "play_id"]).merge(G[["game_id", "posteam", "q", "sc"]].rename(columns={"q": "st"}), on=["game_id", "posteam"])
k = v.groupby(["season", "st"]).agg(n=("sc", "size"), sc=("sc", "mean")).reset_index()
cut = k[k.n >= 200].groupby("season").sc.quantile(0.75)
k["x"] = (k.sc >= k.season.map(cut)) * 1.0
v = v.merge(k[["season", "st", "x"]], on=["season", "st"])
v["man"] = 100.0 * (v.defense_man_zone_type == "MAN_COVERAGE")
v["c2"] = v.season.astype(str) + v.cell + v.offense_personnel.fillna("").str.extract(r"(\d) RB")[0].fillna("x") + v.offense_personnel.fillna("").str.extract(r"(\d) TE")[0].fillna("x")
print("H366: %+.2f points of man rate, %d dropbacks" % (coef(v, "man", "x", ["ds", "c2"]), len(v)))
