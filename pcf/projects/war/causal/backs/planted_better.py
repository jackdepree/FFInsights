"""Looking for a sharper test before giving up (W74): all eight season pairs at once, does the gap
add beside the whole run (equally: does the teammates' part of a run carry forward less than his
own part)? Made-up points only; opens nothing real."""

from __future__ import annotations

import common as C
import numpy as np
import polars as pl

c = pl.col
K = 200
RHO = 0.0


def slope(p, rows, seed):
    """The gap's slope beside the whole run: (point, 2.5%), teams resampled."""
    p = p.filter(rows)
    s = p["whole"].to_numpy() * p["runs"].to_numpy() / (p["runs"].to_numpy() + K)
    g = p["gap"].to_numpy() * p["neff"].to_numpy() / (p["neff"].to_numpy() + K)
    y, w = p["y"].to_numpy(), p["n1"].to_numpy().astype(float)
    T = p["target"].to_numpy()
    D = np.column_stack([(T == t).astype(float) for t in np.unique(T)] + [s, g])
    ids, inv = np.unique(p["team"].to_numpy(), return_inverse=True)
    XX = np.zeros((len(ids), D.shape[1], D.shape[1]))
    Xy = np.zeros((len(ids), D.shape[1]))
    for j in range(len(ids)):
        m = inv == j
        XX[j] = (D[m] * w[m, None]).T @ D[m]
        Xy[j] = (D[m] * w[m, None]).T @ y[m]
    pick = np.random.default_rng(seed).integers(0, len(ids), (1000, len(ids)))
    counts = np.stack([np.bincount(r, minlength=len(ids)) for r in pick])
    boot = np.linalg.solve(np.einsum("bj,jkl->bkl", counts, XX) + 1e-9 * np.eye(D.shape[1]), np.einsum("bj,jk->bk", counts, Xy)[..., None])
    return np.linalg.solve(XX.sum(0), Xy.sum(0))[-1], float(np.quantile(boot[:, -1, 0], 0.025))


def main() -> None:
    x = C.runs()
    st = C.stints(x)
    sd_play = float(x["res"].std())
    n = st["n"].to_numpy().astype(float)
    pid_i = np.unique(st["pid"].to_numpy(), return_inverse=True)[1]
    teams = sorted(st["team"].unique().to_list())
    ti = np.array([teams.index(t) for t in st["team"]])
    si = st["season"].to_numpy() - C.SEASONS[0]
    # the worlds where the forecast's true gain is about 1%, 2% and 3% (planted.txt), and nothing
    worlds = [("nothing", 0.05, 0.0), ("1%", 0.05, 0.066), ("1% (spread backs)", 0.07, 0.047),
              ("2%", 0.07, 0.064), ("3%", 0.07, 0.095)]  # fmt: skip
    for name, sd_back, sd_team in worlds:
        hit = {"all": [], "movers": []}
        for i in range(400):
            rng = np.random.default_rng(9000 + i)
            back = rng.normal(0, sd_back, pid_i.max() + 1)
            u = rng.normal(0, 1, (len(C.SEASONS), len(teams)))
            mean = back[pid_i] + sd_team * u[si, ti] + rng.normal(0, sd_play, len(n)) / np.sqrt(n)
            total = pl.Series(mean * n)
            p = C.pairs(C.seasons_of(st.with_columns(epa=total, res=total)))
            hit["all"].append(slope(p, pl.lit(True), i)[1] > 0)
            hit["movers"].append(slope(p, c("moved"), i)[1] > 0)
        print(f"planted {name:18s} (back sd {sd_back}, team sd {sd_team}): found, all backs {np.mean(hit['all']):.0%}, "
              f"movers {np.mean(hit['movers']):.0%}", flush=True)


if __name__ == "__main__":
    main()
