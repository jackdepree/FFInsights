"""PPR points from volume (R3-3, I1090): receptions, yards and touchdowns at the position's mean
per target and per carry, the same for both forecasts. No fumbles or two-point plays."""

from __future__ import annotations

import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
STATS = ("receptions", "receiving_yards", "receiving_tds", "rushing_yards", "rushing_tds")


def scored(seasons) -> pl.DataFrame:
    """gsis_id, game_id, `rec_points` and `rush_points` scored."""
    parts = []
    for s in seasons:
        view = Gateway(TableSource(seasons=[s])).view(
            END_OF_TIME, "in_season", {"player_game": ("stats",)}
        )
        parts.append(view.table("player_game", seasons=[s]).select(*B.KEYS, *STATS))
    x = pl.concat(parts).unique(B.KEYS, keep="first", maintain_order=True)
    x = x.with_columns(c(*STATS).fill_null(0))
    return x.select(
        *B.KEYS,
        rec_points=c("receptions") + 0.1 * c("receiving_yards") + 6 * c("receiving_tds"),
        rush_points=0.1 * c("rushing_yards") + 6 * c("rushing_tds"),
    )


def rates(y: pl.DataFrame, pts: pl.DataFrame, seasons) -> pl.DataFrame:
    """Per season in `seasons` and position: points per target and per carry over the games
    played from 2016 to the season before. `y`: build.py's rows' outcomes."""
    j = y.filter(c("played")).join(pts, on=B.KEYS, how="left")
    j = j.with_columns(c("rec_points", "rush_points").fill_null(0.0))
    out = []
    for s in seasons:
        past = j.filter(c("season").is_between(2016, s - 1)).group_by("pos")
        out.append(
            past.agg(
                per_target=c("rec_points").sum() / c("targets").sum().clip(1),
                per_carry=c("rush_points").sum() / c("carries").sum().clip(1),
            ).with_columns(season=pl.lit(s, pl.Int64))
        )
    return pl.concat(out)


def forecast(preds: pl.DataFrame, y: pl.DataFrame, rate: pl.DataFrame, name: str) -> pl.DataFrame:
    """`preds` (given he plays) as points, column `name`."""
    r = preds.join(y.select(*B.KEYS, c("season").cast(pl.Int64), "pos"), on=B.KEYS)
    r = r.join(rate, on=["season", "pos"])
    return r.select(
        *B.KEYS,
        (c("targets_pred") * c("per_target") + c("carries_pred") * c("per_carry")).alias(name),
    )
