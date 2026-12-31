"""F1711 again (RULES.md): the on/off judge's own code, on odd and on even test seasons apart.
`python .../onoff_repeat.py > .../onoff_repeat.txt`. Reads war/onoff's saved tables."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parents[1] / "onoff"))
import judge  # noqa: E402

c = pl.col
ALL_ROWS = judge.rows_of


def joint(name: str) -> None:
    """Both gaps in one model, points of pressure per spread of each, with the planted check."""
    D = judge.Design("main", "rush", "y")
    fits = {m: D.fit(m) for m in ("voe", "war")}
    X = np.column_stack([fits["voe"]["rx"], fits["war"]["rx"]])
    A = np.linalg.inv(X.T @ X)
    b = A @ (X.T @ D.ry)
    U = (X * (D.ry - X @ b)[:, None]) @ A
    cov = D.cluster_cov(U)
    null = []
    for pv, pw in zip(D.shuffles("voe"), D.shuffles("war"), strict=True):
        Xn = np.column_stack([D.x(pv), D.x(pw)])
        null.append(np.linalg.solve(Xn.T @ Xn, Xn.T @ D.ry))
    null = np.array(null)
    nsd = null.std(axis=0)
    print(f"\n## {name}: {D.n} plays, {D.men} men")
    for i, m in enumerate(("voe", "war")):
        sd = fits[m]["sd"]
        se = max(float(np.sqrt(max(cov[i, i], 0))), float(nsd[i]))
        iv = [100 * x * sd for x in (b[i], b[i] - judge.Z90 * se, b[i] + judge.Z90 * se)]
        alone = fits[m]
        plant = 0.009 / sd  # 0.9 pressure points a spread, what F1711 found
        power = float(np.mean(null[:, i] + plant - judge.Z90 * se > 0))
        print(f"  {m}: alone {100 * alone['b'] * sd:+.2f} points a spread; with the other in {iv[0]:+.2f} ({iv[1]:+.2f} to {iv[2]:+.2f}); planted 0.9 found {power:.0%}")


def main() -> None:
    for name, keep in (("all seasons (F1711 again)", None), ("odd seasons", 1), ("even seasons", 0)):
        judge.rows_of = ALL_ROWS if keep is None else (lambda design, job, what, k=keep: ALL_ROWS(design, job, what).filter(c("season") % 2 == k))
        joint(name)


if __name__ == "__main__":
    main()
