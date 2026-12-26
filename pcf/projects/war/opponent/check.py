"""I1275, I1276, I1278 by RULES.md. PCF_DATA_DIR=... python projects/war/opponent/check.py"""

import glob
import os

import numpy as np
import polars as pl

c, D = pl.col, os.environ["PCF_DATA_DIR"]
u = pl.read_parquet(glob.glob(f"{D}/outputs/war/d846b05c*/units.parquet")[0])
u = u.select("game_id", "team", "side", "season", "week", "actual", "mean", c("qb").fill_null(0))
o = u.select(
    "game_id",
    c("team").alias("t2"),
    pl.when(c("side") == "o").then(pl.lit("d")).otherwise(pl.lit("o")).alias("side"),
    opp="mean",
    oqb="qb",
)
x = u.join(o, on=["game_id", "side"]).filter(c("team") != c("t2")).drop_nulls()
print("unit-games", len(x), "of", len(u))
w = x.group_by("season", "side", "week").agg(s=(c("actual") - c("mean")).sum(), n=pl.len())
w = w.sort("season", "side", "week").with_columns(
    lg=(c("s").cum_sum().shift(1) / c("n").cum_sum().shift(1)).over("season", "side").fill_null(0)
)
x = x.join(w.select("season", "side", "week", "lg"), on=["season", "side", "week"])
x = x.sort("season", "week", "game_id", "side")
Y = range(2021, 2025)


def errs(d, y, cols, extra=None):
    out = np.full(len(d), np.nan)
    s, sd = d["season"].to_numpy(), d["side"].to_numpy()
    M = [np.ones(len(d)), *[d[k].to_numpy() for k in cols]] + ([] if extra is None else [extra])
    M = np.column_stack(M)
    for a in np.unique(sd):
        for t in Y:
            tr, te = (sd == a) & (s < t), (sd == a) & (s == t)
            out[te] = (y[te] - M[te] @ np.linalg.lstsq(M[tr], y[tr], rcond=None)[0]) ** 2
    return out


def score(d, a, b, B=2000):
    k = ~np.isnan(a)
    ix = np.unique((d["season"] * 100 + d["week"]).to_numpy()[k], return_inverse=True)[1]
    E, F = np.bincount(ix, a[k]), np.bincount(ix, b[k])
    dr = np.random.default_rng(5).integers(0, len(E), (B, len(E)))
    return 100 * (1 - F.sum() / E.sum()), *np.quantile(100 * (1 - F[dr].sum(1) / E[dr].sum(1)), [0.05, 0.95])


def shuffled(d, col, rng):
    v, s = d[col].to_numpy().copy(), (d["season"].cast(pl.Utf8) + d["side"]).to_numpy()
    for g in np.unique(s):
        q = np.flatnonzero(s == g)
        v[q] = v[rng.permutation(q)]
    return v


def test(name, d, base, col, size, plants=60):
    y, rng = d["actual"].to_numpy(), np.random.default_rng(3)
    e0 = errs(d, y, base)
    found = 0
    for _ in range(plants):
        v = shuffled(d, col, rng)
        v = v - v.mean()
        amp = np.sqrt(size / 100 * np.nanmean(e0) / (1 - size / 100)) / v.std()
        yy = y + amp * v
        found += score(d, errs(d, yy, base), errs(d, yy, base, v), 300)[1] > 0
    print(f"\n{name}: planted {size}% found {found / plants:.0%}")
    if found / plants < 0.6:
        return print("  can't be seen; not opened")
    e1 = errs(d, y, base, d[col].to_numpy())
    r = score(d, e0, e1)
    cp = [score(d, e0, errs(d, y, base, shuffled(d, col, rng)), 2)[0] for _ in range(19)]
    print(f"  {r[0]:+.2f}% ({r[1]:+.2f} to {r[2]:+.2f}); beat {sum(r[0] > z for z in cp)} of 19, best copy {max(cp):+.2f}")
    s, sd = d["season"].to_numpy(), d["side"].to_numpy()
    f = lambda q: round(float(100 * (1 - np.nansum(e1[q]) / np.nansum(e0[q]))), 2)  # noqa: E731
    print("  by season", {t: f(s == t) for t in Y}, "by side", {a: f(sd == a) for a in np.unique(sd)})


if __name__ == "__main__":
    test("I1275 the opponent", x, ["mean"], "opp", 3.0)
    test("I1276 the opposing quarterback, defense", x.filter(c("side") == "d"), ["mean", "opp"], "oqb", 0.8)
    test("I1278 the league's miss so far", x, ["mean", "opp"], "lg", 0.3)
