"""game-replay's inputs, read a season at a time through the gateway and cached (decision 0069, calls 1-6).

- **Snaps** (the live view, regular seasons): runs, passes and penalties with no snap, kneels and
  spikes out. Each carries its offense, defense, situation bucket keys (down, yards to go, the red
  zone), the yards it gained (with an accepted penalty's yards), its interception and fumble, and
  flags for a first down by penalty and a replayed down (no snap counted).
- **Drives** (from the same plays): each drive's first snap (yardline, down, to go), its result and
  real points (touchdown 7, field goal 3), and whether it's simulated (it ended at the half or had
  no snap: not simulated, as in the exploration).
- **Fourth downs**: every fourth-down go (run or pass), field goal or punt, with the head coach and
  whether it was neutral (the score within 16, more than 5 minutes left: H162's situations).
- **Games**: schedule, kickoff, scores, the closing spread and total, the head coaches.

Each row carries the kickoff of its game, so every window is a set of games that kicked off before
the row's (`known_at` of a game's plays is the day after it). The 2025 vault stays closed: nothing
here reads a season after `LAST`.
"""

# ruff: noqa: E501
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
ID = "game-replay"
FIRST, LAST = 2006, 2024
SEASONS = tuple(range(FIRST, LAST + 1))
INPUTS = {"play": ("pbp",), "game": ("schedule", "pregame", "result")}
PBP = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "home_team", "away_team", "play_type",
       "down", "ydstogo", "yardline_100", "yards_gained", "interception", "fumble", "fumble_lost", "qb_kneel", "qb_spike",
       "fixed_drive", "fixed_drive_result", "field_goal_result", "penalty", "penalty_yards", "penalty_team",
       "first_down_penalty", "home_coach", "away_coach", "score_differential", "game_seconds_remaining"]  # fmt: skip
SNAP = (
    c("play_type").is_in(["run", "pass"]) | ((c("play_type") == "no_play") & (c("penalty") == 1))
) & c("down").is_not_null()


_at: datetime = END_OF_TIME
_live_cache: Path | None = None


@contextmanager
def at_moment(moment: datetime, season: int, folder: Path) -> Iterator[None]:
    """Point the pipeline at a live moment: seasons through `season`, only what was known at
    `moment`, cached in `folder` instead of the build's cache."""
    global SEASONS, _at, _live_cache
    kept = SEASONS, _at, _live_cache
    SEASONS, _at, _live_cache = tuple(range(FIRST, season + 1)), moment, folder
    try:
        yield
    finally:
        SEASONS, _at, _live_cache = kept


def cache_dir() -> Path:
    p = _live_cache or get_config().data_dir / "interim" / "game_replay_build"
    p.mkdir(parents=True, exist_ok=True)
    return p


def view(seasons):
    return Gateway(TableSource(seasons=list(seasons))).view(_at, "in_season", INPUTS)


def _plays(season: int) -> pl.DataFrame:
    p = view([season]).table("play", seasons=[season])
    return (
        p.select([x for x in PBP if x in p.columns])
        .filter(c("season_type") == "REG")
        .sort("game_id", "play_id")
    )


def _snaps(p: pl.DataFrame) -> pl.DataFrame:
    pen = pl.when((c("penalty") == 1) & c("penalty_yards").is_not_null()).then(
        pl.when(c("penalty_team") == c("defteam")).then(c("penalty_yards")).otherwise(-c("penalty_yards"))).otherwise(0)  # fmt: skip
    return p.filter(SNAP, c("qb_kneel").fill_null(0) == 0, c("qb_spike").fill_null(0) == 0, c("posteam").is_not_null()).select(
        "game_id", "play_id", "season", "posteam", "defteam",
        down=c("down").cast(pl.Int8), togo=c("ydstogo").cast(pl.Int16), y0=c("yardline_100").cast(pl.Int16),
        y=(c("yards_gained").fill_null(0) + pen).cast(pl.Int16), it=c("interception").fill_null(0).cast(pl.Int8),
        fum=c("fumble").fill_null(0).cast(pl.Int8), lost=c("fumble_lost").fill_null(0).cast(pl.Int8),
        fdp=c("first_down_penalty").fill_null(0).cast(pl.Int8), nosnap=(c("play_type") == "no_play").cast(pl.Int8))  # fmt: skip


def _drives(p: pl.DataFrame) -> pl.DataFrame:
    d = p.filter(c("posteam").is_not_null(), c("fixed_drive").is_not_null()).group_by("game_id", "posteam", "fixed_drive", maintain_order=True).agg(
        c("season").first(), c("defteam").drop_nulls().first(), res=c("fixed_drive_result").first(),
        start=c("yardline_100").filter(SNAP).first(), start_down=c("down").filter(SNAP).first(), start_togo=c("ydstogo").filter(SNAP).first())  # fmt: skip
    return d.with_columns(
        real=pl.when(c("res") == "Touchdown").then(7.0).when(c("res") == "Field goal").then(3.0).otherwise(0.0),
        sim=~(c("res").is_in(["End of half", "End of game"]).fill_null(False) | c("start").is_null()))  # fmt: skip


def _fourths(p: pl.DataFrame) -> pl.DataFrame:
    return p.filter(c("down") == 4, c("play_type").is_in(["run", "pass", "punt", "field_goal"]), c("posteam").is_not_null()).select(
        "game_id", "play_id", "season", "posteam", togo=c("ydstogo").cast(pl.Int16), y0=c("yardline_100").cast(pl.Int16),
        act=pl.when(c("play_type") == "punt").then(2).when(c("play_type") == "field_goal").then(1).otherwise(0).cast(pl.Int8),
        made=(c("field_goal_result") == "made").cast(pl.Int8),
        neutral=((c("score_differential").abs() <= 16) & (c("game_seconds_remaining") > 300)).fill_null(False),
        coach=pl.when(c("posteam") == c("home_team")).then(c("home_coach")).otherwise(c("away_coach")))  # fmt: skip


def games_at() -> pl.DataFrame:
    """The games table alone (a live run needs no plays for the shipped cone)."""
    return _games(SEASONS)


def _games(seasons) -> pl.DataFrame:
    g = view(seasons).table("game", seasons=list(seasons))
    return g.filter(c("game_type") == "REG").select(
        "game_id", "season", "week", "kickoff", "home_team", "away_team", "home_score", "away_score",
        "spread_line", "total_line", "home_coach", "away_coach").sort("kickoff", "game_id")  # fmt: skip


def build(refresh: bool = False) -> None:
    d = cache_dir()
    if not refresh and (d / "games.parquet").exists():
        return
    sn, dr, f4 = [], [], []
    for s in SEASONS:
        p = _plays(s)
        sn.append(_snaps(p))
        dr.append(_drives(p))
        f4.append(_fourths(p))
    pl.concat(sn).write_parquet(d / "snaps.parquet")
    pl.concat(dr).write_parquet(d / "drives.parquet")
    pl.concat(f4).write_parquet(d / "fourths.parquet")
    _games(SEASONS).write_parquet(d / "games.parquet")


def load(name: str) -> pl.DataFrame:
    """A cached table: snaps, drives, fourths or games (each built through the gateway)."""
    build()
    return pl.read_parquet(cache_dir() / f"{name}.parquet")
