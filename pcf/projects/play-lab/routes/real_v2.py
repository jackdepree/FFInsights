"""Real numbers for version 2 (RULES_V2.md). 2025 and 2026 are not read.

``python real_v2.py``: inputs and the twelve fitting targets only. Held-back numbers are not computed here.
"""

from __future__ import annotations

import glob
import json

import numpy as np
import polars as pl
from real import DATA, ROUTES, SEASONS, TUNED, rates, read, receivers

OUT = DATA / "interim" / "play_lab_next" / "routes_v2"
COLS = ("complete", "pick", "pbu")
LINE = ("DL", "DE", "DT", "NT", "EDGE")


def linemen() -> list[str]:
    path = glob.glob(str(DATA / "raw/nflverse/players/**/*.parquet"), recursive=True)[0]
    return (
        pl.read_parquet(path)
        .filter(pl.col("position").is_in(LINE))["gsis_id"]
        .drop_nulls()
        .to_list()
    )


def frame() -> pl.DataFrame:
    """Throws to a wide receiver on one of the five routes, 2023-2024, none a lineman got a hand on."""
    wr, dl = list(receivers()), linemen()
    name = {v: k for k, v in ROUTES.items()}
    out = []
    for s in SEASONS:
        pbp = read("pbp", s).filter(
            (pl.col("season_type") == "REG")
            & (pl.col("pass_attempt") == 1)
            & (pl.col("sack") == 0)
            & (pl.col("qb_spike") == 0)
            & (pl.col("play_type") != "no_play")
            & pl.col("receiver_player_id").is_in(wr)
            & ~pl.col("pass_defense_1_player_id").is_in(dl).fill_null(False)
        )
        part = (
            read("participation", s)
            .rename({"nflverse_game_id": "game_id"})
            .select(
                "game_id",
                pl.col("play_id").cast(pl.Int64),
                "route",
                "defense_man_zone_type",
                "defense_coverage_type",
                "number_of_pass_rushers",
                "time_to_throw",
            )
        )
        j = pbp.with_columns(pl.col("play_id").cast(pl.Int64)).join(
            part, on=["game_id", "play_id"], how="inner", validate="1:1"
        )
        out.append(
            j.filter(pl.col("route").is_in(list(name))).select(
                "game_id",
                route=pl.col("route").replace_strict(name),
                man=pl.col("defense_man_zone_type").replace_strict(
                    {"MAN_COVERAGE": True, "ZONE_COVERAGE": False},
                    default=None,
                    return_dtype=pl.Boolean,
                ),
                cov="defense_coverage_type",
                rushers="number_of_pass_rushers",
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
    OUT.mkdir(parents=True, exist_ok=True)
    df = frame()
    base = json.loads((OUT.parent / "tune.json").read_text())  # version 1's inputs
    q = np.linspace(0.005, 0.995, 100)
    res: dict = dict(cushion=base["cushion"], times={}, air={}, target={}, tol={}, n={})
    for r in ROUTES:
        d = df.filter(pl.col("route") == r)
        res["times"][r] = np.quantile(d["time"].drop_nulls().to_numpy(), q).round(3).tolist()
        res["air"][r] = np.quantile(d["air"].drop_nulls().to_numpy(), q).round(2).tolist()
    # a free underneath defender: man snaps in Cover 1 with four or fewer rushers
    man = df.filter(pl.col("man"))
    res["hole_share"] = float(
        ((man["cov"] == "COVER_1") & (man["rushers"] <= 4)).fill_null(False).mean()
    )
    for r in TUNED:
        d = man.filter(pl.col("route") == r)
        for col, floor in zip(COLS, (0.025, 0.008, 0.02), strict=True):
            mean, se, n = rates(d, col)
            res["target"][f"{r}_{col}"] = mean
            res["tol"][f"{r}_{col}"] = max(2 * se, floor) / 2  # one error bar; a fit is within two
            res["n"][r] = n
    (OUT / "tune.json").write_text(json.dumps(res))
    for r in ROUTES:
        t, a = res["times"][r], res["air"][r]
        print(
            f"{r:6} time {t[10]:.2f} {t[50]:.2f} {t[89]:.2f}  air quartiles {a[25]} {a[50]} {a[74]}"
        )
    for k, v in res["target"].items():
        print(f"{k:15} {100 * v:5.1f} +-{100 * res['tol'][k]:.1f}  n {res['n'][k.split('_')[0]]}")
    print("hole share", round(res["hole_share"], 2), "cushion", round(res["cushion"], 2))


if __name__ == "__main__":
    main()
