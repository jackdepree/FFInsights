# ruff: noqa: E501
"""Separate rebuild of H361 to H363's deciding numbers, from the raw files. pandas, plain points."""

import glob
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.linalg import lsqr

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
COL = ["game_id", "play_id", "season", "season_type", "posteam", "down", "ydstogo", "yardline_100", "epa", "pass", "rush", "pass_attempt", "qb_scramble", "two_point_attempt", "receiver_player_id", "passer_player_id", "yards_gained", "air_yards", "run_gap", "play_type"]
sys.argv = ["x", "x", "x"]
import ideas_rebuild as B  # noqa: E402  (positions only)

pos = B.ON.group_by("gsis_id", "season").agg(B.pl.col("group").mode().sort().first()).to_pandas()
pos = {(a, int(b)): g for a, b, g in pos.itertuples(index=False)}


def load(s):
    p = pd.read_parquet(glob.glob(f"{D}pbp/season={s}/*.parquet")[0], columns=COL)
    p = p[(p.season_type == "REG") & p.epa.notna() & p.down.notna() & p.play_type.isin(["run", "pass"]) & (p.two_point_attempt.fillna(0) == 0)]
    q = pd.read_parquet(glob.glob(f"{D}participation/season={s}/*.parquet")[0], columns=["nflverse_game_id", "play_id", "offense_players", "offense_personnel"])
    q = q[q.offense_players.fillna("") != ""].drop_duplicates(["nflverse_game_id", "play_id"])
    p = p.merge(q, left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "play_id"])
    p["ty"] = p.season.astype(str) + p.posteam
    p["men"] = p.offense_players.str.split(";")
    p["cell"] = p.season.astype(str) + "_" + p.down.astype(int).astype(str) + "_" + (p.ydstogo.clip(1, 12) // 2).astype(int).astype(str) + "_" + (p.yardline_100 // 20).astype(int).astype(str) + "_" + p.offense_personnel.fillna("").str.extract(r"(\d RB)")[0].fillna("") + p.offense_personnel.fillna("").str.extract(r"(\d TE)")[0].fillna("")
    return p.drop(columns=["offense_players", "offense_personnel", "nflverse_game_id"]).reset_index(drop=True)


with ThreadPoolExecutor(4) as ex:
    P = pd.concat(ex.map(load, range(2016, 2025)), ignore_index=True)
sn = P[["season", "ty", "pass", "men"]].explode("men")
sn = sn.groupby(["men", "season", "ty"])["pass"].agg(ps="sum", al="size").reset_index()
sn["g"] = [pos.get((m, s)) for m, s in zip(sn.men, sn.season, strict=True)]
sn = sn[sn.g.isin(["WR", "TE"])]
t = P[(P["pass"] == 1) & P.receiver_player_id.notna()].groupby(["receiver_player_id", "season"]).agg(yds=("yards_gained", "sum"), tg=("epa", "size"), ad=("air_yards", "mean")).reset_index().rename(columns={"receiver_player_id": "men"})
ly = sn.groupby(["men", "season", "g"]).ps.sum().reset_index().merge(t, on=["men", "season"], how="left").fillna({"yds": 0, "tg": 0})
ly = ly[ly.ps >= 200].copy()
ly["ypr"], ly["tps"] = ly.yds / ly.ps, ly.tg / ly.ps
ly["rad"], ly["rtp"] = ly.groupby(["season", "g"]).ad.rank(pct=True), ly.groupby(["season", "g"]).tps.rank(pct=True)
ly["season"] += 1
now = sn[(sn.ps >= 150) & (sn.season >= 2017)].merge(ly[["men", "season", "ypr", "rad", "rtp"]], on=["men", "season"])


def onoff(d, who, y):
    """who: ty -> list of men. Least squares with a dummy for every man-teammate-passer and every situation."""
    r = d.merge(who[["ty", "men"]].rename(columns={"men": "man"}), on="ty")
    r = r[r.receiver_player_id != r.man]
    r["on"] = [float(m in x) for m, x in zip(r.man, r.men, strict=True)]
    r["mk"] = r.man + r.ty
    k = r.groupby("mk").on.agg(["sum", "size"])
    r = r[r.mk.isin(k.index[(k["sum"] >= 30) & (k["size"] - k["sum"] >= 30)])]
    f1 = pd.factorize(r.mk + r.receiver_player_id + r.passer_player_id.fillna("x"))[0]
    f2 = pd.factorize(r.cell)[0] + f1.max() + 1
    n = len(r)
    X = sparse.csr_matrix((np.ones(2 * n), (np.tile(np.arange(n), 2), np.r_[f1, f2])))
    x, v = r.on.to_numpy(), r[y].to_numpy(float)
    x, v = x - X @ lsqr(X, x, atol=1e-7, btol=1e-7)[0], v - X @ lsqr(X, v, atol=1e-7, btol=1e-7)[0]
    b = (x @ v) / (x @ x)
    g = pd.Series(x * (v - b * x)).groupby(r.ty.to_numpy()).sum()
    se = np.sqrt((g**2).sum()) / (x @ x)
    return f"{b:+.3f} ({b - 1.645 * se:+.3f} to {b + 1.645 * se:+.3f}) {r.mk.nunique()} men-seasons, {n} rows"


T = P[(P["pass"] == 1) & P.receiver_player_id.notna() & (P.season >= 2017)]
print("H361", onoff(T, now.sort_values("ypr").groupby("ty").tail(1), "epa"))
w = now[(now.g == "WR") & (now.rad >= 2 / 3) & (now.rtp <= 0.5)]
print("H362", onoff(T[T.air_yards < 15], w, "epa"))
R = P[(P.play_type == "run") & (P.qb_scramble.fillna(0) == 0) & P.run_gap.isin(["tackle", "end"])].copy()
R["e"] = R.yards_gained - R.groupby("cell").yards_gained.transform("mean")
tot = R.groupby("ty").e.agg(["sum", "size"])
g = R[["season", "ty", "e", "men"]].explode("men").groupby(["men", "season", "ty"]).e.agg(["sum", "size"]).reset_index()
g = g[[pos.get((m, s)) == "WR" for m, s in zip(g.men, g.season, strict=True)]].merge(tot, left_on="ty", right_index=True, suffixes=("", "_t"))
g["off"] = g.size_t - g["size"]
g = g[(g["size"] >= 30) & (g.off >= 30)]
g["gap"] = g["sum"] / g["size"] - (g.sum_t - g["sum"]) / g.off
g["w"] = g["size"] * g.off / g.size_t
z = g.merge(g.assign(season=g.season - 1), on=["men", "season"], suffixes=("", "2"))
ww = 2 / (1 / z.w + 1 / z.w2)
C = np.cov(z.gap, z.gap2, aweights=ww)
print("H363 repeats", round(C[0, 1] / np.sqrt(C[0, 0] * C[1, 1]), 3), len(z), "pairs")
