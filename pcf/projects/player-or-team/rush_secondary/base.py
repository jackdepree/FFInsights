# ruff: noqa: E501
"""One row per dropback, 2017-2024, with the rush rating of the front men on the field (RUSH_RULES.md). Run from pcf/."""
import glob
import os

import polars as pl

D = os.environ["PCF_DATA_DIR"]
OUT = f"{D}/interim/rush_secondary"
VOE = f"{D}/outputs/voe/1ac8bb36ae324e7fb24a2ab84b54a9e6/history.parquet"
Y = range(2017, 2025)
FRONT = ["DT", "NT", "DE", "OLB", "EDGE"]
one = lambda pat: glob.glob(f"{D}/raw/nflverse/{pat}")[0]  # noqa: E731
PC = ["season", "season_type", "game_id", "play_id", "posteam", "defteam", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "drive", "shotgun",
      "qb_dropback", "qb_kneel", "qb_spike", "two_point_attempt", "play_type", "pass_attempt", "sack", "complete_pass", "cpoe", "air_yards", "pass_location", "epa", "qb_hit",
      "solo_tackle_1_player_id", "assist_tackle_1_player_id", "pass_defense_1_player_id", "interception_player_id"]
i64 = pl.col("season", "play_id").cast(pl.Int64)


def load():
    pbp = pl.concat([pl.read_parquet(one(f"pbp/season={y}/*.parquet"), columns=PC).with_columns(i64) for y in Y], how="vertical_relaxed")
    par = pl.concat([pl.read_parquet(one(f"participation/season={y}/*.parquet"), columns=["nflverse_game_id", "play_id", "offense_personnel", "defense_personnel", "defense_players", "time_to_throw", "was_pressure"]).with_columns(pl.col("play_id").cast(pl.Int64)) for y in Y], how="vertical_relaxed").rename({"nflverse_game_id": "game_id"})
    ros = pl.concat([pl.read_parquet(one(f"rosters/season={y}/*.parquet"), columns=["season", "gsis_id", "position", "depth_chart_position"]).with_columns(pl.col("season").cast(pl.Int64)) for y in Y], how="vertical_relaxed")
    ros = ros.drop_nulls("gsis_id").sort("season", "gsis_id", "depth_chart_position").unique(["season", "gsis_id"], keep="first", maintain_order=True).rename({"gsis_id": "p"})
    return pbp, par, ros


def build():
    pbp, par, ros = load()
    # pbp kept whole for the lag placebo, then cut to dropbacks
    pbp = pbp.sort("game_id", "play_id").with_columns(prev_epa=pl.col("epa").shift(1).over("game_id", "drive"), drive_n=pl.int_range(pl.len()).over("game_id", "drive"))
    x = pbp.filter((pl.col("qb_dropback") == 1) & (pl.col("qb_kneel") == 0) & (pl.col("qb_spike") == 0) & (pl.col("two_point_attempt") == 0) & pl.col("down").is_not_null() & pl.col("epa").is_not_null())
    x = x.join(par, on=["game_id", "play_id"]).filter((pl.col("defense_players").str.len_chars() > 0) & (pl.col("defense_personnel").str.len_chars() > 0))
    long = x.select("season", "game_id", "play_id", pl.col("defense_players").str.split(";").alias("p")).explode("p").join(ros, on=["season", "p"], how="left")
    v = pl.read_parquet(VOE, columns=["gsis_id", "season", "job", "value"]).filter(pl.col("job") == "rush").select(pl.col("gsis_id").alias("p"), (pl.col("season").cast(pl.Int64) + 1).alias("season"), "value")
    front_ids = ros.filter(pl.col("depth_chart_position").is_in(FRONT)).select("p").unique()
    # no value last season: the 25th percentile of last season's front men
    repl = v.join(front_ids, on="p").group_by("season").agg(r=pl.col("value").quantile(0.25))
    front = long.filter(pl.col("depth_chart_position").is_in(FRONT)).join(v, on=["season", "p"], how="left").join(repl, on="season")
    front = front.group_by("game_id", "play_id").agg(rating=pl.col("value").fill_null(pl.col("r")).mean(), n_front=pl.len(), n_new=pl.col("value").is_null().sum())
    dbs = long.filter(pl.col("position") == "DB").group_by("game_id", "play_id").agg(dbset=pl.col("p").sort().str.join("+"), n_db=pl.len())
    return x.join(front, on=["game_id", "play_id"]).join(dbs, on=["game_id", "play_id"])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    d = build()
    d.write_parquet(f"{OUT}/dropbacks.parquet")
    print("rows", d.height, "games", d["game_id"].n_unique())
    print(d.group_by("season").agg(pl.len(), ttt=pl.col("time_to_throw").is_not_null().mean(), loc=pl.col("pass_location").is_not_null().mean(), air=pl.col("air_yards").is_not_null().mean(), new=(pl.col("n_new").sum() / pl.col("n_front").sum()), front=pl.col("n_front").mean(), db=pl.col("n_db").mean()).sort("season"))
    c = d.group_by("game_id", "defteam", "dbset").agg(n=pl.len(), k=pl.col("rating").n_unique())
    print("cells", c.height, "with a change in rating", c.filter(pl.col("k") > 1).height, "plays in those", c.filter(pl.col("k") > 1)["n"].sum())
    print(d["defense_personnel"].value_counts(sort=True).head(8))
