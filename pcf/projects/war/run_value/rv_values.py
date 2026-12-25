# ruff: noqa: E501
"""Builds the run values and saves them under interim/war_run_value/. Run from pcf/ with
PYTHONPATH=src: python projects/war/run_value/rv_values.py succ|epa|report"""

import sys

import polars as pl
import rv_lib as L

from pcf.core.seal import seal

c = pl.col


def one(y):
    col = "succ_oe" if y == "succ" else "epa"
    plays, on = L.load()
    g = L.grid(plays, on, col)
    g.write_parquet(L.out_dir() / f"grid_{y}.parquet")
    v = L.values(plays, on, g, col).with_columns(y=pl.lit(y))
    v.write_parquet(L.out_dir() / f"values_{y}.parquet")
    print(y, "values", v.height)


def report():
    plays, on = L.load()
    scr = pl.read_parquet(L.data_dir() / "interim" / "voe" / "plays.parquet", columns=["game_id", "play_id", "season", "play_type"])
    print("run plays", plays.height, "| expected success mean", round(plays["x_succ"].mean(), 4), "actual", round(plays["succ"].mean(), 4))
    print(plays.group_by("season").agg(n=pl.len(), succ=c("succ").mean(), oe=c("succ_oe").mean()).sort("season"))
    print("play types", scr.join(plays.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")["play_type"].value_counts())
    print("players on a run play (median)", on.group_by("game_id", "play_id").len()["len"].median())
    for y in ("succ", "epa"):
        v = pl.read_parquet(L.out_dir() / f"values_{y}.parquet")
        print(y, v.group_by("reader", "season").agg(h=c("h").first(), lam=c("lam").first()).sort("reader", "season").filter(c("reader") == "chosen"))
        print(v.filter(c("reader") != "chosen").group_by("reader", "season").agg(lam=c("lam").first()).sort("reader", "season").to_dicts())
        print("sd of value, defenders 200+ run snaps", v.filter((c("side") == "d") & (c("n") >= 200)).group_by("reader", "grp").agg(sd=c("value").std(), k=pl.len()).sort("reader", "grp").to_dicts())


if __name__ == "__main__":
    seal()
    a = sys.argv[1]
    report() if a == "report" else one(a)
