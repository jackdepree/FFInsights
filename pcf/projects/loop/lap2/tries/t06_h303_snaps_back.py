"""H303: a receiver who lost snaps but kept his efficiency or target share gets more yards than forecast.

From snap counts of games before this one: share over his last 3 games (all this season) at least 15 points below
the 8 before them, while targets per snap or yards per snap in the last 3 held up (at least the earlier figure).
Injury returns are left out (0): a missed team game this season anywhere in that window or since, or an injury
report of Out, Doubtful or a missed practice (not rest) this week or the three before.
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


DIRECTION = {"h303_lost_kept": 1}


def columns(data):
    games = data["pregame"].select("game_id", "team", "season", "gw").sort("team", "gw")
    games = games.with_columns(no=pl.int_range(pl.len()).over("team", "season"))
    ro = data["roster"].select("gsis_id", "game_id", "team").unique(["gsis_id", "game_id"], keep="last", maintain_order=True)
    s = data["snaps"].filter(c("offense_pct").is_not_null()).select("gsis_id", "game_id", "gw", "season", "offense_snaps", "offense_pct")
    s = s.join(ro, on=K, how="left").join(games.select("game_id", "team", "no"), on=["game_id", "team"], how="left")
    st = data["stats"].select("gsis_id", "game_id", "targets", "receiving_yards")
    s = s.join(st, on=K, how="left").with_columns(c("targets").fill_null(0), c("receiving_yards").fill_null(0)).sort("gsis_id", "gw")
    def total(v, n, shift=0):
        return c(v).shift(shift).rolling_sum(n, min_samples=max(1, n - 3)).over("gsis_id")
    # a hole: since his previous game this season he sat out a team game (or started the season late)
    step = c("no") - c("no").shift(1).over("gsis_id", "season")
    s = s.with_columns(hole=pl.when(step.is_null()).then((c("no") > 0).cast(pl.Int32)).otherwise((step != 1).cast(pl.Int32)).fill_null(1))
    s = s.with_columns(
        p3=c("offense_pct").rolling_mean(3, min_samples=3).over("gsis_id"),
        p8=c("offense_pct").shift(3).rolling_mean(8, min_samples=4).over("gsis_id"),
        n3=total("offense_snaps", 3), n8=total("offense_snaps", 8, 3),
        t3=total("targets", 3), t8=total("targets", 8, 3),
        y3=total("receiving_yards", 3), y8=total("receiving_yards", 8, 3),
        start3=c("season").shift(2).over("gsis_id"),
        holes=c("hole").rolling_sum(11, min_samples=1).over("gsis_id", "season"),
    )
    kept = ((c("t3") / c("n3")) >= (c("t8") / c("n8"))) | ((c("y3") / c("n3")) >= (c("y8") / c("n8")))
    fell = ((c("p8") - c("p3")) >= 0.15) & kept & (c("t3") > 0) & (c("start3") == c("season")) & (c("holes") == 0)
    s = s.with_columns(flag=fell.cast(pl.Float64))
    h = s.select("gsis_id", "gw", "flag", last_no="no", last_season="season")
    rest = c("practice_primary_injury").fill_null("").str.to_lowercase().str.contains("not injury")
    inj = data["injuries"].filter(
        c("report_status").is_in(["Out", "Doubtful"]) | (c("practice_status").str.starts_with("Did Not") & ~rest)
    ).select("gsis_id", "gw", hurt_gw="gw")
    rows = data["rows"].select(*K, "gw", "season", "team").join(games.select("game_id", "team", "no"), on=["game_id", "team"], how="left")
    j = before(rows, h, tol=10)
    j = j.sort("gw").join_asof(inj.sort("gw"), on="gw", by="gsis_id", strategy="backward", tolerance=3, check_sortedness=False)
    played_last = (c("last_season") == c("season")) & (c("no") - c("last_no") == 1)
    j = j.with_columns(h303_lost_kept=pl.when(c("hurt_gw").is_null() & played_last).then(c("flag")).otherwise(0.0))
    return done(data, j, ["h303_lost_kept"])
