"""What line-play's and dline-play's live adapters share (decision 0089): the games due as
team-games with their listed starters, and a size for a game not yet played.

Both pipelines weight a game by its dropbacks or carries, and their ranges widen as that count
falls. The builds read the game's own count; before kickoff there is none, so a game due takes its
team's average over the previous 8 games, times the games left for a rest-of-season quantity.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway
from pcf.validation.adapters import common as A

c = pl.col
Z80 = 1.2815515655446004


def folder(name: str) -> Path:
    """An empty cache for one moment, apart from the build's."""
    path = get_config().data_dir / "interim" / name
    path.mkdir(parents=True, exist_ok=True)
    for old in path.rglob("*"):
        if old.is_file():
            old.unlink()
    return path


def due_teams(gateway: Gateway, due: pl.DataFrame) -> pl.DataFrame:
    """The regular-season team-games due, with the starter the schedule listed (decision 0085)."""
    return A.listed(gateway, due["game_id"]).select("game_id", "team", "qb_id")


def games_left(gateway: Gateway, season: int) -> pl.DataFrame:
    """Per team-game of `season`: the regular-season games left, this one included."""
    s = gateway.source.part("team_game", "schedule")
    if "game_type" not in s.columns:
        s = s.join(
            gateway.source.part("game", "schedule").select("game_id", "game_type"), "game_id"
        )
    s = s.filter(c("game_id").str.slice(0, 4) == str(season), c("game_type") == "REG")
    s = s.sort("team", "kickoff")
    return s.select("game_id", "team", left=pl.int_range(pl.len(), 0, -1).over("team"))


def ahead(g: pl.DataFrame, ids: pl.Series, weight: str, size: pl.Expr, target: str) -> pl.DataFrame:
    """The frame a quantity is fit on, with the games due marked as not yet played: no target (so
    they never train a fit) and `size` as their weight (so they get a range)."""
    due = c("game_id").is_in(ids.implode())
    return g.with_columns(
        pl.when(due).then(size).otherwise(c(weight)).cast(pl.Float64).alias(weight),
        pl.when(due).then(np.nan).otherwise(c(target)).alias(target),
    )


def ranged(
    rows: pl.DataFrame, quantity: str, mean: np.ndarray, sd: np.ndarray, extra: tuple[str, ...]
) -> pl.DataFrame:
    """The normal range both builds save: mean, and q10 and q90 a 1.28 spreads away."""
    out = rows.select("game_id", "team", *extra).with_columns(
        quantity=pl.lit(quantity),
        mean=pl.Series(mean),
        q10=pl.Series(mean - Z80 * sd),
        q50=pl.Series(mean),
        q90=pl.Series(mean + Z80 * sd),
    )
    return out.filter(c("mean").is_finite(), c("q10").is_finite())


def stamped(
    rows: pl.DataFrame, moment: datetime, due: pl.DataFrame, train_end: datetime
) -> pl.DataFrame:
    return rows.join(due.select("game_id", "kickoff"), on="game_id", how="left").with_columns(
        as_of=pl.lit(moment), train_end=pl.lit(train_end)
    )
