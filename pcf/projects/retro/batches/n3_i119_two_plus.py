# ruff: noqa: E501
"""Night batch N3: I119, a game's chance of 2+ touchdowns, not from a Poisson.

The idea (IDEAS.md I119): one game's touchdowns are a sum of small chances, less spread than a Poisson with the same mean, so the Poisson's chance of 2+ is too sure (calibration slope: players 0.89, thrown 0.86, teams 0.88).

Odds (Claude, 2026-11-24, before any test): 65% the slope moves into 0.9-1.1 for players and QBs; the 1+ chance stays calibrated.

Pass rule, written before the run: PASS if, for skill players and for thrown, the binomial's 2+ slope is in 0.9-1.1 and its 1+ slope stays within 0.9-1.1. Report teams too, outside the rule.

Run from pcf/: <venv python> projects/retro/batches/n3_i119_two_plus.py > projects/retro/batches/n3_i119_two_plus.txt
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import polars as pl

from pcf.validation import calibration

HERE = Path(__file__).parent
DATA = Path(os.environ.get("PCF_DATA_DIR", str(HERE.parents[3] / "data")))
NS = (2, 3, 4, 5, 6, 8, 10, 15)
EPS = 1e-12


def week_of(g: str) -> int:
    try:
        return int(str(g).split("_")[1])
    except Exception:
        return 0


def logloss(p, y):
    p = np.clip(p, EPS, 1 - EPS)
    return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())


def binom(m, n, k):
    p = np.clip(m / n, 0.0, 0.95)
    if k == 1:
        return 1.0 - (1.0 - p) ** n
    return 1.0 - (1.0 - p) ** n - n * p * (1.0 - p) ** (n - 1)


def slope_of(p, y):
    f = pl.DataFrame({"mean": p, "y": y.astype(float)})
    return float(calibration.calibration_slope(f, p="mean", y="y"))


def process(family, by_position):
    path = DATA / "interim" / "td_expert" / f"walk_{family}_next_volume.parquet"
    df = pl.read_parquet(path)
    df = df.with_columns(week=pl.col("game_id").map_elements(week_of, return_dtype=pl.Int64))
    df = df.filter(pl.col("mean").is_not_null() & pl.col("y").is_not_null())
    m = df["mean"].to_numpy().astype(float); y = df["y"].to_numpy().astype(float)
    seasons = df["season"].to_numpy(); weeks = df["week"].to_numpy()
    pos = df["position"].to_numpy() if "position" in df.columns else np.array(["all"] * len(df))
    keys = sorted(set(zip(seasons.tolist(), weeks.tolist())))
    ci = int(np.floor(0.8 * len(keys))); ci = max(1, min(ci, len(keys) - 1)); cutoff = keys[ci]
    train = np.array([(s, w) < cutoff for s, w in zip(seasons, weeks)]); test = ~train
    groups = sorted(set(pos[train].tolist())) if by_position else ["all"]
    chosen = {}
    for g in groups:
        mask = (train & (pos == g)) if by_position else train
        if mask.sum() < 100:
            chosen[g] = 5; continue
        chosen[g] = min(NS, key=lambda n: logloss(binom(m[mask], n, 2), (y[mask] >= 2).astype(float)))
    def binp(k):
        out = np.empty_like(m)
        for g, n in chosen.items():
            mask = (pos == g) if by_position else np.ones(len(m), bool)
            out[mask] = binom(m[mask], n, k)
        return out
    pois2 = 1 - np.exp(-m) * (1 + m); pois1 = 1 - np.exp(-m); bin2 = binp(2); bin1 = binp(1)
    y2 = (y >= 2).astype(float); y1 = (y >= 1).astype(float)
    res = {"family": family, "rows_train": int(train.sum()), "rows_test": int(test.sum()),
           "cutoff": f"{cutoff[0]}-w{cutoff[1]}",
           "chosen_n": ";".join(f"{g}={n}" for g, n in sorted(chosen.items())),
           "pois_2plus_slope": slope_of(pois2[test], y2[test]), "binom_2plus_slope": slope_of(bin2[test], y2[test]),
           "pois_2plus_logloss": logloss(pois2[test], y2[test]), "binom_2plus_logloss": logloss(bin2[test], y2[test]),
           "pois_1plus_slope": slope_of(pois1[test], y1[test]), "binom_1plus_slope": slope_of(bin1[test], y1[test]),
           "pois_1plus_logloss": logloss(pois1[test], y1[test]), "binom_1plus_logloss": logloss(bin1[test], y1[test])}
    res["gain_2plus_pct"] = 100 * (res["pois_2plus_logloss"] - res["binom_2plus_logloss"]) / res["pois_2plus_logloss"]
    rows = []
    for s in sorted(set(seasons[test].tolist())):
        mask = test & (seasons == s)
        if mask.sum() == 0: continue
        pll = logloss(pois2[mask], y2[mask]); bll = logloss(bin2[mask], y2[mask])
        rows.append({"family": family, "season": int(s), "rows": int(mask.sum()), "pois_logloss": pll,
                     "binom_logloss": bll, "gain_pct": 100 * (pll - bll) / pll if pll else 0.0})
    return rows, res


def main():
    all_rows, results = [], []
    for family, by_pos in (("skill", True), ("thrown", False), ("team", False)):
        rows, res = process(family, by_pos); all_rows.extend(rows); results.append(res)
        print(f"\n== {family}: train {res['rows_train']:,}, test {res['rows_test']:,}, cutoff {res['cutoff']}, n: {res['chosen_n']}", flush=True)
        print(f"  2+: Poisson slope {res['pois_2plus_slope']:.4f} logloss {res['pois_2plus_logloss']:.6f}; binomial slope {res['binom_2plus_slope']:.4f} logloss {res['binom_2plus_logloss']:.6f}; gain {res['gain_2plus_pct']:+.3f}%", flush=True)
        print(f"  1+: Poisson slope {res['pois_1plus_slope']:.4f} logloss {res['pois_1plus_logloss']:.6f}; binomial slope {res['binom_1plus_slope']:.4f} logloss {res['binom_1plus_logloss']:.6f}", flush=True)
        for r in rows:
            print(f"  {r['season']}: gain {r['gain_pct']:+.3f}% (Poisson {r['pois_logloss']:.6f}, binomial {r['binom_logloss']:.6f}, {r['rows']:,} rows)", flush=True)
    pl.DataFrame(all_rows).write_csv(HERE / "n3_i119_two_plus_seasons.csv")
    ok = True
    for fam in ("skill", "thrown"):
        r = next(x for x in results if x["family"] == fam)
        fam_ok = 0.9 <= r["binom_2plus_slope"] <= 1.1 and 0.9 <= r["binom_1plus_slope"] <= 1.1
        print(f"{fam}: binomial 2+ slope {r['binom_2plus_slope']:.4f}, 1+ slope {r['binom_1plus_slope']:.4f} -> {'in 0.9-1.1' if fam_ok else 'outside 0.9-1.1'}", flush=True)
        ok = ok and fam_ok
    print(f"PASS RULE: {'PASS' if ok else 'FAIL'}", flush=True)


if __name__ == "__main__":
    main()

