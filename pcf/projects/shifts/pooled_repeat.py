# ruff: noqa: SIM115, E731, E501, E741, E402
import sys

sys.path.insert(0, "projects/shifts")
import numpy as np
import polars as pl
from first_look import CC, P, d

x = d.filter(P).drop_nulls(["press"])
v = ["t", "press", *CC]
M = x.select([pl.col(c) - pl.col(c).mean().over("k") for c in v]).to_numpy()
C = M[:, 2:]
rt = M[:, 0] - C @ np.linalg.lstsq(C, M[:, 0], rcond=None)[0]
ry = M[:, 1] - C @ np.linalg.lstsq(C, M[:, 1], rcond=None)[0]
r = x.select("season", "p", "g", "defteam", on=(1 - pl.col("t")), pr="press").with_columns(
    a=pl.Series(rt * ry), b=pl.Series(rt * rt), e=pl.Series(ry**2)
)
m = (
    r.group_by("season", "p", "g")
    .agg(
        pl.col("a").sum(),
        pl.col("b").sum(),
        pl.col("e").mean(),
        pl.col("defteam").n_unique().alias("nt"),
        pl.col("defteam").first(),
        n=pl.len(),
        onrate=(pl.col("pr") * pl.col("on")).sum() / pl.col("on").sum(),
    )
    .with_columns(gap=pl.col("a") / pl.col("b"), se=(pl.col("e") / pl.col("b")).sqrt())
)
m = m.filter(pl.col("b") > 1).with_columns(
    gap=pl.col("gap")
    - ((pl.col("gap") * pl.col("b")).sum() / pl.col("b").sum()).over("season", "g")
)
print("man-seasons", len(m), "typical error", m.filter(pl.col("b") > 40)["se"].median())
for cut in (20, 40, 60):
    q = m.filter((pl.col("b") > cut) & (pl.col("nt") == 1))
    tot = np.average(q["gap"].to_numpy() ** 2, weights=q["b"].to_numpy())
    no = np.average(q["se"].to_numpy() ** 2, weights=q["b"].to_numpy())
    j = q.join(
        q.with_columns(season=pl.col("season") - 1), on=["season", "p", "g", "defteam"], suffix="2"
    )  # same team only: movers wait for H376
    w = np.sqrt(j["b"].to_numpy() * j["b2"].to_numpy())
    A, B = j["gap"].to_numpy(), j["gap2"].to_numpy()
    r_ = (w * A * B).sum() / np.sqrt((w * A * A).sum() * (w * B * B).sum())
    R = np.random.default_rng(1)
    u, ix = np.unique(j["p"].to_numpy(), return_inverse=True)
    bs = []
    for _ in range(1000):
        k = np.bincount(R.integers(0, len(u), len(u)), minlength=len(u))[ix] * w
        bs.append((k * A * B).sum() / np.sqrt((k * A * A).sum() * (k * B * B).sum()))
    print(
        cut,
        "pairs",
        len(j),
        "real share of spread",
        round(1 - no / tot, 3),
        "repeat",
        round(r_, 3),
        np.round(np.quantile(bs, [0.05, 0.95]), 3),
    )
print("POOLED: all earlier seasons with the same team against this one")
q = m.filter((pl.col("b") > 20) & (pl.col("nt") == 1))
D = {}
for s, p, t, g, b in q.sort("season").select("season", "p", "defteam", "gap", "b").iter_rows():
    D.setdefault((p, t), []).append((s, g, b))
rows = []
for k, L in D.items():
    for i in range(2, len(L)):
        bb = sum(z[2] for z in L[:i])
        rows.append(
            (k[0], sum(z[1] * z[2] for z in L[:i]) / bb, L[i][1], bb * L[i][2] / (bb + L[i][2]))
        )
A, B, w = (np.array([r[i] for r in rows]) for i in (1, 2, 3))
ids = np.unique([r[0] for r in rows], return_inverse=True)[1]
f = lambda k: (k * A * B).sum() / np.sqrt((k * A * A).sum() * (k * B * B).sum())
R = np.random.default_rng(2)
n = ids.max() + 1
print(
    "rows",
    len(rows),
    "men",
    n,
    "repeat",
    round(f(w), 3),
    np.round(
        np.quantile(
            [f(np.bincount(R.integers(0, n, n), minlength=n)[ids] * w) for _ in range(1000)],
            [0.05, 0.95],
        ),
        3,
    ),
)
