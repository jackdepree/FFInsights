"""Made-up: one value everywhere."""
import polars as pl
DIRECTION = {"one": 1}
def columns(data):
    return data["rows"].select("gsis_id", "game_id", one=pl.lit(1.0))
