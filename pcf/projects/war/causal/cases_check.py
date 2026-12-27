"""Cases 1 and 5 again, in pandas from the raw plays, sharing no code with cases.py."""

import os
from itertools import combinations

import numpy as np
import pandas as pd

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse/"
d = pd.concat([pd.read_parquet(f"{D}pbp/season={y}") for y in range(2021, 2025)])
d = d[(d.season_type == "REG") & (d.week < 18) & (d.qb_dropback == 1) & d.epa.notna()]


def table(mine, value, usual):
    g = mine.assign(v=value).groupby(["season", "week", "defteam"]).v.agg(["size", "mean"]).reset_index()
    g["u"] = [usual[(s, t)] for s, t in zip(g.season, g.defteam)]
    g["x"] = g["mean"] - g.u
    return g


def gap(g, out):
    a, b = g[out], g[~out]
    return (a["size"] * a.x).sum() / a["size"].sum() - (b["size"] * b.x).sum() / b["size"].sum()


# Johnson: out weeks from the snap counts
hurts = d[(d.posteam == "PHI") & (d.passer_player_name == "J.Hurts")]
usual = d[d.posteam != "PHI"].groupby(["season", "defteam"]).epa.mean()
g = table(hurts, hurts.epa, usual)
missed = {(2021, 4), (2021, 5), (2021, 6), (2022, 17), (2023, 6), (2023, 12), (2024, 4)}
out = np.array([(s, w) in missed for s, w in zip(g.season, g.week)])
real = gap(g, out)
raw = hurts.assign(o=[(s, w) in missed for s, w in zip(hurts.season, hurts.week)])
print("Hurts, points a dropback, raw:", raw.groupby("o").epa.mean().round(3).to_dict(), "adjusted gap", round(real, 3))
rng, null = np.random.default_rng(5), []
for _ in range(4000):
    o = out.copy()
    for s in g.season.unique():
        k = (g.season == s).to_numpy()
        o[k] = rng.permutation(o[k])
    null.append(gap(g, o))
print("luck does as much:", round(np.mean(np.array(null) <= real), 3))

# Hill and Waddle: every way of picking the five games
mia = d[(d.season == 2024) & (d.posteam == "MIA")]
two = mia.receiver_player_name.isin(["T.Hill", "J.Waddle"])
y = mia.receiving_yards.fillna(0).where(two, 0)
wr = set(pd.read_parquet(f"{D}rosters/season=2024").query("position == 'WR'").gsis_id)
o24 = d[(d.season == 2024) & (d.posteam != "MIA")]
usual = o24.receiving_yards.fillna(0).where(o24.receiver_player_id.isin(wr), 0).groupby([o24.season, o24.defteam]).mean()
g = table(mia, y, usual)
out = g.week.isin([3, 4, 5, 7, 17]).to_numpy()
real = gap(g, out)
every = []
for pick in combinations(range(len(g)), int(out.sum())):
    o = np.zeros(len(g), bool)
    o[list(pick)] = True
    every.append(gap(g, o))
o = mia.week.isin([3, 4, 5, 7, 17])
print("Hill and Waddle, yards a dropback, raw:", y.groupby(o).mean().round(2).to_dict(), "adjusted gap", round(real, 3), "luck", round(np.mean(np.array(every) <= real + 1e-12), 3))
print("a game:", y.groupby([mia.week]).sum().groupby(lambda w: w in (3, 4, 5, 7, 17)).mean().round(0).to_dict())
