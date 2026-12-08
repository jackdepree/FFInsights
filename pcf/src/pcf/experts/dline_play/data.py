"""dline-play's inputs, read a season at a time through the gateway and cached (decision 0065, calls 1-6).

- **Dropbacks and team games** are line-play's (`pcf.experts.line_play.data`, the same gateway
  reads, cached once): each dropback's offense and defense, the situation, sacks, QB hits and,
  2016 on, participation's pressure flag and pass rushers.
- **Designed runs** (the live view): regular-season rushes, no scrambles, no kneels; a stuff is no
  gain or a loss.
- **Time to throw** (the retrospective view, 2016 on): for rung 2's time-binned prior only (H156).
- **Defensive player games** (the live view): defensive snaps (known a day after the game) and PFR's
  weekly pressures (known about 8 days after).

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
from pcf.experts.line_play import data as LD

c = pl.col
ID = "dline-play"
FIRST, LAST = LD.FIRST, LD.LAST
SEASONS = LD.SEASONS
RETRO_FIRST = LD.RETRO_FIRST
PFR_FIRST = 2018
FRONT = (
    "DE",
    "DT",
    "NT",
    "DL",
    "OLB",
    "EDGE",
)  # the pass front: roster DL, or a depth-chart DE, DT, NT or OLB (decision 0065, call 4)
LIVE_INPUTS = LD.LIVE_INPUTS
RETRO_INPUTS = {"play": ("participation",)}
RUN = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "down", "ydstogo", "shotgun",
       "rush_attempt", "qb_scramble", "qb_kneel", "yards_gained", "known_at"]  # fmt: skip


_live_cache: Path | None = None


@contextmanager
def at_moment(
    moment: datetime,
    season: int,
    folder: Path,
    due: pl.DataFrame | None = None,
    retro_last: int | None = None,
) -> Iterator[None]:
    """line-play's `at_moment` with this expert's cache in `folder` too (line-play's in
    `folder/line`, never the build's)."""
    global _live_cache
    kept = _live_cache
    line = folder / "line"
    line.mkdir(parents=True, exist_ok=True)
    _live_cache = folder
    try:
        with LD.at_moment(moment, season, line, due, retro_last):
            yield
    finally:
        _live_cache = kept


def cache_dir() -> Path:
    p = _live_cache or get_config().data_dir / "interim" / "dline_play_build"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _runs(season: int) -> pl.DataFrame:
    p = LD.view("in_season", [season]).table("play", seasons=[season])
    p = p.select([x for x in RUN if x in p.columns]).filter(
        c("season_type") == "REG", c("rush_attempt") == 1, c("qb_scramble").fill_null(0) != 1,
        c("qb_kneel").fill_null(0) != 1, c("posteam").is_not_null(), c("yards_gained").is_not_null(),
    )  # fmt: skip
    return p.with_columns(
        stuff=(c("yards_gained") <= 0).cast(pl.Float64),
        down=c("down").fill_null(0).cast(pl.Int8),
        dist=pl.when(c("ydstogo") <= 3)
        .then(0)
        .when(c("ydstogo") <= 7)
        .then(1)
        .otherwise(2)
        .cast(pl.Int8),
    ).select(
        "game_id",
        "play_id",
        "season",
        "week",
        "posteam",
        "defteam",
        "down",
        "dist",
        "stuff",
        "known_at",
    )


def _ttt(season: int) -> pl.DataFrame:
    p = LD.view("retrospective", [season]).table("play", seasons=[season])
    return p.select("game_id", "play_id", "time_to_throw").filter(c("time_to_throw").is_not_null())


def build(refresh: bool = False) -> None:
    """Writes the designed runs, time to throw and defensive player games to the cache."""
    path = cache_dir() / "runs.parquet"
    if path.exists() and not refresh:
        return
    pl.concat([_runs(s) for s in LD.SEASONS], how="diagonal_relaxed").write_parquet(path)
    pl.concat([_ttt(s) for s in range(RETRO_FIRST, LD.RETRO_LAST + 1)]).write_parquet(
        cache_dir() / "ttt.parquet"
    )
    v = LD.view("in_season", LD.SEASONS)
    pg = v.table("player_game").filter(
        c("season").is_between(FIRST, LD.LAST), c("defense_snaps").fill_null(0) > 0
    )
    keep = ["gsis_id", "game_id", "season", "week", "team", "position", "depth_chart_position", "defense_snaps", "snaps_known_at",
            "pfr_def_def_pressures", "pfr_def_def_sacks", "pfr_known_at"]  # fmt: skip
    pg.select(keep).write_parquet(cache_dir() / "def_player_games.parquet")


def carriers() -> pl.DataFrame:
    """Each designed run's ball carrier, yards and EPA (the live view), cached apart from `runs` so
    v2's cache is untouched (decision 0080)."""
    path = cache_dir() / "carriers.parquet"
    if not path.exists():
        parts = []
        for s in SEASONS:
            p = LD.view("in_season", [s]).table("play", seasons=[s])
            parts.append(p.select("game_id", "play_id", c("rusher_player_id").alias("rusher_id"),
                                  "yards_gained", "epa"))  # fmt: skip
        keys = load("runs").select("game_id", "play_id")
        pl.concat(parts, how="diagonal_relaxed").join(keys, on=["game_id", "play_id"], how="semi").write_parquet(path)  # fmt: skip
    return pl.read_parquet(path)


def load(name: str) -> pl.DataFrame:
    """`runs`, `ttt` and `def_player_games` from this cache; `dropbacks` and `team_games` from
    line-play's (the same gateway reads)."""
    if name in ("dropbacks", "team_games"):
        return LD.load(name)
    build()
    return pl.read_parquet(cache_dir() / f"{name}.parquet")
