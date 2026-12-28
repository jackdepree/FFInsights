# ruff: noqa: E501, E701, E702, E401
"""Counts behind QB_FIT.md: what the data covers. Reads no results of plays."""

import pathlib

import polars as pl

c = pl.col
D = pathlib.Path("C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data")
print([p.name for p in sorted((D / "raw/nflverse/pbp").iterdir())][:3])
out = []
cols = [
    "game_id",
    "play_id",
    "season",
    "season_type",
    "posteam",
    "passer_player_id",
    "passer_player_name",
    "rusher_player_id",
    "qb_dropback",
    "qb_scramble",
    "qb_kneel",
    "qb_spike",
    "sack",
    "air_yards",
    "yardline_100",
    "pass_attempt",
    "rush_attempt",
    "down",
    "ydstogo",
    "play_type",
]
for s in range(2016, 2025):
    f = next(iter((D / "raw/nflverse/pbp").rglob(f"*{s}*/*.parquet")), None) or next(
        (D / "raw/nflverse/pbp").rglob(f"*{s}*.parquet")
    )
    p = pl.read_parquet(f, columns=cols).with_columns(c("play_id").cast(pl.Int64))
    t = pl.read_parquet(
        D / f"tables/play/participation/season={s}/data.parquet",
        columns=["game_id", "play_id", "time_to_throw"],
    ).with_columns(c("play_id").cast(pl.Int64), c("time_to_throw").cast(pl.Float64, strict=False))
    out.append(p.join(t, on=["game_id", "play_id"], how="left"))
d = pl.concat(out, how="vertical_relaxed").filter(c("season_type") == "REG")
th = d.filter(
    c("air_yards").is_not_null() & c("passer_player_id").is_not_null() & (c("qb_spike") == 0)
)
qbs = th.group_by("passer_player_id").len().filter(c("len") >= 50)["passer_player_id"].implode()
L = c("time_to_throw") >= 3
print(
    th.group_by("season")
    .agg(
        n=pl.len(),
        timed=c("time_to_throw").is_not_null().mean().round(3),
        med=c("time_to_throw").median(),
        long=L.mean().round(3),
        long_short=(L & (c("air_yards") < 5)).sum(),
        long_mid=(L & c("air_yards").is_between(5, 14)).sum(),
        long_deep=(L & (c("air_yards") >= 15)).sum(),
    )
    .sort("season")
)
r = d.filter(
    (c("play_type") == "run")
    & (c("qb_scramble") == 0)
    & (c("qb_kneel") == 0)
    & c("rusher_player_id").is_in(qbs)
)
z = (
    pl.when(c("yardline_100") <= 5)
    .then(pl.lit("1-5"))
    .when(c("yardline_100") <= 20)
    .then(pl.lit("6-20"))
    .otherwise(pl.lit("21+"))
)
print(
    r.group_by(z.alias("zone")).agg(qb_runs=pl.len(), sneakish=(c("ydstogo") <= 1).mean().round(2))
)
print(
    d.filter(c("play_type").is_in(["run", "pass"]))
    .group_by(z.alias("zone"))
    .agg(plays=pl.len(), per_team=(pl.len() / (32 * 9)).round(0))
)
print(
    "QB seasons 200+ throws",
    th.group_by("passer_player_id", "season").len().filter(c("len") >= 200).height,
)
q = (
    th.with_columns(L.alias("L"))
    .group_by("passer_player_name", "season")
    .agg(
        team=c("posteam").unique().sort().str.join("/"),
        n=pl.len(),
        timed=c("time_to_throw").is_not_null().sum(),
    )
)
for nm in [
    "R.Wilson",
    "T.Tagovailoa",
    "J.Fields",
    "B.Mayfield",
    "N.Foles",
    "J.Goff",
    "G.Smith",
    "S.Darnold",
    "R.Tannehill",
]:
    print(
        nm,
        [
            (x[1] - 2000, x[2], x[3])
            for x in q.filter(c("passer_player_name") == nm).sort("season").rows()
        ],
    )
