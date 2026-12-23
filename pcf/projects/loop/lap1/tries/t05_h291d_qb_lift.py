"""Each QB scored on earlier games only: how far his receivers beat their own 8-game average, and how evenly he spreads targets (H291d)."""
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
    p = past.filter(c("played") & c("pos").is_in(["WR", "TE", "RB"]) & c("qb_top_id").is_not_null() & (c("games_played") >= 4) & (c("receiving_yards_r8") >= 15))
    p = p.with_columns((c("receiving_yards") - c("receiving_yards_r8")).alias("res"))
    lift = p.group_by("qb_top_id").agg(n=pl.len(), m=c("res").mean()).with_columns(lift=c("m") * c("n") / (c("n") + 200)).select("qb_top_id", "lift")
    sh = past.filter(c("played") & c("qb_top_id").is_not_null() & (c("targets") > 0)).with_columns(
        (c("targets") / c("targets").sum().over(["game_id", "team"])).alias("s"))
    hhi = sh.group_by(["qb_top_id", "game_id"]).agg(h=(c("s") ** 2).sum()).group_by("qb_top_id").agg(n2=pl.len(), h=c("h").mean()).with_columns(
        spread=-(c("h") * c("n2") + 0.3 * 8) / (c("n2") + 8)).select("qb_top_id", "spread")
    n = now.with_columns(QBID.alias("qb_top_id")).join(lift, on="qb_top_id", how="left").join(hhi, on="qb_top_id", how="left")
    w = (c("pos").is_in(["WR", "TE", "RB"]) & REC).cast(pl.Float64)
    return n.select(*K, qb_lift=c("lift").fill_null(0) * w, qb_spread=(c("spread") - c("spread").mean()).fill_null(0) * w)
