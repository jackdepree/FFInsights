"""Explanation test: his rank at his position within the team's game, with no chance-to-play in it: by usual snap share among all rostered (a), by the shipped forecast for the target itself (b), flags first / second / third-or-lower times the shipped forecast."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g = ["team", "game_id", "pos"]
    r = now.with_columns(
        ra=c("snap_r8").fill_null(0.0).rank("ordinal", descending=True).over(g),
        rbt=c("shipped_targets").fill_null(0.0).rank("ordinal", descending=True).over(g),
        rbc=c("shipped_carries").fill_null(0.0).rank("ordinal", descending=True).over(g),
    )
    st, sc = c("shipped_targets"), c("shipped_carries")
    cols = {}
    for tag, rt, rc in (("a", c("ra"), c("ra")), ("b", c("rbt"), c("rbc"))):
        for k, lo, hi in (("1", 1, 1), ("2", 2, 2), ("3", 3, 99)):
            cols[f"t_{tag}{k}"] = st * ((rt >= lo) & (rt <= hi)).cast(pl.Float64)
            cols[f"c_{tag}{k}"] = sc * ((rc >= lo) & (rc <= hi)).cast(pl.Float64)
    return r.select("gsis_id", "game_id", **cols)
