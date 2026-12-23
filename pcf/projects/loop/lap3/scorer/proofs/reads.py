"""Made-up, broken on purpose: reads a file."""

import polars as pl


def credit(data):
    return pl.read_parquet("anything.parquet")
