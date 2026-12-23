"""Runs one try, one week at a time, in a fresh process (score.py starts it; don't run it by hand).

    python worker.py <try file> <data folder> <out.parquet> <last gw>

For every week with lines, the try's `forecast(past, now)` gets `past`: every QB/RB/WR/TE player-game
of the weeks before (2016 on), with what happened, and `now`: this week's lines, with only what was
known before kickoff. A try never holds the results of the week it forecasts, or anything later.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import importlib.util
import sys
from pathlib import Path

import polars as pl

c = pl.col
KEYS = ["gsis_id", "game_id", "stat"]


def load_try(path: Path):
    spec = importlib.util.spec_from_file_location("the_try", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "forecast", None)):
        raise TypeError("the try has no function forecast(past, now)")
    return mod.forecast


def main(try_path: str, data: str, out: str, last_gw: str) -> None:
    d = Path(data)
    import os

    os.environ["LOOP_DATA_DIR"] = str(d)  # what a cheating try would look for; the look-ahead check swaps it for a copy with later data removed
    lines = pl.read_parquet(d / "lines.parquet")
    history = pl.read_parquet(d / "history.parquet")
    forecast = load_try(Path(try_path))
    results = []
    for w in sorted(lines["gw"].unique().to_list()):
        if w > int(last_gw):
            continue
        past = history.filter(c("gw") < w)
        now = lines.filter(c("gw") == w)
        keys = now.select(KEYS)
        r = forecast(past, now.clone())
        if not isinstance(r, pl.DataFrame):
            raise TypeError(f"forecast must return a polars DataFrame, got {type(r).__name__}")
        if not set(KEYS) <= set(r.columns):
            raise ValueError("the returned frame needs the columns gsis_id, game_id and stat")
        if r.select(KEYS).is_duplicated().any():
            raise ValueError("the returned frame has two rows for one line")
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
