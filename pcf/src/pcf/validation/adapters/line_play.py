"""line-play live (decision 0089): the build's own data, frame, features and shipped fits
(`ceo.shipped`), with every read cut at the moment and cached apart from the build's.

Five quantities per team-game due: the line's own pass protection (next game, rest of season), the
team's pressure with the starter's part (`pressure_next_game`), and run blocking (next game, rest
of season). The fits are by season, so 2026's forecasts are fit on 2025 and earlier. Last season's
participation is the prior (rule m); this season's isn't out and isn't read.
"""

from __future__ import annotations

import time
from datetime import datetime

import polars as pl

from pcf.data.gateway import Gateway
from pcf.experts.line_play import ceo as CE
from pcf.experts.line_play import common as K
from pcf.experts.line_play import data as D
from pcf.experts.line_play import ladder as L
from pcf.validation import live
from pcf.validation.adapters import common as A
from pcf.validation.adapters import lines as N

c = pl.col
ID, VERSION = "line-play", "v2"
PUBLISHES = ("qb_pm", "five_pm", "m_sh", "m_yb")
# weight column -> (the team's sum over its previous 8 games, how many games), and whether the
# quantity covers the games left
SIZES = {
    "pn": ("n_p8", "sh_games", False),
    "rpn": ("n_p8", "sh_games", True),
    "car": ("car_p8", "yb_games", False),
    "rcar": ("car_p8", "yb_games", True),
}


def forecasts(g: pl.DataFrame, due: pl.DataFrame, left: pl.DataFrame) -> pl.DataFrame:
    """The shipped quantities for the team-games due, from `ceo.columns` rows from 2016."""
    ids = due["game_id"]
    g = g.join(left, on=["game_id", "team"], how="left")
    sizes = {w: c(s) / c(n) * (c("left") if rest else 1) for w, (s, n, rest) in SIZES.items()}
    targets = {"poe_q": "pn", "poe_rest_q": "rpn", "yb_oe": "car", "yb_rest": "rcar"}
    for target, weight in targets.items():
        g = N.ahead(g, ids, weight, sizes[weight], target)
    # `poe` is weighted by `pn` too, which `poe_q` has set
    g = g.with_columns(
        poe=pl.when(c("game_id").is_in(ids.implode())).then(float("nan")).otherwise(c("poe"))
    )
    out = []
    for quantity, (rows, mean, target, weight) in CE.shipped(g).items():
        sd = K.range_sd(
            rows[target].to_numpy(),
            mean,
            rows[weight].cast(pl.Float64).to_numpy(),
            rows[weight].cast(pl.Float64).to_numpy(),
            rows["season"].to_numpy(),
        )
        t = N.ranged(rows, quantity, mean, sd, PUBLISHES)
        out.append(t.join(due.select("game_id"), on="game_id", how="semi"))
    return pl.concat(out).with_columns(c("five_pm").fill_null(0.0))


def run_pipeline() -> pl.DataFrame:
    """The build's steps, inside `data.at_moment`; returns `ceo.columns` from 2016."""
    L.features(refresh=True)
    return CE.columns().filter(c("season") >= 2016)


def build(
    gateway: Gateway, moment: datetime, due: pl.DataFrame, needs: dict, run_id: str
) -> list[live.Output]:
    start = time.perf_counter()
    season = int(due["season"][0])
    teams = N.due_teams(gateway, due)
    with D.at_moment(moment, season, N.folder("line_play_live"), due=teams):
        g = run_pipeline()
        train_end = D.load("dropbacks").filter(c("season") < season)["known_at"].max()
        rows = forecasts(g, due, N.games_left(gateway, season))
    if rows.is_empty():  # playoff games: the pipeline is regular season only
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
            seconds=took / 5,
        )
        for (quantity,), part in rows.group_by("quantity", maintain_order=True)
    ]


def forecast(gateway: Gateway, now: datetime, run_id: str, needs: dict) -> list[live.Output]:
    return A.run_forecast(build, gateway, now, run_id, needs)


def replay(
    gateway: Gateway, weeks: list[int], started: datetime, run_id: str, needs: dict
) -> list[live.Output]:
    return A.run_replay(build, gateway, weeks, started, run_id, needs)
