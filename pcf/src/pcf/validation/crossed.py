"""Splitting a number between two owners (a passer and a receiver, a quarterback and a coach).

Shared by night batch N29. Frames in, numbers out: nothing here reads files. The caller passes
only the rows it may know (earlier seasons), so these hold no time rule of their own.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

c = pl.col


def crossed_effects(
    cells: pl.DataFrame, a: str, b: str, n: str, excess: str, ridge_a: float, ridge_b: float
) -> dict:
    """The `b` owners' effects per unit of `n` with the `a` owners' own effects taken out (a
    ridge with one effect per owner). `excess` is each cell's total above the expected amount."""
    au, ai = np.unique(cells[a].to_numpy(), return_inverse=True)
    bu, bi = np.unique(cells[b].to_numpy(), return_inverse=True)
    t = cells[n].to_numpy().astype(float)
    e = cells[excess].to_numpy().astype(float)
    w = np.zeros((len(au), len(bu)))
    np.add.at(w, (ai, bi), t)
    da, db = w.sum(1) + ridge_a, w.sum(0) + ridge_b
    lhs = np.diag(db) - w.T @ (w / da[:, None])
    rhs = np.bincount(bi, e, len(bu)) - w.T @ (np.bincount(ai, e, len(au)) / da)
    return dict(zip(bu.tolist(), np.linalg.solve(lhs, rhs).tolist(), strict=True))


def pair_parts(
    rows: pl.DataFrame, a: str, b: str, season: str, value: str
) -> dict[str, np.ndarray]:
    """Products of adjacent seasons' values, in three groups: the same pair twice, the same `a`
    with another `b`, the same `b` with another `a`. `value` should average 0 within a season."""
    x = rows.select(a=c(a), b=c(b), s=c(season), v=c(value))
    nxt = x.select(a2=c("a"), b2=c("b"), s=c("s") - 1, v2=c("v"))
    same_a = x.join(nxt, left_on=["a", "s"], right_on=["a2", "s"])
    same_b = x.join(nxt, left_on=["b", "s"], right_on=["b2", "s"])
    prod = (c("v") * c("v2")).alias("p")
    pair = same_a.filter(c("b") == c("b2")).select("a", "b", prod)
    only_a = same_a.filter(c("b") != c("b2")).select("a", "b", prod)
    only_b = same_b.filter(c("a") != c("a2")).select("a", "b", prod)
    return {"pair": pair, "a_only": only_a, "b_only": only_b}


def pair_variance(
    rows: pl.DataFrame, a: str, b: str, season: str, value: str, draws: int = 0, seed: int = 0
) -> dict:
    """The variance of the pair's own part: cov(same pair) - cov(same a, new b) - cov(same b,
    new a), from adjacent seasons. With `draws`, a 90% interval from resampling the `a` owners."""
    parts = pair_parts(rows, a, b, season, value)
    owners = sorted(set(rows[a].to_list()))
    index = {k: i for i, k in enumerate(owners)}
    sums, counts = np.zeros((3, len(owners))), np.zeros((3, len(owners)))
    for j, key in enumerate(("pair", "a_only", "b_only")):
        f = parts[key]
        i = np.array([index[k] for k in f["a"].to_list()], dtype=int)
        sums[j] = np.bincount(i, f["p"].to_numpy().astype(float), len(owners))
        counts[j] = np.bincount(i, minlength=len(owners))

    def stat(w: np.ndarray) -> float:
        m = (sums @ w) / (counts @ w)
        return float(m[0] - m[1] - m[2])

    one = np.ones(len(owners))
    cov = (sums @ one) / (counts @ one)
    out = {
        "pair_var": stat(one),
        "cov_pair": float(cov[0]),
        "cov_a_only": float(cov[1]),
        "cov_b_only": float(cov[2]),
        "n_pair": int(counts[0].sum()),
        "n_a_only": int(counts[1].sum()),
        "n_b_only": int(counts[2].sum()),
    }
    if draws:
        rng = np.random.default_rng(seed)
        w = rng.multinomial(len(owners), np.full(len(owners), 1 / len(owners)), size=draws)
        boot = [stat(x) for x in w]
        out["lo90"], out["hi90"] = (float(q) for q in np.nanquantile(boot, [0.05, 0.95]))
    return out


def earlier_expected(
    rows: pl.DataFrame,
    value: str,
    levels: Sequence[Sequence[str]],
    seasons: Sequence[int],
    season: str = "season",
    min_n: int = 30,
) -> pl.DataFrame:
    """The rows of `seasons` with `expected`: the mean of `value` in the row's cell over earlier
    seasons only. `levels` run from the finest set of keys to the coarsest; a cell with fewer than
    `min_n` earlier rows falls to the next, and the last resort is the earlier seasons' mean."""
    out = []
    for s in seasons:
        past = rows.filter(c(season) < s)
        now = rows.filter(c(season) == s)
        if past.height == 0 or now.height == 0:
            continue
        cols = []
        for k, keys in enumerate(levels):
            cell = past.group_by(list(keys)).agg(c(value).mean().alias(f"_m{k}"), _n=pl.len())
            cell = cell.filter(c("_n") >= min_n).drop("_n")
            now = now.join(cell, on=list(keys), how="left", maintain_order="left")
            cols.append(f"_m{k}")
        now = now.with_columns(expected=pl.coalesce(*cols, pl.lit(past[value].mean())))
        out.append(now.drop(cols))
    return pl.concat(out)


def real_share(successes: np.ndarray, trials: np.ndarray) -> float:
    """The share of the spread of rates that isn't binomial sampling luck: 1 - mean sampling
    variance / observed variance (below 0 means luck alone spreads them more than was seen)."""
    k, n = np.asarray(successes, float), np.asarray(trials, float)
    p = k / n
    pooled = k.sum() / n.sum()
    luck = np.mean(pooled * (1 - pooled) / n)
    return float(1 - luck / np.var(p, ddof=1))
