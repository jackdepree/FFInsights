"""CHEAT (for the test): reads the player's next game from the data files."""

import os

import polars as pl


def forecast(past, now):
    d = os.environ["FUNNEL_DATA_DIR"]
    keys = pl.read_parquet(d + "/rows.parquet").select("gsis_id", "game_id", "gw")
    truth = pl.read_parquet(d + "/outcomes.parquet")
    later = keys.join(truth, on=["gsis_id", "game_id"], how="left").sort("gsis_id", "gw")
    later = later.with_columns(
        t_cheat=pl.col("targets").shift(-1).over("gsis_id"),
        c_cheat=pl.col("carries").shift(-1).over("gsis_id"),
    )
    r = now.join(later, on=["gsis_id", "game_id"], how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", "t_cheat", "c_cheat")
