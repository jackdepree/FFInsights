"""When the expected QB is a backup (not the usual passer, few attempts), the receiver with high catch rate and yards after catch but short targets gains (H294)."""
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
    prof = z(c("catch_rate_r8")) + z(c("yac_per_rec_r8")) - z(c("air_per_target_r8"))
    bk = ((c("qb_diff_r8") == 1) & (c("qb_exp_att_r8").fill_null(0) < 20)).cast(pl.Float64)
    return now.select(*K, f=prof.fill_null(0) * bk * (NQB & REC).cast(pl.Float64))
