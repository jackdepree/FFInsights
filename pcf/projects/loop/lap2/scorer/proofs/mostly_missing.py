"""Made-up: filled on about a quarter of rows."""
import polars as pl
DIRECTION = {"sparse": 1}
def columns(data):
    rows = data["rows"]
    return rows.select("gsis_id", "game_id", sparse=pl.when(pl.col("week") % 4 == 0).then(pl.col("gsis_id").hash(seed=3) % 100))
