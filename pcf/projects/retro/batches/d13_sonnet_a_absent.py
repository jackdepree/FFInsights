# ruff: noqa: E501, I001
"""D13 Sonnet A: starters and their absences, point in time (I942 secondary, I944 line).
Starters: the top-k of a team's roster this season by the PREVIOUS season's snaps (8+ games at 50%+ of
that team-game's top snap count); absent in a game = on that week's roster table and under 5 snaps;
out before kickoff = on that week's roster table with status not ACT (INA or reserve)."""

from __future__ import annotations

import polars as pl

from d13_sonnet_a_common import LAST, c, table

B = "interim/"


def games(side: str) -> pl.DataFrame:
    """gsis_id, game_id, season, week, team, snaps for the unit (DB on defense, OL on offense)."""
    from pcf.config import get_config

    base = get_config().zone("outputs").parent
    if side == "defense":
        f = base / B / "dline_play_build" / "def_player_games.parquet"
        d = pl.scan_parquet(f).filter(c("season") <= LAST).filter(c("position").is_in(["DB", "CB", "S", "FS", "SS", "SAF"])).select("gsis_id", "game_id", "season", "week", "team", snaps=c("defense_snaps").fill_null(0))
    else:
        f = base / B / "line_play_build" / "player_games.parquet"
        d = pl.scan_parquet(f).filter(c("season") <= LAST).filter(c("position") == "OL").select("gsis_id", "game_id", "season", "week", "team", snaps=c("offense_snaps").fill_null(0))
    return d.collect().with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))


def starters(g: pl.DataFrame, k: int) -> pl.DataFrame:
    """(gsis_id, team, season) for the previous season's top-k by snaps among this season's roster players."""
    mx = g.group_by("game_id", "team").agg(mx=c("snaps").max())
    g = g.join(mx, on=["game_id", "team"]).with_columns(on=(c("snaps") / c("mx").clip(lower_bound=1) >= 0.5))
    ps = g.group_by("gsis_id", "season").agg(tot=c("snaps").sum(), n_on=c("on").sum()).filter(c("n_on") >= 8)
    ps = ps.with_columns(season=c("season") + 1).rename({"tot": "prev_snaps"})  # keyed to the NEXT season
    roster = g.select("gsis_id", "team", "season").unique()
    cand = roster.join(ps.select("gsis_id", "season", "prev_snaps"), on=["gsis_id", "season"])
    cand = cand.with_columns(rk=c("prev_snaps").rank("ordinal", descending=True).over("team", "season"))
    return cand.filter(c("rk") <= k).select("gsis_id", "team", "season", "prev_snaps")


def absences(side: str, k: int, first: int = 2016) -> pl.DataFrame:
    """One row per starter-game on that week's roster table: absent (snaps < 5) and out_pre (status not ACT)."""
    g = games(side)
    st = starters(g, k).filter(c("season") >= first)
    rw = table("roster_week", ("status",), range(first, LAST + 1)).select("gsis_id", "team", "season", "week", "status").unique(["gsis_id", "team", "season", "week"])
    sched = table("team_game", ("schedule",), range(first, LAST + 1)).filter(c("game_type") == "REG").select("game_id", "team", "season", "week").unique()
    x = st.join(sched, on=["team", "season"]).join(rw, on=["gsis_id", "team", "season", "week"], how="inner")
    x = x.join(g.select("gsis_id", "game_id", "snaps"), on=["gsis_id", "game_id"], how="left").with_columns(c("snaps").fill_null(0))
    return x.with_columns(absent=(c("snaps") < 5), out_pre=(c("status") != "ACT"))


def team_games(side: str, k: int, first: int = 2016) -> pl.DataFrame:
    """Per team-game: n starters on the roster table, count absent, count out before kickoff."""
    a = absences(side, k, first)
    return a.group_by("game_id", "team", "season", "week").agg(nst=pl.len(), n_abs=c("absent").sum(), n_out=c("out_pre").sum())
