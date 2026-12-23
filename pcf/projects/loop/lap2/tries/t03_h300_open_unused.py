"""H300: a receiver open beyond his targets last season gains yards beyond the forecast. Running backs are left at 0.

Claim: some receivers beat their man and don't get the ball. Stand-in: last season's Next Gen separation
(z-score within position) minus last season's targets per dropback he was on the field for (z-score within
position, men with 150+ such dropbacks). Both from the season before the row's. 0 without both.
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


DIRECTION = {"h300_open_unused": 1}


def columns(data):
    part = data["participation"].select("game_id", "play_id", "season", "offense_players")
    db = data["plays"].filter((c("qb_dropback") == 1) & (c("season_type") == "REG")).select("game_id", "play_id")
    part = part.join(db, on=["game_id", "play_id"], how="inner")
    on = part.with_columns(gsis_id=c("offense_players").str.split(";")).explode("gsis_id")
    snaps = on.filter(c("gsis_id") != "").group_by("gsis_id", "season").agg(routes=pl.len())
    reg = data["schedule"].filter(c("game_type") == "REG").select("game_id")
    st = data["stats"].join(reg, on="game_id", how="semi").group_by("gsis_id", "season").agg(tg=c("targets").sum())
    snaps = snaps.join(st, on=["gsis_id", "season"], how="left").with_columns(tg=c("tg").fill_null(0))
    ng = data["ngs_season"].select("gsis_id", "season", sep="avg_separation").drop_nulls()
    pos = data["roster"].select("gsis_id", "season", "position").unique(["gsis_id", "season"], keep="last", maintain_order=True)
    x = snaps.filter(c("routes") >= 150).join(pos, on=["gsis_id", "season"]).filter(c("position").is_in(["WR", "TE"]))
    x = x.with_columns(rate=c("tg") / c("routes")).join(ng, on=["gsis_id", "season"], how="inner")
    g = ["season", "position"]
    x = x.with_columns(
        h300_open_unused=(c("sep") - c("sep").mean().over(g)) / c("sep").std().over(g)
        - (c("rate") - c("rate").mean().over(g)) / c("rate").std().over(g)
    ).select("gsis_id", season=c("season") + 1, h300_open_unused=c("h300_open_unused"))
    j = data["rows"].select(*K, "season", "position").join(x, on=["gsis_id", "season"], how="left")
    j = j.with_columns(h300_open_unused=pl.when(c("position") == "RB").then(0.0).otherwise(c("h300_open_unused")))
    return done(data, j, ["h300_open_unused"])
