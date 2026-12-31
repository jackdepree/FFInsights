"""Fit how fast the room the quarterback needs grows with depth, to the real share of throws by depth
2021-2024, then refit the pass spread once (RULES_V42.md). ``python need_v42.py``.

Only air yards are read from 2021-2022. No catch rate is computed or printed."""

from __future__ import annotations

import json
from pathlib import Path

import fit_v41
import full
import numpy as np
import polars as pl
from real import read
from real_v2 import linemen

HERE = Path(__file__).parent
BANDS = (-99, 0, 5, 10, 15, 20, 99)
N = 10000
RUN = full.V42


def real_shares() -> tuple[list[float], int]:
    dl, air = linemen(), []
    for s in (2021, 2022, 2023, 2024):
        pbp = read("pbp", s).filter(
            (pl.col("season_type") == "REG")
            & (pl.col("pass_attempt") == 1)
            & (pl.col("sack") == 0)
            & (pl.col("qb_spike") == 0)
            & (pl.col("play_type") != "no_play")
            & pl.col("receiver_player_id").is_not_null()
            & ~pl.col("pass_defense_1_player_id").is_in(dl).fill_null(False)
        )
        part = read("participation", s).select(
            pl.col("nflverse_game_id").alias("game_id"), pl.col("play_id").cast(pl.Int64), "route"
        )
        j = pbp.with_columns(pl.col("play_id").cast(pl.Int64)).join(
            part, on=["game_id", "play_id"], how="inner", validate="1:1"
        )
        # 2021-2022 name routes differently, so: any route but a screen (the lab has none)
        j = j.filter(pl.col("route").is_not_null() & ~pl.col("route").is_in(["SCREEN", ""]))
        air.append(j["air_yards"].drop_nulls().cast(pl.Float64).to_numpy())
    a = np.concatenate(air)
    return [float(((a >= lo) & (a < hi)).mean()) for lo, hi in zip(BANDS[:-1], BANDS[1:], strict=True)], len(a)


def lab_shares(data: dict, g: float, dr: dict) -> np.ndarray:
    d = dict(data, need=g)
    out = 0
    for man, w in ((True, data["man_share"]), (False, 1 - data["man_share"])):
        o = full.play(dr, man, d, sw=RUN, far=np.inf)
        a = o["air"][~o["away"]]
        out = out + w * np.array([((a >= lo) & (a < hi)).mean() for lo, hi in zip(BANDS[:-1], BANDS[1:], strict=True)])
    return out


def fit_g(data: dict, real: list[float], dr: dict) -> float:
    cost = lambda g: float(((lab_shares(data, g, dr) - real) ** 2).sum())  # noqa: E731
    tried = {g: cost(g) for g in (0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.45, 0.6)}
    for step in (0.025, 0.012):
        best = min(tried, key=tried.get)
        for g in (best - step, best + step):
            if g >= 0:
                tried[round(g, 4)] = cost(g)
    return min(tried, key=tried.get)


def fit_miss(data: dict, g: float, dr: dict) -> dict:
    bands = json.loads((HERE / "real_v41.json").read_text())["bands"]
    real = np.array([b["untouched"] for b in bands])
    weight = np.array([b["n"] for b in bands], float)
    seen: dict = {}

    def at(a, b):
        key = (round(a, 3), round(b, 4))
        if key not in seen:
            d = dict(data, need=g, miss42=dict(a=key[0], b=key[1]))
            got = np.array([v for v, _ in fit_v41.lab(d, *key, dr, sw=RUN)])
            ok = np.isfinite(got)
            seen[key] = float(np.average((got[ok] - real[ok]) ** 2, weights=weight[ok]))
        return seen[key], *key

    best = at(data["miss"]["a"], data["miss"]["b"])
    for step_a, step_b in ((0.15, 0.015), (0.07, 0.007)):
        while True:
            _, a0, b0 = best
            new = min(at(a0 + i * step_a, max(b0 + j * step_b, 0)) for i in (-1, 0, 1) for j in (-1, 0, 1))
            if new[0] >= best[0]:
                break
            best = new
    return dict(a=best[1], b=best[2])


def main() -> None:
    real, n = real_shares()
    data = full.inputs()
    data.pop("miss42", None)
    dr = full.draws(N, 402)
    g = fit_g(data, real, dr)
    print(f"first g {g:.3f}")
    miss = fit_miss(data, g, dr)
    print(f"spread {miss['a']:.2f} + {miss['b']:.4f} x depth")
    g = fit_g(dict(data, miss42=miss), real, dr)
    print(f"g {g:.3f} yd of room per yd of depth")
    (HERE / "need_v42.json").write_text(json.dumps(dict(g=g, miss=miss, real=real)), newline="\n")
    data = dict(data, miss42=miss)
    print(f"depth band (yd)   real {n} passes   lab")
    for lo, hi, r, v in zip(BANDS[:-1], BANDS[1:], real, lab_shares(data, g, dr), strict=True):
        print(f"  {lo:4} to {hi:3}   {100 * r:5.1f}   {100 * v:5.1f}")


if __name__ == "__main__":
    main()
