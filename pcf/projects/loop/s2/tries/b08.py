"""B8 big favourites run more and throw less than the line says"""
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

    fav = c("spread") <= -7
    return now.select(*K, x=pl.when(fav & (c("stat") == "rushing_yards")).then(1.0).when(fav).then(-1.0).otherwise(0.0))
