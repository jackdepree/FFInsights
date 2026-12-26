"""H376's deciding number rebuilt another way: one long table of credits, one regression with interactions."""

import os
import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/shifts")
from h376 import SACK, TKL, one

D, c = os.environ["PCF_DATA_DIR"], pl.col
S = []
for y in range(2016, 2025):
    cols = ["game_id", "play_id", "defteam", "qb_dropback", "play_type", "qb_scramble", "qb_kneel"]
    b = pl.read_parquet(one(f"pbp/season={y}/*.parquet"), columns=[*cols, "yards_gained", *SACK, *TKL])
    b = b.with_columns(c("play_id").cast(pl.Int64), c("qb_dropback").fill_null(0))
    b = b.filter(
        (c("qb_dropback") == 1)
        | ((c("play_type") == "run") & (c("qb_scramble") == 0) & (c("qb_kneel") == 0))
    ).with_columns(kind=pl.when(c("qb_dropback") == 1).then(pl.lit("P")).otherwise(pl.lit("R")))
    a = pl.read_parquet(one(f"participation/season={y}/*.parquet"))
    a = a.select(c("nflverse_game_id").alias("game_id"), c("play_id").cast(pl.Int64), "defense_players")
    on = b.join(a, on=["game_id", "play_id"]).select(
        "game_id", "play_id", "defteam", "kind", c("defense_players").str.split(";").alias("p")
    )
    on = on.explode("p")
    cr = [b.filter(c("kind") == "P").select("game_id", "play_id", c(k).alias("p")) for k in SACK]
    short = b.filter((c("kind") == "R") & (c("yards_gained") <= 2))
    cr += [short.select("game_id", "play_id", c(k).alias("p")) for k in TKL]
    cr = pl.concat(cr).drop_nulls().unique().with_columns(h=pl.lit(1.0))
    on = on.join(cr, on=["game_id", "play_id", "p"], how="left")
    S.append(
        on.group_by("p", "defteam", "kind").agg(n=pl.len(), h=c("h").sum()).with_columns(season=pl.lit(y))
    )
s = pl.concat(S)
team = s.group_by("season", "p", "defteam").agg(c("n").sum()).sort("n").group_by("season", "p").last()
r = s.group_by("season", "p", "kind").agg(c("n", "h").sum()).with_columns(v=c("h") / c("n"))
w = r.pivot(on="kind", index=["season", "p"], values=["n", "v"]).filter((c("n_P") >= 100) & (c("n_R") >= 100))
pos = pl.concat(
    [
        pl.read_parquet(one(f"*roster*/season={y}/*.parquet"), columns=["gsis_id", "depth_chart_position"])
        .with_columns(season=pl.lit(y))
        for y in range(2016, 2025)
    ]
).rename({"gsis_id": "p"})
G = {"DT": "i", "NT": "i", "DE": "e", "OLB": "e", "EDGE": "e"}
pos = pos.with_columns(g=c("depth_chart_position").replace_strict(G, default=None)).drop_nulls("g")
w = w.join(pos.group_by("season", "p").agg(c("g").min()), on=["season", "p"]).join(
    team.drop("n"), on=["season", "p"]
)
for k in "PR":
    w = w.with_columns((c("v_" + k) - c("v_" + k).mean().over("season", "g")).alias(k))
j = w.join(w.with_columns(c("season") - 1), on=["season", "p"], suffix="2")
mv = (j["defteam"] != j["defteam2"]).to_numpy().astype(float)
sh = {}
for k in "PR":
    x = j[k].to_numpy()
    b = np.linalg.lstsq(np.column_stack([1 - mv, mv, x * (1 - mv), x * mv]), j[k + "2"].to_numpy(), rcond=None)
    sh[k] = b[0][3] / b[0][2]
print(f"rebuild: moves {int(mv.sum())}, stays {int((1 - mv).sum())}; kept", {k: round(float(v), 3) for k, v in sh.items()}, "difference", round(float(sh["P"] - sh["R"]), 3))
