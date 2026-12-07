"""What every adapter needs: the due games by moment, what the schedule listed at the pull, and the
standard output."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import datetime

import polars as pl

from pcf.config import get_config
from pcf.core.contract import OUTPUT_SCHEMA, UTC_TIME, check_output
from pcf.data.gateway import Gateway
from pcf.data.timeline.moments import game_moments
from pcf.validation import live

c = pl.col
RUN = "saturday"  # every adapter's moment: Thursday noon for Thursday and Friday games


def due_by_moment(gateway: Gateway, now: datetime) -> Iterator[tuple[datetime, pl.DataFrame]]:
    """The games due at `now`, grouped by their prediction moment."""
    due = live.due_games(gateway, RUN, now)
    for (moment,), games in due.group_by("moment", maintain_order=True):
        yield moment, games


def played_by_moment(
    gateway: Gateway, weeks: list[int], before: datetime
) -> Iterator[tuple[datetime, pl.DataFrame]]:
    """The live season's played games in `weeks`, grouped by their prediction moment (replay)."""
    season = get_config().seasons.live
    games = game_moments(gateway.calendar, RUN).filter(
        (c("season") == season) & c("week").is_in(weeks) & (c("kickoff") <= before)
    )
    for (moment,), part in games.sort("moment", "game_id").group_by("moment", maintain_order=True):
        yield moment, part.select("game_id", "season", "week", "kickoff", "moment")


def listed(gateway: Gateway, game_ids: pl.Series) -> pl.DataFrame:
    """What nflverse's schedule listed for these games at the last pull: per team-game, the
    starting QB (`qb_id`), the spread and the total line.

    The gateway dates these at kickoff, because history only holds the closing values. A live run
    reads them for games that haven't kicked off, from files pulled before it ran, so they are
    what was known then. In a replay they are the closing values and the actual starter
    (decision 0085): a replay is never counted."""
    part = gateway.source.part("team_game", "pregame")
    return part.filter(c("game_id").is_in(game_ids.implode())).select(
        "game_id", "team", "qb_id", "spread", "total_line"
    )


def output(
    model: str,
    rows: pl.DataFrame,
    keys: list[str],
    run_id: str,
    version: str,
    publishes: tuple[str, ...] = (),
    kind: str = "amount",
    seconds: float = 0.0,
) -> live.Output:
    """`rows` (keys, as_of, quantity, mean, q10, q50, q90, train_end, kickoff, published columns)
    in the standard schema, as the ledger takes them."""
    rows = rows.with_columns(
        model=pl.lit(model),
        model_version=pl.lit(version),
        run_id=pl.lit(run_id),
        cadence=pl.lit("in_season"),
    )
    columns = [*keys, *(c(k).cast(v) for k, v in OUTPUT_SCHEMA.items())]
    rows = rows.select(*columns, c("kickoff").cast(UTC_TIME), *publishes).sort(*keys)
    check_output(rows.drop("kickoff", *publishes), keys, kind)
    return live.Output(model, rows, keys, kind, publishes, seconds={"total": seconds})


def stacked(parts: list[live.Output]) -> list[live.Output]:
    """One output per model, from several moments' outputs."""
    by: dict[str, list[live.Output]] = {}
    for part in parts:
        by.setdefault(part.model, []).append(part)
    out = []
    for group in by.values():
        first = group[0]
        first.rows = pl.concat([g.rows for g in group], how="vertical_relaxed")
        first.seconds = {"total": sum((g.seconds or {}).get("total", 0.0) for g in group)}
        out.append(first)
    return out


def needed(needs: dict[str, list[live.Output]], job: str) -> pl.DataFrame:
    """The rows of a job this one waits for. Missing means it failed, and so does this."""
    outputs = needs.get(job) or []
    if not outputs:
        raise RuntimeError(f"needs {job}'s forecasts, which this run doesn't have")
    return outputs[0].rows


Builder = Callable[[datetime, pl.DataFrame], list[live.Output]]


def run_forecast(build, gateway: Gateway, now: datetime, run_id: str, needs) -> list:
    """An adapter's live forecast: `build(gateway, moment, due, needs, run_id)` per moment."""
    parts = []
    for moment, due in due_by_moment(gateway, now):
        parts.extend(build(gateway, moment, due, needs, run_id))
    return stacked(parts)


def run_replay(
    build, gateway: Gateway, weeks: list[int], started: datetime, run_id: str, needs
) -> list:
    parts = []
    for moment, due in played_by_moment(gateway, weeks, started):
        parts.extend(build(gateway, moment, due, needs, run_id))
    return stacked(parts)
