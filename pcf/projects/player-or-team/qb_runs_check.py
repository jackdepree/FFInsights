# ruff: noqa: E501
"""Separate rebuild of I1242's deciding number. pandas, straight from the play-by-play."""

import glob
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/pbp/season="


def one(s):
    p = pd.read_parquet(glob.glob(f"{D}{s}/*.parquet")[0], columns=["season_type", "play_type", "epa", "qb_scramble", "two_point_attempt", "passer_player_id", "rusher_player_id"])
    p = p[(p.season_type == "REG") & p.play_type.isin(["pass", "run"]) & p.epa.notna() & (p.two_point_attempt.fillna(0) == 0)]
    a = p[(p.play_type == "pass") & p.passer_player_id.notna()].groupby("passer_player_id").epa.agg(["sum", "size"])
    b = p[(p.play_type == "run") & p.rusher_player_id.notna()].groupby("rusher_player_id").epa.agg(["sum", "size"])
    x = a[a["size"] >= 100].join(b, suffixes=("", "_r")).fillna(0)
    x["n"] = x["size"] + x.size_r
    x = x[x.n >= 200]
    x["old"], x["new"] = x["sum"] / x["size"], (x["sum"] + x.sum_r) / x.n
    for k in ("old", "new"):
        x[k] -= np.average(x[k], weights=x.n)
    return x[["old", "new", "n"]].assign(season=s).rename_axis("q").reset_index()


with ThreadPoolExecutor(4) as ex:
    A = pd.concat(ex.map(one, range(2006, 2025)))
d = A.merge(A.assign(season=A.season - 1)[["q", "season", "new", "n"]], on=["q", "season"], suffixes=("", "2"))
e = {"old": 0.0, "new": 0.0}
for s in range(2009, 2024):
    tr, te = d[d.season < s], d[d.season == s]
    for k in e:
        b, a = np.polyfit(tr[k], tr.new2, 1, w=np.sqrt(tr.n2))
        e[k] += (te.n2 * (te.new2 - a - b * te[k]) ** 2).sum()
print("separate rebuild: %+.2f%%, %d pairs" % (100 * (1 - e["new"] / e["old"]), (d.season >= 2009).sum()))
