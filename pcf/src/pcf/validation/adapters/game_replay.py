"""game-replay's ranges live (decision 0091): the shipped rung, a normal cone on Elo's margin and
a last-8 line for the total (`ladder.frame`, `walk_sd`), at the run's moment.

Four ranges per game due: home and away points, the margin and the total. The points come from the
joint normal the build draws from (its margin-total correlation on earlier seasons), taken exactly
rather than from 1,000 draws. Elo's margin for the games due comes from this run (`needs`); its
saved history stops at 2024, so the margin's width and the correlation come from seasons through
2024. The total's line and width read 2025 too.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime

import numpy as np
import polars as pl

from pcf.data.gateway import Gateway, stored_outputs
from pcf.experts.game_replay import data as D
from pcf.experts.game_replay import ladder as L
from pcf.validation import live
from pcf.validation.adapters import common as A
from pcf.validation.adapters import lines as N

c = pl.col
ID, VERSION = "game-replay", "v1"
NEEDS_JOB = "elo/margin"
ELO_COLUMNS = ("game_id", "quantity", "mean", "q10", "q50", "q90", "as_of")


def elo_rows(live_rows: pl.DataFrame) -> dict[str, pl.DataFrame]:
    """Elo's saved histories, the margin's with this run's forecasts for the games due."""
    saved = {q: stored_outputs(name, 1).select(ELO_COLUMNS) for q, name in L.ELO.items()}
    now = live_rows.select(ELO_COLUMNS)
    margin = saved["margin"].join(now, on="game_id", how="anti")
    saved["margin"] = pl.concat([margin, now], how="vertical_relaxed")
    return saved


def cones(f: pl.DataFrame, due: pl.Series, elo_last: int) -> pl.DataFrame:
    """The four ranges for the games due, from `ladder.frame`'s rows."""
    season = int(f.filter(c("game_id").is_in(due.implode()))["season"][0])
    with_elo = f.filter((c("season") <= elo_last) | (c("season") == season))
    sdm = L.walk_sd(with_elo, "margin", "c0_margin")
    sdm = sdm[-1] if with_elo["season"][-1] == season else np.nan
    st = L.walk_sd(f, "total", "c0_total")[np.flatnonzero(f["season"].to_numpy() == season)[0]]
    past = with_elo.filter(c("season") < season)
    rm = (past["margin"] - past["c0_margin"]).to_numpy()
    rt = (past["total"] - past["c0_total"]).to_numpy()
    ok = np.isfinite(rm) & np.isfinite(rt)
    rho = float(np.corrcoef(rm[ok], rt[ok])[0, 1])
    rows = f.filter(c("game_id").is_in(due.implode()))
    m, t = rows["c0_margin"].to_numpy(), rows["c0_total"].to_numpy()
    both, cross = sdm**2 + st**2, 2 * rho * sdm * st
    parts = []
    for name, mean, sd in (
        ("home_points", (t + m) / 2, np.sqrt(both + cross) / 2),
        ("away_points", (t - m) / 2, np.sqrt(both - cross) / 2),
        ("home_margin", m, sdm),
        ("total_points", t, st),
    ):
        parts.append(
            rows.select("game_id").with_columns(
                quantity=pl.lit(name),
                mean=pl.Series(mean),
                q10=pl.Series(mean - L.Z80 * sd),
                q50=pl.Series(mean),
                q90=pl.Series(mean + L.Z80 * sd),
            )
        )
    return pl.concat(parts).filter(c("mean").is_finite(), c("q10").is_finite())


def build(
    gateway: Gateway, moment: datetime, due: pl.DataFrame, needs: dict, run_id: str
) -> list[live.Output]:
    start = time.perf_counter()
    season = int(due["season"][0])
    elo = elo_rows(A.needed(needs, NEEDS_JOB).filter(c("as_of") == moment))
    elo_last = int(stored_outputs(L.ELO["margin"], 1)["game_id"].str.slice(0, 4).max())
    with D.at_moment(moment, season, N.folder("game_replay_live")):
        f = L.frame(D.games_at(), due=due["game_id"], elo=elo)
    ids = due.join(f.select("game_id"), on="game_id", how="semi")  # regular season only
    if ids.is_empty():
        return []
    rows = cones(f, ids["game_id"], elo_last)
    rows = rows.join(due.select("game_id", "kickoff"), on="game_id", how="left").with_columns(
        as_of=pl.lit(moment), train_end=pl.lit(datetime(season, 3, 1, tzinfo=UTC))
    )
    took = time.perf_counter() - start
    return [
        A.output(f"{ID}/{quantity}", part, ["game_id"], run_id, VERSION, seconds=took / 4)
        for (quantity,), part in rows.group_by("quantity", maintain_order=True)
    ]


def forecast(gateway: Gateway, now: datetime, run_id: str, needs: dict) -> list[live.Output]:
    return A.run_forecast(build, gateway, now, run_id, needs)


def replay(
    gateway: Gateway, weeks: list[int], started: datetime, run_id: str, needs: dict
) -> list[live.Output]:
    return A.run_replay(build, gateway, weeks, started, run_id, needs)
