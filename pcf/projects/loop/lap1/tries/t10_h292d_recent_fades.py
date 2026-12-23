"""What the defense gave up lately (3 games) above its 8-game level fades: pushes toward the under (H292d)."""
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
    return now.select(*K, f=z(c("opp_allowed_pos_r3") - c("opp_allowed_pos_r8")).fill_null(0))
