# ruff: noqa: E501
"""The lineman-absence term, team-season, offense (I510a, F514, F901; night batch N25).

RETROSPECTIVE ONLY. It counts who actually played, over a whole season, so it is not known before any
kickoff of that season. No in-season model may read it for that season; `as_of` is the season's
participation release. It is an after-the-season account of how much of its line a team was missing,
not a forecast input, and it makes no claim that a team hit by absences rebounds next year (I127).

A usual starter is one of the team's five offensive linemen with the most snaps among those with at
least half the line's top snap count in 6+ games. He is missing a game, between his first and last week
with the team that season, when he has under 5 snaps (N8's definition).
`ol_absence_term_retro` = 0.49 x the mean number missing a game (I81's slope, fixed: the walk-forward
slope is clearly worse, F901).

It is its own table, not a column of the player history, so it can't be joined to a player by accident.
"""

from __future__ import annotations

import polars as pl

c = pl.col
SLOPE = 0.49
STARTERS, FULL_SHARE, MIN_GAMES, OUT_UNDER = 5, 0.5, 6, 5
SEASONS = (2016, 2024)  # participation-era rows only, as in the rest of VOE


def ol_absence(team_games: pl.DataFrame, player_games: pl.DataFrame) -> pl.DataFrame:
    """`team_games`: game_id, season, week, team. `player_games`: gsis_id, game_id, season, week,
    team, position, offense_snaps. Returns team, season, side, games, ol_starters_missing_retro
    (mean a game), ol_absence_term_retro."""
    tg = team_games.filter(c("season").is_between(*SEASONS)).select("game_id", "season", "week", "team").unique(["game_id", "team"])
    p = player_games.filter((c("position") == "OL") & c("season").is_between(*SEASONS))
    p = p.select("gsis_id", "game_id", "season", "week", "team", snaps=c("offense_snaps").fill_null(0))
    p = p.join(tg.select("game_id", "team"), on=["game_id", "team"])
    p = p.with_columns(share=c("snaps") / c("snaps").max().over("game_id", "team").clip(lower_bound=1))
    season = p.group_by("gsis_id", "team", "season").agg(
        tot=c("snaps").sum(), full=(c("share") >= FULL_SHARE).sum(), first=c("week").min(), last=c("week").max())  # fmt: skip
    # ties in snaps go to the lower id, so the same five come out on every run
    starters = (
        season.filter(c("full") >= MIN_GAMES)
        .sort("tot", "gsis_id", descending=[True, False])
        .filter(pl.int_range(pl.len()).over("team", "season") < STARTERS)
    )
    missed = (
        starters.join(tg, on=["team", "season"])
        .filter(c("week").is_between(c("first"), c("last")))
        .join(p.select("gsis_id", "game_id", "snaps"), on=["gsis_id", "game_id"], how="left")
        .filter(c("snaps").fill_null(0) < OUT_UNDER)
        .group_by("game_id", "team")
        .agg(missing=pl.len())
    )
    games = tg.join(missed, on=["game_id", "team"], how="left").with_columns(c("missing").fill_null(0))
    return (
        games.group_by("team", "season")
        .agg(games=pl.len(), ol_starters_missing_retro=c("missing").mean())
        .with_columns(side=pl.lit("offense"), ol_absence_term_retro=SLOPE * c("ol_starters_missing_retro"))
        .select("team", c("season").cast(pl.Int32), "side", "games", "ol_starters_missing_retro", "ol_absence_term_retro")
        .sort("season", "team")
    )


def table(known: pl.DataFrame) -> pl.DataFrame:
    """The saved table: from line-play's cached tables, stamped with the season's release (`known`:
    season, known_at, from `voe.data.load`)."""
    from pcf.experts.line_play import data as LP

    out = ol_absence(LP.load("team_games"), LP.load("player_games"))
    out = out.join(known.select(c("season").cast(pl.Int32), as_of="known_at"), on="season", how="left")
    return out.with_columns(cadence=pl.lit("retrospective"), known_before_kickoff=pl.lit(False))
