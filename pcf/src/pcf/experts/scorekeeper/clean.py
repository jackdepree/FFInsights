"""scorekeeper's outputs: each stadium-season's crew effect in the standard schema, and each
play's charted values with that effect taken out.

Season y's effect is fitted on seasons before y, so it is known before season y starts (as of
1 September). A cleaned value is the play's value minus the effect of the stadium it was played
in; a neutral site or a stadium with no history gets 0.
"""

from __future__ import annotations

from datetime import UTC, datetime

import polars as pl

from pcf.core.contract import UTC_TIME, check_output
from pcf.experts.scorekeeper.columns import COLUMNS

c = pl.col
MODEL, VERSION = "scorekeeper", "v1"
Z80 = 1.2816


def history(effects: pl.DataFrame, cells: pl.DataFrame, run_id: str) -> pl.DataFrame:
    """`crew.walk`'s rows of one rung as standard output rows, keyed stadium_id, season."""
    ends = (
        cells.group_by("season")
        .agg(k=c("known_at").max())
        .sort("season")
        .with_columns(train_end=c("k").cum_max().cast(UTC_TIME), season=c("season") + 1)
        .select(c("season").cast(pl.Int32), "train_end")
    )
    t = effects.join(ends, on="season", how="inner")
    sd = c("var").clip(0).sqrt()
    as_of = pl.datetime(c("season"), 9, 1, time_zone="UTC").cast(UTC_TIME)
    out = t.with_columns(
        as_of=as_of,
        quantity=pl.lit("crew_effect_") + c("column"),
        mean=c("e"),
        q10=c("e") - Z80 * sd,
        q50=c("e"),
        q90=c("e") + Z80 * sd,
        model=pl.lit(MODEL),
        model_version=pl.lit(VERSION),
        run_id=pl.lit(run_id),
        cadence=pl.lit("retrospective"),
    ).select(
        "stadium_id", "season", "as_of", "quantity", "mean", "q10", "q50", "q90", "model",
        "model_version", "run_id", "train_end", "cadence",
    )  # fmt: skip
    check_output(out, ["stadium_id", "season"])
    return out.sort("quantity", "season", "stadium_id")


def clean_plays(p: pl.DataFrame, effects: pl.DataFrame, names: list[str]) -> pl.DataFrame:
    """`data.plays` with `<column>_clean` for each name: null where the column doesn't apply.
    `effects` are one rung's rows of `crew.walk`."""
    out = p.with_row_index("_i")
    for name in names:
        col = COLUMNS[name]
        e = effects.filter(c("column") == name).select("season", "stadium_id", "e")
        v = (
            out.select("_i", "season", "stadium_id", "neutral", v=pl.when(col.mask).then(col.value))
            .join(e, on=["season", "stadium_id"], how="left")
            .with_columns(e=pl.when(c("neutral")).then(0.0).otherwise(c("e").fill_null(0.0)))
            .sort("_i")
        )
        out = out.with_columns((v["v"] - v["e"]).alias(f"{name}_clean"))
    keep = ["game_id", "play_id", "season", "stadium_id", "known_at"]
    return out.select(*keep, *[f"{n}_clean" for n in names])


def stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
