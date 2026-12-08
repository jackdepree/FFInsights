"""dline-play live (decision 0089): the build's own data, frame, features and fits
(`history.IN_SEASON`), with every read cut at the moment and cached apart from the build's.

Seven quantities per game and offense due. `matchup_pressure_next_game` reads line-play's
`pressure_next_game`: its saved history for the training seasons, which stops at 2024, and this
run's forecasts for the games due (`needs`). So that one is fit on 2016-2024; the others on 2025
and earlier.
"""

from __future__ import annotations

import time
from datetime import datetime

import polars as pl

from pcf.data.gateway import Gateway, stored_outputs
from pcf.experts.dline_play import ceo as CE
from pcf.experts.dline_play import common as K
from pcf.experts.dline_play import data as D
from pcf.experts.dline_play import history as H
from pcf.experts.dline_play import ladder as L
from pcf.experts.dline_play import report as R
from pcf.validation import live
from pcf.validation.adapters import common as A
from pcf.validation.adapters import lines as N

c = pl.col
ID, VERSION = "dline-play", "v2"
LINE_JOB = "line-play/pressure_next_game"
PUBLISHES = ("defteam", "d_sh", "d_st", "o_sh", "o_st")
# weight column -> the previous-8 sum and count it takes for a game due. The matchup's count is
# the offense's; the front's rest of season is what the defense faces.
SIZES = {
    "pn": c("o_sh_n8") / c("o_sh_games"),
    "n": c("o_sh_n8") / c("o_sh_games"),
    "r": c("o_st_n8") / c("o_st_games"),
    "rr": c("d_st_n8") / c("d_st_games") * c("left"),
}


def line_rows(live_rows: pl.DataFrame) -> pl.DataFrame:
    """line-play's saved history, plus this run's forecasts for the games due."""
    now = live_rows.select("game_id", "team", "quantity", "mean")
    saved = stored_outputs("line-play/in_season", 2).select(now.columns)
    return pl.concat([saved.join(now, on=["game_id", "team", "quantity"], how="anti"), now])


def forecasts(g0: pl.DataFrame, due: pl.DataFrame, left: pl.DataFrame) -> pl.DataFrame:
    """Every shipped quantity for the games due, as `history.in_season` fits them."""
    ids = due["game_id"]
    g0 = g0.join(left.rename({"team": "dft"}), on=["game_id", "dft"], how="left")
    out = []
    for quantity, (y, w, cols, first) in H.IN_SEASON.items():
        base = [x for x in cols if not x.startswith("fade:")]
        fade = [x.removeprefix("fade:") for x in cols if x.startswith("fade:")]
        g = N.ahead(g0, ids, w, SIZES[w], y).filter(
            c("season") >= first,
            c(w) > 0,
            c(y).is_not_null() if fade else pl.lit(True),
            *[c(x).is_not_null() for x in base],
        )
        mean = CE._fade(g, base, fade[0], y, w)[0] if fade else K.walk(g, cols, y, w)
        sd = K.range_sd(
            g[y].to_numpy(),
            mean,
            g[w].cast(pl.Float64).to_numpy(),
            g[w].cast(pl.Float64).to_numpy(),
            g["season"].to_numpy(),
        )
        g = g.with_columns(defteam=c("dft"))
        t = N.ranged(g, quantity, mean, sd, PUBLISHES)
        out.append(t.join(due.select("game_id"), on="game_id", how="semi"))
    return pl.concat(out)


def build(
    gateway: Gateway, moment: datetime, due: pl.DataFrame, needs: dict, run_id: str
) -> list[live.Output]:
    start = time.perf_counter()
    season = int(due["season"][0])
    teams = N.due_teams(gateway, due)
    line = A.needed(needs, LINE_JOB).filter(c("as_of") == moment)
    with D.at_moment(moment, season, N.folder("dline_play_live"), due=teams):
        L.features(refresh=True, line=line_rows(line))
        g = CE.columns(R.g_all())
        train_end = D.load("dropbacks").filter(c("season") < season)["known_at"].max()
        rows = forecasts(g, due, N.games_left(gateway, season))
    if rows.is_empty():
        return []
    rows = N.stamped(rows, moment, due, train_end)
    took = time.perf_counter() - start
    return [
        A.output(
            f"{ID}/{quantity}",
            part,
            ["game_id", "team"],
            run_id,
            VERSION,
            PUBLISHES,
            seconds=took / len(H.IN_SEASON),
        )
        for (quantity,), part in rows.group_by("quantity", maintain_order=True)
    ]


def forecast(gateway: Gateway, now: datetime, run_id: str, needs: dict) -> list[live.Output]:
    return A.run_forecast(build, gateway, now, run_id, needs)


def replay(
    gateway: Gateway, weeks: list[int], started: datetime, run_id: str, needs: dict
) -> list[live.Output]:
    return A.run_replay(build, gateway, weeks, started, run_id, needs)
