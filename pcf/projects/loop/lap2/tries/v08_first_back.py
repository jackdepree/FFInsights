"""Own idea: his first game back from missing time gives fewer yards than forecast.

1 if he played this season for this team, then sat out at least the team's last game, and is not listed Out or
Doubtful this week (so he is expected back); else 0.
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


DIRECTION = {"v_first_back": -1}


def team_frame(data):
    """Team game numbers, each player's team by game, and his mean target share over his last 8 games played."""
    games = data["pregame"].select("game_id", "team", "season", "gw").sort("team", "gw")
    games = games.with_columns(no=pl.int_range(pl.len()).over("team", "season"))
    ro = data["roster"].select("gsis_id", "game_id", "team").unique(["gsis_id", "game_id"], keep="last", maintain_order=True)
    s = data["snaps"].filter(c("offense_snaps") > 0).select("gsis_id", "game_id", "gw", "season")
    s = s.join(data["stats"].select("gsis_id", "game_id", "target_share"), on=K, how="left").with_columns(c("target_share").fill_null(0))
    s = roll(s, "target_share", 8, "share")
    return games, ro, s


def columns(data):
    games, ro, s = team_frame(data)
    s = s.join(ro, on=K, how="left").join(games.select("game_id", "team", "no"), on=["game_id", "team"], how="left")
    last = s.select("gsis_id", "gw", last_no="no", last_season="season", last_team="team")
    j = data["rows"].select(*K, "gw", "season", "team").join(games.select("game_id", "team", "no"), on=["game_id", "team"], how="left")
    j = before(j, last, tol=100)
    hurt = data["injuries"].filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id", out=pl.lit(True))
    j = j.join(hurt.unique(["gsis_id", "game_id"], maintain_order=True), on=K, how="left")
    flag = (c("season") == c("last_season")) & (c("team") == c("last_team")) & (c("no") - c("last_no") >= 2) & c("out").is_null()
    return done(data, j.with_columns(v_first_back=flag.cast(pl.Float64)), ["v_first_back"])
