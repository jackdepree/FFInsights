"""Made-up: tries to read a file itself."""
import polars as pl
DIRECTION = {"x": 1}
def columns(data):
    return pl.read_parquet("outcomes.parquet")
