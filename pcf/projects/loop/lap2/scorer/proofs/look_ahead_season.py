"""Made-up look-ahead: his yards a game over the whole season, this game and later ones included."""
import polars as pl
DIRECTION = {"season_yards": 1}
def columns(data):
    year = data["stats"].group_by("gsis_id", "season").agg(season_yards=pl.col("receiving_yards").mean())
    return data["rows"].select("gsis_id", "game_id", "season").join(year, on=["gsis_id", "season"], how="left").drop("season").with_columns(pl.col("season_yards").fill_null(0))
