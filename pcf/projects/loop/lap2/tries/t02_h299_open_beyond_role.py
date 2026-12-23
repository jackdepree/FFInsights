"""H299: openness beyond what a receiver's depth role and his team's other receivers explain adds yards. Running backs are left at 0.

Claim: some receivers get open through role, scheme and the QB's bias, not by being impressive. The column is the
part that is left: mean Next Gen separation over his last 8 such games, minus his position's earlier average,
minus the slope of separation on throw depth (fit on earlier weeks) times his depth against the position,
minus the same leftover averaged over his team-mates in the same game (the scheme's share; 0 if none had a row). 0 with no Next Gen games.
"""

import numpy as np
import polars as pl

c = pl.col
K = ["gsis_id", "game_id"]


def before(rows, hist, by="gsis_id", tol=200):
    """Each row gets hist's latest entry from a strictly earlier week (tol: oldest allowed, in gw; 200 is about two seasons back at most)."""
    by = [by] if isinstance(by, str) else by
    return rows.sort("gw").join_asof(hist.sort("gw"), on="gw", by=by, strategy="backward",
                                     allow_exact_matches=False, tolerance=tol, check_sortedness=False)


def earlier_avg(t, value, by="position", name="avg"):
    """Average of `value` by group over all weeks up to and including each week (join with before(), so strictly earlier)."""
    w = t.filter(c(value).is_not_null()).group_by(by, "gw").agg(s=c(value).sum(), n=pl.len()).sort(by, "gw")
    return w.with_columns((c("s").cum_sum().over(by) / c("n").cum_sum().over(by)).alias(name)).select(by, "gw", name)


def roll(t, value, n, name, by="gsis_id"):
    """Mean of his last n entries including this one (join with before())."""
    return t.sort(by, "gw").with_columns(c(value).rolling_mean(n, min_samples=1).over(by).alias(name))


def done(data, x, cols):
    """One row per player-game, 0 where there is nothing."""
    out = data["rows"].select(K).join(x.select(*K, *cols), on=K, how="left")
    return out.with_columns(c(v).fill_null(0.0).fill_nan(0.0) for v in cols)


def ngs_rec(data):
    """Next Gen receiving rows (games with five targets), with his position."""
    n = data["ngs"].filter(c("ngs_rec_targets").is_not_null())
    return n.join(data["rows"].select(*K, "position"), on=K, how="inner")


DIRECTION = {"h299_open_beyond": 1}


def columns(data):
    n = ngs_rec(data).filter(c("position") != "RB")
    n = n.join(data["rows"].select(*K, "team"), on=K, how="left")
    n = n.select(*K, "gw", "team", "position", sep="ngs_rec_avg_separation", dep="ngs_rec_avg_intended_air_yards").drop_nulls()
    # position averages and the depth slope, from strictly earlier weeks
    w = n.group_by("position", "gw").agg(m=pl.len(), sx=c("dep").sum(), sy=c("sep").sum(),
                                        sxx=(c("dep") ** 2).sum(), sxy=(c("dep") * c("sep")).sum()).sort("position", "gw")
    w = w.with_columns(*[c(v).cum_sum().over("position") for v in ("m", "sx", "sy", "sxx", "sxy")])
    w = w.with_columns(mx=c("sx") / c("m"), my=c("sy") / c("m"),
                       b=(c("sxy") - c("sx") * c("sy") / c("m")) / (c("sxx") - c("sx") ** 2 / c("m")))
    n = before(n, w.select("position", "gw", "mx", "my", "b"), by="position", tol=None).drop_nulls("b")
    n = n.with_columns(left=c("sep") - c("my") - c("b") * (c("dep") - c("mx")))
    # scheme: team-mates' leftover in the same game, without him
    tg = n.group_by("game_id", "team").agg(ts=c("left").sum(), tn=pl.len())
    n = n.join(tg, on=["game_id", "team"], how="left").with_columns(
        mates=pl.when(c("tn") > 1).then((c("ts") - c("left")) / (c("tn") - 1)).otherwise(0.0))
    n = n.with_columns(own=c("left") - c("mates"))
    h = roll(n, "own", 8, "h299_open_beyond").select("gsis_id", "gw", "h299_open_beyond")
    j = before(data["rows"].select(*K, "gw", "position"), h)
    j = j.with_columns(h299_open_beyond=pl.when(c("position") == "RB").then(0.0).otherwise(c("h299_open_beyond")))
    return done(data, j, ["h299_open_beyond"])
