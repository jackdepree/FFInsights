"""Open-Meteo: each game's weather (environment's build; the CEO's sign-off, 2026-11-27; decisions
0054 and 0057). No key, and the requests carry only coordinates and dates.

Three kinds, saved raw as one JSON a game under `raw/open_meteo/<kind>/<game_id>.json`:
- **archive:** the observed weather (ERA5 and its blends, "best match"), every outdoor or
  open-roof game 1999 on. It stands in for a forecast before 2022 (decision 0054, call 1).
- **forecast:** the historical forecast API (each run's first hours, stitched), 2022 on: a
  short-lead forecast, known by kickoff.
- **live** (in `pcf-data`, `raw/open_meteo_live/season=YYYY/<game_id>__<fetched>.json`): the
  collector's forecasts at the lead they were issued (`projects/environment/explore/
  collect_forecast.py`). Read here for description only until a season of them exists.

A game's weather is the mean of the hours from kickoff (UTC) to three hours after, read from
the hourly rows stamped from 59 minutes before kickoff to before kickoff + 3 hours (the
exploration's window, kept so its numbers carry over): temperature (°F), precipitation, rain
and snow (inches an hour), wind and gusts (mph at 10 m), and the stadium's elevation (m).
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.log import get_logger

log = get_logger(__name__)
c = pl.col
STADIUMS = Path(__file__).with_name("stadiums.csv")  # 67 stadiums: lat, lon (decision 0054)
HOURLY = "temperature_2m,precipitation,rain,snowfall,wind_speed_10m,wind_gusts_10m"
HOSTS = {
    "archive": "https://archive-api.open-meteo.com/v1/archive",
    "forecast": "https://historical-forecast-api.open-meteo.com/v1/forecast",
    "live": "https://api.open-meteo.com/v1/forecast",  # today's forecast (the paper bet's)
}
FORECAST_FROM = 2022  # the historical forecast API's first season
OUTDOOR = ("outdoors", "open")  # roofs that let the weather in (a null roof counts as outdoors)
VARIABLES = {
    "temp": "temperature_2m",
    "precip": "precipitation",
    "rain": "rain",
    "snow": "snowfall",
    "wind": "wind_speed_10m",
    "gust": "wind_gusts_10m",
}
BEFORE = np.timedelta64(59, "m")
AFTER = np.timedelta64(180, "m")


def raw_dir(kind: str) -> Path:
    if kind == "live":
        return get_config().zone("raw") / "open_meteo_live"
    if kind not in HOSTS:
        raise ValueError(f"no Open-Meteo kind {kind!r}: {', '.join([*HOSTS, 'live'])}")
    return get_config().zone("raw") / "open_meteo" / kind


def stadiums() -> pl.DataFrame:
    return pl.read_csv(STADIUMS).select("stadium_id", "lat", "lon")


def outdoor(schedule: pl.DataFrame) -> pl.Expr:
    return c("roof").is_null() | c("roof").is_in(list(OUTDOOR))


def window_mean(payload: Mapping, kickoff: datetime) -> dict[str, float | None]:
    """One game's weather from one Open-Meteo response (hourly, UTC): the mean of each variable
    over the kickoff window, None where the window has no value."""
    hourly = payload.get("hourly") or {}
    out: dict[str, float | None] = {k: None for k in VARIABLES}
    out["elevation"] = payload.get("elevation")
    if not hourly.get("time"):
        return out
    t = np.array(hourly["time"], dtype="datetime64[m]")
    k0 = np.datetime64(kickoff.replace(tzinfo=None), "m")
    m = (t >= k0 - BEFORE) & (t < k0 + AFTER)
    for name, var in VARIABLES.items():
        a = np.array([np.nan if x is None else x for x in hourly.get(var, [])], dtype=float)
        if len(a) != len(t):
            continue
        a = a[m]
        out[name] = float(np.nanmean(a)) if np.isfinite(a).any() else None
    return out


def read_saved(
    kind: str, kickoffs: Mapping[str, datetime], folder: Path | None = None
) -> pl.DataFrame:
    """Every saved game of a kind: game_id, the window's means and the elevation. `kickoffs`
    maps game_id to its kickoff (UTC); files for other games are skipped."""
    folder = folder or raw_dir(kind)
    rows = []
    for f in sorted(folder.glob("*.json")):
        k = kickoffs.get(f.stem)
        if k is None:
            continue
        rows.append({"game_id": f.stem, **window_mean(json.loads(f.read_text("utf-8")), k)})
    schema = {"game_id": pl.String, **{k: pl.Float64 for k in [*VARIABLES, "elevation"]}}
    return pl.DataFrame(rows, schema=schema)


def read_live(kickoffs: Mapping[str, datetime], folder: Path | None = None) -> pl.DataFrame:
    """The collector's live forecasts: one row a game and fetch, with the fetch time and the
    lead in hours (description only, until a season of them exists)."""
    folder = folder or raw_dir("live")
    rows = []
    for f in sorted(folder.glob("season=*/*.json")):
        j = json.loads(f.read_text("utf-8"))
        gid = j.get("game_id") or f.stem.split("__")[0]
        k = kickoffs.get(gid)
        fetched = j.get("fetched_utc")
        if k is None or fetched is None:
            continue
        w = window_mean(j.get("response") or j.get("forecast") or {}, k)
        rows.append(
            {"game_id": gid, "fetched_utc": fetched, "lead_hours": j.get("lead_hours"), **w}
        )
    return pl.DataFrame(rows) if rows else pl.DataFrame(schema={"game_id": pl.String})


def _request(kind: str, rows: Sequence[Mapping], tries: int = 6) -> list[dict] | None:
    """One request for every game kicking off on one UTC day (Open-Meteo takes lists of
    coordinates). None after `tries` failures."""
    d0 = rows[0]["kickoff"].date()
    q = {
        "latitude": ",".join(str(r["lat"]) for r in rows),
        "longitude": ",".join(str(r["lon"]) for r in rows),
        "start_date": str(d0),
        "end_date": str(d0 + timedelta(days=1)),
        "hourly": HOURLY,
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
    }
    url = HOSTS[kind] + "?" + urllib.parse.urlencode(q)
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "pcf-research/0.1"})
            with urllib.request.urlopen(req, timeout=90) as r:
                body = json.loads(r.read().decode("utf-8"))
            return body if isinstance(body, list) else [body]
        except Exception as e:  # noqa: BLE001  (the network: retried, then counted)
            wait = 65 if "429" in str(e) else 5 * (attempt + 1)
            log.info("open-meteo %s %s: %s; retry in %ss", kind, d0, e, wait)
            time.sleep(wait)
    return None


def fetch(kind: str, games: pl.DataFrame, workers: int = 3) -> int:
    """Fetch and save every game in `games` (game_id, kickoff, stadium_id) not saved yet, for an
    outdoor or open roof. Resumable. Returns how many games failed. Never fetches the vault or
    later seasons unless asked: the caller picks the games."""
    if kind not in ("archive", "forecast"):
        raise ValueError(f"fetch: {kind!r} isn't a history kind (today's forecast: forecast_now)")
    folder = raw_dir(kind)
    folder.mkdir(parents=True, exist_ok=True)
    have = {f.stem for f in folder.glob("*.json")}
    todo = games.join(stadiums(), on="stadium_id", how="left").filter(~c("game_id").is_in(have))
    missing = todo.filter(c("lat").is_null())["stadium_id"].unique().to_list()
    if missing:
        raise ValueError(f"fetch: stadiums without coordinates: {missing}")
    todo = todo.with_columns(day=c("kickoff").dt.date())
    groups = [g.to_dicts() for _, g in todo.group_by("day", maintain_order=True)]

    def one(rows: list[dict]) -> int:
        body = _request(kind, rows)
        if body is None:
            return len(rows)
        for row, b in zip(rows, body, strict=True):
            (folder / f"{row['game_id']}.json").write_text(json.dumps(b), encoding="utf-8")
        return 0

    with ThreadPoolExecutor(workers) as ex:
        fails = sum(ex.map(one, groups))
    log.info("open-meteo %s: %d games, %d failed", kind, todo.height, fails)
    return fails


def forecast_now(games: pl.DataFrame, now: datetime) -> pl.DataFrame:
    """Today's forecast for each game in `games` (game_id, kickoff, stadium_id; the caller picks
    the outdoor ones), read at `now` and not saved (the collector saves its own raw copies):
    game_id, `fetched_at`, `lead_hours`, and the window's `wx_` means. A game whose request
    failed is left out (the paper bet's runner counts it; decision 0057, call 34)."""
    todo = games.join(stadiums(), on="stadium_id", how="left")
    missing = todo.filter(c("lat").is_null())["stadium_id"].unique().to_list()
    if missing:
        raise ValueError(f"forecast_now: stadiums without coordinates: {missing}")
    rows = []
    todo = todo.with_columns(day=c("kickoff").dt.date())
    for _, g in todo.group_by("day", maintain_order=True):
        r = g.to_dicts()
        body = _request("live", r, tries=3)
        if body is None:
            continue
        for row, b in zip(r, body, strict=True):
            w = window_mean(b, row["kickoff"])
            lead = (row["kickoff"] - now).total_seconds() / 3600
            rows.append(
                {"game_id": row["game_id"], "fetched_at": now, "lead_hours": lead}
                | {f"wx_{k}": v for k, v in w.items()}
            )
    schema = {
        "game_id": pl.String,
        "fetched_at": pl.Datetime("us", "UTC"),
        "lead_hours": pl.Float64,
        **{f"wx_{k}": pl.Float64 for k in [*VARIABLES, "elevation"]},
    }
    return pl.DataFrame(rows, schema=schema)


def seasons_with(kind: str, seasons: Iterable[int]) -> list[int]:
    return [s for s in seasons if kind != "forecast" or s >= FORECAST_FROM]
