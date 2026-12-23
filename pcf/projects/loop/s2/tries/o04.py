"""O4 receivers' lines sum high against the QB's line"""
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
    r = now.filter(c("stat") == "receiving_yards").group_by("game_id", "team").agg(rs=c("close").sum(), n=pl.len())
    q = now.filter(c("stat") == "passing_yards").group_by("game_id", "team").agg(ql=c("close").max())
    j = r.join(q, on=["game_id", "team"]).filter(c("n") >= 3)
    j = j.with_columns(gap=(c("rs") / c("ql")).log())
    # remove what the number of receivers with a line explains
    j = j.with_columns(gap=c("gap") - c("gap").mean().over("n"))
    now = now.join(j.select("game_id", "team", "gap"), on=["game_id", "team"], how="left", maintain_order="left")
    x = pl.when(rec).then(-c("gap")).when(c("stat") == "passing_yards").then(c("gap")).otherwise(0.0).clip(-0.6, 0.6)
    return lock(past, now.select(*K, x=x.cast(pl.Float64).fill_nan(0.0).fill_null(0.0)))
