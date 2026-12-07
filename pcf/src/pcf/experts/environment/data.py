"""Environment's frames, read only through the gateway (decision 0057).

- `games(view)`: one row a regular-season game: the conditions (brief, Terms), the total and the
  margin, the closing total and spread, ESPN's opening total (2022 on), and the observed weather
  beside the forecast (for the forecast's miss only, never a feature).
- `team_games(view, g)`: one row a team-game (2000 on): the play mix and yards a play, points,
  the team's and opponent's means of each over their previous 8 games (known before kickoff),
  the team's spread and implied points, and the game's conditions with the team's own rest.

**The conditions** (brief): wind (mph at 10 m), cold (50°F less the temperature, 0 when
warmer), precipitation (inches an hour), dome (dome or closed roof; calm, dry, 70°F), turf,
short rest (5 days or fewer), long rest (13 or more), altitude (over 1,000 m, outdoors) and
prime time (7 PM Eastern or later, or not on a Sunday). The weather is `game.weather`: the
forecast from 2022, the observed weather as its stand-in before (decision 0054, call 1).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway, View

c = pl.col
ID = "environment"
ELO = "elo/margin"
ROLES = "roles-archetypes"
INPUTS: dict[str, tuple[str, ...] | int] = {
    "game": ("schedule", "pregame", "result", "weather", "weather_observed"),
    "team_game": ("schedule", "pregame", "result", "openers", "pace", "tendencies", "stats"),
    ELO: 1,
    ROLES: 1,
}
CADENCE = "in_season"
FIRST = 1999
LAST = 2024  # the 2025 vault stays closed (the CEO: "Keep 2025 vault closed")
WEATHER = ("wind", "cold", "precip")
GAME_X = (
    "wind",
    "cold",
    "precip",
    "dome",
    "turf",
    "short_rest",
    "long_rest",
    "altitude",
    "primetime",
)
TEAM_X = (*GAME_X, "opp_short_rest", "opp_long_rest")
MIX = ("dropbacks", "runs", "proe", "yards_per_play")
TEAM_OUT = ("points", *MIX)
PRIOR_N = 8
LABEL = {
    "total": "the game total",
    "points": "a team's points",
    "dropbacks": "dropbacks",
    "runs": "runs",
    "proe": "pass rate over expected",
    "yards_per_play": "yards a play",
    "margin": "the home margin",
}


def view(at=END_OF_TIME, seasons: Sequence[int] | None = None) -> View:
    """The build's view: every declared input known at `at` (default: everything known)."""
    from pcf.data.gateway import TableSource

    src = TableSource(seasons=list(seasons or range(FIRST, LAST + 1)))
    return Gateway(src).view(at, CADENCE, INPUTS)


def with_conditions(x: pl.DataFrame, prefix: str = "wx_") -> pl.DataFrame:
    """The weather conditions from one set of weather columns (`wx_`: forecast or stand-in;
    `obs_`: observed), with domes calm, dry and 70°F."""
    dome = c("dome")
    return x.with_columns(
        wind=pl.when(dome).then(0.0).otherwise(c(f"{prefix}wind")),
        cold=pl.when(dome).then(0.0).otherwise((50 - c(f"{prefix}temp")).clip(0, None)),
        precip=pl.when(dome).then(0.0).otherwise(c(f"{prefix}precip")),
    )


def conditions(g: pl.DataFrame) -> pl.DataFrame:
    """The conditions (GAME_X) from the schedule's facts (roof, surface, kickoff, weekday, rest)
    and the `wx_` weather columns. Shared by `games` and the live paper bet (decision 0057, call
    33), so a live row is made exactly as a backtest row was."""
    et = c("kickoff").dt.convert_time_zone("America/New_York")
    surface = c("surface").str.strip_chars().fill_null("")
    g = g.with_columns(
        dome=c("roof").is_in(["dome", "closed"]).fill_null(False),
        turf=~surface.is_in(["grass", "dessograss", ""]),
        primetime=(et.dt.hour() >= 19) | (c("weekday") != "Sunday"),
        altitude=(c("wx_elevation") > 1000).fill_null(False),
        home_short=c("home_rest") <= 5,
        away_short=c("away_rest") <= 5,
        home_long=c("home_rest") >= 13,
        away_long=c("away_rest") >= 13,
        month=c("kickoff").dt.month(),
    )
    return with_conditions(g).with_columns(
        altitude=c("altitude") & ~c("dome"),
        short_rest=c("home_short") | c("away_short"),
        long_rest=c("home_long") | c("away_long"),
    )


