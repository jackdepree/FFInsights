"""Runs one try, one week at a time, in a fresh process (score.py starts it; don't run it by hand).

    python worker.py <try file> <data folder> <out.parquet> <last gw>

For every week from 2016 on, the try's `forecast(past, now)` gets `past`: every player-game of
the weeks before, with what happened, and `now`: this week's rows, with only what was known before
kickoff. So a try never holds the outcomes of the rows it forecasts, or anything later.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import importlib.util
import sys
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
KEYS = ["gsis_id", "game_id"]


def load_try(path: Path):
    spec = importlib.util.spec_from_file_location("the_try", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "forecast", None)):
        raise TypeError("the try has no function forecast(past, now)")
    return mod.forecast


def main(try_path: str, data: str, out: str, last_gw: str) -> None:
    d = Path(data)
    # a try must never be told where the data is; this is what a cheating one would look for,
    # and the look-ahead check swaps it for a copy with the later data removed
    import os

    os.environ["FUNNEL_DATA_DIR"] = str(d)
    rows = pl.read_parquet(d / "rows.parquet")
    outcomes = pl.read_parquet(d / "outcomes.parquet")
    past_all = rows.join(outcomes, on=KEYS, how="inner", maintain_order="left")
    forecast = load_try(Path(try_path))
    gw = rows["gw"].to_numpy()
    first = rows.filter(c("season") >= paths.TRAIN_FROM)["gw"].min()
    results = []
    for w in np.unique(gw):
        if w < first or w > int(last_gw):
            continue
        lo, hi = np.searchsorted(gw, w, "left"), np.searchsorted(gw, w, "right")
        # `past` is only the rows before this week that have outcomes
        past = past_all.filter(c("gw") < int(w))
        now = rows.slice(lo, hi - lo)
        keys = now.select(KEYS)
        r = forecast(past, now.clone())
        if not isinstance(r, pl.DataFrame):
            raise TypeError(f"forecast must return a polars DataFrame, got {type(r).__name__}")
        if not set(KEYS) <= set(r.columns):
            raise ValueError("the returned frame needs the columns gsis_id and game_id")
        if r.select(KEYS).is_duplicated().any():
            raise ValueError("the returned frame has two rows for one player-game")
        if r.join(keys, on=KEYS, how="anti").height:
            raise ValueError("the returned frame has rows that aren't in `now`")
        cols = [x for x in r.columns if x not in KEYS]
        if not cols:
            raise ValueError("the returned frame has no forecast columns")
        r = r.select(*KEYS, *[c(x).cast(pl.Float64).fill_nan(None) for x in cols])
        results.append(keys.join(r, on=KEYS, how="left", maintain_order="left").with_columns(gw=pl.lit(int(w))))
    pl.concat(results, how="diagonal_relaxed").write_parquet(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
