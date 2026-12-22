# ruff: noqa: E501
"""Ranges for a player's own rate NEXT season (decision 0103; I613, F906), beside the history's
`q10` and `q90`, which say how sure we are of this season's value and are too narrow for next
season (69% coverage where 80% is meant).

For a row of season s and a shipped job: `points` plus the 10th and 90th percentiles of earlier
rows' misses (the player's rate the season after, less `points`), taken within the same job and
third of players by chances. Only rows of seasons before s are used, so every miss was known when
season s ended. It reads: "if he plays enough next season (`values.FLOOR` chances), his own rate
lands inside 8 times in 10". It isn't a forecast of the rate's centre (no age, role or team change).

    python -m pcf.experts.voe.next_range                 # publish: the pinned history plus the two columns,
                                                         # and the retrospective team table (`voe.absence`)
    python -m pcf.experts.voe.next_range --no-log --out f.parquet
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import polars as pl
from polars.testing import assert_frame_equal

from pcf.experts.voe import absence as A
from pcf.experts.voe import data as D
from pcf.experts.voe import values as V

c = pl.col
PINNED = "1ac8bb36ae324e7fb24a2ab84b54a9e6"  # registry: voe history_runs.job_values v1
OFF, DEF = ["qb", "back", "receiver"], ["rush", "run_d"]
JOBS = [*OFF, *DEF]  # the jobs the coverage test covered (F906); cover, unit and line stay null
COLS = ["next_q10", "next_q90"]
# 2017 has one earlier season of misses and 2018 two; see projects/retro/batches/N25.md
FIRST_SEASON = 2017
LEVELS = (0.1, 0.9)


def next_rates(raw: dict, ppu: dict[str, pl.DataFrame]) -> pl.DataFrame:
    """gsis_id, season, job, rate: each player's own rate in season + 1, in the history's `points`
    units (defense: points saved, priced with season's points per event), for players with at least
    `values.FLOOR` chances that season. `raw`: {(False, by_group): values.job_tables(...)}."""
    out = []
    for job in JOBS:
        t = raw[(False, job in DEF)][job].filter(c("n") >= V.FLOOR[job])
        t = t.select("gsis_id", season=(c("season") - 1).cast(pl.Int32), rate=c("x") / c("n"))
        if job in DEF:
            pts = ppu[job].with_columns(c("season").cast(pl.Int32))
            t = t.join(pts, on="season").select("gsis_id", "season", rate=-c("pts") * c("rate"))
        out.append(t.with_columns(job=pl.lit(job)))
    return pl.concat(out)


def add(history: pl.DataFrame, rates: pl.DataFrame) -> pl.DataFrame:
    """`history` with `next_q10` and `next_q90` appended; its own columns and row order unchanged."""
    h = history.drop(COLS, strict=False).with_row_index("_row")
    pairs = h.filter(c("job").is_in(JOBS)).join(rates, on=["gsis_id", "season", "job"])
    pairs = pairs.with_columns(miss=c("rate") - c("points"))
    found = []
    for job in JOBS:
        rows = h.filter(c("job") == job)
        for s in sorted(rows["season"].unique().to_list()):
            tr = pairs.filter((c("job") == job) & (c("season") < s))
            if s < FIRST_SEASON or tr.is_empty():
                continue
            te = rows.filter(c("season") == s)
            cuts = np.quantile(tr["chances"].to_numpy(), [1 / 3, 2 / 3])
            third_tr = np.searchsorted(cuts, tr["chances"].to_numpy())
            third = np.searchsorted(cuts, te["chances"].to_numpy())
            miss = tr["miss"].to_numpy()
            # an empty third (every chance count tied) falls back to the job's misses as a whole
            q = np.array([np.quantile(miss[third_tr == b] if (third_tr == b).any() else miss, LEVELS) for b in range(3)])
            points = te["points"].to_numpy()
            found.append(pl.DataFrame({"_row": te["_row"], "next_q10": points + q[third, 0], "next_q90": points + q[third, 1]}))
    schema = {"_row": h["_row"].dtype, "next_q10": pl.Float64, "next_q90": pl.Float64}
    new = pl.concat(found) if found else pl.DataFrame(schema=schema)
    return h.join(new, on="_row", how="left").sort("_row").drop("_row")


def coverage(history: pl.DataFrame, rates: pl.DataFrame, lo: str, hi: str, seasons) -> pl.DataFrame:
    """job, season, inside, width: whether next season's own rate fell between `lo` and `hi`."""
    j = history.filter(c("job").is_in(JOBS) & c("season").is_in(list(seasons))).join(rates, on=["gsis_id", "season", "job"])
    j = j.filter(c(lo).is_not_null())
    return j.select("job", "season", inside=(c("rate") >= c(lo)) & (c("rate") <= c(hi)), width=c(hi) - c(lo))


def raw_tables(p: pl.DataFrame, on_field: pl.DataFrame) -> dict:
    on = V.on_with_plays(p, on_field)
    info = V.player_info(on)
    return {(False, g): V.job_tables(p, on, info, near=False, by_group=g) for g in (False, True)}


def main(argv=None) -> None:
    from pcf.config import get_config

    ap = argparse.ArgumentParser()
    ap.add_argument("--history", help="the history to widen (default: the pinned job_values v1 run)")
    ap.add_argument("--out", help="write here instead of a new run folder (with --no-log)")
    ap.add_argument("--no-log", action="store_true")
    args = ap.parse_args(argv)
    pinned = Path(args.history) if args.history else get_config().zone("outputs") / "voe" / PINNED / "history.parquet"
    old = pl.read_parquet(pinned).drop(COLS, strict=False)
    d = D.load()
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    new = add(old, next_rates(raw_tables(p, d["on_field"]), V.points_per_unit(p)))
    assert_frame_equal(new.select(old.columns), old, check_exact=True)
    n = new["next_q10"].drop_nulls().len()
    print(f"{new.height:,} rows, {len(old.columns)} existing columns identical to {pinned.parent.name}; next_q10/next_q90 on {n:,} rows")
    if args.no_log:
        if args.out:
            new.write_parquet(args.out)
        return
    from pcf.core import tracking

    with tracking.attempt("voe", train_end=new["train_end"].max(), name="voe next-season ranges (decision 0103)",
                          params={"base_run": pinned.parent.name, "seasons": "2016-2024"}) as run:  # fmt: skip
        folder = get_config().zone("outputs") / "voe" / run.info.run_id
        folder.mkdir(parents=True, exist_ok=True)
        new.write_parquet(folder / "history.parquet")
        A.table(d["known"]).write_parquet(folder / "team_absence_retro.parquet")  # retrospective only (I510a)
        print(f"history: {folder / 'history.parquet'}\nadd to registry.yaml, voe history_runs.job_values: 2: {run.info.run_id}")


if __name__ == "__main__":
    main()
