"""Made-up look-ahead: this game's own targets."""
import polars as pl
DIRECTION = {"targets_today": 1}
def columns(data):
    stats = data["stats"].select("gsis_id", "game_id", targets_today=pl.col("targets"))
    return data["rows"].select("gsis_id", "game_id").join(stats, on=["gsis_id", "game_id"], how="left").with_columns(pl.col("targets_today").fill_null(0))
