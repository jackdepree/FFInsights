"""B5 quick catchers are underpriced"""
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

    z = lambda n: ((c(n) - c(n).mean().over("stat")) / c(n).std().over("stat")).clip(-3, 3)
    return now.select(*K, x=pl.when(rec).then(z("catch_rate_r8") - z("air_per_target_r8") + z("yac_per_rec_r8")).otherwise(0.0).fill_null(0.0).fill_nan(0.0))
