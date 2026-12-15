# ruff: noqa: E501
"""war's tests: a new column's partial r beyond the rungs below (resampled by cluster from
per-cluster cross-products), walk-forward least squares on earlier seasons, and shuffles."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

c = pl.col


def _design(df: pl.DataFrame, base: Sequence[str], side: bool) -> np.ndarray:
    cols = [np.ones(df.height)]
    if side:
        cols.append((df["side"] == "o").to_numpy().astype(float))
    cols += [df[b].to_numpy().astype(float) for b in base]
    return np.column_stack(cols)


def _partial_from(S: np.ndarray, k: int, p: int) -> np.ndarray:
    """S: cross-products of [base (k columns), adds (p), y]. Partial r of y with each add given
    base (and the other adds are ignored): one value per add."""
    A = S[..., :k, :k]
    B = S[..., :k, k:]
    C = S[..., k:, k:]
    R = C - np.swapaxes(B, -1, -2) @ np.linalg.pinv(A) @ B
    y = p
    d = np.diagonal(R, axis1=-1, axis2=-2)
    return R[..., :p, y] / np.sqrt(d[..., :p] * d[..., y : y + 1])


def partial(
    df: pl.DataFrame,
    base: Sequence[str],
    add: str,
    y: str = "uvg",
    cluster: str = "team",
    nb: int = 2000,
    side: bool = True,
    seed: int = 1,
) -> tuple[float, float, float]:
    """(partial r, 5%, 95%) of `add` with `y` given `base` (and the side), clusters resampled."""
    d = df.drop_nulls([y, add, *base])
    X = _design(d, base, side and d["side"].n_unique() > 1)
    M = np.column_stack([X, d[add].to_numpy().astype(float), d[y].to_numpy().astype(float)])
    k = X.shape[1]
    ids = d[cluster].cast(pl.String).to_numpy()
    uniq, inv = np.unique(ids, return_inverse=True)
    S = np.zeros((len(uniq), M.shape[1], M.shape[1]))
    for i in range(len(uniq)):
        Mi = M[inv == i]
        S[i] = Mi.T @ Mi
    point = float(_partial_from(S.sum(0), k, 1)[0])
    if not nb:
        return point, float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(len(uniq), np.full(len(uniq), 1 / len(uniq)), size=nb)
    boot = _partial_from(np.einsum("bi,ijk->bjk", counts, S), k, 1)[:, 0]
    return point, float(np.percentile(boot, 5)), float(np.percentile(boot, 95))


def walk_forward(
    df: pl.DataFrame,
    cols: Sequence[str],
    tests: Sequence[int],
    y: str = "uvg",
    side: bool = True,
    min_rows: int = 200,
) -> pl.DataFrame:
    """Least squares on seasons before each test season; adds `pred` (null where not fit)."""
    pred = np.full(df.height, np.nan)
    season = df["season"].to_numpy()
    X = _design(df, cols, side)
    t = df[y].to_numpy()
    for s in tests:
        tr, te = season < s, season == s
        if tr.sum() >= min_rows and te.any():
            b = np.linalg.lstsq(X[tr], t[tr], rcond=None)[0]
            pred[te] = X[te] @ b
    return df.with_columns(pred=pl.Series(pred).fill_nan(None))


def error_gain(
    a: pl.DataFrame,
    b: pl.DataFrame,
    y: str = "uvg",
    cluster: str = "team",
    nb: int = 2000,
    seed: int = 2,
) -> tuple[float, float, float]:
    """(share of squared error `b` removes from `a`, 5%, 95%) on rows both forecast."""
    d = a.select(cluster, y, pa="pred").with_columns(pb=b["pred"]).drop_nulls(["pa", "pb"])
    g = (
        d.group_by(cluster)
        .agg(ea=((c(y) - c("pa")) ** 2).sum(), eb=((c(y) - c("pb")) ** 2).sum())
        .sort(cluster)
    )
    ea, eb = g["ea"].to_numpy(), g["eb"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(ea), (nb, len(ea)))
    boot = 1 - eb[idx].sum(1) / ea[idx].sum(1)
    return (
        float(1 - eb.sum() / ea.sum()),
        float(np.percentile(boot, 5)),
        float(np.percentile(boot, 95)),
    )


def shuffled(
    df: pl.DataFrame, col: str, seed: int, within: Sequence[str] = ("season", "week", "side")
) -> pl.DataFrame:
    """`col` handed to another unit of the same season, week and side."""
    return df.with_columns(c(col).shuffle(seed=seed).over(list(within)))


def planted(df: pl.DataFrame, col: str, share: float = 0.1, y: str = "uvg") -> pl.DataFrame:
    """The target given `share` of its own sd per sd of `col` (W37)."""
    z = (c(col) - c(col).mean()) / c(col).std()
    return df.with_columns((c(y) + share * df[y].std() * z).alias(y))
