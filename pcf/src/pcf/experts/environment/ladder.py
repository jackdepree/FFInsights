"""Environment's walk-forward and its scores (decision 0057).

- `walk`: each test season fit on every earlier season (the brief: "fit on earlier seasons"),
  so a row is forecast only by a model that never saw its season. No random splitters.
- `gain`: the share of the rung below's squared error removed, with a 90% interval from 1,000
  resamples of whole weeks (VALIDATION §4); `by_season` gives it per test season (W13).
- `shuffle_conditions`: the shuffled-weather null. Each game's conditions move together to
  another game in the same month and roof (dome or not), so the copies keep the calendar's and
  the roof's mix; a team-game takes its game's shuffled conditions, with its side's rest.
- `normal_ranges` and `range_score`: q10, q50 and q90 from a normal around the forecast, with a
  constant spread or one that moves with the conditions; the range score is the mean pinball
  loss over the three (lower is better).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

from pcf.experts.environment.data import design

c = pl.col
Z90 = 1.2815515655446004
DRAWS = 1000
QS = (0.1, 0.5, 0.9)
BANDS = ((10, 15), (15, 20), (20, None))  # wind under 10 mph is the base


def ols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    A = np.column_stack([np.ones(len(y)), X]) if X.size else np.ones((len(y), 1))
    return np.linalg.lstsq(A, y, rcond=None)[0]


def ols_predict(b: np.ndarray, X: np.ndarray) -> np.ndarray:
    A = np.column_stack([np.ones(len(X)), X]) if X.size else np.ones((len(X), 1))
    return A @ b


def robust_cov(X: np.ndarray, y: np.ndarray, b: np.ndarray) -> np.ndarray:
    """HC1 covariance of an OLS fit (with its intercept first)."""
    A = np.column_stack([np.ones(len(y)), X])
    e = y - A @ b
    inv = np.linalg.pinv(A.T @ A)
    return inv @ (A.T * e**2) @ A @ inv * len(y) / max(len(y) - A.shape[1], 1)


def with_bands(x: pl.DataFrame, prefix: str = "") -> pl.DataFrame:
    """Wind in bands (under 10, 10-15, 15-20, 20+) and wind x rain, beside the other conditions."""
    w = c(f"{prefix}wind")
    cols = []
    for lo, hi in BANDS:
        e = (w >= lo) if hi is None else ((w >= lo) & (w < hi))
        cols.append(e.cast(pl.Float64).fill_null(0.0).alias(f"wind_{lo}"))
    cols.append((w * c(f"{prefix}precip")).fill_null(0.0).alias("wind_x_precip"))
    return x.with_columns(cols)


BAND_X = tuple(f"wind_{lo}" for lo, _ in BANDS) + ("wind_x_precip",)


@dataclass
class Fit:
    kind: str  # "ols" or "trees"
    cols: tuple[str, ...]
    beta: np.ndarray | None = None
    cov: np.ndarray | None = None
    trees: HistGradientBoostingRegressor | None = None
    sigma: float = float("nan")
    var_beta: np.ndarray | None = None  # the conditional spread's fit (squared residuals)


def fit(
    x: pl.DataFrame,
    y: np.ndarray,
    cols: Sequence[str],
    kind: str = "ols",
    seed: int = 0,
    var_cols: Sequence[str] = (),
) -> Fit:
    X = design(x, cols) if cols else np.zeros((len(y), 0))
    if kind == "trees":
        m = HistGradientBoostingRegressor(
            max_iter=150, learning_rate=0.05, max_leaf_nodes=15, random_state=seed
        ).fit(X, y)
        e = y - m.predict(X)
        f = Fit(kind, tuple(cols), trees=m)
    else:
        b = ols(X, y)
        e = y - ols_predict(b, X)
        f = Fit(kind, tuple(cols), beta=b, cov=robust_cov(X, y, b) if cols else None)
    f.sigma = float(np.sqrt(np.mean(e**2)))
    if var_cols:
        V = design(x, var_cols)
        f.var_beta = ols(V, e**2)
    return f


def predict(f: Fit, x: pl.DataFrame) -> np.ndarray:
    X = design(x, f.cols) if f.cols else np.zeros((x.height, 0))
    return f.trees.predict(X) if f.kind == "trees" else ols_predict(f.beta, X)


def spread(f: Fit, x: pl.DataFrame, var_cols: Sequence[str] = ()) -> np.ndarray:
    """Each row's standard deviation: constant, or from the squared residuals' fit (floored at
    half the constant)."""
    if not var_cols or f.var_beta is None:
        return np.full(x.height, f.sigma)
    v = ols_predict(f.var_beta, design(x, var_cols))
    return np.sqrt(np.maximum(v, (0.5 * f.sigma) ** 2))


def walk(
    x: pl.DataFrame,
    y: str,
    cols: Sequence[str],
    test: Sequence[int],
    *,
    offset: str | None = None,
    kind: str = "ols",
    seed: int = 0,
    var_cols: Sequence[str] = (),
    transform: Callable[[pl.DataFrame, int], pl.DataFrame] | None = None,
    tax_cols: Sequence[str] = (),
) -> pl.DataFrame:
    """Walk-forward forecasts of `y` for each `test` season, fit on every earlier season. With
    `offset`, the model forecasts `y - offset` and the offset is added back (the close). Returns
    the test rows' keys (game_id, team where present), season, week, y, mean and sd.
    `transform(test_rows, season)` changes the test rows' inputs only (the forecast's error).
    `tax_cols` (a linear fit's columns): each row's tax, their summed contribution, and its
    standard error from the fit's robust covariance (`tax`, `tax_se`), plus the fit's
    `train_end` (the last training kickoff)."""
    keys = [k for k in ("game_id", "team") if k in x.columns]
    out = []
    for s in test:
        tr = x.filter(c("season") < s)
        te = x.filter(c("season") == s)
        if te.is_empty() or tr.is_empty():
            continue
        if transform is not None:
            te = transform(te, s)
        off_tr = tr[offset].to_numpy() if offset else 0.0
        off_te = te[offset].to_numpy() if offset else 0.0
        f = fit(tr, tr[y].to_numpy() - off_tr, cols, kind, seed, var_cols)
        mean = predict(f, te) + off_te
        rows = te.select(*keys, "season", "week").with_columns(
            y=te[y],
            mean=pl.Series(mean),
            sd=pl.Series(spread(f, te, var_cols)),
            train_end=pl.lit(tr["kickoff"].max()) if "kickoff" in tr.columns else pl.lit(None),
        )
        if tax_cols and f.kind == "ols":
            idx = [1 + list(cols).index(k) for k in tax_cols]
            Xt = design(te, tax_cols)
            b = f.beta[idx]
            V = f.cov[np.ix_(idx, idx)]
            se = np.sqrt(np.einsum("ij,jk,ik->i", Xt, V, Xt))
            rows = rows.with_columns(tax=pl.Series(Xt @ b), tax_se=pl.Series(se))
        out.append(rows)
    return pl.concat(out)


@dataclass
class Gain:
    share: float
    lo: float
    hi: float
    rows: int

    def clear(self) -> bool:
        return self.lo > 0

    def fmt(self) -> str:
        return f"{100 * self.share:+.2f}% (90%: {100 * self.lo:+.2f}% to {100 * self.hi:+.2f}%; {self.rows:,} rows)"


def _joined(new: pl.DataFrame, base: pl.DataFrame, rows: pl.Series | None = None) -> pl.DataFrame:
    keys = [k for k in ("game_id", "team") if k in new.columns]
    j = new.select(*keys, "season", "week", "y", "mean").join(
        base.select(*keys, base_mean="mean"), on=keys, how="inner"
    )
    if rows is not None:
        j = j.filter(c("game_id").is_in(rows.implode()))
    return j.drop_nulls(["y", "mean", "base_mean"])


def gain(
    new: pl.DataFrame,
    base: pl.DataFrame,
    rows: pl.Series | None = None,
    seed: int = 0,
    draws: int = DRAWS,
) -> Gain:
    """The share of `base`'s squared error that `new` removes, on the same rows (`rows`: only
    these game_ids), with a 90% interval from resampled weeks."""
    j = _joined(new, base, rows)
    if j.is_empty():
        return Gain(float("nan"), float("nan"), float("nan"), 0)
    e1 = (j["y"] - j["mean"]).to_numpy() ** 2
    e0 = (j["y"] - j["base_mean"]).to_numpy() ** 2
    wk = (j["season"] * 100 + j["week"]).to_numpy()
    u, inv = np.unique(wk, return_inverse=True)
    a, b = np.bincount(inv, e1), np.bincount(inv, e0)
    idx = np.random.default_rng(seed).integers(0, len(u), (draws, len(u)))
    boot = 1 - a[idx].sum(1) / b[idx].sum(1)
    return Gain(
        float(1 - e1.sum() / e0.sum()),
        float(np.quantile(boot, 0.05)),
        float(np.quantile(boot, 0.95)),
        len(j),
    )


def by_season(
    new: pl.DataFrame, base: pl.DataFrame, rows: pl.Series | None = None
) -> dict[int, float]:
    j = _joined(new, base, rows)
    out = {}
    for (s,), d in j.group_by("season"):
        e1 = ((d["y"] - d["mean"]) ** 2).sum()
        e0 = ((d["y"] - d["base_mean"]) ** 2).sum()
        out[int(s)] = float(1 - e1 / e0) if e0 else float("nan")
    return dict(sorted(out.items()))


def shuffle_conditions(g: pl.DataFrame, cols: Sequence[str], seed: int) -> pl.DataFrame:
    """`g` (one row a game) with `cols` permuted together among games in the same month and
    roof, so the copy has no weather signal but the same calendar and roof mix."""
    rng = np.random.default_rng(seed)
    g = g.with_row_index("_i")
    perm = np.arange(g.height)
    for _, d in g.group_by("month", "dome"):
        i = d["_i"].to_numpy()
        perm[i] = rng.permutation(i)
    moved = g.select(cols)[perm]
    return g.drop(*cols, "_i").hstack(moved).select(g.drop("_i").columns)


def normal_ranges(rows: pl.DataFrame) -> pl.DataFrame:
    return rows.with_columns(
        q10=c("mean") - Z90 * c("sd"), q50=c("mean"), q90=c("mean") + Z90 * c("sd")
    )


def range_score(rows: pl.DataFrame) -> float:
    """The mean pinball loss over q10, q50 and q90 (points; lower is better)."""
    r = normal_ranges(rows)
    y = r["y"].to_numpy()
    out = []
    for q, col in zip(QS, ("q10", "q50", "q90"), strict=True):
        d = y - r[col].to_numpy()
        out.append(np.mean(np.maximum(q * d, (q - 1) * d)))
    return float(np.mean(out))


def range_gain(new: pl.DataFrame, base: pl.DataFrame, seed: int = 0) -> Gain:
    """The share of `base`'s range score `new` removes, with a 90% interval from resampled weeks."""
    keys = [k for k in ("game_id", "team") if k in new.columns]
    a, b = normal_ranges(new), normal_ranges(base)

    def loss(r: pl.DataFrame) -> np.ndarray:
        y = r["y"].to_numpy()
        tot = np.zeros(len(y))
        for q, col in zip(QS, ("q10", "q50", "q90"), strict=True):
            d = y - r[col].to_numpy()
            tot += np.maximum(q * d, (q - 1) * d)
        return tot / 3

    j = (
        a.select(*keys, "season", "week")
        .with_columns(la=pl.Series(loss(a)))
        .join(b.select(*keys).with_columns(lb=pl.Series(loss(b))), on=keys)
    )
    wk = (j["season"] * 100 + j["week"]).to_numpy()
    u, inv = np.unique(wk, return_inverse=True)
    A, B = np.bincount(inv, j["la"].to_numpy()), np.bincount(inv, j["lb"].to_numpy())
    idx = np.random.default_rng(seed).integers(0, len(u), (DRAWS, len(u)))
    boot = 1 - A[idx].sum(1) / B[idx].sum(1)
    return Gain(
        float(1 - A.sum() / B.sum()),
        float(np.quantile(boot, 0.05)),
        float(np.quantile(boot, 0.95)),
        j.height,
    )


def coverage(rows: pl.DataFrame) -> float:
    r = normal_ranges(rows)
    return float(((r["y"] >= r["q10"]) & (r["y"] <= r["q90"])).mean())
