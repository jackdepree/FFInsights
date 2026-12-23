"""B6 RB lines too low against a defense that is run on a lot"""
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

    a = c("opp_allowed_car_r8")
    return now.select(*K, x=pl.when((c("stat") == "rushing_yards") & (c("pos") == "RB")).then(a - a.mean()).otherwise(0.0).fill_null(0.0))
