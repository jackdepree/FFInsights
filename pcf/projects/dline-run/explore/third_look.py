# ruff: noqa: E501
"""dline-run, the third look (2026-12-03): method 3, each run's whole distribution (a report). Pass rules: BRIEF.md
(committed 18d1709 before this ran). Discovery only, designed runs 2016-2024; the 2025 vault untouched.

Each run falls in one of five bins: a loss or no gain, 1-3 yards, 4-9, 10-19, 20 or more. A front's shape is its
share of runs in each bin to date, shrunk to the league by 100 runs (common.bin_shape).
  - does the shape repeat better than the mean? (split halves of each bin's share, against yards a carry)
  - a multinomial model of the bin (leave-one-season-out, log loss) with the expected run's inputs plus either the
    front's mean (yards a carry to date) or its shape, both sides; and the same inputs for success.
Run from pcf/ (PCF_DATA_DIR set):  python projects/dline-run/explore/third_look.py > projects/dline-run/explore/third_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, "projects/dline-run/explore")
from common import BINS, OUTS, c, fmt, gain, lazy, loso_fit, runs, split_half, src, to_date, bin_shape  # noqa: E402

r = runs()
part = lazy(src.part("play", "participation")).select("game_id", "play_id", box=c("defenders_in_box"))
r = r.join(part, on=["game_id", "play_id"], how="left").with_columns(box=c("box").fill_null(7).cast(pl.Float64))
r = r.with_columns(b5=(c("box") <= 5).cast(pl.Float64), b7=(c("box") == 7).cast(pl.Float64), b8=(c("box") >= 8).cast(pl.Float64),
                   dn2=(c("down") == 2).cast(pl.Float64), dn3=(c("down") >= 3).cast(pl.Float64), q4=(c("qtr") >= 4).cast(pl.Float64),
                   *[(c("cell") == k).cast(pl.Float64).alias(f"cl_{k}") for k in ["left_end", "left_tackle", "left_guard", "right_guard", "right_tackle", "right_end"]])
E = ["dn2", "dn3", "ydstogo", "yardline_100", "score_differential", "q4", "b5", "b7", "b8"] + [f"cl_{k}" for k in ["left_end", "left_tackle", "left_guard", "right_guard", "right_tackle", "right_end"]]
print("Bins (league): " + ", ".join(f"{lo}-{hi if hi < 999 else '+'}: {(r['ybin'] == i).mean():.1%}" for i, (lo, hi) in enumerate(BINS)))

print("\n== Does a front's shape repeat? (odd against even games, stepped up to a season)")
pg = r.with_columns(*[(c("ybin") == i).cast(pl.Float64).alias(f"b{i}") for i in range(len(BINS))]).group_by("defteam", "season", "week", "game_id").agg(n=pl.len(), y=c("y").mean(), *[c(f"b{i}").mean() for i in range(len(BINS))])
print("  yards a carry " + f"{split_half(pg, 'defteam', 'y'):.2f}; " + ", ".join(f"bin {lo}-{hi if hi < 999 else '+'} {split_half(pg, 'defteam', f'b{i}'):.2f}" for i, (lo, hi) in enumerate(BINS)))

dS = bin_shape(r, "defteam", "dS_")
oS = bin_shape(r, "posteam", "oS_")
dA = to_date(r, "defteam", "dA_", by_down=False)
oA = to_date(r, "posteam", "oA_", by_down=False)
f = r.join(dS, on=["defteam", "season", "game_id"]).join(oS, on=["posteam", "season", "game_id"]).join(dA, on=["defteam", "season", "game_id"]).join(oA, on=["posteam", "season", "game_id"]).sort("game_id", "play_id")
f = f.drop_nulls([*[f"dS_b{i}" for i in range(5)], "dA_ypc"])
print(f"\n  per-run frame: {f.height:,} runs")
MEAN = ["dA_ypc", "oA_ypc"]
SHAPE = [f"dS_b{i}" for i in (0, 1, 3, 4)] + [f"oS_b{i}" for i in (0, 1, 3, 4)]  # bin 2 left out (the shares sum to 1)


def mlogit(feats):
    X = f.select(feats).to_numpy().astype(float)
    Y = f["ybin"].to_numpy()
    s = f["season"].to_numpy()
    P = np.zeros((len(Y), len(BINS)))
    for t in np.unique(s):
        tr = s != t
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
        m = LogisticRegression(max_iter=300).fit((X[tr] - mu) / sd, Y[tr])
        P[~tr] = m.predict_proba((X[~tr] - mu) / sd)
    return -np.log(np.clip(P[np.arange(len(Y)), Y], 1e-12, 1))


print("\n== The distribution model (multinomial, leave-one-season-out; gain = % fall in log loss)")
sw = f["sw"].to_numpy()
l0 = mlogit(E)
lm = mlogit(E + MEAN)
lsh = mlogit(E + SHAPE)
lb = mlogit(E + MEAN + SHAPE)
print("  the means beside the expected run: " + fmt(gain(l0, lm, sw)))
print("  the shapes beside the expected run: " + fmt(gain(l0, lsh, sw)))
print("  the shapes against the means: " + fmt(gain(lm, lsh, sw)) + "; both against the means: " + fmt(gain(lm, lb, sw)))

print("\n== Success and yards per run (ridge, leave-one-season-out)")
for y in ["succ", "y"]:
    yv = f[y].to_numpy()
    a = (yv - loso_fit(f, E + MEAN, y)) ** 2
    b = (yv - loso_fit(f, E + SHAPE, y)) ** 2
    cc = (yv - loso_fit(f, E + MEAN + SHAPE, y)) ** 2
    print(f"  {'success' if y == 'succ' else 'yards'}: shapes against means {fmt(gain(a, b, sw))}; both against means {fmt(gain(a, cc, sw))}")
