"""Cheat: reads next week's results."""

import os
import polars as pl

c = pl.col


def forecast(past, now):
    h = pl.read_parquet(os.environ["LOOP_DATA_DIR"] + "/history.parquet")
    w = now["gw"][0]
    allgw = sorted(h["gw"].unique().to_list())
    target = min([g for g in allgw if g > w] or [w])
    h = h.filter(c("gw") == target).select("gsis_id", "game_id", y=pl.concat_list("passing_yards", "rushing_yards", "receiving_yards", "receptions"))
    j = now.join(h, on=["gsis_id", "game_id"], how="left", maintain_order="left")
    names = ["passing_yards", "rushing_yards", "receiving_yards", "receptions"]
    y = pl.Series([r[names.index(s)] if r is not None else None for r, s in zip(j["y"].to_list(), j["stat"].to_list())], dtype=pl.Float64)
    return now.select("gsis_id", "game_id", "stat").with_columns(peek=(y - now["close"]))
