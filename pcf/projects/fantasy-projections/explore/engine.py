"""The walk-forward used by every rung and input test.

A week's model trains on every earlier week's played rows (from 2019), recency-weighted
(half-life 4 seasons), one lasso per position with the penalty chosen on the training window's
latest 20% (rechosen at each season's start). Predictions run from 2020 so that ranges can come
from earlier out-of-sample misses: the q10, q50 and q90 of those misses by position and tier of
predicted points (or by other groups a test names).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from common import HALF_LIFE, KEYS, POSITIONS, TEST, load, with_loss
from pcf.baselines.common import fit_offsets, with_ranges
from pcf.baselines.lasso import ALPHAS, fit_lasso, predict_lasso, weighted_mse

c = pl.col
FIRST_PRED = 202001


def matrix(df: pl.DataFrame, cols: Sequence[str]) -> np.ndarray:
    x = df.select(pl.col(x_).cast(pl.Float64).fill_null(0.0).fill_nan(0.0) for x_ in cols)
    return x.to_numpy()


def walk(df: pl.DataFrame, cols: Sequence[str], train_on: pl.Expr | None = None,
         first: int = FIRST_PRED, shrink: str = "lasso", order_seed: int | None = None
         ) -> pl.DataFrame:
    """Out-of-sample point predictions (keys, mean) for every row of each week from `first`."""
    df = df.sort("week_id", *KEYS)
    out = []
    for pos in POSITIONS:
        g = df.filter(c("position") == pos)
        if order_seed is not None:  # a different row order within each week
            g = g.with_columns(_r=pl.Series(np.random.default_rng(order_seed).random(g.height)))
            g = g.sort("week_id", "_r")
        x = matrix(g, cols)
        y = g["y"].to_numpy().astype(float)
        week = g["week_id"].to_numpy()
        season = g["season"].to_numpy()
        usable = ~np.isnan(y)
        if train_on is not None:
            usable &= g.select(train_on.alias("t"))["t"].to_numpy()
        pred = np.full(g.height, np.nan)
        alpha, alpha_season = None, None
        for step in np.unique(week[week >= first]):
            tr = usable & (week < step)
            if tr.sum() < 100:
                continue
            te = week == step
            s = step // 100
            w = 0.5 ** ((s - season[tr]) / HALF_LIFE)
            xt, yt = x[tr], y[tr]
            if alpha_season != s:
                cut = int(len(yt) * 0.8)
                errs = [weighted_mse(predict_lasso(m, xt[cut:]), yt[cut:], w[cut:])
                        for m in fit_lasso(xt[:cut], yt[:cut], w[:cut], ALPHAS)]
                alpha, alpha_season = float(ALPHAS[int(np.argmin(errs))]), s
            (model,) = fit_lasso(xt, yt, w, [alpha])
            pred[te] = predict_lasso(model, x[te])
        out.append(g.select(*KEYS).with_columns(mean=pl.Series(pred)))
    return pl.concat(out).filter(c("mean").is_not_nan())


def tiers(pred: pl.DataFrame) -> pl.DataFrame:
    """Volume tier: the row's rank of predicted points within its position and week."""
    rank = c("mean").rank("ordinal", descending=True).over("week_id", "position")
    return pred.with_columns(
        tier=pl.when(rank <= 12).then(1).when(rank <= 30).then(2).when(rank <= 60).then(3)
        .otherwise(4))


def ranges(pred: pl.DataFrame, frame: pl.DataFrame, by: Sequence[str] = ("position", "tier"),
           seasons: Sequence[int] = TEST) -> pl.DataFrame:
    """q10, q50, q90 and the range score for `seasons`, from earlier weeks' misses in each group.
    `pred` has keys and mean; `frame` gives y, position, week and any group column."""
    extra = [b for b in by if b not in ("position", "tier")]
    p = pred.join(frame.select(*KEYS, "y", "position", "season", "week_id", *extra), on=KEYS)
    p = tiers(p).with_columns([c(b).fill_null("none") for b in extra])
    by = list(by)
    out = []
    for step in sorted(p.filter(c("season").is_in(seasons))["week_id"].unique().to_list()):
        past = p.filter((c("week_id") < step) & c("y").is_not_null() & c("y").is_not_nan())
        resid = past.select(*by, weight=0.5 ** ((step // 100 - c("season")) / HALF_LIFE),
                            resid=c("y") - c("mean"))
        offsets = fit_offsets(resid, by)
        if len(by) > 2:  # a finer grouping: thin cells fall back to the overall misses
            n = resid.group_by(by).len().filter(c("len") >= 100)
            offsets = pl.concat([offsets.join(n, on=by, how="semi"),
                                 offsets.filter(c(by[0]).is_null())])
        out.append(with_ranges(p.filter(c("week_id") == step), offsets, by))
    out = pl.concat(out).filter(c("y").is_not_null() & c("y").is_not_nan())
    return with_loss(out)


_rows = None


def scoring_rows(frame: pl.DataFrame) -> pl.DataFrame:
    """The yardstick rows: ECR's Saturday rows (2022-2024) for players who played."""
    global _rows
    if _rows is None:
        _rows = (load("bars").filter(c("variant") == "ecr_iso_half")
                 .filter(c("y").is_not_null()).select(KEYS))
    return _rows


def on_rows(scored: pl.DataFrame, frame: pl.DataFrame) -> pl.DataFrame:
    return scored.join(scoring_rows(frame), on=KEYS, how="semi")


def load_frame() -> pl.DataFrame:
    f = load("frame").with_columns(y=c("y").cast(pl.Float64))
    return f
