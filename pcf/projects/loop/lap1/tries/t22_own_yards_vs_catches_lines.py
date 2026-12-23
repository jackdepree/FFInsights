"""Two lines of one player that disagree: catches line times his yards per catch against his yards line."""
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
    w = now.filter(c("stat").is_in(["receptions", "receiving_yards"])).select("gsis_id", "game_id", "stat", "close", "receiving_yards_r8", "receptions_r8")
    a = w.filter(c("stat") == "receptions").select("gsis_id", "game_id", rec=c("close"), ypr=(c("receiving_yards_r8") / c("receptions_r8").clip(0.3)))
    b = w.filter(c("stat") == "receiving_yards").select("gsis_id", "game_id", yd=c("close"))
    d = a.join(b, on=["gsis_id", "game_id"]).with_columns((c("rec") * c("ypr") - c("yd")).alias("d"))
    n = now.join(d.select("gsis_id", "game_id", "d", "ypr", "rec", "yd"), on=["gsis_id", "game_id"], how="left")
    f = (pl.when(c("stat") == "receiving_yards").then(c("d") / c("yd").clip(1)).when(c("stat") == "receptions").then(-c("d") / (c("ypr").clip(1) * c("rec").clip(0.5))).otherwise(0.0)).fill_null(0).clip(-2, 2)
    return n.select(*K, f=f)
