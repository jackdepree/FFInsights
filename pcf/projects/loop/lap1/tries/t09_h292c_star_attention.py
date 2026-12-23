"""Teammates of a star gain when the defense is stingy to receivers (a star drawing attention) (H292c)."""
import polars as pl
c = pl.col
K = ["gsis_id", "game_id", "stat"]
def S(a, b, d, e):
    return (pl.when(c("stat") == "passing_yards").then(c(a)).when(c("stat") == "rushing_yards").then(c(b))
            .when(c("stat") == "receiving_yards").then(c(d)).otherwise(c(e)))
R8 = S("passing_yards_r8", "rushing_yards_r8", "receiving_yards_r8", "receptions_r8")
R3 = S("passing_yards_r3", "rushing_yards_r3", "receiving_yards_r3", "receptions_r3")
SD = S("passing_yards_sd8", "rushing_yards_sd8", "receiving_yards_sd8", "receptions_sd8")
G = ["stat", "pos"]
def z(x):
    return (x - x.mean().over(G)) / (x.std().over(G) + 1e-6)
NQB = c("pos") != "QB"
REC = c("stat").is_in(["receiving_yards", "receptions"])
QBID = pl.coalesce(c("qb_exp_id"), c("qb_fb_id"))


def forecast(past, now):
    star = c("tgt_share_r8").max().over(["game_id", "team"])
    stingy = (-z(c("opp_allowed_pos_r8"))).clip(0, 3)
    f = ((c("tgt_rank_in") > 1) & c("pos").is_in(["WR", "TE"]) & REC).cast(pl.Float64) * star.fill_null(0) * stingy.fill_null(0)
    return now.select(*K, f=f)
