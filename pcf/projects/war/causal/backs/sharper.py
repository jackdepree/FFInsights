"""The deciding number (TESTS_RULES.md, amendment 1): next season's points a run on this season's
whole run and the gap to teammates, all eight season pairs. Not a forecast test."""

from __future__ import annotations

import common as C
import numpy as np
import polars as pl

c = pl.col
K = 200


def pulled(p, col, n):
    return p[col].to_numpy() * p[n].to_numpy() / (p[n].to_numpy() + K)


def slopes(p, columns, draws=4000, seed=0):
    """Coefficients of `columns` (name -> values) with a constant per target season, weighted by next
    season's runs: {name: (point, 2.5%, 97.5%)}, whole teams resampled."""
    y, w, T = p["y"].to_numpy(), p["n1"].to_numpy().astype(float), p["target"].to_numpy()
    D = np.column_stack([(T == t).astype(float) for t in np.unique(T)] + list(columns.values()))
    ids, inv = np.unique(p["team"].to_numpy(), return_inverse=True)
    XX = np.stack([(D[inv == j] * w[inv == j, None]).T @ D[inv == j] for j in range(len(ids))])
    Xy = np.stack([(D[inv == j] * w[inv == j, None]).T @ y[inv == j] for j in range(len(ids))])
    rng = np.random.default_rng(seed)
    counts = np.stack([np.bincount(r, minlength=len(ids)) for r in rng.integers(0, len(ids), (draws, len(ids)))])
    ridge = 1e-9 * np.eye(D.shape[1])
    boot = np.linalg.solve(np.einsum("bj,jkl->bkl", counts, XX) + ridge, np.einsum("bj,jk->bk", counts, Xy)[..., None])[..., 0]
    point = np.linalg.solve(XX.sum(0) + ridge, Xy.sum(0))
    lo, hi = np.quantile(boot, [0.025, 0.975], axis=0)
    k = len(columns)
    return {name: (point[-k + i], lo[-k + i], hi[-k + i]) for i, name in enumerate(columns)}


def show(label, p, cols):
    r = slopes(p, cols)
    print(f"{label:52s} pairs {p.height:4d} | " + " | ".join(f"{n} {v[0]:+.3f} ({v[1]:+.3f} to {v[2]:+.3f})" for n, v in r.items()))
    return r


def main() -> None:
    x = C.runs()
    st = C.stints(x)
    st = st.join(C.teammate_quality(st), on=["season", "team", "pid"], how="left")
    sv = C.seasons_of(st)
    p = C.pairs(sv)
    whole, gap = pulled(p, "whole", "runs"), pulled(p, "gap", "neff")
    print(f"season pairs {p.height} (2016->17 to 2023->24), movers {p['moved'].sum()}")
    print("\n## Deciding: the gap beside the whole run")
    show("all backs", p, {"whole": whole, "gap": gap})
    print("\n## Reported, deciding nothing")
    show("whole alone", p, {"whole": whole})
    show("gap alone", p, {"gap": gap})
    long = C.pairs(C.seasons_of(st, res="res_long", n="n_long")).join(p.select("pid", "season"), on=["pid", "season"])
    long = long.sort("season", "pid")
    show("without goal-line and short-yardage runs", long, {"whole": pulled(long, "whole", "runs"), "gap": pulled(long, "gap", "neff")})
    show("adjusted for teammates' other teams and seasons", p, {"whole": whole, "adj gap": pulled(p, "gap2", "neff")})
    held = x.group_by("pid", "season").agg(r=c("res").mean())
    q = p.join(held, on=["pid", "season"], how="left").sort("season", "pid")
    q = q.with_columns(held=c("r") - (c("r") * c("runs")).sum().over("season") / c("runs").sum().over("season"))
    show("with his own situation-held runs also in", q, {"whole": whole, "held": pulled(q, "held", "runs"), "gap": gap})
    show("situation-held runs beside whole, no teammates", q, {"whole": whole, "held": pulled(q, "held", "runs")})
    for t in range(2017, 2025):
        sub = p.filter(c("target") != t)
        show(f"leaving out target season {t}", sub, {"whole": pulled(sub, "whole", "runs"), "gap": pulled(sub, "gap", "neff")})
    print("\n## Each target season alone (small)")
    for t in range(2017, 2025):
        sub = p.filter(c("target") == t)
        show(f"target {t}", sub, {"whole": pulled(sub, "whole", "runs"), "gap": pulled(sub, "gap", "neff")})
    print("\n## Fake change: gaps shuffled among backs within a season (must show nothing)")
    hits, pts = 0, []
    season = p["season"].to_numpy()
    for i in range(200):
        rng = np.random.default_rng(i)
        g = gap.copy()
        for s in np.unique(season):
            idx = np.where(season == s)[0]
            g[idx] = g[rng.permutation(idx)]
        r = slopes(p, {"whole": whole, "gap": g}, draws=500, seed=i)["gap"]
        hits += r[1] > 0
        pts.append(r[0])
    print(f"200 shuffles: low end above zero {hits / 200:.1%}; mean slope {np.mean(pts):+.3f}, "
          f"2.5% to 97.5% {np.quantile(pts, 0.025):+.3f} to {np.quantile(pts, 0.975):+.3f}")


if __name__ == "__main__":
    main()
