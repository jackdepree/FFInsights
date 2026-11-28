# ruff: noqa: E501
"""qb-talent: a reading after the run (not pre-registered, 2026-11-27): does any one stat add to his
pulled EPA per dropback on its own? Each stat's pulled t-1 rate beside pulled EPA, walk-forward.

Run from pcf/:  python projects/qb-talent/explore/readings.py > projects/qb-talent/explore/readings.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import common as cm  # noqa: E402
import data  # noqa: E402

c = pl.col
d, g = data.load()
S = cm.seasons(g)
names = [k for k, v in data.STATS.items() if v[3] <= 2018 and k not in ("epa", "success", "first_down")]
B = cm.design(g, S, ["epa", *names]).filter(c("target") >= 2017)
y, w, tgt, ids, mv = (B[x].to_numpy() for x in ("y", "w", "target", "id", "mover"))
tgt = tgt.astype(int)
base = cm.walk_ols(B["epa"].to_numpy(), y, w, tgt)
print("One stat beside his pulled EPA per dropback (walk-forward OLS, no intercept), against pulled EPA alone; 2016+ stats on targets 2018-2024, 2018+ stats on 2020-2024")
rows = []
for k in names:
    first = data.STATS[k][3]
    m = tgt >= (2018 if first == 2016 else 2020)
    tr_ok = tgt >= (2017 if first == 2016 else 2019)
    X = np.column_stack([B["epa"].to_numpy(), B[k].fill_null(0).to_numpy()])
    f = np.full(len(y), np.nan)
    f[tr_ok] = cm.walk_ols(X[tr_ok], y[tr_ok], w[tr_ok], tgt[tr_ok], min_rows=cm.MIN_FIT)
    ok = m & np.isfinite(f)
    gd = cm.gain(y[ok], w[ok], base[ok], f[ok], ids[ok])
    rows.append((gd["gain"], k, cm.fmt(gd)))
for _, k, s in sorted(rows, reverse=True):
    print(f"  {k:16s} {s}")
