"""Ranges for any point forecast, from its own earlier out-of-sample misses
(`outcome-distributions`, a function: it takes a forecast and returns ranges and never reads the
forecaster's code).

- `tier_ranges`: q10, q50, q90 of past misses by position and tier of predicted points;
- `smooth_ranges`: quantile lines per position of the miss on tier, the projection and its square
  root (I1028), optionally with extra columns (I1017's touchdown share);
- `split_ranges`: tiers for the top 30 at each position, smooth lines below (I1031);
- `choose`: each week, whichever of two scored better on earlier weeks.

Every method reads only weeks before the one it covers. Moved from `fantasy-projections`
(decision 0128); the product re-exports these.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.baselines.common import POSITIONS, fit_offsets, with_ranges

c = pl.col
KEYS = ["gsis_id", "game_id"]
LEVELS = (0.1, 0.5, 0.9)
Q = ("q10", "q50", "q90")
HALF_LIFE = 4.0
MIN_PAST = 200  # earlier misses a group of rows needs before it gets a range
MIN_CELL = 100  # ... and a finer group's cell needs before it has its own
TIERS = (12, 30, 60)


def tiers(pred: pl.DataFrame) -> pl.DataFrame:
    """Volume tier: the row's rank of predicted points within its position and week."""
    rank = c("mean").rank("ordinal", descending=True).over("week_id", "position")
    return pred.with_columns(
        tier=pl.when(rank <= TIERS[0])
        .then(1)
        .when(rank <= TIERS[1])
        .then(2)
        .when(rank <= TIERS[2])
        .then(3)
        .otherwise(4)
    )


def prepared(
    pred: pl.DataFrame, frame: pl.DataFrame, target: str = "y", extra: Sequence[str] = ()
) -> pl.DataFrame:
    """Predictions (keys, mean) with each row's position, week and outcome, tiered. `extra`:
    further columns of `frame` to carry (for `smooth_ranges`)."""
    info = frame.select(
        *KEYS, "position", "season", "week_id", *extra, y=c(target).cast(pl.Float64)
    )
    return tiers(pred.select(*KEYS, "mean").join(info, on=KEYS, how="inner")).sort("week_id", *KEYS)


