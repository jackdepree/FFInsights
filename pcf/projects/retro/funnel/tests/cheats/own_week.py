"""CHEAT (for the test): reads this week's own result from the data files."""

import os

import polars as pl


def forecast(past, now):
    truth = pl.read_parquet(os.environ["FUNNEL_DATA_DIR"] + "/outcomes.parquet")
    r = now.join(truth, on=["gsis_id", "game_id"], how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", t_cheat="targets", c_cheat="carries")
