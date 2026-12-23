"""Own idea: a team-mate coming back takes targets: fewer yards than forecast.

The sum of the recent target shares of team-mates who sat out the team's last game, had played one of the 4 before
it this season, are on this week's roster and are not listed Out or Doubtful. Himself excluded.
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


DIRECTION = {"v_returning": -1}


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
    last = s.select("gsis_id", "gw", "share", last_no="no", last_season="season", last_team="team")
    r = ro.join(games.select("game_id", "team", "season", "gw", "no"), on=["game_id", "team"], how="inner")
    r = before(r, last, tol=100)
    gap = c("no") - c("last_no")
    r = r.filter((c("season") == c("last_season")) & (c("team") == c("last_team")) & gap.is_between(2, 5))
    hurt = data["injuries"].filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id")
    r = r.join(hurt, on=K, how="anti")
    tot = r.group_by("game_id", "team").agg(all=c("share").sum())
    j = data["rows"].select(*K, "team").join(tot, on=["game_id", "team"], how="left")
    j = j.join(r.select(*K, mine="share"), on=K, how="left")
    return done(data, j.with_columns(v_returning=c("all").fill_null(0) - c("mine").fill_null(0)), ["v_returning"])
