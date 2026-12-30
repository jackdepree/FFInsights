"""What version 4.1 fits and draws from (RULES_V41.md): 2023-2024 only. ``python real_v41.py``.

No catch, pick or breakup rate is computed here."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import polars as pl
from real import SEASONS, read
from real_v2 import linemen
from real_v4 import FITTED, LABELS

HERE = Path(__file__).parent
BANDS = (-99, 0, 5, 10, 15, 20, 30, 99)  # yd past the line


def attempts() -> pl.DataFrame:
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
            "time_to_throw",
        )
        j = pbp.with_columns(pl.col("play_id").cast(pl.Int64)).join(
            part, on=["game_id", "play_id"], how="inner", validate="1:1"
        )
        out.append(
            j.select(
                "route",
                air=pl.col("air_yards").cast(pl.Float64),
                time=pl.col("time_to_throw").cast(pl.Float64).fill_nan(None),
                away=(pl.col("incomplete_pass") == 1) & pl.col("receiver_player_id").is_null(),
                untouched=(pl.col("incomplete_pass") == 1)
                & pl.col("pass_defense_1_player_id").is_null()
                & (pl.col("interception") == 0),
            )
        )
    return pl.concat(out)


def main() -> None:
    df = attempts()
    q = np.linspace(0.005, 0.995, 100)
    res: dict = dict(
        times=np.quantile(df["time"].drop_nulls().to_numpy(), q).round(3).tolist(),
        away=float(df["away"].mean()),
        bands=[],
    )
    thrown = df.filter(pl.col("route").is_in([LABELS[r] for r in FITTED]) & ~pl.col("away"))
    for lo, hi in zip(BANDS[:-1], BANDS[1:], strict=True):
        d = thrown.filter((pl.col("air") >= lo) & (pl.col("air") < hi))
        res["bands"].append(dict(lo=lo, hi=hi, n=d.height, untouched=float(d["untouched"].mean())))
    (HERE / "real_v41.json").write_text(json.dumps(res, indent=1), newline="\n")
    t = res["times"]
    print(f"attempts {df.height}; clock {t[10]:.2f} {t[50]:.2f} {t[89]:.2f}; no receiver {100 * res['away']:.1f}%")
    for b in res["bands"]:
        print(f"  {b['lo']:4} to {b['hi']:3} yd: nobody touched it and incomplete {100 * b['untouched']:5.1f}%  n {b['n']}")


if __name__ == "__main__":
    main()
