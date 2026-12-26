"""Whose doing is an outcome? Three tools for splitting play outcomes among the people involved.

- `expected_from_earlier`: the outcome's average in a row's situation, learned from earlier seasons.
- `Shares`: several crossed random effects fitted together by restricted likelihood, so each
  person is judged by what happens when he changes and the others stay; draws give ranges for
  each one's share of the lasting difference (moved from the "who earns a run" look, H368).
- `residualize`: take several sets of fixed effects out of a column, for within-group slopes.

Nothing football-specific: the caller picks the outcome, the cells and the groups.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl
from scipy import linalg, optimize, sparse

c = pl.col


def expected_from_earlier(
    rows: pl.DataFrame,
    value: str,
    levels: Sequence[Sequence[str]],
    seasons: Sequence[int],
    pull: float = 50.0,
    season: str = "season",
) -> pl.DataFrame:
    """The rows of `seasons` with `expected`: the average of `value` over strictly earlier seasons
    in the row's cell. `levels` go coarse to fine; each cell is pulled toward the level above by
    `pull` rows, the first toward the average of everything earlier."""
    out = []
    for s in seasons:
        past = rows.filter(c(season) < s)
        now = rows.filter(c(season) == s)
        if past.height == 0:
            raise ValueError(f"no earlier season to learn {s} from")
        now = now.with_columns(expected=pl.lit(float(past[value].mean())))
        for cols in levels:
            cells = past.group_by(list(cols)).agg(total=c(value).sum(), n=pl.len())
            now = (
                now.join(cells, on=list(cols), how="left", maintain_order="left", nulls_equal=True)
                .with_columns(
                    expected=(c("total").fill_null(0) + pull * c("expected"))
                    / (c("n").fill_null(0) + pull)
                )
                .drop("total", "n")
            )
        out.append(now)
    return pl.concat(out)


def one_hot(values: np.ndarray) -> sparse.csr_matrix:
    u, i = np.unique(values, return_inverse=True)
    return sparse.csr_matrix((np.ones(len(i)), (np.arange(len(i)), i)), shape=(len(i), len(u)))


def members(lists: Sequence[Sequence[str]], rare: int = 0) -> sparse.csr_matrix:
    """A row-by-person matrix for rows with several people; those under `rare` rows are one."""
    row = np.repeat(np.arange(len(lists)), [len(v) for v in lists])
    flat = np.array([x for v in lists for x in v])
    j = np.unique(pooled(flat, rare), return_inverse=True)[1]
    return sparse.csr_matrix((np.ones(len(j)), (row, j)), shape=(len(lists), j.max() + 1))


def pooled(values: np.ndarray, rare: int) -> np.ndarray:
    """Values seen under `rare` times become one value, "rare"."""
    _, i, n = np.unique(values, return_inverse=True, return_counts=True)
    return np.where(n[i] < rare, "rare", values)


class Shares:
    """y = fixed effects + crossed random effects + luck, fitted by restricted likelihood.

    `parts` are row-by-level matrices, one per random effect; `fixed` is the fixed-effect matrix
    (full rank). A standard deviation is in units of the luck's."""

    def __init__(
        self, parts: Sequence[sparse.spmatrix], fixed: sparse.spmatrix, y: np.ndarray
    ) -> None:
        self.parts = [sparse.csr_matrix(z) for z in parts]
        self.n = self.parts[0].shape[0]
        # how much one unit of a part's variance moves rows apart
        self.k = np.array(
            [
                np.asarray(z.multiply(z).sum(1)).mean() - (np.asarray(z.mean(0)) ** 2).sum()
                for z in self.parts
            ]
        )
        self.W = sparse.hstack([fixed, *self.parts]).tocsr()
        self.p = fixed.shape[1]
        self.C = (self.W.T @ self.W).toarray()
        self.at = np.repeat(np.arange(len(self.parts)), [z.shape[1] for z in self.parts])
        self.set(y)

    def set(self, y: np.ndarray) -> Shares:
        self.y, self.b, self.yy = y, self.W.T @ y, y @ y
        return self

    def solve(self, sd: np.ndarray) -> tuple[float, float]:
        """(-2 log restricted likelihood, the luck's variance) at these standard deviations."""
        d = np.maximum(np.abs(sd), 1e-4)[self.at]
        A = self.C.copy()
        i = np.arange(self.p, len(A))
        A[i, i] += 1 / d**2
        j = np.arange(self.p)
        A[j, j] += 1e-6
        L = linalg.cholesky(A, lower=True, overwrite_a=True, check_finite=False)
        h = linalg.solve_triangular(L, self.b, lower=True, check_finite=False)
        s2 = (self.yy - h @ h) / (self.n - self.p)
        f = (self.n - self.p) * np.log(s2) + 2 * np.log(np.diag(L)).sum() + 2 * np.log(d).sum()
        return float(f), float(s2)

    def best(self, start: np.ndarray | None = None, evaluations: int = 250) -> np.ndarray:
        x0 = np.full(len(self.parts), 0.03) if start is None else np.asarray(start, float)
        r = optimize.minimize(
            lambda x: self.solve(x)[0],
            x0,
            method="Nelder-Mead",
            options={
                "maxfev": evaluations,
                "xatol": 1e-3,
                "fatol": 0.02,
                "initial_simplex": np.vstack([x0, x0 + np.diag(x0 * 0.6)]),
            },
        )
        return np.abs(r.x)

    def draws(self, x: np.ndarray, n: int, seed: int = 0) -> tuple[np.ndarray, float]:
        """Metropolis draws of the standard deviations (flat prior), the step tuned while the
        first fifth burns in; returns the kept draws and the share of steps accepted after it."""
        rg = np.random.default_rng(seed)
        cur = self.solve(x)[0]
        base, scale = np.maximum(x, 0.01), 0.3
        out, ok, burn = [], 0, n // 5
        for i in range(n):
            y = np.abs(x + rg.normal(0, base * scale))
            f = self.solve(y)[0]
            took = np.log(rg.random()) < (cur - f) / 2
            if took:
                x, cur = y, f
            if i < burn:
                scale *= np.exp((0.3 if took else -0.13) * 0.2)
            else:
                ok += took
                out.append(x)
        return np.array(out), ok / max(n - burn, 1)

    def variances(self, sd: np.ndarray) -> np.ndarray:
        """Each part's lasting variance in units of the luck's (rows of draws stay rows)."""
        return np.atleast_2d(sd) ** 2 * self.k

    def shares(self, sd: np.ndarray, among: Sequence[int]) -> np.ndarray:
        v = self.variances(sd)[:, list(among)]
        return v / v.sum(1, keepdims=True)


def residualize(
    x: np.ndarray, groups: Sequence[np.ndarray], tol: float = 1e-8, rounds: int = 500
) -> np.ndarray:
    """`x` with every set of fixed effects in `groups` (integer codes) taken out, by alternating
    projections. A slope of y on a residualized x is then the slope within all the groups."""
    r = np.asarray(x, float).copy()
    counts = [np.maximum(np.bincount(g), 1) for g in groups]
    for _ in range(rounds):
        moved = 0.0
        for g, n in zip(groups, counts, strict=True):
            m = np.bincount(g, weights=r, minlength=len(n)) / n
            r -= m[g]
            moved = max(moved, float(np.abs(m).max()))
        if moved < tol:
            break
    return r
