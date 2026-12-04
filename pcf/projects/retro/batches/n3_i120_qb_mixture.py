# ruff: noqa: E501
"""Night batch N3: I120, a QB's season of thrown touchdowns as a mixture.

The idea (IDEAS.md I120): a QB keeps starting or he doesn't, so one count spreads wrong around his rest-of-season mean (the chance of 1+ has slope 0.76). A two-part count: the chance he keeps the job times a count while he starts.

Odds (Claude, 2026-11-24): 55% the 1+ slope reaches 0.9-1.1 with calibration error under 3 points.

Pass rule, written before the run: PASS if the mixture's 1+ slope is in 0.9-1.1 and its 1+ calibration error is under 3 points.

Run from pcf/: <venv python> projects/retro/batches/n3_i120_qb_mixture.py > projects/retro/batches/n3_i120_qb_mixture.txt
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import polars as pl

from pcf.validation import calibration

HERE = Path(__file__).parent
DATA = Path(os.environ.get("PCF_DATA_DIR", str(HERE.parents[3] / "data")))
EPS = 1e-12


def pois_at_least(m, k):
    m = np.maximum(np.asarray(m, dtype=float), 0.0)
    p0 = np.exp(-m)
    if k <= 1:
        return 1.0 - p0
    return np.maximum(0.0, 1.0 - p0 - m * p0)


def slope_of(p, y):
    frame = pl.DataFrame({"mean": np.clip(p, EPS, 1 - EPS), "y": y.astype(float)})
    return float(calibration.calibration_slope(frame, p="mean", y="y"))


def cal_error(p, y):
    table = calibration.probability_table(pl.DataFrame({"mean": np.clip(p, EPS, 1 - EPS), "y": y.astype(float)}))
    return float(calibration.calibration_error(table))


def main():
    walk = pl.read_parquet(DATA / "interim" / "td_expert" / "walk_thrown_rest_volume.parquet")
    feats = pl.read_parquet(DATA / "interim" / "td_expert" / "saved_thrown_rest" / "features.parquet")
    targets = pl.read_parquet(DATA / "interim" / "td_expert" / "saved_thrown_rest" / "targets.parquet")
    walk = walk.join(targets, on=["gsis_id", "game_id"], how="inner")
    df = walk.join(feats, on=["gsis_id", "game_id"], how="inner", suffix="_f")
    df = df.filter((pl.col("season") >= 2017) & (pl.col("season") <= 2024))
    df = df.filter(pl.col("mean").is_not_null() & pl.col("y").is_not_null() & pl.col("games_played").is_not_null() & pl.col("games_left").is_not_null())
    season, week = df["season"].to_numpy(), df["step_week"].to_numpy()
    gl = df["games_left"].to_numpy().astype(float)
    m = df["mean"].to_numpy().astype(float); y = df["y"].to_numpy().astype(float)
    team = df["team"].to_numpy()
    print(f"rows {len(df):,} (seasons 2017-2024), mean {m.mean():.4f}, y mean {y.mean():.4f}", flush=True)
    gp = df["games_played"].to_numpy().astype(float)
    # team games so far from the schedule implied by games_left: total = max games_left
    sched = df.group_by("season", "team").agg(tmax=pl.col("games_left").max())
    tmap = {(r["season"], r["team"]): r["tmax"] for r in sched.to_dicts()}
    tot = np.array([tmap[(season[i], team[i])] for i in range(len(df))], dtype=float)
    tg = np.clip(tot - gl, 1.0, None)  # bye weeks break uniform steps; clamp >= 1
    k = np.clip(gp / tg, 0.0, 1.0)  # share of the team's games so far he started
    print(f"k mean {k.mean():.4f}, share k=0: {(k == 0).mean():.3f}, share k=1: {(k == 1).mean():.3f}", flush=True)
    m_start = m / np.maximum(k, 0.05)
    m_out = 0.1 * gl
    res = {}
    for kk, name in ((1, "1+"), (2, "2+")):
        pois = pois_at_least(m, kk); mix = k * pois_at_least(m_start, kk) + (1 - k) * pois_at_least(m_out, kk)
        yt = (y >= kk).astype(float)
        res[name] = dict(pois_slope=slope_of(pois, yt), mix_slope=slope_of(mix, yt),
                         pois_err=cal_error(pois, yt), mix_err=cal_error(mix, yt))
        print(f"  {name}: Poisson slope {res[name]['pois_slope']:.4f} err {res[name]['pois_err']:.2f} pts; mixture slope {res[name]['mix_slope']:.4f} err {res[name]['mix_err']:.2f} pts", flush=True)
    rows = []
    for s in sorted(set(season.tolist())):
        mask = season == s
        yt = (y[mask] >= 1).astype(float)
        rows.append({"family": "thrown", "season": int(s), "rows": int(mask.sum()),
                     "pois_1plus_slope": slope_of(pois_at_least(m[mask], 1), yt),
                     "mix_1plus_slope": slope_of(k[mask] * pois_at_least(m_start[mask], 1) + (1 - k[mask]) * pois_at_least(m_out[mask], 1), yt)})
        print(f"  {s}: Poisson 1+ slope {rows[-1]['pois_1plus_slope']:.4f}, mixture 1+ slope {rows[-1]['mix_1plus_slope']:.4f} ({rows[-1]['rows']:,} rows)", flush=True)
    pl.DataFrame(rows).write_csv(HERE / "n3_i120_qb_mixture_seasons.csv")
    ok = 0.9 <= res["1+"]["mix_slope"] <= 1.1 and res["1+"]["mix_err"] < 3.0
    print(f"PASS RULE: {'PASS' if ok else 'FAIL'}", flush=True)


if __name__ == "__main__":
    main()

