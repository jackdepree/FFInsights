# ruff: noqa: E501
"""Batch C1, I462: teams' chance of 2+ touchdowns from a binomial, on earlier seasons.

Why (IDEAS.md I462): in N3's I119 run, teams' chance of 2+ from a binomial with 15 tries beat the
Poisson by +1.6% of log loss on 2023-2024 (2+ slope 0.97 against 1.08). Does it hold on earlier
seasons?

Odds (December, before any test): 60% the gain holds on earlier seasons with its interval above 0;
about +1% (80% between +0.2% and +2%).

What to do: the team walk the I119 script used (walk_team_next_volume, seasons 2016-2024), all its
seasons. Walk by season: for each test season T from the third season in the walk to 2024, choose n
from {2,3,4,5,6,8,10,15,20,30} on all seasons before T (log loss of "2+ happened"), then score T.
Per season: the chosen n, both log losses, the gain in percent, the 2+ slope of each. Pooled: the
gain with a 90% interval by resampling weeks (1000 draws, seed 0).

Pass rule (written before the run): PASS if the pooled gain over the seasons before 2023 is above
0 with its 90% interval above 0.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/c1_i462_team_two_plus.py | Out-File -Encoding utf8 projects/retro/batches/c1_i462_team_two_plus.txt
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

from pcf.validation import calibration

HERE = Path(__file__).parent
DATA = Path(os.environ.get("PCF_DATA_DIR", str(HERE.parents[3] / "data")))
NS = (2, 3, 4, 5, 6, 8, 10, 15, 20, 30)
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


def main():
    path = DATA / "interim" / "td_expert" / "walk_team_next_volume.parquet"
    df = pl.read_parquet(path)
    df = df.with_columns(week=pl.col("game_id").map_elements(week_of, return_dtype=pl.Int64))
    df = df.filter(pl.col("mean").is_not_null() & pl.col("y").is_not_null())
    m = df["mean"].to_numpy().astype(float)
    y = df["y"].to_numpy().astype(float)
    seasons = df["season"].to_numpy()
    weeks = df["week"].to_numpy()
    walk = sorted(set(seasons.tolist()))
    print(f"walk seasons: {walk}; rows {len(m):,}", flush=True)
    y2 = (y >= 2).astype(float)
    rows = []
    all_pois, all_bin, all_y, all_wk = [], [], [], []
    for t in walk[2:]:
        tr = seasons < t
        te = seasons == t
        n = min(NS, key=lambda n: logloss(binom(m[tr], n, 2), y2[tr]))
        pb = binom(m[te], n, 2)
        pp = 1 - np.exp(-m[te]) * (1 + m[te])
        pll, bll = logloss(pp, y2[te]), logloss(pb, y2[te])
        sp = slope_of(pp, y2[te])
        sb = slope_of(pb, y2[te])
        gain = 100 * (pll - bll) / pll if pll else 0.0
        rows.append({"season": int(t), "chosen_n": n, "rows": int(te.sum()),
                     "pois_logloss": pll, "binom_logloss": bll, "gain_pct": gain,
                     "pois_slope": sp, "binom_slope": sb})
        print(f"  {t}: n={n}; Poisson slope {sp:.4f} logloss {pll:.6f}; "
              f"binomial slope {sb:.4f} logloss {bll:.6f}; gain {gain:+.3f}% "
              f"({int(te.sum()):,} rows)", flush=True)
        all_pois.append(-(y2[te] * np.log(np.clip(pp, EPS, 1 - EPS))
                          + (1 - y2[te]) * np.log(1 - np.clip(pp, EPS, 1 - EPS))))
        all_bin.append(-(y2[te] * np.log(np.clip(pb, EPS, 1 - EPS))
                         + (1 - y2[te]) * np.log(1 - np.clip(pb, EPS, 1 - EPS))))
        all_y.append(np.zeros(int(te.sum())))
        all_wk.append(np.array([f"{t}-{w}" for w in weeks[te]]))
    pl.DataFrame(rows).write_csv(HERE / "c1_i462_team_two_plus_seasons.csv")
    wk = np.concatenate(all_wk)
    uniq = np.unique(wk)
    num = np.concatenate(all_pois) - np.concatenate(all_bin)
    den = np.concatenate(all_pois)
    wnum = np.array([num[wk == w].sum() for w in uniq])
    wden = np.array([den[wk == w].sum() for w in uniq])
    rng = np.random.default_rng(0)
    draws = rng.multinomial(len(uniq), np.full(len(uniq), 1 / len(uniq)), size=1000)
    gs = (draws @ wnum) / (draws @ wden)
    g = 100 * num.sum() / den.sum()
    lo, hi = 100 * float(np.quantile(gs, 0.05)), 100 * float(np.quantile(gs, 0.95))
    print(f"pooled 2018-2024: gain {g:+.3f}% ({lo:+.3f} to {hi:+.3f})", flush=True)
    pre = np.array([r["season"] < 2023 for r in rows])
    pnum = np.array([(r["pois_logloss"] - r["binom_logloss"]) * r["rows"] for r in rows])
    pden = np.array([r["pois_logloss"] * r["rows"] for r in rows])
    print(f"pooled before 2023: gain {100 * pnum[pre].sum() / pden[pre].sum():+.3f}% "
          f"({int(pre.sum())} seasons)", flush=True)
    wpre = np.array([w.split("-")[0] < "2023" for w in uniq])
    draws = rng.multinomial(wpre.sum(), np.full(wpre.sum(), 1 / wpre.sum()), size=1000)
    gs = (draws @ wnum[wpre]) / (draws @ wden[wpre])
    pg = 100 * wnum[wpre].sum() / wden[wpre].sum()
    plo, phi = 100 * float(np.quantile(gs, 0.05)), 100 * float(np.quantile(gs, 0.95))
    print(f"pooled before 2023 (week-resampled): gain {pg:+.3f}% "
          f"({plo:+.3f} to {phi:+.3f})", flush=True)


if __name__ == "__main__":
    _t0 = datetime.now(UTC)
    main()
    print(f"elapsed {(datetime.now(UTC) - _t0).total_seconds():.0f}s", flush=True)