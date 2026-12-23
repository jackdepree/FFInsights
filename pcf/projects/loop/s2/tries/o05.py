"""O5 a median model fit on 2016 to last season says more than the line (direction locked)"""
import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

c = pl.col
STATS = ["passing_yards", "rushing_yards", "receiving_yards", "receptions"]
K = ["gsis_id", "game_id", "stat"]
MEM = []
FIT = {}


def feats(s):
    return [s + "_r8", s + "_r3", s + "_sd8", "targets_r8", "carries_r8", "attempts_r8", "snap_share_r8", "implied_total", "spread"]


def matrix(df, s):
    return np.column_stack([df[x].cast(pl.Float64).to_numpy() for x in feats(s)])


def results(past):
    return pl.concat([past.filter(c("played") & c("line_close_" + s).is_not_null() & (c(s) != c("line_close_" + s)))
                      .select("gsis_id", "game_id", stat=pl.lit(s), over=(c(s) > c("line_close_" + s)).cast(pl.Float64))
                      for s in STATS])


def forecast(past, now):
    season = now["season"][0]
    if season not in FIT:
        h = past.filter((c("season") < season) & c("played"))
        FIT[season] = {}
        for s in STATS:
            # players of the kind who get a line: a real recent average
            t = h.filter(c(s + "_r8") > {"passing_yards": 100, "rushing_yards": 15, "receiving_yards": 15, "receptions": 1.2}[s])
            m = HistGradientBoostingRegressor(loss="absolute_error", max_depth=3, learning_rate=0.05, max_iter=150,
                                              min_samples_leaf=100, random_state=0, early_stopping=False)
            FIT[season][s] = m.fit(matrix(t, s), t[s].cast(pl.Float64).to_numpy())
    parts = []
    for s in STATS:
        n = now.filter(c("stat") == s)
        if n.height:
            pred = FIT[season][s].predict(matrix(n, s))
            parts.append(n.select(*K, x=((pl.Series(pred) - c("close")) / c("close").clip(1)).clip(-1, 1)))
    cur = pl.concat(parts)
    s_ = 0.0
    if MEM:
        h = pl.concat(MEM).join(results(past), on=K, how="inner")
        if h.height:
            s_ = h.select(((c("x") - c("x").mean().over("gw", "stat")) * (c("over") - c("over").mean().over("gw", "stat"))).sum()).item()
    MEM.append(cur.with_columns(gw=pl.lit(len(MEM))))
    return cur if s_ > 0 else cur.with_columns(x=pl.lit(0.0))
