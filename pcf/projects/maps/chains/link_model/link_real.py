"""Which open links are real (METHOD.md): two-sided p from r/se, Benjamini-Hochberg at 10% over the
open links that are not excluded. Reads links_open.csv only."""
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import false_discovery_control, norm

c = pl.col
HERE = Path(__file__).resolve().parent


def mark(t: pl.DataFrame) -> pl.DataFrame:
    p = 2 * norm.sf(np.abs(t["r"].to_numpy() / t["se"].to_numpy()))
    q = false_discovery_control(p)
    return t.with_columns(p=pl.Series(p), q=pl.Series(q), real=pl.Series(q <= 0.10))


def main() -> None:
    opened = pl.read_csv(HERE / "links_open.csv")
    for excluded, name in [(0, "counted"), (1, "excluded (overlap or same family)")]:
        t = mark(opened.filter(c("excluded") == excluded))
        t.sort(c("r").abs(), descending=True).write_csv(
            HERE / f"real_{'counted' if excluded == 0 else 'excluded'}.csv", float_precision=6)
        real = t.filter(c("real"))
        print(name, "links", t.height, "real", real.height,
              "positive", real.filter(c("r") > 0).height,
              "| |r|>0.1:", real.filter(c("r").abs() > 0.1).height,
              "|r|>0.2:", real.filter(c("r").abs() > 0.2).height,
              "| median |r| of real", round(float(real["r"].abs().median()), 3))
        print(t.group_by("position").agg(links=pl.len(), real=c("real").sum()).sort("position"))
        with pl.Config(tbl_rows=40, fmt_str_lengths=60, tbl_width_chars=200):
            print(real.sort(c("r").abs(), descending=True).head(30 if excluded == 0 else 8)
                  .select("position", "a", "b", "r", "se", "n"))


if __name__ == "__main__":
    main()
