"""The QB's passing line against the sum of his teammates' receiving-yard lines: when the receivers' lines sum short of the QB's, the receivers' overs."""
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
    g = now.filter(c("stat") == "receiving_yards").group_by(["game_id", "team"]).agg(rsum=c("close").sum())
    q = now.filter(c("stat") == "passing_yards").group_by(["game_id", "team"]).agg(qline=c("close").max())
    n = now.join(g, on=["game_id", "team"], how="left").join(q, on=["game_id", "team"], how="left")
    gap = (c("qline") - c("rsum")) / c("qline").clip(1)
    gap = gap - gap.mean()
    f = pl.when(c("stat") == "passing_yards").then(-gap).when(c("stat") == "receiving_yards").then(gap).otherwise(0.0)
    return n.select(*K, f=f.fill_null(0))
