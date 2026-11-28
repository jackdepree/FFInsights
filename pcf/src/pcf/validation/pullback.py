"""The pull-back null (I188, built in aging's build; decision 0056, call 21).

A claim that labels players by kind or by a change ("two ways to decline", "a comeback", "stars
keep their jobs") can pass its own rule only because a high season is followed by a fall and a low
one by a rise. The null asks whether the label still says something **beyond what his own pulled
level and last seasons already forecast**:

1. walk forward by season: fit a weighted least squares of the outcome on the level columns
   (his pulled rate, his last seasons, anything else the claim takes as known) on earlier seasons
   only, and forecast each season's rows;
2. the leftover is the outcome less that forecast;
3. the label's effect is read twice, on the outcome (`raw`) and on the leftover (`beyond`): the
   difference in weighted means for a yes/no label, the weighted slope for a number;
4. 90% intervals from resampling players (`group`).

A claim "falls under the pull-back" when its raw effect is clear and its beyond effect isn't.

    r = pullback_null(rows, y="y", label="star", levels=["x", "l1", "l2"])
    r.verdict  # "beyond the pull-back", "the pull-back" or "no effect"
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import polars as pl

c = pl.col
DRAWS = 1000


@dataclass(frozen=True)
class Pullback:
    claim: str
    rows: int
    players: int
    raw: tuple[float, float, float]
    beyond: tuple[float, float, float]

    @staticmethod
    def _clear(t: tuple[float, float, float]) -> bool:
        return t[1] > 0 or t[2] < 0

    @property
    def verdict(self) -> str:
        if self._clear(self.beyond):
            return "beyond the pull-back"
        if self._clear(self.raw):
            return "the pull-back"
        return "no effect"

    def line(self, scale: float = 1.0, unit: str = "") -> str:
        f = lambda t: f"{t[0] * scale:+.4g}{unit} ({t[1] * scale:+.4g} to {t[2] * scale:+.4g})"  # noqa: E731
        return (f"{self.claim}: raw {f(self.raw)}; beyond his level {f(self.beyond)}; "
                f"{self.rows:,} rows, {self.players:,} players -> {self.verdict}")  # fmt: skip


def leftovers(
    df: pl.DataFrame,
    y: str,
    levels: Sequence[str],
    weight: str | None = None,
    season: str = "season",
    min_train: int = 200,
    ridge: float = 1e-6,
) -> pl.DataFrame:
    """`df` with `_expect` (the walk-forward forecast from `levels`, fit on earlier seasons only)
    and `_left` (y less it). Rows whose season has under `min_train` earlier rows get no forecast.
    Missing level values are 0 with a missing flag."""
    d = df.filter(c(y).is_not_null()).with_columns(
        _w=c(weight).cast(pl.Float64) if weight else pl.lit(1.0)
    )
    cols = []
    for lv in levels:
        cols.append(c(lv).cast(pl.Float64).fill_null(0.0).fill_nan(0.0).alias(f"_l_{lv}"))
        if d[lv].null_count():
            cols.append(c(lv).is_null().cast(pl.Float64).alias(f"_n_{lv}"))
    d = d.with_columns(cols)
    X_cols = [x for x in d.columns if x.startswith(("_l_", "_n_"))]
    out = []
    for t in sorted(d[season].unique().to_list()):
        tr = d.filter(c(season) < t)
        te = d.filter(c(season) == t)
        if tr.height < min_train:
            continue
        A = np.column_stack([np.ones(tr.height), tr.select(X_cols).to_numpy()])
        B = np.column_stack([np.ones(te.height), te.select(X_cols).to_numpy()])
        mu, sd = A[:, 1:].mean(0), A[:, 1:].std(0) + 1e-9
        A[:, 1:], B[:, 1:] = (A[:, 1:] - mu) / sd, np.clip((B[:, 1:] - mu) / sd, -5, 5)
        w = tr["_w"].to_numpy()
        W = w / w.sum()
        P = ridge * np.eye(A.shape[1])
        P[0, 0] = 0
        b = np.linalg.solve(A.T @ (A * W[:, None]) + P, A.T @ (W * tr[y].to_numpy()))
        out.append(te.with_columns(_expect=pl.Series(B @ b)))
    if not out:
        return d.head(0).with_columns(_expect=pl.lit(None, pl.Float64), _left=pl.lit(None, pl.Float64))
    r = pl.concat(out)
    return r.with_columns(_left=c(y) - c("_expect")).drop([x for x in X_cols])


def _effect(v: np.ndarray, lab: np.ndarray, w: np.ndarray, binary: bool) -> float:
    if binary:
        a, b = lab > 0.5, lab <= 0.5
        if a.sum() == 0 or b.sum() == 0:
            return float("nan")
        return float(np.average(v[a], weights=w[a]) - np.average(v[b], weights=w[b]))
    lm = np.average(lab, weights=w)
    vm = np.average(v, weights=w)
    den = np.sum(w * (lab - lm) ** 2)
    return float(np.sum(w * (lab - lm) * (v - vm)) / den) if den > 0 else float("nan")


def effect_interval(
    v: np.ndarray, lab: np.ndarray, w: np.ndarray, ids: np.ndarray, binary: bool, seed: int = 0,
    draws: int = DRAWS,
) -> tuple[float, float, float]:  # fmt: skip
    """The label's effect on v, with a 90% interval from resampling players."""
    point = _effect(v, lab, w, binary)
    uniq, inv = np.unique(ids, return_inverse=True)
    groups = [np.flatnonzero(inv == i) for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(draws):
        pick = rng.integers(0, len(groups), len(groups))
        idx = np.concatenate([groups[i] for i in pick])
        bs.append(_effect(v[idx], lab[idx], w[idx], binary))
    bs = np.array([x for x in bs if np.isfinite(x)])
    if not len(bs):
        return point, float("nan"), float("nan")
    return point, float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))


def pullback_null(
    df: pl.DataFrame,
    y: str,
    label: str,
    levels: Sequence[str],
    *,
    claim: str | None = None,
    weight: str | None = None,
    group: str = "gsis_id",
    season: str = "season",
    rows: pl.Expr | None = None,
    min_train: int = 200,
    seed: int = 0,
    draws: int = DRAWS,
) -> Pullback:
    """The label's effect on `y` and on what's left after his own level forecasts `y` (see the
    module's notes). `rows` limits the scored rows (the fit still uses every earlier row: the
    pull-back is learned on all players, not only the labelled kind)."""
    d = leftovers(df, y, levels, weight, season, min_train)
    if rows is not None:
        d = d.filter(rows)
    d = d.filter(c(label).is_not_null() & c("_left").is_not_null())
    lab = d[label].cast(pl.Float64).to_numpy()
    binary = bool(np.isin(np.unique(lab), [0.0, 1.0]).all())
    w = d["_w"].to_numpy()
    ids = d[group].to_numpy()
    raw = effect_interval(d[y].to_numpy(), lab, w, ids, binary, seed, draws)
    beyond = effect_interval(d["_left"].to_numpy(), lab, w, ids, binary, seed + 1, draws)
    return Pullback(claim or label, d.height, len(np.unique(ids)), raw, beyond)
