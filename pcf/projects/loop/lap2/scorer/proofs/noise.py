"""Made-up: seeded noise for every row."""

import numpy as np
import polars as pl

DIRECTION = {"noise": 1}


def columns(data):
    rows = data["rows"].select("gsis_id", "game_id")
    keys = (rows["gsis_id"] + rows["game_id"]).hash(seed=7)
    return rows.with_columns(noise=pl.Series(np.sin(keys.to_numpy().astype(float) % 1e6)))
