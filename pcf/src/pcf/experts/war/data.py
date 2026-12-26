# ruff: noqa: E501
"""war's inputs, all through the gateway (decision 0098). The 2025 vault stays closed: nothing
here reads a season after `LAST`."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
FIRST, LAST = 2016, 2024
SEASONS = tuple(range(FIRST, LAST + 1))
GROUPS = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]
COARSE = {
    "QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE",
    "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL", "OL": "OL", "LT": "OL", "LG": "OL", "RG": "OL", "RT": "OL",
    "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL", "LDE": "DL", "RDE": "DL", "LDT": "DL", "RDT": "DL", "EDGE": "DL",
    "OLB": "LB", "ILB": "LB", "MLB": "LB", "LB": "LB", "LOLB": "LB", "ROLB": "LB", "LILB": "LB", "RILB": "LB", "WLB": "LB", "SLB": "LB",
    "CB": "DB", "DB": "DB", "FS": "DB", "SS": "DB", "S": "DB", "LCB": "DB", "RCB": "DB", "NB": "DB",
}  # fmt: skip
PBP = [
    "game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "play_type", "epa",
    "two_point_attempt", "qb_dropback", "sack", "yardline_100", "passer_player_id",
    "receiver_player_id", "rusher_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id",
    "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "kicker_player_id",
    "punter_player_id", "field_goal_result", "extra_point_result", "kick_distance", "punt_attempt", "aborted_play",
]  # fmt: skip
INPUTS = {
    "play": ("pbp", "participation", "leverage"),
    "player_play": ("on_field",),
    "player_game": ("roster", "snaps"),
    "roster_week": ("status",),
    "team_game": ("schedule", "pregame", "result"),
    "draft_pick": ("pick",),
    "contract": ("signed",),
    "voe/job_values": 3,  # run defense on runs only (F1134); war read 1 until version 5
    "elo/margin": 1,
}
JOBS_O = ("qb", "back", "receiver")
JOBS = (*JOBS_O, "rush", "run_d", "cover")


@dataclass
class Frames:
    """Everything war reads. `plays` are the regular-season pass and run plays with an EPA;
    `kicks` the regular-season kicks and punts; `on` one row per player on a play in `plays`."""

    plays: pl.DataFrame
    kicks: pl.DataFrame
    on: pl.DataFrame
    positions: pl.DataFrame
    snaps: pl.DataFrame
    roster: pl.DataFrame
    games: pl.DataFrame
    draft: pl.DataFrame
    contracts: pl.DataFrame
    voe: pl.DataFrame
    elo: pl.DataFrame


def _view(season: int | None):
    source = TableSource() if season is None else TableSource(seasons=[season])
    return Gateway(source).view(END_OF_TIME, "retrospective", INPUTS)


def _season(season: int) -> dict[str, pl.DataFrame]:
    v = _view(season)
    play = v.table("play")
    cols = [k for k in [*PBP, "leverage", "was_pressure"] if k in play.columns]
    pbp = play.select(cols).filter(c("season_type") == "REG")
    plays = pbp.filter(
        c("play_type").is_in(["pass", "run"])
        & (c("two_point_attempt").fill_null(0) == 0)
        & c("epa").is_not_null()
        & c("epa").is_not_nan()
    )
    kicks = pbp.filter(c("play_type").is_in(["field_goal", "extra_point", "punt"]))
    on = v.table("player_play").select(
        "game_id", "play_id", "season", "team", "gsis_id", "position",
        side=c("side").replace_strict({"offense": "o", "defense": "d"}, default=None),
    )  # fmt: skip
    on = on.join(plays.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")
    pg = v.table("player_game")
    pos = pg.select("gsis_id", "season", "position").drop_nulls()
    snaps = pg.select("gsis_id", "season", "game_id", "offense_snaps", "defense_snaps").drop_nulls(
        ["offense_snaps"]
    )
    return {"plays": plays, "kicks": kicks, "on": on, "positions": pos, "snaps": snaps,
            "roster": v.table("roster_week").select("gsis_id", "game_id", "season", "week", "team", "status")}  # fmt: skip


def positions_of(rows: pl.DataFrame) -> pl.DataFrame:
    """(gsis_id, season, grp): the season's most common position group, else his usual one."""
    x = rows.with_columns(grp=c("position").replace_strict(COARSE, default=None)).drop_nulls("grp")
    season = x.group_by("gsis_id", "season").agg(grp=c("grp").mode().sort().first())
    any_ = x.group_by("gsis_id").agg(grp_any=c("grp").mode().sort().first())
    return season.join(any_, on="gsis_id", how="left")


def frames(seasons=SEASONS, note: Callable[[str], None] = lambda _: None) -> Frames:
    if max(seasons) > LAST:
        raise ValueError(f"war reads no season after {LAST} (the vault)")
    parts: dict[str, list[pl.DataFrame]] = {}
    for s in seasons:
        for k, v in _season(s).items():
            parts.setdefault(k, []).append(v)
        note(f"read {s}")
    got = {k: pl.concat(v, how="diagonal_relaxed") for k, v in parts.items()}
    on = got["on"].drop_nulls(["side", "gsis_id"])
    pos = positions_of(pl.concat([got["positions"], on.select("gsis_id", "season", "position")]))
    v = _view(None)
    games = v.table("team_game", seasons=seasons)
    contracts = (
        v.table("contract").select("gsis_id", "season", "apy", "known_at").drop_nulls("gsis_id")
    )
    draft = v.table("draft_pick").select("gsis_id", "season", "pick", "round").drop_nulls("gsis_id")
    voe = v.output("voe/job_values").filter(c("season").is_in(list(seasons)) & c("job").is_in(JOBS))
    elo = v.output("elo/margin").select("game_id", elo="mean")
    return Frames(
        plays=got["plays"], kicks=got["kicks"], on=on, positions=pos, snaps=got["snaps"],
        roster=got["roster"], games=games, draft=draft, contracts=contracts,
        voe=voe.select("gsis_id", "season", "job", "points", "chances"), elo=elo,
    )  # fmt: skip
