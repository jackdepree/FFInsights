"""A QB's record with new receivers (under 3 earlier games together), applied to his new receivers (H291d, second form)."""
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
    p = past.filter(c("played") & c("pos").is_in(["WR", "TE", "RB"]) & c("qb_top_id").is_not_null() & (c("games_played") >= 4) & (c("receiving_yards_r8") >= 15)).sort("gw")
    p = p.with_columns((c("receiving_yards") - c("receiving_yards_r8")).alias("res"), (pl.int_range(pl.len()).over(["gsis_id", "qb_top_id"])).alias("tog"))
    newq = p.filter(c("tog") < 3).group_by("qb_top_id").agg(n=pl.len(), m=c("res").mean()).with_columns(nl=c("m") * c("n") / (c("n") + 50)).select("qb_top_id", "nl")
    tog = past.filter(c("played") & c("qb_top_id").is_not_null()).group_by(["gsis_id", "qb_top_id"]).agg(g=pl.len())
    n = now.with_columns(QBID.alias("qb_top_id")).join(tog, on=["gsis_id", "qb_top_id"], how="left").join(newq, on="qb_top_id", how="left")
    isnew = (c("g").fill_null(0) < 3) & c("pos").is_in(["WR", "TE", "RB"]) & REC
    return n.select(*K, new_lift=c("nl").fill_null(0) * isnew.cast(pl.Float64))
