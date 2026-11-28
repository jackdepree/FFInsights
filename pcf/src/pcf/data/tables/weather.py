"""The `game.weather` and `game.weather_observed` parts (environment's build, decision 0057).

- **`weather`** (known at kickoff): the weather a forecaster had for the game. The historical
  forecast (2022 on) where it exists, otherwise the observed weather as its stand-in (decision
  0054, call 1); dome and closed-roof games get calm, dry, 70°F weather. `wx_source` says which:
  `forecast`, `observed_stand_in`, `roof` or null (no weather saved). Known at kickoff: the
  archived forecast is short-lead (each run's first hours), leaning late.
- **`weather_observed`** (after the game, like the result): the archive's observed weather for
  every outdoor or open game, so the forecast's miss can be measured where both exist.

Columns (`wx_` for the forecast part, `obs_` for the observed): wind and gust (mph at 10 m),
temp (°F), precip, rain and snow (inches an hour), elevation (m).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import polars as pl

from pcf.data.sources import open_meteo as om

c = pl.col
VALUES = ("wind", "gust", "temp", "precip", "rain", "snow", "elevation")
DOME = {"wind": 0.0, "gust": 0.0, "temp": 70.0, "precip": 0.0, "rain": 0.0, "snow": 0.0}


def _kickoffs(schedule: pl.DataFrame) -> dict:
    return dict(zip(schedule["game_id"], schedule["kickoff"], strict=True))


def weather_parts(
    schedule: pl.DataFrame,
    archive: pl.DataFrame,
    forecast: pl.DataFrame,
) -> dict[str, pl.DataFrame]:
    """The two parts on `schedule` (game_id, season, kickoff, roof), from the saved windows
    (`open_meteo.read_saved`) of each kind."""
    base = schedule.select("game_id", "season", "kickoff", outside=om.outdoor(schedule))
    obs = (
        base.filter(c("outside"))
        .join(archive, on="game_id", how="inner")
        .with_columns(known_at=c("kickoff") + pl.duration(days=1))  # with the result
        .select("game_id", "season", "known_at", *[c(v).alias(f"obs_{v}") for v in VALUES])
    )
    fc = forecast.rename({v: f"f_{v}" for v in VALUES})
    ar = archive.rename({v: f"a_{v}" for v in VALUES})
    w = base.join(fc, on="game_id", how="left").join(ar, on="game_id", how="left")
    has_f = c("f_wind").is_not_null()
    has_a = c("a_wind").is_not_null()
    src = (
        pl.when(~c("outside"))
        .then(pl.lit("roof"))
        .when(has_f)
        .then(pl.lit("forecast"))
        .when(has_a)
        .then(pl.lit("observed_stand_in"))
    )
    cols = []
    for v in VALUES:
        dome = pl.lit(DOME.get(v)) if v in DOME else pl.coalesce(f"f_{v}", f"a_{v}")
        cols.append(
            pl.when(~c("outside"))
            .then(dome)
            .when(has_f)
            .then(c(f"f_{v}"))
            .otherwise(c(f"a_{v}"))
            .cast(pl.Float64)
            .alias(f"wx_{v}")
        )
    wx = w.with_columns(*cols, wx_source=src, known_at=c("kickoff")).select(
        "game_id", "season", "known_at", "wx_source", *[f"wx_{v}" for v in VALUES]
    )
    wx = wx.filter(c("wx_source").is_not_null())
    return {"weather": wx, "weather_observed": obs}


def build_weather(seasons: Sequence[int] | None = None, root: Path | None = None) -> None:
    """Only the two weather parts, for `seasons` (default: every season with saved weather),
    without rebuilding the rest of `game`."""
    from pcf.data.tables.store import read_part, write_parts

    spine = read_part("game", "schedule", seasons, root).collect()
    k = _kickoffs(spine)
    parts = weather_parts(spine, om.read_saved("archive", k), om.read_saved("forecast", k))
    chosen = sorted(
        set(parts["weather"]["season"].unique().to_list())
        | set(parts["weather_observed"]["season"].unique().to_list())
    )
    if seasons is not None:
        chosen = [s for s in chosen if s in set(seasons)]
    write_parts(parts, "game", chosen, root)
