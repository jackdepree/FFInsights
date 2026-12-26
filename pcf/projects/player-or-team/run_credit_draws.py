# ruff: noqa: E501
"""Better draws for run_credit (its own kept 5%): four chains with smaller, learned steps, and a moment rebuild."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl
import run_credit as R


def get(lab):
    r = pl.read_parquet(R.OUT)
    return r.with_columns(y=pl.col("epa") if lab == "epa" else pl.col("yards_gained").clip(-10, 10))


def chain(a):
    lab, seed = a
    f = R.Fit(get(lab))
    rg = np.random.default_rng(seed)
    x = np.abs(f.best() * rg.uniform(0.6, 1.4, 5))
    cur, H, C, sc, ok = f.solve(x)[0], [], np.diag((0.15 * np.maximum(x, 0.01)) ** 2), 1.0, 0
    n = 1800
    for i in range(n):
        if i in (200, 400, 600):
            C = np.cov(np.array(H[-200:]).T) + np.eye(5) * 1e-8
            sc = 2.38**2 / 5
        y = np.abs(rg.multivariate_normal(x, sc * C))
        v = f.solve(y)[0]
        if np.log(rg.random()) < (cur - v) / 2:
            x, cur = y, v
            ok += i >= 600
        H.append(x)
    return f.shares(np.array(H[600:])), ok / (n - 600)


def moment(lab):
    """No likelihood: how alike two runs are when they share a back, a blocker, a QB, a caller."""
    f = R.Fit(get(lab))
    X = f.X.toarray()
    y = f.y - X @ np.linalg.lstsq(X.T @ X, X.T @ f.y, rcond=None)[0]
    n = f.n
    A = np.zeros((6, 6))
    b = np.zeros(6)
    for i, z in enumerate(f.Z):
        b[i] = ((z.T @ y) ** 2).sum()
        for j, w in enumerate(f.Z):
            A[i, j] = ((z.T @ w).power(2)).sum()
        A[i, 5] = A[5, i] = z.power(2).sum()
    A[5, 5], b[5] = n, y @ y
    v = np.linalg.solve(A, b)[:4] * f.k[:4]
    return np.round(100 * v / v.sum())


if __name__ == "__main__":
    with ProcessPoolExecutor(8) as ex:
        for lab, res in zip(("cap", "epa"), (list(ex.map(chain, [(lb, s) for s in range(4)])) for lb in ("cap", "epa")), strict=True):
            S = np.vstack([a for a, _ in res])
            b, l, q, k = S.T
            print(lab, "kept", [round(o, 2) for _, o in res], "| chain means of the line", [round(a[:, 1].mean(), 2) for a, _ in res])
            for i, nm in enumerate(R.PARTS):
                print("   %-7s middle %.0f%% (%.0f%% to %.0f%%)" % (nm, *100 * np.quantile(S[:, i], [0.5, 0.05, 0.95])))
            print("   line>back %.2f back>call %.2f call>qb %.2f line>call %.2f line leads %.2f order %.2f" % ((l > b).mean(), (b > k).mean(), (k > q).mean(), (l > k).mean(), ((l > b) & (l > q) & (l > k)).mean(), ((l > b) & (b > k) & (k > q)).mean()))
            print("   moment rebuild, back line qb caller:", moment(lab), flush=True)
