"""H369 rebuilt apart from receiver_channels.py: one regression a game instead of averaged pairs.
A game's points in each channel on 'he is out' and 'last game before he is out', with a level for each
team, season and quarterback. Out less before is the loss; teams are redrawn whole."""

import glob

import numpy as np
import polars as pl

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
c = pl.col
ids = pl.read_parquet(f"{D}players/players.parquet").select("gsis_id", pfr_player_id="pfr_id").drop_nulls()
rows = []
for s in range(2012, 2025):
    p = pl.read_parquet(glob.glob(f"{D}pbp/season={s}/*.parquet")[0]).filter(
        c("season_type") == "REG", c("play_type").is_in(["pass", "run"]), c("epa").is_not_null(), c("down").is_not_null(), c("two_point_attempt").fill_null(0) == 0)
    wr = pl.read_parquet(glob.glob(f"{D}rosters/season={s}/*.parquet")[0]).filter(c("position") == "WR")["gsis_id"].drop_nulls().unique()
    top = p.filter(c("receiver_player_id").is_in(wr.to_list())).group_by("posteam", "receiver_player_id").len().sort("len", "receiver_player_id").group_by("posteam").last().select("posteam", top="receiver_player_id")
    p = p.join(top, on="posteam")
    tgt, late = c("receiver_player_id").is_not_null(), c("down") >= 3
    scr = c("qb_scramble").fill_null(0) == 1
    run = c("passer_player_id").is_null() & ~scr
    p = p.with_columns(ch=pl.when(scr | (~tgt & ~run)).then(pl.lit("comfort")).when(run & (c("yards_gained") >= 10)).then(pl.lit("long")).when(run).then(pl.lit("short")).when(late).then(pl.lit("chains")).when(c("receiver_player_id") == c("top")).then(pl.lit("own")).otherwise(pl.lit("mates")))
    g = p.group_by("game_id", "week", "posteam", "top").agg(*[c("epa").filter(c("ch") == k).sum().alias(k) for k in ("mates", "short", "comfort", "chains", "long", "own")], *[(c("ch") == k).sum().alias("n_" + k) for k in ("mates", "own")], qb=c("passer_player_id").drop_nulls().mode().sort().first())
    sn = pl.read_parquet(glob.glob(f"{D}snap_counts/season={s}/*.parquet")[0]).filter(c("offense_snaps") > 0).join(ids, on="pfr_player_id").select("game_id", top="gsis_id", inn=pl.lit(True)).unique()
    rows.append(g.join(sn, on=["game_id", "top"], how="left").with_columns(c("inn").fill_null(False), season=pl.lit(s)))
g = pl.concat(rows).sort("season", "posteam", "week").with_columns(before=c("inn") & (c("inn").shift(-1).over("season", "posteam") == False).fill_null(False))  # noqa: E712
u = ["season", "posteam", "qb"]
g = g.with_columns(a=(c("inn") & ~c("before")).sum().over(u), x=(~c("inn")).cast(int), z=c("before").cast(int)).filter(c("a") >= 3, (c("x") + c("z")).sum().over(u) > 0)
# early targets: his share of them is replaced at the teammates' usual points a target
rate = c("mates").filter(c("inn")).sum().over(u) / c("n_mates").filter(c("inn")).sum().over(u)
g = g.with_columns(r=rate).with_columns(pull=c("short") + c("mates") + c("own") - (c("own") - c("n_own") * c("r")) - (c("n_mates") + c("n_own")) * c("r"), chains_=c("chains"), all_=pl.sum_horizontal("mates", "short", "comfort", "chains", "long", "own"))
Y = ["pull", "comfort", "chains_", "long", "all_"]
d = g.with_columns([(c(k) - c(k).mean().over(u)).alias(k) for k in [*Y, "x", "z"]])
key = d.select(pl.concat_str(u).rank("dense").cast(int) - 1).to_series().to_numpy()
X, V = d.select("x", "z").to_numpy().astype(float), d.select(Y).to_numpy()
K = key.max() + 1
XX = np.zeros((K, 2, 2))
XY = np.zeros((K, 2, len(Y)))
np.add.at(XX, key, X[:, :, None] * X[:, None, :])
np.add.at(XY, key, X[:, :, None] * V[:, None, :])
f = lambda w: np.linalg.solve(np.tensordot(w, XX, 1), np.tensordot(w, XY, 1))  # noqa: E731
rg = np.random.default_rng(1)
e, B = f(np.ones(K)), np.array([f(rg.multinomial(K, np.ones(K) / K).astype(float)) for _ in range(3000)])
print("games without him", int(g["x"].sum()), "| team-seasons", K)
for lab, a, b in (("less the fake date", e[1] - e[0], B[:, 1] - B[:, 0]), ("raw", -e[0], -B[:, 0])):
    print(lab, "| neighbors in order", [(round(float((b[:, i] > b[:, i + 1]).mean()), 2)) for i in range(3)])
    for i, k in enumerate(Y):
        print(f"  {k:8s} {a[i]:+.2f} ({np.quantile(b[:, i], 0.05):+.2f} to {np.quantile(b[:, i], 0.95):+.2f})")
