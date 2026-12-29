# ruff: noqa: E501
"""SECOND LOOK (after t1.py open; moves no verdict): why did the rebuilt play-before check move? The same check with
the play's place in its drive held as separate steps, not a straight line, and with the other habits.
Run from pcf/: python projects/natural-experiments/rest/second.py"""
import numpy as np
import polars as pl
from est import OUT, Sample, U, Z, controls
from t1 import before, before_rating, load

d, V = load()
p, have = before(d)
rate, _ = before_rating(p, V)
y_all = p["epa"].fill_null(0).to_numpy().astype(float)
rows = []
base = controls(p)
k, dk = np.clip(p["drive_n"].to_numpy(), 0, 15), np.clip(d["drive_n"].to_numpy(), 0, 15)
place = np.column_stack([(k == j).astype(float) for j in range(1, 16)])
for name, C in (("as ruled", base), ("+ place in drive as steps", np.column_stack([base, place]))):
    S = Sample(d, C, have)
    A = S.resid(-rate(V.val)[S.idx] / U)
    y = S.resid(y_all[S.idx])
    y = y - A * (A @ y) / (A @ A)
    for h in ("s1", "s2", "s3"):
        z = S.resid(-V.planned(V.val, h)[S.idx] / U)
        z = z - A * (A @ z) / (A @ A)
        b, s1, s2 = S.fit(z, y)
        se = max(s1, s2)
        rows.append({"held": name, "habit": h, "on_planned": b, "lo": b - Z * se, "hi": b + Z * se})
# what the planned rush itself does along a drive (no outcome)
z = -V.planned(V.val, "s2") / U
z = z - (np.bincount(S.cell if len(S.cell) == d.height else np.unique(d["cell"].to_numpy(), return_inverse=True)[1], z) / np.bincount(np.unique(d["cell"].to_numpy(), return_inverse=True)[1]))[np.unique(d["cell"].to_numpy(), return_inverse=True)[1]]
print("planned rush (steps worse, within group) by place in drive:", [round(float(z[dk == j].mean()), 4) for j in range(12)])
t = pl.DataFrame(rows)
t.write_csv(f"{OUT}/second.csv")
with pl.Config(tbl_rows=10, float_precision=4, fmt_str_lengths=30):
    print(t)

# the first stage with the same steps held (no outcome)
C = controls(d)
steps = np.column_stack([(dk == j).astype(float) for j in range(1, 16)])
S = Sample(d, np.column_stack([C, steps]), np.ones(d.height, bool))
x = S.resid(-V.actual(V.val) / U)
rows = []
for h in ("s1", "s2"):
    b, s1, s2 = S.fit(S.resid(-V.planned(V.val, h) / U), x)
    rows.append({"habit": h, "first_stage": b, "F": (b / max(s1, s2)) ** 2})
t = pl.DataFrame(rows)
t.write_csv(f"{OUT}/second_first.csv")
print(t)
