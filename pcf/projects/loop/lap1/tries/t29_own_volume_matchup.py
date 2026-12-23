"""Pass or run volume: his team's attempts (carries) and what the opponent allows, last 8, centered."""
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
    v = pl.when(c("stat") == "rushing_yards").then(c("team_car_r8") + c("opp_allowed_car_r8")).otherwise(c("team_att_r8") + c("opp_allowed_att_r8"))
    return now.select(*K, f=((v - v.mean().over(G)) / (v.std().over(G) + 1e-6)).fill_null(0) * (c("stat") != "passing_yards").cast(pl.Float64))
