"""O7 second form: how far he has beaten his past lines"""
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
    r = pl.concat([past.filter(c("played") & c("line_close_" + s).is_not_null()).select(
            "gsis_id", stat=pl.lit(s), e=((c(s) - c("line_close_" + s)) / c("line_close_" + s).clip(1)).clip(-1.5, 1.5)) for s in STATS])
    r = r.with_columns(e=c("e") - c("e").mean().over("stat"))
    d = r.group_by("gsis_id").agg(d=c("e").sum() / (pl.len() + 12))
    now = now.join(d, on="gsis_id", how="left", maintain_order="left")
    x = c("d")
    return lock(past, now.select(*K, x=x.cast(pl.Float64).fill_nan(0.0).fill_null(0.0)))
