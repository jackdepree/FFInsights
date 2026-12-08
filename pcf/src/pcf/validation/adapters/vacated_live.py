"""vacated-live (decision 0090): the build's own walk, ladder and ranges, with the live season
walked at the run's moment.

Per player-game due: snap, target and carry share if he plays, with the change an expected absence
makes. availability's chance each top player plays comes from this run (`needs`). Its saved history
stops at 2024, so the pair part's penalty and the ranges come from the walk of 2014-2024, and the
transfer rates from every completed season, 2025 included.
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta

import polars as pl

from pcf.data.gateway import Gateway
from pcf.experts.vacated_opportunity import common as K
from pcf.experts.vacated_opportunity import data as D
from pcf.experts.vacated_opportunity import ladder as Lad
from pcf.experts.vacated_opportunity import live as V
from pcf.experts.vacated_opportunity import report as Rep
from pcf.validation import live
from pcf.validation.adapters import common as A
from pcf.validation.adapters import lines as N

c = pl.col
ID, VERSION = "vacated-live", "v1"
NEEDS_JOB = "availability/next_logit"
KEYS = ["gsis_id", "game_id"]
PUBLISHES = ("team", "group", "no_change", "change", "expected_absent")
# the walk of the finished seasons, made once per process: (measure, seasons) -> rows
_past: dict[tuple[str, tuple[int, ...]], pl.DataFrame] = {}


def chances_now(rows: pl.DataFrame) -> pl.DataFrame:
    """availability's forecasts in this run, as `data.chances` reads its history."""
    h = rows.filter(c("quantity") == "p_health_absent")
    return h.select("gsis_id", "game_id", "as_of", p_play=1 - c("mean"))


def typical_swing(past: pl.DataFrame, season: int) -> pl.Expr:
    """Each group's median swing: the finished seasons' own, and for the live season the last
    finished season's. The build takes the whole season's, later weeks included, which a live run
    can't; early in a season the weeks so far would make it near zero."""
    last = past.filter(c("season") == past["season"].max())
    by = dict(last.group_by("group").agg(c("sd").median()).iter_rows())
    return (
        pl.when(c("season") == season)
        .then(c("group").replace_strict(by, default=None, return_dtype=pl.Float64))
        .otherwise(c("sd").median().over("group", "season"))
    )


def measure_rows(inp: V.Inputs, measure: str, season: int) -> pl.DataFrame:
    """One measure's saved columns for the live season, as the build's history makes them."""
    past = (measure, tuple(range(2014, min(season, K.LAST + 1))))
    if past not in _past:
        _past[past] = V.walk(inp, measure, past[1])
    now = V.walk(inp, measure, [season])
    f = Lad.forecasts(pl.concat([_past[past], now], how="diagonal_relaxed"))
    typical = typical_swing(_past[past], season)
    f = Lad.add_ranges(f, "f_pair", [season], by_swing=True, prefix="s", typical=typical)
    return Rep.history_rows(f, measure)


def build(
    gateway: Gateway, moment: datetime, due: pl.DataFrame, needs: dict, run_id: str
) -> list[live.Output]:
    start = time.perf_counter()
    season = int(due["season"][0])
    ids = due["game_id"].implode()
    avail = chances_now(A.needed(needs, NEEDS_JOB).filter(c("as_of") == moment))
    with D.at_moment(moment, season, N.folder("vacated_live")):
        keep = (c("kickoff") < moment) | c("game_id").is_in(ids)
        inp = V.Inputs(last=season, chances_now=avail, games=keep)
        parts = [measure_rows(inp, m, season) for m in K.MEASURES]
        last_game = inp.tg.filter(c("kickoff") < moment)["kickoff"].max()
    rows = pl.concat(parts).filter(c("game_id").is_in(ids), c("mean").is_not_null())
    if rows.is_empty():  # week 1 (no earlier game), playoff games, or no roster for the week yet
        return []
    rows = rows.join(due.select("game_id", "kickoff"), on="game_id", how="left").with_columns(
        as_of=pl.lit(moment), train_end=pl.lit(last_game + timedelta(hours=4))
    )
    took = time.perf_counter() - start
    return [
        A.output(f"{ID}/{quantity}", part, KEYS, run_id, VERSION, PUBLISHES, seconds=took / 3)
        for (quantity,), part in rows.group_by("quantity", maintain_order=True)
    ]


def forecast(gateway: Gateway, now: datetime, run_id: str, needs: dict) -> list[live.Output]:
    return A.run_forecast(build, gateway, now, run_id, needs)


def replay(
    gateway: Gateway, weeks: list[int], started: datetime, run_id: str, needs: dict
) -> list[live.Output]:
    return A.run_replay(build, gateway, weeks, started, run_id, needs)
