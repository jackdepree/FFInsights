"""The ECR bar: the best of three walk-forward fits of FantasyPros' consensus rank to half-PPR
points, per position: a lasso or a ridge on rank, log rank, the experts' spread and the rank
band, or the rank-to-points curve (isotonic). Each week trains on the earlier weeks ECR ranked
(2021 on), recency-weighted; the ranges come from `ranges`, the same as every model's.

The yardstick rows are the ones ECR ranked at the Saturday run (Sunday and Monday games).
"""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import Ridge

from pcf.baselines.common import POSITIONS
from pcf.baselines.ecr import BANDS, band
from pcf.baselines.lasso import ALPHAS, fit_lasso, predict_lasso, weighted_mse
from pcf.products.fantasy_projections.walk import HALF_LIFE, HOLDOUT, KEYS, MIN_ROWS

c = pl.col
FITS = ("lasso", "ridge", "iso")
FIRST = 202101
RIDGE_ALPHAS = np.geomspace(100.0, 0.1, 13)


def ranked(frame: pl.DataFrame) -> pl.DataFrame:
    """The rows ECR ranked before a Saturday run: Sunday and Monday games."""
    day = c("kickoff").dt.convert_time_zone("America/New_York").dt.weekday()
    return frame.filter(c("ecr_rank").is_not_null() & day.is_in([7, 1]))


def yardstick(frame: pl.DataFrame, seasons=(2022, 2023, 2024)) -> pl.DataFrame:
    """Keys of the scored rows: ranked at the Saturday run, played, in the test seasons."""
    return (
        ranked(frame).filter(c("y").is_not_null() & c("season").is_in(list(seasons))).select(KEYS)
    )


def design(rank: np.ndarray, sd: np.ndarray, bands: np.ndarray) -> np.ndarray:
    labels = [f"{lo + 1}-{hi}" for lo, hi in zip(BANDS, BANDS[1:], strict=False)]
    labels.append(f"{BANDS[-1] + 1}+")
    cols = [rank, np.log(rank), sd, sd / np.sqrt(rank)]
    cols += [(bands == k).astype(float) for k in labels]
    return np.column_stack(cols)


def _ridge(x, y, w, alpha):
    mu = w @ x / w.sum()
    sd = np.sqrt(w @ (x - mu) ** 2 / w.sum())
    sd[sd == 0] = 1.0
    r = Ridge(alpha=alpha).fit((x - mu) / sd, y, sample_weight=w / w.mean())
    return lambda z: r.predict((z - mu) / sd)


def _lasso(x, y, w, alpha):
    (m,) = fit_lasso(x, y, w, [alpha])
    return lambda z: predict_lasso(m, z)


def walk_fit(frame: pl.DataFrame, fit: str, target: str = "y") -> pl.DataFrame:
    """One fit's out-of-sample means (keys, mean) for every ranked row from 2021."""
    g0 = ranked(frame).with_columns(band=band(c("ecr_rank"))).sort("week_id", *KEYS)
    out = []
    for pos in POSITIONS:
        g = g0.filter(c("position") == pos)
        rank = g["ecr_rank"].to_numpy().astype(float)
        x = design(rank, g["ecr_sd"].fill_null(0).to_numpy().astype(float), g["band"].to_numpy())
        y = g[target].cast(pl.Float64).to_numpy()
        week, season = g["week_id"].to_numpy(), g["season"].to_numpy()
        usable = ~np.isnan(y)
        pred = np.full(g.height, np.nan)
        alpha, chosen_for = None, None
        for step in np.unique(week[week >= FIRST]):
            train = usable & (week < step)
            if train.sum() < MIN_ROWS:
                continue
            now = week == step
            s = int(step) // 100
            w = 0.5 ** ((s - season[train]) / HALF_LIFE)
            if fit == "iso":
                iso = IsotonicRegression(increasing=False, out_of_bounds="clip")
                iso.fit(rank[train], y[train], sample_weight=w)
                pred[now] = iso.predict(rank[now])
                continue
            one, grid = (_ridge, RIDGE_ALPHAS) if fit == "ridge" else (_lasso, ALPHAS)
            xt, yt = x[train], y[train]
            if chosen_for != s:
                cut = int(len(yt) * (1 - HOLDOUT))
                errors = [
                    weighted_mse(one(xt[:cut], yt[:cut], w[:cut], a)(xt[cut:]), yt[cut:], w[cut:])
                    for a in grid
                ]
                alpha, chosen_for = float(grid[int(np.argmin(errors))]), s
            pred[now] = one(xt, yt, w, alpha)(x[now])
        out.append(g.select(*KEYS).with_columns(mean=pl.Series(pred)))
    return pl.concat(out).filter(c("mean").is_not_nan())
