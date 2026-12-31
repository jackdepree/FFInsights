"""Real numbers for one receiver against one defensive back (RULES.md). 2025 and 2026 are not read.

``python real.py tune``: the inputs and the eight tuned numbers only.
``python real.py test``: the held-back numbers. Run it only after the kept settings are committed.
"""

from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

DATA = Path(os.environ["PCF_DATA_DIR"])
OUT = DATA / "interim" / "play_lab_next"
SEASONS = [2023, 2024]  # one route-label source
ROUTES = {  # lab name -> participation label, 2023 on
    "hitch": "HITCH/CURL",
    "out": "QUICK OUT",
    "slant": "SLANT",
    "drag": "SHALLOW CROSS/DRAG",
    "go": "GO",
}
TUNED = ["hitch", "out", "slant", "drag"]
HELD = "go"


def read(table: str, season: int) -> pl.DataFrame:
    if season >= 2025:
        raise ValueError("2025 and 2026 are not read")
    return pl.read_parquet(glob.glob(str(DATA / f"raw/nflverse/{table}/season={season}/*.parquet"))[0])


def receivers() -> set[str]:
    path = glob.glob(str(DATA / "raw/nflverse/players/**/*.parquet"), recursive=True)[0]
    p = pl.read_parquet(path)
    return set(p.filter(pl.col("position") == "WR")["gsis_id"].drop_nulls().to_list())


def targets_frame() -> pl.DataFrame:
    """Regular-season throws to a wide receiver on one of the five routes, with coverage."""
    wr = list(receivers())
    out = []
    for s in SEASONS:
        pbp = read("pbp", s).filter(
            (pl.col("season_type") == "REG")
            & (pl.col("pass_attempt") == 1)
            & (pl.col("sack") == 0)
            & (pl.col("qb_spike") == 0)
            & (pl.col("play_type") != "no_play")
            & pl.col("receiver_player_id").is_in(wr)
        )
        part = read("participation", s).rename({"nflverse_game_id": "game_id"})
        cols = ["game_id", "play_id", "route", "defense_man_zone_type", "time_to_throw"]
        j = pbp.with_columns(pl.col("play_id").cast(pl.Int64)).join(
            part.select(cols).with_columns(pl.col("play_id").cast(pl.Int64)),
            on=["game_id", "play_id"],
            how="inner",
            validate="1:1",
        )
        name = {v: k for k, v in ROUTES.items()}
        out.append(
            j.filter(pl.col("route").is_in(list(name))).select(
                "game_id",
                route=pl.col("route").replace_strict(name),
                man=pl.col("defense_man_zone_type").replace_strict(
                    {"MAN_COVERAGE": True, "ZONE_COVERAGE": False}, default=None, return_dtype=pl.Boolean
                ),
                complete=pl.col("complete_pass").cast(pl.Float64),
                pick=pl.col("interception").cast(pl.Float64),
                air=pl.col("air_yards").cast(pl.Float64),
                time=pl.col("time_to_throw").cast(pl.Float64).fill_nan(None),
                season=pl.lit(s),
            )
        )
    return pl.concat(out).filter(pl.col("man").is_not_null())


def ngs() -> pl.DataFrame:
    """Next Gen Stats receiver-weeks, wide receivers, regular season."""
    path = glob.glob(str(DATA / "raw/nflverse/ngs_receiving/**/*.parquet"), recursive=True)[0]
    return pl.read_parquet(path).filter(
        pl.col("season").is_in(SEASONS)
        & (pl.col("season_type") == "REG")
        & (pl.col("week") > 0)
        & (pl.col("player_position") == "WR")
    )


def rates(df: pl.DataFrame, col: str, n_boot: int = 1000, seed: int = 7) -> tuple[float, float, int]:
    """Mean of ``col``, its standard error over resampled games, and the count."""
    g = df.group_by("game_id").agg(pl.col(col).sum().alias("s"), pl.len().alias("n")).sort("game_id")
    s, n = g["s"].to_numpy(), g["n"].to_numpy()
    pick = np.random.default_rng(seed).integers(0, len(s), (n_boot, len(s)))
    return float(s.sum() / n.sum()), float((s[pick].sum(1) / n[pick].sum(1)).std()), int(n.sum())


def tune() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = targets_frame()
    q = np.linspace(0.005, 0.995, 100)
    res: dict = dict(times={}, air={}, mix={}, man_share={}, target={}, tol={}, n={})
    for r in ROUTES:
        d = df.filter(pl.col("route") == r)
        res["times"][r] = np.quantile(d["time"].drop_nulls().to_numpy(), q).round(3).tolist()
        res["air"][r] = np.quantile(d["air"].drop_nulls().to_numpy(), q).round(2).tolist()
        res["mix"][r] = d.height / df.height
        res["man_share"][r] = float(d["man"].mean())
    for r in TUNED:
        d = df.filter((pl.col("route") == r) & pl.col("man"))
        for col, floor in (("complete", 0.025), ("pick", 0.008)):
            mean, se, n = rates(d, col)
            res["target"][f"{r}_{col}"] = mean
            res["tol"][f"{r}_{col}"] = max(2 * se, floor) / 2  # one error bar; a fit is within two
            res["n"][r] = n
    res["cushion"] = float(np.average(ngs()["avg_cushion"].to_numpy(), weights=ngs()["targets"].to_numpy()))
    (OUT / "tune.json").write_text(json.dumps(res))
    print("cushion", round(res["cushion"], 2))
    for r in ROUTES:
        t = res["times"][r]
        print(f"{r:6} mix {res['mix'][r]:.3f} man {res['man_share'][r]:.2f}",
              f"time {t[10]:.2f} {t[50]:.2f} {t[89]:.2f}  air quartiles {[res['air'][r][i] for i in (25, 50, 74)]}")
    for k, v in res["target"].items():
        print(f"{k:15} {100 * v:5.1f} +-{100 * res['tol'][k]:.1f}  n {res['n'][k.split('_')[0]]}")


def test() -> None:
    """Held back: go against man, every route against zone, and NGS separation."""
    df = targets_frame()
    res: dict = {}
    for man, name in ((True, "man"), (False, "zone")):
        for r in ROUTES:
            if man and r != HELD:
                continue
            d = df.filter((pl.col("route") == r) & (pl.col("man") == man))
            for col in ("complete", "pick"):
                res[f"{name}_{r}_{col}"] = rates(d, col)
    g = ngs()
    w = g["targets"].to_numpy()
    for col in ("avg_separation", "avg_cushion"):
        res[col] = float(np.average(g[col].to_numpy(), weights=w))
    res["ngs_rows"] = g.height
    (OUT / "test.json").write_text(json.dumps(res))
    for k, v in res.items():
        print(k, v)


if __name__ == "__main__":
    {"tune": tune, "test": test}[sys.argv[1]]()
