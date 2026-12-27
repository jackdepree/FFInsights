"""The table contract (docs/ARCHITECTURE.md, "Storage"; decision 0008).

Each table is saved as parts that share its keys. The first part is the spine: it decides which
rows the table has. Every other part holds one source's columns with that source's `known_at`.
Every part has the keys, an Int32 `season` and a UTC `known_at`, and is checked before it's written.
"""

from collections.abc import Mapping
from dataclasses import dataclass

import polars as pl

from pcf.data.timeline import check_known_at

# Columns every part has besides its keys.
PART_COLUMNS = ("season", "known_at")
KNOWN_AT = pl.Datetime("us", "UTC")


@dataclass(frozen=True)
class Table:
    """`after`: parts about the game's result, never known before kickoff (leakage check 2).
    `post_season`: parts published only after the season, which an in-season view sees only for
    finished seasons (rule m, check 5)."""

    name: str
    keys: tuple[tuple[str, pl.DataType], ...]
    parts: tuple[str, ...]  # the spine first
    after: tuple[str, ...] = ()
    post_season: tuple[str, ...] = ()

    @property
    def key_names(self) -> list[str]:
        return [k for k, _ in self.keys]

    @property
    def spine(self) -> str:
        return self.parts[0]


_GAME = ("game_id", pl.String)
_TEAM = ("team", pl.String)
_PLAY = ("play_id", pl.Int64)
_PLAYER = ("gsis_id", pl.String)
_DRIVE = ("fixed_drive", pl.Int32)
_SEASON = ("season", pl.Int32)

TABLES: dict[str, Table] = {
    t.name: t
    for t in [
        Table(
            "game",
            (_GAME,),
            ("schedule", "pregame", "result", "weather", "weather_observed"),
            after=("result", "weather_observed"),
        ),
        Table(
            "team_game",
            (_GAME, _TEAM),
            (
                "schedule",
                "pregame",
                "result",
                "opening_coach",
                "stats",
                "tendencies",
                "charted",
                "tags",
                "tags_result",
                "pace",
                "efficiency",
                "touchdowns",
                "openers",
            ),
            after=(
                "result",
                "stats",
                "tendencies",
                "charted",
                "tags_result",
                "pace",
                "efficiency",
                "touchdowns",
            ),  # fmt: skip
            post_season=("charted",),
        ),
        # One row per team and season; retrospective (decision 0026)
        Table(
            "team_season",
            (_TEAM, _SEASON),
            ("charted",),
            after=("charted",),
            post_season=("charted",),
        ),
        # One row per player and season; retrospective (decision 0029)
        Table(
            "player_season",
            (_PLAYER, _SEASON),
            ("on_field_pace",),
            after=("on_field_pace",),
            post_season=("on_field_pace",),
        ),
        Table(
            "play",
            (_GAME, _PLAY),
            ("pbp", "participation", "ftn", "tags", "pace", "leverage", "xfp", "xtd", "xyac"),
            after=(
                "pbp", "participation", "ftn", "tags", "pace", "leverage", "xfp", "xtd", "xyac",
            ),  # fmt: skip
            post_season=("participation",),
        ),
        Table(
            "drive",
            (_GAME, _DRIVE),
            ("summary", "tags", "td_chance"),
            after=("summary", "tags", "td_chance"),
        ),
        Table(
            "player_play",
            (_GAME, _PLAY, _PLAYER),
            ("on_field",),
            after=("on_field",),
            post_season=("on_field",),
        ),
        Table(
            "player_game",
            (_PLAYER, _GAME),
            (
                "roster",
                "game_status",
                "injury",
                "depth",
                "stats",
                "snaps",
                "ff_opportunity",
                "ngs",
                "pfr",
                "tags",
                "tags_result",
                "ecr",
                "on_field_pace",
                "leverage_usage",
                "opportunity",
                "touchdowns",
                "injured",
            ),
            after=(
                "stats",
                "snaps",
                "ff_opportunity",
                "ngs",
                "pfr",
                "tags_result",
                "on_field_pace",
                "leverage_usage",
                "opportunity",
                "touchdowns",
                "injured",
            ),
            post_season=("on_field_pace", "leverage_usage"),
        ),
        # Every player on a team's 53-man roster or a health reserve list, per team-game, 2016 on
        # (availability, decision 0047). Known at the start of the week, like player_game's spine.
        Table("roster_week", (_PLAYER, _GAME), ("status",)),
        # One row per draft pick and per contract (draft-slot, decision 0096)
        Table("draft_pick", (_SEASON, ("pick", pl.Int32)), ("pick",)),
        Table("contract", (("contract_id", pl.Int32),), ("signed", "terms")),
        # Veteran money and the transaction wire (team-capital, decision 0127)
        Table("cap_year", (_PLAYER, _SEASON, _TEAM), ("cash",)),
        Table("transaction", (("transaction_id", pl.Int32),), ("wire",)),
    ]
}


def table(name: str) -> Table:
    if name not in TABLES:
        raise ValueError(f"no table {name!r}. Tables: {', '.join(TABLES)}")
    return TABLES[name]


def check_part(df: pl.DataFrame, name: str, part: str) -> None:
    """One part against the contract: its table's keys with their types and no nulls, unique
    keys, an Int32 `season` with no nulls, and a valid `known_at` (leakage check 2)."""
    t = table(name)
    if part not in t.parts:
        raise ValueError(f"{name} has no part {part!r}. Parts: {', '.join(t.parts)}")
    where = f"{name}.{part}"
    for col, dtype in (*t.keys, ("season", pl.Int32)):
        if col not in df.columns:
            raise ValueError(f"{where}: no {col} column")
        if df.schema[col] != dtype:
            raise ValueError(f"{where}: {col} is {df.schema[col]}, not {dtype}")
        if df[col].null_count():
            raise ValueError(f"{where}: {df[col].null_count()} rows have no {col}")
    dupes = df.select(t.key_names).is_duplicated().sum()
    if dupes:
        raise ValueError(f"{where}: {dupes} rows share their keys")
    check_known_at(df)


def check_parts(parts: Mapping[str, pl.DataFrame], name: str) -> None:
    """Parts built together: each passes `check_part`, no column comes from two parts, and every
    part's keys are on the spine."""
    t = table(name)
    shared = {*t.key_names, *PART_COLUMNS}
    owner: dict[str, str] = {}
    for part, df in parts.items():
        check_part(df, name, part)
        for col in set(df.columns) - shared:
            if col in owner:
                raise ValueError(f"{name}: {col} is in both {owner[col]} and {part}")
            owner[col] = part
    if t.spine in parts:
        spine = parts[t.spine].select(t.key_names)
        for part, df in parts.items():
            off = df.join(spine, on=t.key_names, how="anti").height
            if off:
                raise ValueError(f"{name}.{part}: {off} rows aren't on the spine")
