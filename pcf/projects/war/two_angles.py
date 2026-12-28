# ruff: noqa: E501
"""How alike VOE's and WAR's player rankings are, by position (TWO_ANGLES.md). A description."""

import polars as pl

c = pl.col
RUN = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/outputs/war/2793e2786d7645f1a76142f18ca3629c/history.parquet"
w = pl.read_parquet(RUN).filter(
    c("voe_points").is_not_null()
    & c("rate").is_not_null()
    & (c("plays") >= 300)
    & (c("group") != "OL")  # VOE rates no linemen: their column is zeros
    & c("season").is_between(2017, 2024)
)


def pct(x):
    return x.rank().over("season", "group") / pl.len().over("season", "group")


w = w.with_columns(a=pct(c("rate")), b=pct(c("voe_points") / c("plays")))
for g, n, r in w.group_by("group").agg(n=pl.len(), r=pl.corr("a", "b")).sort("r").rows():
    print(f"{g:3} {n:5} player-seasons  {r:+.2f}")
