"""Made-up: a column that is blank everywhere."""
import polars as pl
DIRECTION = {"nothing": 1}
def columns(data):
    return data["rows"].select("gsis_id", "game_id", nothing=pl.lit(None, pl.Float64))
