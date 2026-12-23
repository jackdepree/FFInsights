"""Made-up: the week number, the same for every player that week."""
import polars as pl
DIRECTION = {"week_no": 1}
def columns(data):
    return data["rows"].select("gsis_id", "game_id", week_no=pl.col("week"))
