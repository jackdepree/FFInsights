"""B10 a player new to the team this season is overpriced"""
import polars as pl
c = pl.col
REC = ["receiving_yards", "receptions"]
K = ["gsis_id", "game_id", "stat"]
rec = c("stat").is_in(REC)
own = lambda suf: (pl.when(c("stat") == "passing_yards").then(c("passing_yards_" + suf))
    .when(c("stat") == "rushing_yards").then(c("rushing_yards_" + suf))
    .when(c("stat") == "receiving_yards").then(c("receiving_yards_" + suf))
    .otherwise(c("receptions_" + suf)))


def forecast(past, now):
    return now.select(*K, x=(c("joined_this_season") == 1).fill_null(False).cast(pl.Float64))
