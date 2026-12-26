# ruff: noqa: E501
"""W74 for H372 to H375: how small a change could these comparisons see? Never prints the real on/off difference.

    PCF_DATA_DIR=... python projects/shifts/can_we_see_it.py > projects/shifts/can_we_see_it.txt

Top linemen come from the season before: the 40 edge and 40 interior men with the most sacks, hits and tackles for
loss a game. Each defense's plays are compared inside the same game with the man on and off, holding down, distance,
score and clock. The error is by game. Seeable = 2.49 errors (80% of the time, on a 90% interval)."""
import glob
import os

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"]
Y = range(2016, 2025)
one = lambda pat: [f for f in glob.glob(f"{D}/raw/**/{pat}", recursive=True)]  # noqa: E731
PC = ["season", "week", "game_id", "play_id", "defteam", "down", "ydstogo", "score_differential", "game_seconds_remaining", "yardline_100", "play_type", "qb_dropback", "no_huddle", "run_location", "run_gap", "yards_gained", "success", "sack", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id", "qb_kneel", "qb_spike", "qb_scramble"]
pbp = pl.concat([pl.read_parquet(f, columns=PC).with_columns(pl.col("season").cast(pl.Int64), pl.col("play_id").cast(pl.Int64)) for y in range(2015, 2025) for f in one(f"pbp/season={y}/*.parquet")[:1]], how="vertical_relaxed")
par = pl.concat([pl.read_parquet(f, columns=["nflverse_game_id", "play_id", "defense_players", "number_of_pass_rushers", "time_to_throw", "was_pressure"]).with_columns(pl.col("play_id").cast(pl.Int64)) for y in Y for f in one(f"participation/season={y}/*.parquet")[:1]], how="vertical_relaxed").rename({"nflverse_game_id": "game_id"})
ros = pl.concat([pl.read_parquet(f, columns=["season", "gsis_id", "position", "depth_chart_position"]).with_columns(pl.col("season").cast(pl.Int64)) for f in one("*roster*/season=*/*.parquet") if any(f"season={y}" in f for y in Y)], how="vertical_relaxed").drop_nulls("gsis_id").unique(["season", "gsis_id"])
wk = pl.concat([pbp.select("season", "game_id", pl.col(c).alias("p")) for c in PC if c.endswith("player_id")]).drop_nulls("p")
prod = wk.group_by("season", "p").agg(pl.len().alias("n"), pl.col("game_id").n_unique()).with_columns(pl.col("season") + 1).rename({"p": "gsis_id"})
grp = pl.when(pl.col("depth_chart_position").is_in(["DT", "NT"])).then(pl.lit("interior")).when(pl.col("depth_chart_position").is_in(["DE", "OLB", "EDGE"])).then(pl.lit("edge"))
star = ros.with_columns(grp.alias("g")).drop_nulls("g").join(prod, on=["season", "gsis_id"]).with_columns(pl.col("n").rank("ordinal", descending=True).over("season", "g").alias("r")).filter(pl.col("r") <= 40)
pl_ = pbp.filter(pl.col("season").is_in(list(Y)) & pl.col("play_type").is_in(["run", "pass"]) & (pl.col("qb_kneel") == 0) & (pl.col("qb_spike") == 0) & pl.col("down").is_not_null()).join(par, on=["game_id", "play_id"]).filter(pl.col("defense_players").str.len_chars() > 0)
long = pl_.select("season", "game_id", "play_id", pl.col("defense_players").str.split(";").alias("p")).explode("p").join(star.select("season", pl.col("gsis_id").alias("p"), "g"), on=["season", "p"])
dt = pbp.select("game_id", "play_id", "defteam")
men = long.join(dt, on=["game_id", "play_id"]).group_by("game_id", "defteam", "p", "g").len()
on = long.select("game_id", "play_id", "p").with_columns(pl.lit(1).alias("on"))
d = pl_.join(men.select("game_id", "defteam", "p", "g"), on=["game_id", "defteam"]).join(on, on=["game_id", "play_id", "p"], how="left").with_columns(off=1 - pl.col("on").fill_null(0)).sort("p", "game_id", "play_id")
d = d.with_columns(first=((pl.col("off") == 1) & (pl.col("off").shift(1).over("p", "game_id") == 0)).cast(pl.Int8).fill_null(0))
inside = ((pl.col("run_location") == "middle") | (pl.col("run_gap") == "guard")).fill_null(False).cast(float)
d = d.with_columns(run=((pl.col("play_type") == "run") & (pl.col("qb_scramble") == 0)).cast(float), inside=inside, pr=pl.col("was_pressure").cast(float), blitz=(pl.col("number_of_pass_rushers") >= 5).cast(float), ttt=pl.col("time_to_throw").cast(float).clip(0, 8), yds=pl.col("yards_gained").cast(float).clip(-5, 20), hur=pl.col("no_huddle").cast(float))
print(f"seasons 2016-2024; {star.select('gsis_id').n_unique()} men; {d.select('p', 'game_id').n_unique()} man-games; plays off {d['off'].mean():.2f}, first play after he leaves {d['first'].mean():.3f}\n")


def see(x, y, t):
    """The error of the on/off gap within a man-game, with situation held; the planted share found."""
    x = x.drop_nulls([y]).with_columns(k=pl.concat_str("p", "game_id"))
    z = [pl.col(t).cast(float).alias("t"), pl.col(y).alias("y"), *[(pl.col("down") == k).cast(float).alias(f"d{k}") for k in (2, 3, 4)], pl.col("ydstogo").cast(float).clip(0, 20).alias("q"), (pl.col("score_differential").fill_null(0).cast(float) / 10).alias("s"), (pl.col("game_seconds_remaining").fill_null(0).cast(float) / 900).alias("c"), (pl.col("yardline_100").cast(float) / 50).alias("f"), ((pl.col("down") == 3) & (pl.col("ydstogo") >= 6)).cast(float).alias("l")]
    x = x.select("k", "game_id", *z)
    v = [c for c in x.columns if c not in ("k", "game_id")]
    x = x.with_columns([pl.col(c) - pl.col(c).mean().over("k") for c in v])
    C = x.select([c for c in v if c not in ("t", "y")]).to_numpy()
    T, W = x["t"].to_numpy(), x["y"].to_numpy()
    rt = T - C @ np.linalg.lstsq(C, T, rcond=None)[0]
    ry = W - C @ np.linalg.lstsq(C, W, rcond=None)[0]
    e = ry - rt * (rt @ ry) / (rt @ rt)
    g = np.unique(x["game_id"].to_numpy(), return_inverse=True)[1]
    se = np.sqrt((np.bincount(g, rt * e) ** 2).sum()) / (rt @ rt)
    return se, len(x)


passes, runs = pl.col("qb_dropback") == 1, pl.col("run") == 1
Q = [("H372/3 calls a run", "run", None, 0.03), ("H373 inside, of runs", "inside", runs, 0.03), ("H373 no-huddle", "hur", None, 0.02), ("H374 pressure", "pr", passes, 0.03), ("H374 seconds to throw", "ttt", passes, 0.05), ("H374 five or more rushers", "blitz", passes, 0.03), ("H375 yards a run", "yds", runs, 0.20)]
print("| Question | Men | When | Plays | Usual level | Seeable change | Size worth finding | Can we see it? |\n|---|---|---|---|---|---|---|---|")
for name, y, f, want in Q:
    for gr in ("edge", "interior"):
        for t, lab in (("off", "all plays off"), ("first", "first play off")):
            if t == "first" and "H373" not in name and "H372" not in name:
                continue
            x = d.filter(pl.col("g") == gr)
            x = x.filter((pl.col("off") == 0) | (pl.col("first") == 1)) if t == "first" else x
            x = x.filter(f) if f is not None else x
            se, n = see(x, y, t)
            print(f"| {name} | {gr} | {lab} | {n:,} | {x[y].mean():.3f} | {2.49 * se:.3f} | {want} | {'yes' if 2.49 * se <= want else 'no'} |")
