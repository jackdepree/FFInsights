# ruff: noqa: E501
"""The build's play table and on-field map (brief, "Inputs").

Read through the gateway, a retrospective view at the end of time (participation is post-season),
regular-season run and pass snaps, 2010-2024 for plays (the situation model needs six seasons
before 2016) and 2016-2024 for who was on the field. The 2025 vault is never read.
Expected completion and yards after the catch are PCF's own walk-forward ones (`play.xyac`:
`pcf_cp`, `pcf_xyac`), not nflverse's (night batch EA1, I879).
Cached in `<interim>/voe/`.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
SEASONS = tuple(range(2016, 2025))  # participation's span; the vault (2025) stays closed
PLAY_SEASONS = tuple(range(2010, 2025))
INPUTS = {"play": ("pbp", "xyac"), "player_play": ("on_field",)}
GROUPS = ("QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB")
GROUP_OF = {
    "QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE",
    "T": "OL", "G": "OL", "C": "OL", "OL": "OL", "OT": "OL", "OG": "OL", "LT": "OL", "RT": "OL",
    "LG": "OL", "RG": "OL", "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL", "OLB": "LB",
    "ILB": "LB", "MLB": "LB", "LB": "LB", "CB": "DB", "SS": "DB", "FS": "DB", "S": "DB", "DB": "DB",
}  # fmt: skip
SIT = ["yardline_100", "down", "ydstogo", "goal_to_go", "qtr", "half_seconds_remaining",
       "score_differential", "wp", "pass"]  # fmt: skip
# credited ids (nflverse play-by-play): rushers, coverage, run defense
RUSH_IDS = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id",
            "qb_hit_1_player_id", "qb_hit_2_player_id"]  # fmt: skip
RUSH_W = [1.0, 0.5, 0.5, 1.0, 1.0]
COVER_IDS = ["pass_defense_1_player_id", "pass_defense_2_player_id", "interception_player_id"]
RUND_IDS = ["tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]
TACKLE_IDS = ["solo_tackle_1_player_id", "solo_tackle_2_player_id",
              "assist_tackle_1_player_id", "assist_tackle_2_player_id"]  # fmt: skip
PBP = ["game_id", "play_id", "season", "season_type", "week", "posteam", "defteam", "play_type",
       "two_point_attempt", "yardline_100", "down", "ydstogo", "goal_to_go", "qtr",
       "half_seconds_remaining", "score_differential", "wp", "epa", "yards_gained",
       "complete_pass", "interception", "sack", "qb_hit", "air_yards", "yards_after_catch",
       "first_down", "pcf_cp", "pcf_xyac", "run_gap", "run_location", "pass_location", "pass_length", "passer_player_id",
       "rusher_player_id", "receiver_player_id", *RUSH_IDS, *COVER_IDS, *RUND_IDS, *TACKLE_IDS]  # fmt: skip


def cache_dir() -> Path:
    path = get_config().zone("interim") / "voe"
    path.mkdir(parents=True, exist_ok=True)
    return path


def standard_teams(frame: pl.DataFrame, col: str) -> pl.DataFrame:
    from pcf.data.clean import standard

    return standard.standard_teams(frame, col)


def clean_plays(p: pl.DataFrame) -> pl.DataFrame:
    """Regular-season run and pass snaps with an EPA (two-point tries out), standard team ids."""
    p = p.filter(
        (c("season_type") == "REG")
        & c("play_type").is_in(["run", "pass"])
        & (c("two_point_attempt") == 0)
        & c("posteam").is_not_null()
        & c("epa").is_not_null()
    ).with_columns(c("play_id").cast(pl.Int64), pass_=(c("play_type") == "pass").cast(pl.Float64))
    p = p.rename({"pass_": "pass"})
    num = ["complete_pass", "interception", "sack", "qb_hit", "air_yards", "yards_after_catch",
           "first_down", "yards_gained", "pcf_cp", "pcf_xyac"]  # fmt: skip
    p = p.with_columns([c(x).cast(pl.Float64) for x in num])
    p = standard_teams(p, "posteam")
    return standard_teams(p, "defteam").drop("season_type", "two_point_attempt")


def season_plays(season: int, gateway: Gateway | None = None) -> pl.DataFrame:
    gw = gateway or Gateway(TableSource(seasons=[season]))
    v = gw.view(END_OF_TIME, "retrospective", INPUTS)
    return clean_plays(v.table("play", seasons=[season]).select(PBP))


def season_on_field(season: int, gateway: Gateway | None = None) -> pl.DataFrame:
    gw = gateway or Gateway(TableSource(seasons=[season]))
    v = gw.view(END_OF_TIME, "retrospective", INPUTS)
    of = v.table("player_play", seasons=[season])
    of = of.select("game_id", c("play_id").cast(pl.Int64), "side", "gsis_id", "position",
                   "position_label").unique(["game_id", "play_id", "gsis_id"])  # fmt: skip
    return of.with_columns(group=c("position").replace_strict(GROUP_OF, default=None))


def season_known(season: int, gateway: Gateway | None = None) -> pl.DataFrame:
    """When the season's on-field map (and so every VOE value made from it) is known."""
    gw = gateway or Gateway(TableSource(seasons=[season]))
    of = gw.view(END_OF_TIME, "retrospective", INPUTS).table("player_play", seasons=[season])
    return pl.DataFrame({"season": [season], "known_at": [of["known_at"].max()]})


def build(seasons: Sequence[int] = PLAY_SEASONS) -> dict[str, pl.DataFrame]:
    assert max(seasons) <= 2024, "the 2025 vault is closed"
    plays = pl.concat([season_plays(s) for s in seasons], how="vertical_relaxed")
    on = pl.concat([season_on_field(s) for s in seasons if s >= SEASONS[0]])
    known = pl.concat([season_known(s) for s in seasons if s >= SEASONS[0]])
    return {"plays": plays, "on_field": on, "known": known}


def load(refresh: bool = False) -> dict[str, pl.DataFrame]:
    paths = {k: cache_dir() / f"{k}.parquet" for k in ("plays", "on_field", "known")}
    stale = paths["plays"].exists() and "pcf_cp" not in pl.read_parquet_schema(paths["plays"])
    if refresh or stale or not all(p.exists() for p in paths.values()):
        for k, f in build().items():
            f.write_parquet(paths[k])
    return {k: pl.read_parquet(p) for k, p in paths.items()}
