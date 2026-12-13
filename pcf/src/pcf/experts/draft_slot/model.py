"""The ladder (rule k): position-by-career-year means, a log-pick line, a shrunk flexible curve,
and boosted trees. Each takes training rows and test rows and returns predictions of relative
usage. Rungs 2 and 3 tune on an inner walk-forward over the training classes only.
"""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

from pcf.experts.draft_slot.data import GROUPS

c = pl.col
CAP = 1.5
KNOTS = (8, 16, 32, 48, 64, 100, 135, 170, 220)  # picks where the curve may bend
LAMBDAS = (0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0)
TREE_GRID = tuple(
    {"max_depth": d, "max_iter": n, "learning_rate": 0.03, "min_samples_leaf": leaf}
    for d in (2, 3)
    for n in (150, 300)
    for leaf in (40, 100)
)
INNER = 3  # inner test classes


def _clip(p: np.ndarray) -> np.ndarray:
    return np.clip(p, 0.0, CAP)


def mean_rung(train: pl.DataFrame, test: pl.DataFrame) -> np.ndarray:
    """Rung 0: the mean relative usage of the position group in that career year."""
    m = train.group_by("group", "k").agg(p=c("rel").mean())
    years = train.group_by("k").agg(py=c("rel").mean())
    out = test.select("group", "k").join(m, on=["group", "k"], how="left", maintain_order="left")
    out = out.join(years, on="k", how="left", maintain_order="left")
    return out.select(c("p").fill_null(c("py")))["p"].to_numpy().copy()


def _basics(d: pl.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    lp = np.log(d["pick"].to_numpy().astype(float))
    g = d["group"].to_numpy()
    groups = np.column_stack([(g == x).astype(float) for x in GROUPS])
    k = d["k"].to_numpy()
    years = np.column_stack([(k == y).astype(float) for y in (2, 3, 4)])
    return lp, groups, years


def _linear_x(d: pl.DataFrame, vac: bool) -> np.ndarray:
    lp, groups, years = _basics(d)
    cols = [np.ones(d.height), lp, groups[:, 1:], years]
    if vac:
        cols.append(d["vac"].to_numpy())
    return np.column_stack(cols)


def linear_rung(train: pl.DataFrame, test: pl.DataFrame, vac: bool = False) -> np.ndarray:
    """Rung 1: log pick, position levels and career year."""
    b = np.linalg.lstsq(_linear_x(train, vac), train["rel"].to_numpy(), rcond=None)[0]
    return _clip(_linear_x(test, vac) @ b)


def _structured_x(d: pl.DataFrame, slopes: bool, vac: bool) -> tuple[np.ndarray, np.ndarray]:
    """(free columns, shrunk columns)."""
    lp, groups, years = _basics(d)
    hinge = np.column_stack([np.maximum(0.0, lp - np.log(k)) for k in KNOTS])
    free = [np.ones(d.height), lp, groups[:, 1:], years]
    if vac:
        free.append(d["vac"].to_numpy())
    shrunk = [hinge]
    for j in range(years.shape[1]):  # the curve by career year
        shrunk.append(years[:, [j]] * np.column_stack([lp, hinge]))
    for j in range(groups.shape[1]):
        if slopes:  # position x pick (H217)
            shrunk.append(groups[:, [j]] * (lp[:, None] - np.log(64)))
        shrunk.append(groups[:, [j]] * years)  # position growth (H219, I739)
    return np.column_stack(free), np.column_stack(shrunk)


def _ridge(xf: np.ndarray, xs: np.ndarray, y: np.ndarray, sd: np.ndarray, lam: float) -> np.ndarray:
    x = np.column_stack([xf, xs / sd])
    pen = np.r_[np.zeros(xf.shape[1]), np.full(xs.shape[1], lam)]
    return np.linalg.solve(x.T @ x + np.diag(pen + 1e-8), x.T @ y)


def inner_folds(train: pl.DataFrame) -> list[tuple[np.ndarray, np.ndarray]]:
    """Walk-forward inside the training rows: for each of the last `INNER` classes, fit on rows
    of seasons before it and predict its rows."""
    cls, season = train["cls"].to_numpy(), train["season"].to_numpy()
    out = []
    for s in sorted(np.unique(cls))[-INNER:]:
        fit, te = np.flatnonzero(season < s), np.flatnonzero(cls == s)
        if len(fit) >= 200 and len(te):
            out.append((fit, te))
    return out


def structured_rung(
    train: pl.DataFrame, test: pl.DataFrame, slopes: bool = True, vac: bool = False
) -> np.ndarray:
    """Rung 2: a flexible pick curve by career year, position slopes and growth, each shrunk
    toward the pooled curve by one ridge strength chosen inside the training rows."""
    xf, xs = _structured_x(train, slopes, vac)
    y = train["rel"].to_numpy()
    sd = xs.std(0)
    sd[sd < 1e-9] = 1.0
    folds = inner_folds(train)
    best, best_err = 10.0, np.inf
    for lam in LAMBDAS if folds else ():
        err = 0.0
        for fit, te in folds:
            b = _ridge(xf[fit], xs[fit], y[fit], sd, lam)
            p = _clip(np.column_stack([xf[te], xs[te] / sd]) @ b)
            err += float(((y[te] - p) ** 2).sum())
        if err < best_err:
            best, best_err = lam, err
    b = _ridge(xf, xs, y, sd, best)
    tf, ts = _structured_x(test, slopes, vac)
    return _clip(np.column_stack([tf, ts / sd]) @ b)


def _tree_x(d: pl.DataFrame, vac: bool) -> np.ndarray:
    code = {g: i for i, g in enumerate(GROUPS)}
    cols = [
        d["pick"].to_numpy(),
        d["round"].to_numpy(),
        np.array([code[g] for g in d["group"].to_list()]),
        d["k"].to_numpy(),
    ]
    if vac:
        cols.append(d["vac"].to_numpy())
    return np.column_stack(cols).astype(float)


def _tree(params: dict, x: np.ndarray, y: np.ndarray) -> HistGradientBoostingRegressor:
    mono = [-1, -1] + [0] * (x.shape[1] - 2)
    cat = [False, False, True] + [False] * (x.shape[1] - 3)
    return HistGradientBoostingRegressor(
        early_stopping=False, monotonic_cst=mono, categorical_features=cat, **params
    ).fit(x, y)


def trees_rung(train: pl.DataFrame, test: pl.DataFrame, vac: bool = False) -> np.ndarray:
    """Rung 3: gradient boosting, a later pick never forecast higher than an earlier one."""
    x, y = _tree_x(train, vac), train["rel"].to_numpy()
    folds = inner_folds(train)
    best, best_err = TREE_GRID[0], np.inf
    for params in TREE_GRID if folds else ():
        err = sum(
            float(((y[te] - _tree(params, x[fit], y[fit]).predict(x[te])) ** 2).sum())
            for fit, te in folds
        )
        if err < best_err:
            best, best_err = params, err
    return _clip(_tree(best, x, y).predict(_tree_x(test, vac)))


RUNGS = {
    "0-baseline": mean_rung,
    "1-linear": linear_rung,
    "2-structured": structured_rung,
    "3-trees": trees_rung,
}
