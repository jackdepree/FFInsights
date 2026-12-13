"""Plays, staffs and games for coaching-choices.

Plays and games come through the gateway, viewed on `AT` (after the 2024 season, before 2025's
games), so the sealed season can't be read. Coordinators are the staff table's opening ones: a
team-season with a mid-season change has no coordinator here (decision 0097, call 1)."""

from __future__ import annotations

import pickle
import re
import unicodedata
from datetime import UTC, datetime

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway, TableSource
from pcf.data.tables import leverage as LV

c = pl.col
ID = "coaching-choices"
FIRST, LAST = 1999, 2024
AT = datetime(2025, 3, 1, tzinfo=UTC)
FRANCHISE = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX", "WSH": "WAS"}
SITUATION = [
    "qtr", "game_seconds_remaining", "half_seconds_remaining", "score_differential", "down",
    "ydstogo", "yardline_100", "posteam_timeouts_remaining", "defteam_timeouts_remaining", "wp",
]  # fmt: skip
COLUMNS = sorted(set(SITUATION) | {
    "game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "home_team",
    "away_team", "home_coach", "away_coach", "play_type", "pass", "rush", "qb_kneel", "qb_spike",
    "two_point_attempt", "yards_gained", "field_goal_result", "epa", "home_score", "away_score",
    "vegas_home_wp", "spread_line", "total_line",
})  # fmt: skip
INPUTS = {"play": ("pbp", "leverage", "participation"), "game": ("schedule",)}


def person(name: str | None) -> str | None:
    """A coach's name as one key across play-by-play and the staff table."""
    if name is None:
        return None
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)|\[.*?\]|\b(jr|sr|ii|iii|iv)\b|[^a-z ]", "", s)
    return " ".join(s.split()) or None


def plays(seasons=range(FIRST, LAST + 1)) -> pl.DataFrame:
    """Regular-season plays with a win chance: the situation, the call, who coached, leverage and
    (2016 on, after each season) the pass rushers."""
    view = Gateway(TableSource(seasons=list(seasons))).view(AT, "retrospective", INPUTS)
    parts = []
    for s in seasons:
        p = view.table("play", seasons=[s])
        rushers = "number_of_pass_rushers"
        cols = [x for x in COLUMNS if x in p.columns] + [
            x for x in ("wpa_sd", rushers) if x in p.columns
        ]
        parts.append(p.filter(c("season_type") == "REG").select(cols))
    p = pl.concat(parts, how="diagonal_relaxed")
    return (
        p.with_columns(c("down").fill_null(0))
        .with_columns(c(SITUATION).cast(pl.Float64), c("play_id").cast(pl.Int64))
        .filter(c("wp").is_not_null() & c("wp").is_not_nan())
        .with_columns(
            team=c("posteam").replace(FRANCHISE),
            dteam=c("defteam").replace(FRANCHISE),
            coach_name=pl.when(c("posteam") == c("home_team"))
            .then(c("home_coach"))
            .otherwise(c("away_coach")),
        )
        .sort("season", "game_id", "play_id")
    )


def swing(d: pl.DataFrame) -> pl.DataFrame:
    """`d` with `stakes`: `play.leverage`'s spread of win chance (`wpa_sd`) on every row, punts and
    field goals included (the part itself holds scrimmage snaps only). Each season uses the
    fit the leverage build cached for it, made on earlier seasons."""
    out = []
    for s in sorted(d["season"].unique().to_list()):
        v = d.filter(c("season") == s)
        path = get_config().zone("interim") / "leverage" / f"season={s}" / LV.CACHE_FILE
        sd = np.full(v.height, np.nan)
        if path.exists():
            with path.open("rb") as fh:
                fitted = pickle.load(fh)["fitted"]  # PCF's own interim file
            LV.check_fit(fitted, s)
            sd = np.sqrt(np.clip(fitted["model"].predict(v.select(LV.X).to_numpy()), 1e-8, None))
        out.append(v.with_columns(stakes=pl.Series(sd).fill_nan(None)))
    return pl.concat(out)


def staff() -> pl.DataFrame:
    """Team-season: the opening head coach and coordinators (keys), coordinators null when the
    role changed mid-season."""
    path = get_config().zone("interim") / "coordinators" / "coordinators.parquet"
    t = pl.read_parquet(path).filter(c("season") <= LAST)
    key = lambda x: c(x).map_elements(person, return_dtype=pl.String)  # noqa: E731
    return t.select(
        "team",
        c("season").cast(pl.Int64),
        oc=pl.when(~c("oc_changed")).then(key("oc_open")),
        dc=pl.when(~c("dc_changed")).then(key("dc_open")),
    )


def calls(p: pl.DataFrame, st: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """(pass-or-run snaps on downs 1-3, go-or-kick fourth downs), each with `y`, `hc`, `oc`."""
    base = (
        p.filter(c("two_point_attempt").fill_null(0) == 0)
        .with_columns(hc=c("coach_name").map_elements(person, return_dtype=pl.String))
        .join(st, on=["team", "season"], how="left")
    )
    pr = base.filter(
        c("down").is_between(1, 3)
        & c("play_type").is_in(["pass", "run"])
        & ((c("pass") == 1) | (c("rush") == 1))
        & (c("qb_kneel").fill_null(0) == 0)
        & (c("qb_spike").fill_null(0) == 0)
    ).with_columns(y=(c("pass") == 1).cast(pl.Float64))
    f4 = base.filter(
        (c("down") == 4) & c("play_type").is_in(["pass", "run", "punt", "field_goal"])
    ).with_columns(y=c("play_type").is_in(["pass", "run"]).cast(pl.Float64))
    return pr, f4
