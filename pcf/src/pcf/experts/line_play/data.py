"""line-play's inputs, read a season at a time through the gateway and cached (decision 0064, calls 1-5).

- **The live view** (in season, what a forecast may read): play-by-play (sacks, QB hits, dropbacks,
  the situation), the schedule and the pregame starter, weekly snap counts (known a day after the
  game) and PFR's weekly advanced stats (known the Tuesday after the following week, about 8 days).
- **The retrospective view** (between seasons, never read by an in-season forecast except as last
  season's prior): participation's pressure flag and pass rushers, and who was on the field.

The 2025 vault stays closed: nothing here reads a season after `LAST`.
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
ID = "line-play"
FIRST, LAST = 2006, 2024
SEASONS = tuple(range(FIRST, LAST + 1))
RETRO_FIRST = 2016  # participation's first season
RETRO_LAST = LAST  # the last season whose after-the-season data is read
# what a live run points the pipeline at (`at_moment`); the build reads everything
DUE: pl.DataFrame | None = None  # the games due: game_id, team, qb_id
_at: datetime = END_OF_TIME
_live_cache: Path | None = None
OL = ("OL", "T", "G", "C", "OT", "OG", "LT", "LG", "RG", "RT")
LIVE_INPUTS = {
    "play": ("pbp",),
    "player_game": ("roster", "snaps", "pfr"),
    "team_game": ("schedule", "pregame"),
}
RETRO_INPUTS = {"play": ("participation",), "player_play": ("on_field",)}
PBP = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "down", "ydstogo", "shotgun",
       "sack", "qb_hit", "qb_dropback", "qb_spike", "passer_player_id", "known_at"]  # fmt: skip


@contextmanager
def at_moment(
    moment: datetime,
    season: int,
    folder: Path,
    due: pl.DataFrame | None = None,
    retro_last: int | None = None,
) -> Iterator[None]:
    """Point the pipeline at a live moment: seasons through `season`, only what was known at
    `moment`, after-the-season data through `retro_last` (the season before), cached in `folder`
    instead of the build's cache. `due` adds an empty row for each team-game still to be played
    (`frame.placeholders`) and gives it the listed starter."""
    global LAST, SEASONS, RETRO_LAST, DUE, _at, _live_cache
    kept = LAST, SEASONS, RETRO_LAST, DUE, _at, _live_cache
    LAST, SEASONS = season, tuple(range(FIRST, season + 1))
    RETRO_LAST = season - 1 if retro_last is None else retro_last
    DUE, _at, _live_cache = due, moment, folder
    try:
        yield
    finally:
        LAST, SEASONS, RETRO_LAST, DUE, _at, _live_cache = kept


def cache_dir() -> Path:
    p = _live_cache or get_config().data_dir / "interim" / "line_play_build"
    p.mkdir(parents=True, exist_ok=True)
    return p


def view(cadence: str, seasons):
    inputs = LIVE_INPUTS if cadence == "in_season" else RETRO_INPUTS
    return Gateway(TableSource(seasons=list(seasons))).view(_at, cadence, inputs)


def _dropbacks(season: int) -> pl.DataFrame:
    p = view("in_season", [season]).table("play", seasons=[season])
    p = p.select([x for x in PBP if x in p.columns]).filter(
        c("season_type") == "REG",
        c("qb_dropback") == 1,
        c("qb_spike").fill_null(0) != 1,
        c("posteam").is_not_null(),
    )
    p = p.with_columns(
        sack=c("sack").fill_null(0).cast(pl.Float64), qb_hit=c("qb_hit").fill_null(0).cast(pl.Float64),
        down=c("down").fill_null(0).cast(pl.Int8), shotgun=c("shotgun").fill_null(0).cast(pl.Int8),
        dist=pl.when(c("ydstogo") <= 3).then(0).when(c("ydstogo") <= 7).then(1).otherwise(2).cast(pl.Int8),
    ).with_columns(sh=pl.max_horizontal("sack", "qb_hit"))  # fmt: skip
    if RETRO_FIRST <= season <= RETRO_LAST:
        pa = view("retrospective", [season]).table("play", seasons=[season])
        pa = pa.select("game_id", "play_id", "was_pressure", "number_of_pass_rushers")
        p = p.join(pa, on=["game_id", "play_id"], how="left")
    return p.drop("season_type", "qb_dropback", "qb_spike")


def build(refresh: bool = False) -> None:
    """Writes the dropbacks, team games, player games and the linemen on each play to the cache."""
    path = cache_dir() / "dropbacks.parquet"
    if path.exists() and not refresh:
        return
    pl.concat([_dropbacks(s) for s in SEASONS], how="diagonal_relaxed").write_parquet(path)
    v = view("in_season", SEASONS)
    tg = v.table("team_game").filter(c("game_type") == "REG", c("season").is_between(FIRST, LAST))
    tg = tg.select("game_id", "season", "week", "team", "opponent", "kickoff", "qb_id", "pregame_known_at")  # fmt: skip
    if DUE is not None:  # the listed starter for the games due
        tg = tg.update(DUE.select("game_id", "team", "qb_id"), on=["game_id", "team"], how="left")
    tg.write_parquet(cache_dir() / "team_games.parquet")
    pg = v.table("player_game").filter(c("season").is_between(FIRST, LAST))
    keep = ["gsis_id", "game_id", "season", "week", "team", "position", "offense_snaps", "snaps_known_at",
            "pfr_pass_times_pressured", "pfr_pass_times_sacked", "pfr_rush_carries",
            "pfr_rush_rushing_yards_before_contact", "pfr_known_at", "known_at"]  # fmt: skip
    pg.select(keep).write_parquet(cache_dir() / "player_games.parquet")
    lines = []
    for s in range(RETRO_FIRST, RETRO_LAST + 1):
        of = view("retrospective", [s]).table("player_play", seasons=[s])
        of = of.filter(c("side") == "offense", c("position").is_in(list(OL)))
        lines.append(
            of.group_by("game_id", "play_id", "team").agg(
                ids=c("gsis_id").sort(), season=c("season").first()
            )
        )
    pl.concat(lines).write_parquet(cache_dir() / "play_lines.parquet")


def load(name: str) -> pl.DataFrame:
    build()
    return pl.read_parquet(cache_dir() / f"{name}.parquet")