def games(v: View, last: int = LAST) -> pl.DataFrame:
    """Every regular-season game through `last` (the build: 2024) with its conditions and lines
    (see the module)."""
    g = v.table("game").filter((c("game_type") == "REG") & (c("season") <= last))
    g = g.with_columns(
        total=(c("home_score") + c("away_score")).cast(pl.Float64),
        margin=(c("home_score") - c("away_score")).cast(pl.Float64),
        close_total=c("total_line"),
        close_spread=c("spread_line"),  # the home side's expected margin
    )
    g = conditions(g).with_columns(
        has_weather=c("wx_source").is_not_null(),
        obs_ok=c("obs_wind").is_not_null() | c("dome"),
    )
    tg = v.table("team_game").filter(c("home")).select("game_id", "open_total", "open_spread")
    return g.join(tg, on="game_id", how="left").sort("kickoff", "game_id")


def bad_weather(prefix: str = "") -> pl.Expr:
    """Outdoors with 10+ mph wind, 0.02+ inches an hour, or 40°F or colder (cold 10+)."""
    return ~c("dome") & (
        (c(f"{prefix}wind") >= 10) | (c(f"{prefix}precip") >= 0.02) | (c(f"{prefix}cold") >= 10)
    )


def prior_means(t: pl.DataFrame, cols: Sequence[str], n: int = PRIOR_N) -> pl.DataFrame:
    """Each team's mean of `cols` over its previous `n` games (at least 3), then the opponent's
    (`<col>_prior`, `<col>_opp`). Rows must be one a team-game; only earlier games are read."""
    t = t.sort("team", "kickoff")
    t = t.with_columns(
        [
            c(o).shift(1).rolling_mean(n, min_samples=3).over("team").alias(f"{o}_prior")
            for o in cols
        ]
    )
    opp = t.select(
        "game_id", c("team").alias("opponent"), *[c(f"{o}_prior").alias(f"{o}_opp") for o in cols]
    )
    return t.join(opp, on=["game_id", "opponent"], how="left")


def team_games(v: View, g: pl.DataFrame) -> pl.DataFrame:
    """Every team-game 2000-2024 (pace's part starts there) with the outcomes, priors, lines and
    conditions (see the module)."""
    t = v.table("team_game").filter((c("game_type") == "REG") & (c("season") <= LAST))
    keep = [
        "game_id",
        "dome",
        "turf",
        "altitude",
        "primetime",
        "wind",
        "cold",
        "precip",
        "has_weather",
        "obs_wind",
        "obs_temp",
        "obs_precip",
        "obs_ok",
        "month",
        "close_total",
    ]
    t = t.join(g.select(keep), on="game_id", how="inner").filter(c("season") >= 2000)
    plays = c("attempts") + c("sacks_suffered") + c("carries")
    t = t.with_columns(
        points=c("points_for").cast(pl.Float64),
        yards_per_play=(c("passing_yards") + c("rushing_yards") - c("sack_yards_lost").fill_null(0))
        / plays,
        dropbacks=c("dropbacks").cast(pl.Float64),
        runs=c("runs").cast(pl.Float64),
        short_rest=c("rest") <= 5,
        long_rest=c("rest") >= 13,
        implied=(c("total_line") - c("spread")) / 2,
    )
    t = prior_means(t, TEAM_OUT)
    rest = t.select(
        "game_id", opponent=c("team"), opp_short_rest=c("short_rest"), opp_long_rest=c("long_rest")
    )
    return t.join(rest, on=["game_id", "opponent"], how="left").sort("kickoff", "game_id", "team")


def design(x: pl.DataFrame, cols: Sequence[str]) -> np.ndarray:
    return np.column_stack([x[k].cast(pl.Float64).fill_null(0.0).to_numpy() for k in cols])


def last_season_tendencies(v: View) -> pl.DataFrame:
    """Each team's neutral pass rate over expected over a season, weighted by neutral plays, keyed
    to the next season (`season` + 1): known before that season starts."""
    t = v.table("team_game").filter(c("game_type") == "REG")
    return (
        t.filter(c("neutral_plays") > 0)
        .group_by("team", "season")
        .agg(proe_last=(c("neutral_pass_oe") * c("neutral_plays")).sum() / c("neutral_plays").sum())
        .with_columns(season=c("season") + 1)
    )


def role_mix(v: View) -> pl.DataFrame:
    """Each team's offensive role mix over a season (snap-weighted z0-z5 from roles-archetypes'
    walk-forward history), keyed to the next season; only rows made by the start of that season."""
    r = v.output(ROLES).filter(c("side") == "offense")
    z = [f"z{i}" for i in range(6)]
    mix = r.group_by("team", "season").agg(
        [((c(k) * c("snaps")).sum() / c("snaps").sum()).alias(f"mix_{k}") for k in z],
        as_of=c("as_of").max(),
    )
    return mix.with_columns(season=c("season") + 1)


def elo_margin(v: View) -> pl.DataFrame:
    """Elo's walk-forward forecast of the home margin (2016-2024), made before each game."""
    e = v.output(ELO)
    return e.select("game_id", elo=c("mean"), elo_as_of=c("as_of"))
