"""Real dropbacks. ``python real.py tune`` writes the four-man numbers only;
``python real.py test`` opens 3, 5 and 6 rushers (only after the kept settings are committed)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

DATA = Path(os.environ["PCF_DATA_DIR"])
OUT = DATA / "interim" / "play_lab"
BINS = [0, 2.0, 2.5, 3.0, 4.0, float("inf")]
MAIN = [2023, 2024]
SHAPE = [2018, 2022]


def dropbacks(season: int) -> pl.DataFrame:
    """Regular-season dropbacks with rushers, pressure (sacks count) and throw time."""
    if season >= 2025:
        raise ValueError("2025 and 2026 are not read")
    raw = DATA / "raw" / "nflverse"

    def read(table):
        return pl.read_parquet(next((raw / table / f"season={season}").glob("*.parquet")))

    pbp = read("pbp").filter(
        (pl.col("season_type") == "REG")
        & (pl.col("qb_dropback") == 1)
        & (pl.col("qb_spike") == 0)
        & (pl.col("qb_kneel") == 0)
        & pl.col("down").is_not_null()
        & (pl.col("play_type") != "no_play")
    )
    part = read("participation").rename({"nflverse_game_id": "game_id"})
    cols = ["game_id", "play_id", "number_of_pass_rushers", "was_pressure", "time_to_throw"]
    j = pbp.with_columns(pl.col("play_id").cast(pl.Int64)).join(
        part.select(cols).with_columns(pl.col("play_id").cast(pl.Int64)),
        on=["game_id", "play_id"],
        how="inner",
        validate="1:1",
    )
    return j.select(
        "game_id",
        rushers=pl.col("number_of_pass_rushers"),
        down=pl.col("down").cast(pl.Int8).clip(1, 3),
        togo=pl.when(pl.col("ydstogo") <= 3)
        .then(pl.lit("a"))
        .when(pl.col("ydstogo") <= 7)
        .then(pl.lit("b"))
        .otherwise(pl.lit("c")),
        sack=pl.col("sack") == 1,
        throw=(pl.col("sack") == 0) & (pl.col("qb_scramble") == 0),
        pressure=pl.col("was_pressure").cast(pl.Float64).fill_null(0).eq(1) | (pl.col("sack") == 1),
        charted=pl.col("was_pressure").is_not_null() | (pl.col("sack") == 1),
        time=pl.col("time_to_throw").cast(pl.Float64).fill_nan(None),
        air=pl.col("air_yards").cast(pl.Float64).fill_nan(None),
        season=pl.lit(season),
    ).filter(pl.col("charted"))


def arrays(df: pl.DataFrame) -> dict:
    return dict(
        pressure=df["pressure"].to_numpy().astype(float),
        sack=df["sack"].to_numpy().astype(float),
        time=np.where(df["throw"].to_numpy(), df["time"].fill_null(np.nan).to_numpy(), np.nan),
    )


def clock(df: pl.DataFrame) -> np.ndarray:
    """1,000 quantiles of how long the ball was due to be held.

    Throws alone run short: sacked and scrambled plays last longer but are mostly uncharted, so the
    charted ones stand in for all of them, at their real share of dropbacks.
    """
    t = df["time"].fill_null(np.nan).to_numpy()
    sack, throw = df["sack"].to_numpy(), df["throw"].to_numpy()
    w = np.zeros(len(t))
    for group in (throw, sack, ~sack & ~throw):
        seen = group & ~np.isnan(t)
        w[seen] = group.mean() / seen.sum()
    order = np.argsort(t[w > 0])
    cum = np.cumsum(w[w > 0][order])
    return np.interp(np.linspace(0.0005, 0.9995, 1000), cum / cum[-1], t[w > 0][order])


def numbers(a: dict, w: np.ndarray) -> np.ndarray:
    """Pressure rate, sack rate, five curve bins, five bin weights, under play weights w."""
    cols = [np.average(a["pressure"], weights=w), np.average(a["sack"], weights=w)]
    weights = []
    for lo, hi in zip(BINS[:-1], BINS[1:], strict=True):
        m = (a["time"] >= lo) & (a["time"] < hi)
        cols.append((w * m * a["pressure"]).sum() / (w * m).sum())
        weights.append((w * m).sum() / w.sum())
    return np.array(cols + weights)


def boot(a: dict, games: np.ndarray, w: np.ndarray, n: int = 500, seed: int = 7) -> np.ndarray:
    """numbers() over resampled games."""
    ids, inv = np.unique(games, return_inverse=True)
    g = np.random.default_rng(seed)
    res = []
    for _ in range(n):
        mult = np.bincount(g.integers(0, len(ids), len(ids)), minlength=len(ids))
        res.append(numbers(a, w * mult[inv]))
    return np.array(res)


def tune() -> None:
    by = {s: dropbacks(s).filter(pl.col("rushers") == 4) for s in MAIN + SHAPE}
    main = pl.concat([by[s] for s in MAIN])
    a = arrays(main)
    w = np.ones(main.height)
    target = numbers(a, w)[:7]
    se = boot(a, main["game_id"].to_numpy(), w)[:, :7].std(0)
    season = {s: numbers(arrays(d), np.ones(d.height))[:7] for s, d in by.items()}
    floor = np.array([0.015, 0.007] + [0.04] * 5)
    tol = np.maximum.reduce([2 * se, np.abs(season[2023] - season[2024]), floor])
    times = a["time"][~np.isnan(a["time"])]
    q = clock(main)
    OUT.mkdir(parents=True, exist_ok=True)
    run = ~a["sack"].astype(bool) & ~main["throw"].to_numpy()
    hot = a["pressure"].astype(bool) & ~a["sack"].astype(bool)
    scramble = [run[hot].mean(), run[~a["pressure"].astype(bool)].mean()]
    res = dict(
        n=main.height,
        scramble=scramble,
        target=target.tolist(),
        se=se.tolist(),
        tol=tol.tolist(),
        season={s: v.tolist() for s, v in season.items()},
        bin_share=numbers(a, w)[7:].tolist(),
        throw_q=q.tolist(),
    )
    (OUT / "tune.json").write_text(json.dumps(res))
    names = ["pressure", "sack", "<2.0", "2.0-2.5", "2.5-3.0", "3.0-4.0", "4.0+"]
    print("scramble share, pressured and not", np.round(scramble, 3))
    print("dropbacks", main.height, "throw median", np.median(times).round(2))
    print("clock quantiles 10/50/90", np.round(q[[100, 500, 900]], 2))
    for i, nm in enumerate(names):
        print(
            f"{nm:8} {100 * target[i]:5.1f} tol {100 * tol[i]:4.1f} | "
            + " ".join(f"{s}:{100 * season[s][i]:5.1f}" for s in SHAPE + MAIN)
        )


def cells(df: pl.DataFrame) -> np.ndarray:
    return (df["down"].to_numpy().astype(int) - 1) * 3 + np.array(
        ["abc".index(x) for x in df["togo"].to_list()]
    )


def test() -> None:
    df = pl.concat([dropbacks(s) for s in MAIN])
    four = df.filter(pl.col("rushers") == 4)
    mix = np.bincount(cells(four), minlength=9) / four.height
    res = {}
    for k in (3, 4, 5, 6):
        d = df.filter(pl.col("rushers") == k)
        c = cells(d)
        w = mix[c] / (np.bincount(c, minlength=9) / d.height)[c]
        a = arrays(d)
        games = d["game_id"].to_numpy()
        res[k] = dict(
            n=d.height,
            real=numbers(a, w).tolist(),
            raw=numbers(a, np.ones(d.height)).tolist(),
            boot=boot(a, games, w, n=1000, seed=7).tolist(),
            throw_q=clock(d).tolist(),
        )
        print(k, "n", d.height, "reweighted", np.round(100 * np.array(res[k]["real"][:7]), 1))
        print(k, "raw       ", np.round(100 * np.array(res[k]["raw"][:7]), 1))
    (OUT / "test.json").write_text(json.dumps(res))


if __name__ == "__main__":
    {"tune": tune, "test": test}[sys.argv[1]]()
