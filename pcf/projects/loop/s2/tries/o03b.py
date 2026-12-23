"""O3 second form: yards-per-catch mismatch against the week's position average"""
import polars as pl
c = pl.col
REC = ["receiving_yards", "receptions"]
STATS = ["passing_yards", "rushing_yards", "receiving_yards", "receptions"]
K = ["gsis_id", "game_id", "stat"]
rec = c("stat").is_in(REC)
own = lambda suf: (pl.when(c("stat") == "passing_yards").then(c("passing_yards_" + suf))
    .when(c("stat") == "rushing_yards").then(c("rushing_yards_" + suf))
    .when(c("stat") == "receiving_yards").then(c("receiving_yards_" + suf))
    .otherwise(c("receptions_" + suf)))
MEM = []


def results(past):
    return pl.concat([past.filter(c("played") & c("line_close_" + s).is_not_null() & (c(s) != c("line_close_" + s)))
                      .select("gsis_id", "game_id", stat=pl.lit(s), over=(c(s) > c("line_close_" + s)).cast(pl.Float64))
                      for s in STATS])


def lock(past, cur):
    """cur = K + x. Pass x through only if earlier weeks say it points the claimed way (positive = over)."""
    s = 0.0
    if MEM:
        h = pl.concat(MEM).join(results(past), on=K, how="inner")
        if h.height:
            s = h.select(((c("x") - c("x").mean().over("gw", "stat")) * (c("over") - c("over").mean().over("gw", "stat"))).sum()).item()
    MEM.append(cur.with_columns(gw=pl.lit(len(MEM))))
    return cur if s > 0 else cur.with_columns(x=pl.lit(0.0))


def forecast(past, now):
    w = now.filter(c("stat") == "receiving_yards").select("gsis_id", "game_id", yl="close").join(
        now.filter(c("stat") == "receptions").select("gsis_id", "game_id", rl="close"), on=["gsis_id", "game_id"])
    now = now.join(w, on=["gsis_id", "game_id"], how="left", maintain_order="left")
    ypr = c("receiving_yards_r8") / c("receptions_r8").clip(0.5)
    gap = (ypr * c("rl") / c("yl").clip(1)).log()
    now = now.with_columns(gap=pl.when(gap.is_finite()).then(gap))
    g = (c("gap") - c("gap").mean().over("pos", "stat")).clip(-1, 1)
    x = pl.when(c("stat") == "receiving_yards").then(g).when(c("stat") == "receptions").then(-g).otherwise(0.0)
    return lock(past, now.select(*K, x=x.cast(pl.Float64).fill_nan(0.0).fill_null(0.0)))
