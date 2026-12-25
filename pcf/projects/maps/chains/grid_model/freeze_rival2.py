"""The second cold rival asked for in REVIEW3.md, frozen before scoring: the position's average
plus, for each question and `count` word, the shrunk weighted average of what's left over.

Reads cells_open.csv, stats.csv and the keys of the already frozen cold forecasts. No sealed file."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

import models as M

c = pl.col
HERE = Path(__file__).resolve().parent
KEYS = ["stat", "family", "position", "era", "question", "never_logged"]
PRIOR = 5.0


def predict(train: pl.DataFrame, targets: pl.DataFrame, sp: dict) -> np.ndarray:
    mean = M.Mean(train)
    w = M.weights(train["se"].to_numpy())
    w = w / w.mean()
    left = train["r"].to_numpy() - mean.predict(train)
    total: dict = {}
    for q, stat, wi, x in zip(train["question"], train["stat"], w, left):
        num, den = total.get((q, sp[stat]["count"]), (0.0, 0.0))
        total[q, sp[stat]["count"]] = (num + wi * x, den + wi)
    add = [total.get((q, sp[s]["count"]), (0.0, 0.0)) for q, s in
           zip(targets["question"], targets["stat"])]
    return mean.predict(targets) + np.array([num / (den + PRIOR) for num, den in add])


def main() -> None:
    opened = pl.read_csv(HERE / "cells_open.csv")
    sp = M.spellings()
    train, tune = (opened.filter(c("part") == p) for p in ("train", "tune"))
    err = M.score(predict(train, tune, sp), tune["r"].to_numpy(), tune["se"].to_numpy())
    print(f"train to tune {err:.5f}")

    keys = (pl.read_parquet(HERE / "forecasts.parquet")
            .filter((c("way") == "cold") & (c("model") == "rival")).select(KEYS))
    out = keys.with_columns(forecast=pl.Series(predict(opened, keys, sp)).round(5))
    out.write_parquet(HERE / "rival2.parquet", compression="zstd")
    print("frozen cells", out.height)


if __name__ == "__main__":
    main()
