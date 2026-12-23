"""With the star out, how a QB's earlier no-star games lifted each position's targets over their averages; applied to that position (H296; over)."""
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
    p = past.filter(c("played") & c("qb_top_id").is_not_null() & c("pos").is_in(["WR", "TE", "RB"]) & (c("targets_r8") > 0))
    star = p.group_by(["game_id", "team"]).agg(mx=c("targets_r8").max(), gp=c("gsis_id").first())
    p = p.join(star, on=["game_id", "team"]).filter(c("targets_r8") < c("mx"))
    # games where the star was quiet: his own targets under half his average
    stars = past.join(star.select("game_id", "team", "mx"), on=["game_id", "team"]).filter(c("targets_r8") == c("mx")).select("game_id", "team", quiet=(c("targets") < 0.5 * c("targets_r8")) | ~c("played"))
    p = p.join(stars, on=["game_id", "team"]).filter(c("quiet")).with_columns((c("targets") - c("targets_r8")).alias("up"))
    u = p.group_by(["qb_top_id", "pos"]).agg(n=pl.len(), m=c("up").mean()).with_columns(up=c("m") * c("n") / (c("n") + 10)).select("qb_top_id", "pos", "up")
    n = now.with_columns(QBID.alias("qb_top_id")).join(u, on=["qb_top_id", "pos"], how="left")
    return n.select(*K, f=c("up").fill_null(0) * c("top_tgt_out").fill_null(0) * (NQB & REC).cast(pl.Float64))