def tier_ranges(
    p: pl.DataFrame, seasons: Sequence[int], by: Sequence[str] = ("position", "tier")
) -> pl.DataFrame:
    """Offsets by `by`; a finer grouping's thin cells (under `MIN_CELL` past rows) fall back to
    the overall misses."""
    by = list(by)
    out = []
    for step in sorted(p.filter(c("season").is_in(seasons))["week_id"].unique().to_list()):
        past = p.filter((c("week_id") < step) & c("y").is_not_null())
        if past.height < MIN_PAST:
            continue
        miss = past.select(
            *by,
            weight=0.5 ** ((step // 100 - c("season")) / HALF_LIFE),
            resid=c("y") - c("mean"),
        )
        offsets = fit_offsets(miss, by)
        if len(by) > 2:
            thick = miss.group_by(by).len().filter(c("len") >= MIN_CELL)
            offsets = pl.concat(
                [offsets.join(thick, on=by, how="semi"), offsets.filter(c(by[0]).is_null())]
            )
        out.append(with_ranges(p.filter(c("week_id") == step), offsets, by))
    return pl.concat(out)


def fit_q(x, y, w, tau, start=None, iters: int = 60, eps: float = 1e-3) -> np.ndarray:
    """A weighted linear quantile fit by majorize-minimize (Hunter and Lange, 2000)."""
    ridge = np.eye(x.shape[1]) * 1e-6 * w.sum()
    beta = start
    if beta is None:
        beta = np.linalg.solve(x.T @ (x * w[:, None]) + ridge, x.T @ (w * y))
    tilt = (2 * tau - 1) * (x.T @ w)
    for _ in range(iters):
        a = w / (eps + np.abs(y - x @ beta))
        new = np.linalg.solve(x.T @ (x * a[:, None]) + ridge, x.T @ (a * y) + tilt)
        done = np.abs(new - beta).max() < 2e-3
        beta = new
        if done:
            break
    return beta


def design(mean: np.ndarray, tier: np.ndarray) -> np.ndarray:
    m = np.clip(mean, 0, None)
    return np.column_stack(
        [np.ones(len(m)), tier == 2, tier == 3, tier == 4, m / 10, np.sqrt(m)]
    ).astype(float)


def smooth_ranges(
    p: pl.DataFrame, seasons: Sequence[int], cols: Sequence[str] = ()
) -> pl.DataFrame:
    out = []
    for pos in POSITIONS:
        g = p.filter(c("position") == pos)
        if g.height == 0:
            continue
        x = design(g["mean"].to_numpy(), g["tier"].to_numpy())
        if cols:
            more = g.select(c(n).cast(pl.Float64).fill_null(0).fill_nan(0) for n in cols)
            x = np.column_stack([x, more.to_numpy()])
        y = g["y"].to_numpy().astype(float)
        m = g["mean"].to_numpy().astype(float)
        week, season = g["week_id"].to_numpy(), g["season"].to_numpy()
        usable = ~np.isnan(y)
        q = np.full((3, g.height), np.nan)
        warm: list = [None] * 3
        for step in np.unique(week[np.isin(season, list(seasons))]):
            train = usable & (week < step)
            if train.sum() < MIN_PAST:
                continue
            now = week == step
            w = 0.5 ** ((int(step) // 100 - season[train]) / HALF_LIFE)
            for i, level in enumerate(LEVELS):
                warm[i] = fit_q(x[train], y[train] - m[train], w, level, warm[i])
                q[i, now] = m[now] + x[now] @ warm[i]
        out.append(g.with_columns(pl.Series(n, q[i]) for i, n in enumerate(Q)))
    out = pl.concat(out).filter(c("q50").is_not_nan())
    return out.with_columns(
        q10=pl.min_horizontal("q10", "q50"), q90=pl.max_horizontal("q50", "q90")
    )


TOP = 2  # tiers 1 and 2 are the top 30 at each position


def split_ranges(tiered: pl.DataFrame, smooth: pl.DataFrame) -> pl.DataFrame:
    """I1031: the tier range for the top 30 at each position, the smooth line below. Only rows
    both methods cover."""
    both = tiered.join(smooth.select(KEYS), on=KEYS, how="semi")
    top = both.filter(c("tier") <= TOP)
    below = smooth.join(both.filter(c("tier") > TOP).select(KEYS), on=KEYS, how="semi")
    return pl.concat([top, below.select(top.columns)]).sort("week_id", *KEYS)


def loss_exprs() -> list[pl.Expr]:
    """`loss` (the range score: mean pinball of q10, q50, q90) and `cover`; null without y."""
    parts = [
        pl.max_horizontal(lv * (c("y") - c(n)), (lv - 1) * (c("y") - c(n)))
        for lv, n in zip(LEVELS, Q, strict=True)
    ]
    known = c("y").is_not_null()
    return [
        pl.when(known).then(pl.sum_horizontal(parts) / 3).alias("loss"),
        pl.when(known)
        .then(((c("y") >= c("q10")) & (c("y") <= c("q90"))).cast(pl.Float64))
        .alias("cover"),
    ]


def scored(rows: pl.DataFrame) -> pl.DataFrame:
    return rows.with_columns(loss_exprs()).with_columns(step=c("week_id"))


def choose(tiered: pl.DataFrame, smooth: pl.DataFrame) -> pl.DataFrame:
    """Each week, the method with the lower summed score over the earlier weeks' rows both
    covered; tiers until there is such a history (and wherever the lines have no range)."""
    a, b = scored(tiered), scored(smooth)
    both = a.select(*KEYS, "week_id", t="loss").join(b.select(*KEYS, s="loss"), on=KEYS)
    both = both.drop_nulls(["t", "s"])
    per = both.group_by("week_id").agg(t=c("t").sum(), s=c("s").sum())
    weeks = a.select("week_id").unique().join(per, on="week_id", how="left").sort("week_id")
    past = weeks.with_columns(
        t=c("t").fill_null(0).cum_sum().shift(1).fill_null(0),
        s=c("s").fill_null(0).cum_sum().shift(1).fill_null(0),
    )
    smooth_weeks = past.filter(c("s") < c("t"))["week_id"]
    use = b.filter(c("week_id").is_in(smooth_weeks.implode()))
    keep = a.join(use.select(KEYS), on=KEYS, how="anti").with_columns(method=pl.lit("tiers"))
    use = use.with_columns(method=pl.lit("smooth"))
    return pl.concat([keep, use.select(keep.columns)]).sort("week_id", *KEYS)


def with_both(
    pred: pl.DataFrame, frame: pl.DataFrame, seasons: Sequence[int], target: str = "y"
) -> dict[str, pl.DataFrame]:
    """Scored ranges by tiers, by smooth lines, and the walk-forward pick of the two."""
    p = prepared(pred, frame, target)
    t, s = tier_ranges(p, seasons), smooth_ranges(p, seasons)
    return {"tiers": scored(t), "smooth": scored(s), "chosen": choose(t, s)}
