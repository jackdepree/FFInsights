"""I1102: when the QB changes, a receiver whose snap share is high for his target share gains.

Only rows where this week's starter (pregame qb_id) is not the QB who threw the most of the team's passes over its
last 8 games: his mean offensive snap share over his last 4 games minus 4.5 times his mean target share over them
(4.5 is about the ratio of the two on average), less his position's average of that over all earlier weeks.
0 when the QB is the same.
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


DIRECTION = {"i1102_role_over_share": 1}


def columns(data):
    q = data["qb_games"].group_by("team", "gw", "gsis_id").agg(a=c("attempts").sum()).sort("team", "gw", "gsis_id")
    rows_q, cur, hist = [], None, []
    for team, gw, ids, atts in q.group_by("team", "gw", maintain_order=True).agg("gsis_id", "a").iter_rows():
        if team != cur:
            cur, hist = team, []
        hist = (hist + [list(zip(ids, atts))])[-8:]
        tot = {}
        for game in hist:
            for i, a in game:
                tot[i] = tot.get(i, 0) + a
        rows_q.append((team, gw, max(sorted(tot), key=tot.get)))
    main = pl.DataFrame(rows_q, schema=["team", "gw", "main"], orient="row")
    s = data["snaps"].filter(c("offense_snaps") > 0).select("gsis_id", "game_id", "gw", "offense_pct")
    s = s.join(data["stats"].select("gsis_id", "game_id", "target_share"), on=K, how="left").with_columns(c("target_share").fill_null(0))
    s = roll(roll(s, "offense_pct", 4, "o4"), "target_share", 4, "t4")
    h = s.select("gsis_id", "gw", gap=c("o4") - 4.5 * c("t4"))
    avg = earlier_avg(h.join(data["snaps"].select("gsis_id", "game_id", "gw"), on=["gsis_id", "gw"], how="inner")
                      .join(data["rows"].select(*K, "position"), on=K, how="inner"), "gap")
    rows = data["rows"].select(*K, "gw", "team", "position").join(data["pregame"].select("game_id", "team", "qb_id"), on=["game_id", "team"], how="left")
    j = before(before(before(rows, main, by="team"), h), avg, by="position", tol=None)
    j = j.with_columns(i1102_role_over_share=pl.when(c("qb_id") != c("main")).then(c("gap") - c("avg")).otherwise(0.0))
    return done(data, j, ["i1102_role_over_share"])
