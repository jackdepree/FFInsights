"""qb-talent live (decision 0086): the build's own pipeline (`inseason.run_all`, `value.values`,
`history`) with its seasons moved to the live one and every read cut at the moment.

- `qb-talent/next_game`: the listed starter's EPA a dropback over the situation in the game due.
- `qb-talent/value`: that starter's value in points a game over a backup.

The pipeline walks QB games, so each listed starter gets a placeholder row for the game due (one
dropback worth nothing). It adds nothing to its own forecast, which reads games strictly before,
and is below the 15 dropbacks any fit scores.
"""

from __future__ import annotations

import time
from datetime import datetime

import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import history as H
from pcf.experts.qb_talent import inseason as I
from pcf.experts.qb_talent import value as V
from pcf.validation import live
from pcf.validation.adapters import common as A

c = pl.col
VERSION = "v2"
NEXT, VALUE = "qb-talent/next_game", "qb-talent/value"
VALUE_COLUMNS = ("gsis_id", "usual", "backup", "pass_value", "run_value", "exp_db", "usual_value")


def prepare(due: pl.DataFrame, starters: pl.DataFrame, moment: datetime) -> None:
    """In the live cache: the games due get their listed starter and lines, and a placeholder QB
    game each."""
    D.build(refresh=True)
    folder = D.cache_dir()
    tg = D.load("team_games")
    now = starters.select("game_id", "team", "qb_id", "spread", "total_line")
    tg = tg.update(now, on=["game_id", "team"], how="left")
    tg.write_parquet(folder / "team_games.parquet")
    (folder / "qb_games.parquet").unlink(missing_ok=True)
    g = D.qb_games()
    rows = tg.join(due.select("game_id"), on="game_id", how="semi").filter(c("qb_id").is_not_null())
    rows = rows.select(
        "season",
        "week",
        "game_id",
        c("qb_id").alias("id"),
        c("team").alias("posteam"),
        c("opponent").alias("defteam"),
        db=pl.lit(1.0),
        known_at=pl.lit(moment),
        kickoff="kickoff",
    )
    rows = rows.with_columns(
        pl.lit(0.0).alias(x) for x in [*D.SUMS, "sq", "run_n", "run_epa"] if x != "db"
    )
    g = pl.concat([g, rows], how="diagonal_relaxed").sort("kickoff", "game_id", "id")
    g.write_parquet(folder / "qb_games.parquet")


def build(
    gateway: Gateway,
    moment: datetime,
    due: pl.DataFrame,
    needs: dict,
    run_id: str,
) -> list[live.Output]:
    start = time.perf_counter()
    season = int(due["season"][0])
    folder = get_config().data_dir / "interim" / "qb_talent_live"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.parquet"):
        old.unlink()
    starters = A.listed(gateway, due["game_id"])
    if starters["qb_id"].drop_nulls().is_empty():
        raise RuntimeError("the schedule lists no starting QB for any game due")
    with D.at_moment(moment, season, folder):
        prepare(due, starters, moment)
        o = I.run_all()
        V.values(o)["team_games"].write_parquet(D.cache_dir() / "values.parquet")
        talent, _, _ = H.talent_and_rating(o, run_id)
        values = H.value_rows(run_id)
    ids = due["game_id"].implode()
    kick = due.select("game_id", "kickoff")
    stamp = dict(as_of=pl.lit(moment))
    named = starters.select("game_id", c("qb_id").alias("gsis_id"))
    nxt = (
        talent.filter(c("quantity") == "next_game_epa_per_dropback", c("game_id").is_in(ids))
        .join(named, on=["game_id", "gsis_id"], how="semi")
        .join(kick, on="game_id", how="left")
        .with_columns(**stamp)
    )
    val = (
        values.filter(c("quantity") == "value_points_game", c("game_id").is_in(ids))
        .join(kick, on="game_id", how="left")
        .with_columns(**stamp)
    )
    took = time.perf_counter() - start
    return [
        A.output(NEXT, nxt, ["game_id", "gsis_id"], run_id, VERSION, ("posteam",), seconds=took),
        A.output(VALUE, val, ["game_id", "team"], run_id, VERSION, VALUE_COLUMNS),
    ]


def forecast(gateway: Gateway, now: datetime, run_id: str, needs: dict) -> list[live.Output]:
    return A.run_forecast(build, gateway, now, run_id, needs)


def replay(
    gateway: Gateway, weeks: list[int], started: datetime, run_id: str, needs: dict
) -> list[live.Output]:
    return A.run_replay(build, gateway, weeks, started, run_id, needs)
