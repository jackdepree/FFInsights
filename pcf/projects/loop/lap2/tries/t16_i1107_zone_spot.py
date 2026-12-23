"""I1107: a receiver who gained more a zone dropback than his man figure implies keeps gaining.

Last season, regular season, coverage labels from participation: his yards per zone dropback on the field, minus
his yards per man dropback times the league's zone-to-man ratio that season, shrunk by n/(n+100) on his zone
dropbacks. WR and TE only; 0 without 100 of each (labels start in 2018).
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


DIRECTION = {"i1107_zone_over_man": 1}


def columns(data):
    part = data["participation"].filter(c("defense_man_zone_type").is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]))
    part = part.select("game_id", "play_id", "season", "offense_players", zone=c("defense_man_zone_type") == "ZONE_COVERAGE")
    db = data["plays"].filter((c("qb_dropback") == 1) & (c("season_type") == "REG"))
    db = db.select("game_id", "play_id", rec="receiver_player_id", y=c("receiving_yards").fill_null(0))
    x = part.join(db, on=["game_id", "play_id"], how="inner")
    x = x.with_columns(gsis_id=c("offense_players").str.split(";")).explode("gsis_id").filter(c("gsis_id") != "")
    x = x.with_columns(y=pl.when(c("rec") == c("gsis_id")).then(c("y")).otherwise(0.0))
    g = x.group_by("gsis_id", "season", "zone").agg(n=pl.len(), y=c("y").sum())
    z = g.filter(c("zone")).select("gsis_id", "season", zn="n", zy="y")
    m = g.filter(~c("zone")).select("gsis_id", "season", mn="n", my="y")
    j2 = z.join(m, on=["gsis_id", "season"], how="inner").filter((c("zn") >= 100) & (c("mn") >= 100))
    pos = data["roster"].select("gsis_id", "season", "position").unique(["gsis_id", "season"], keep="last", maintain_order=True)
    j2 = j2.join(pos, on=["gsis_id", "season"]).filter(c("position").is_in(["WR", "TE"]))
    lg = j2.group_by("season", "position").agg(k=(c("zy").sum() / c("zn").sum()) / (c("my").sum() / c("mn").sum()))
    j2 = j2.join(lg, on=["season", "position"]).with_columns(d=(c("zy") / c("zn") - c("k") * c("my") / c("mn")) * c("zn") / (c("zn") + 100))
    h = j2.select("gsis_id", season=c("season") + 1, i1107_zone_over_man="d")
    j = data["rows"].select(*K, "season", "position").join(h, on=["gsis_id", "season"], how="left")
    j = j.with_columns(i1107_zone_over_man=pl.when(c("position") == "RB").then(0.0).otherwise(c("i1107_zone_over_man")))
    return done(data, j, ["i1107_zone_over_man"])
