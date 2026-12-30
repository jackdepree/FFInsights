"""Real numbers for version 4 (RULES_V4.md). Reads 2023 and 2024 only; post and corner stay closed.

``python real_v4.py``: writes real_v4.json."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import polars as pl
from real import SEASONS, read
from real_v2 import linemen

HERE = Path(__file__).parent
LABELS = {
    "hitch": "HITCH/CURL",
    "out": "QUICK OUT",
    "slant": "SLANT",
    "drag": "SHALLOW CROSS/DRAG",
    "in": "IN/DIG",
    "deepout": "DEEP OUT",
    "go": "GO",
    "swing": "SWING",
    "post": "POST",
    "corner": "CORNER",
    "angle": "TEXAS/ANGLE",
}
FITTED = ("hitch", "out", "slant", "drag", "in", "deepout", "go", "swing")
CLOSED = ("post", "corner")  # their outcomes are never computed here
COLS = ("complete", "pick", "pbu")


def frame() -> pl.DataFrame:
    name = {v: k for k, v in LABELS.items()}
    dl, out = linemen(), []
    for s in SEASONS:
        pbp = read("pbp", s).filter(
            (pl.col("season_type") == "REG")
            & (pl.col("pass_attempt") == 1)
            & (pl.col("sack") == 0)
            & (pl.col("qb_spike") == 0)
            & (pl.col("play_type") != "no_play")
            & ~pl.col("pass_defense_1_player_id").is_in(dl).fill_null(False)
        )
        part = read("participation", s).select(
            pl.col("nflverse_game_id").alias("game_id"),
            pl.col("play_id").cast(pl.Int64),
            "route",
            "defense_man_zone_type",
            "time_to_throw",
        )
        j = pbp.with_columns(pl.col("play_id").cast(pl.Int64)).join(
            part, on=["game_id", "play_id"], how="inner", validate="1:1"
        )
        out.append(
            j.filter(pl.col("route").is_in(list(name))).select(
                route=pl.col("route").replace_strict(name),
                man=pl.col("defense_man_zone_type").replace_strict(
                    {"MAN_COVERAGE": True, "ZONE_COVERAGE": False},
                    default=None,
                    return_dtype=pl.Boolean,
                ),
                complete=pl.col("complete_pass").cast(pl.Float64),
                pick=pl.col("interception").cast(pl.Float64),
                pbu=(
                    (pl.col("incomplete_pass") == 1)
                    & pl.col("pass_defense_1_player_id").is_not_null()
                    & (pl.col("interception") == 0)
                ).cast(pl.Float64),
                air=pl.col("air_yards").cast(pl.Float64),
                time=pl.col("time_to_throw").cast(pl.Float64).fill_nan(None),
            )
        )
    return pl.concat(out).filter(pl.col("man").is_not_null())


def main() -> None:
    df = frame()
    q = np.linspace(0.005, 0.995, 100)
    res: dict = dict(
        man_share=float(df["man"].mean()),
        times=np.quantile(df["time"].drop_nulls().to_numpy(), q).round(3).tolist(),
        mix={},
        air={},
        time={},
        cell={},
    )
    for r in LABELS:
        d = df.filter(pl.col("route") == r)
        res["mix"][r] = d.height / df.height
        res["air"][r] = float(d["air"].median())
        res["time"][r] = float(d["time"].drop_nulls().median())
        if r in CLOSED:
            continue
        for man in (True, False):
            c = d.filter(pl.col("man") == man)
            res["cell"][f"{r}_{'man' if man else 'zone'}"] = dict(
                n=c.height, **{k: float(c[k].mean()) for k in COLS}
            )
    (HERE / "real_v4.json").write_text(json.dumps(res, indent=1), newline="\n")
    print(f"throws {df.height}, man share {res['man_share']:.2f}")
    t = res["times"]
    print(f"clock {t[10]:.2f} {t[50]:.2f} {t[89]:.2f}")
    for r in LABELS:
        line = f"{r:8} share {100 * res['mix'][r]:5.1f}  depth {res['air'][r]:4.0f}  time {res['time'][r]:.2f}"
        for k in ("man", "zone"):
            c = res["cell"].get(f"{r}_{k}")
            if c:
                line += f" | {k} {100 * c['complete']:4.1f}/{100 * c['pick']:3.1f}/{100 * c['pbu']:4.1f} n{c['n']}"
        print(line)


if __name__ == "__main__":
    main()
