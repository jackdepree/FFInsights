"""environment's total live (decision 0087): the shipped rung is the market total plus the average
miss of the total on earlier seasons (`ladder.fit` with no columns), with a constant spread.

The line is the total nflverse's schedule listed at the pull (published as `line_at_pull`); the
ledger scores the forecast against the closing total. In a replay the line is the closing one.
"""

from __future__ import annotations

import time
from datetime import datetime

import polars as pl

from pcf.data.gateway import Gateway
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S
from pcf.validation import live
from pcf.validation.adapters import common as A

c = pl.col
MODEL, VERSION = "environment/total", "total_line_plus_mean"


def build(
    gateway: Gateway, moment: datetime, due: pl.DataFrame, needs: dict, run_id: str
) -> list[live.Output]:
    start = time.perf_counter()
    season = int(due["season"][0])
    v = D.view(moment, range(D.FIRST, season + 1))
    train = S.totals_rows(D.games(v, last=season - 1))
    miss = (train["total"] - train["close_total"]).to_numpy()
    fit = L.fit(train, miss, [])
    lines = A.listed(gateway, due["game_id"]).unique("game_id").select("game_id", "total_line")
    rows = due.join(lines, on="game_id", how="inner").drop_nulls("total_line")
    if rows.is_empty():
        raise RuntimeError("the schedule lists no total line for any game due")
    rows = rows.with_columns(
        mean=pl.Series(L.predict(fit, rows)) + c("total_line"),
        sd=pl.Series(L.spread(fit, rows)),
    )
    rows = L.normal_ranges(rows).with_columns(
        as_of=pl.lit(moment),
        train_end=pl.lit(train["kickoff"].max()),
        quantity=pl.lit("total"),
        line_at_pull=c("total_line"),
    )
    took = time.perf_counter() - start
    return [A.output(MODEL, rows, ["game_id"], run_id, VERSION, ("line_at_pull",), seconds=took)]


def forecast(gateway: Gateway, now: datetime, run_id: str, needs: dict) -> list[live.Output]:
    return A.run_forecast(build, gateway, now, run_id, needs)


def replay(
    gateway: Gateway, weeks: list[int], started: datetime, run_id: str, needs: dict
) -> list[live.Output]:
    return A.run_replay(build, gateway, weeks, started, run_id, needs)
