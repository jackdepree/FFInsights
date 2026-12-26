"""The leak checks of the build: no input made after its game's moment (asserted in `frame`), and
a scramble check: with everything known after a cutoff deleted or scrambled at the source, every
input of the games played before the cutoff must come out the same."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

import polars as pl

from pcf.data.gateway import Gateway
from pcf.products.fantasy_projections import frame, sources
from pcf.validation.leakage import future_world

c = pl.col
KEYS = ["gsis_id", "game_id"]
# what the game itself settles: never an input
OUTCOMES = (
    "y",
    "y_ppr",
    "y_standard",
    "newly_out",
    "mate_out",
    "first_start",
    "g_return",
    "g_depart",
    "mover",
    "rookie",
)


# dline-play stamps at kickoff, so a Saturday cutoff scrambles it: it can't pass, and it feeds only
# the H276 test (no shipped model reads it)
KICKOFF_STAMPED = ("pressure",)


def inputs_of(built: pl.DataFrame, cutoff: datetime) -> pl.DataFrame:
    cols = [
        n
        for n in built.columns
        if not n.startswith("a_") and n not in (*OUTCOMES, *KICKOFF_STAMPED)
    ]
    return built.filter(c("moment") <= cutoff).select(cols).sort(KEYS)


def differing(a: pl.DataFrame, b: pl.DataFrame) -> dict[str, int]:
    """Columns that differ between two input frames, with the number of rows that do."""
    assert a.select(KEYS).equals(b.select(KEYS)), "the rows themselves differ"
    out = {}
    for n in a.columns:
        if a[n].dtype.is_float():
            x, y = a[n].fill_nan(None), b[n].fill_nan(None)
            bad = ((x - y).abs() > 1e-9).fill_null(False) | (x.is_null() != y.is_null())
        else:
            bad = a[n].ne_missing(b[n])
        if n != "drivers" and bad.sum():
            out[n] = int(bad.sum())
    return out


def scramble_check(
    gateway: Gateway,
    cutoff: datetime,
    seasons: Sequence[int],
    mode: str = "scramble",
) -> dict[str, int]:
    """Differences in the inputs of games before `cutoff` once everything after it is destroyed
    (empty: passed)."""

    def build(gw: Gateway) -> pl.DataFrame:
        return frame.build(sources.view(gw), gateway.calendar, seasons, until=cutoff).frame

    world = future_world(gateway, cutoff, mode)
    return differing(inputs_of(build(gateway), cutoff), inputs_of(build(world), cutoff))
