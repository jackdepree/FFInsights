"""The walk-forward of the fitted rungs: a model per position each week, trained on every earlier
week's played rows (from 2019), recency-weighted (half-life 4 seasons). Hyperparameters are chosen
once a season on the training window's latest 20%, then the model is refit on all of it.

`lasso` is R3's linear rung; `net` the one-hidden-layer net (8 or 16 tanh units, weight decay,
early stopping, five seeds averaged).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl

from pcf.baselines.common import POSITIONS
from pcf.baselines.lasso import ALPHAS, fit_lasso, predict_lasso, weighted_mse

c = pl.col
KEYS = ["gsis_id", "game_id"]
HALF_LIFE = 4.0
FIRST_PRED = 202001
MIN_ROWS = 100
HOLDOUT = 0.2
UNITS = (8, 16)
SEEDS = 5
MAX_EPOCHS = 1500
MIN_EPOCHS = 20
PATIENCE = 50


def matrix(df: pl.DataFrame, cols: Sequence[str]) -> np.ndarray:
    return df.select(c(n).cast(pl.Float64).fill_null(0.0).fill_nan(0.0) for n in cols).to_numpy()


def fit_lasso_step(x, y, w, choice: float | None) -> tuple[Callable, float]:
    """A lasso; `choice` None picks the penalty on the latest rows."""
    if choice is None:
        cut = int(len(y) * (1 - HOLDOUT))
        errors = [
            weighted_mse(predict_lasso(m, x[cut:]), y[cut:], w[cut:])
            for m in fit_lasso(x[:cut], y[:cut], w[:cut], ALPHAS)
        ]
        choice = float(ALPHAS[int(np.argmin(errors))])
    (model,) = fit_lasso(x, y, w, [choice])
    return lambda z: predict_lasso(model, z), choice


def _one_net(xs, ys, w, units, seed, epochs, val=None):
    import torch

    torch.manual_seed(seed)
    m = torch.nn.Sequential(
        torch.nn.Linear(xs.shape[1], units), torch.nn.Tanh(), torch.nn.Linear(units, 1)
    )
    opt = torch.optim.AdamW(m.parameters(), lr=0.01, weight_decay=0.05)
    w = w / w.sum()
    best = (np.inf, 0)
    for epoch in range(1, epochs + 1):
        opt.zero_grad()
        (w * (m(xs)[:, 0] - ys) ** 2).sum().backward()
        opt.step()
        if val is not None:
            with torch.no_grad():
                v = float((val[2] * (m(val[0])[:, 0] - val[1]) ** 2).sum() / val[2].sum())
            if v < best[0] - 1e-5:
                best = (v, epoch)
            elif epoch - best[1] >= PATIENCE:
                break
    return m, best[0], best[1]


def fit_net_step(x, y, w, choice: tuple[int, int] | None) -> tuple[Callable, tuple[int, int]]:
    """Five small nets averaged; `choice` (units, epochs) None picks both on the latest rows."""
    import torch

    torch.set_num_threads(1)
    mu = np.average(x, 0, w)
    sd = np.sqrt(np.average((x - mu) ** 2, 0, w))
    sd[sd == 0] = 1.0
    y_mu = np.average(y, weights=w)
    y_sd = np.sqrt(np.average((y - y_mu) ** 2, weights=w))

    def t(a):
        return torch.tensor(a, dtype=torch.float32)

    xs, ys, ws = t((x - mu) / sd), t((y - y_mu) / y_sd), t(w)
    if choice is None:
        cut = int(len(y) * (1 - HOLDOUT))
        trials = []
        for units in UNITS:
            _, loss, epoch = _one_net(
                xs[:cut], ys[:cut], ws[:cut], units, 0, MAX_EPOCHS, (xs[cut:], ys[cut:], ws[cut:])
            )
            trials.append((loss, units, max(epoch, MIN_EPOCHS)))
        choice = min(trials)[1:]
    nets = [_one_net(xs, ys, ws, choice[0], s, choice[1])[0] for s in range(SEEDS)]

    def predict(z):
        zs = t((z - mu) / sd)
        with torch.no_grad():
            return np.mean([m(zs)[:, 0].numpy() for m in nets], axis=0) * y_sd + y_mu

    return predict, choice


FITS = {"lasso": fit_lasso_step, "net": fit_net_step}


def walk_position(job) -> pl.DataFrame:
    g, cols, kind, target, first = job
    g = g.sort("week_id", *KEYS)
    x = matrix(g, cols)
    y = g[target].cast(pl.Float64).to_numpy()
    week, season = g["week_id"].to_numpy(), g["season"].to_numpy()
    usable = ~np.isnan(y)
    pred = np.full(g.height, np.nan)
    choice, chosen_for = None, None
    for step in np.unique(week[week >= first]):
        train = usable & (week < step)
        if train.sum() < MIN_ROWS:
            continue
        s = int(step) // 100
        if chosen_for != s:
            choice, chosen_for = None, s
        w = 0.5 ** ((s - season[train]) / HALF_LIFE)
        model, choice = FITS[kind](x[train], y[train], w, choice)
        pred[week == step] = model(x[week == step])
    return g.select(*KEYS).with_columns(mean=pl.Series(pred)).filter(c("mean").is_not_nan())


def walk(
    df: pl.DataFrame,
    cols: Sequence[str],
    kind: str = "lasso",
    target: str = "y",
    first: int = FIRST_PRED,
    pool: ProcessPoolExecutor | None = None,
) -> pl.DataFrame:
    """Out-of-sample point predictions (keys, mean) for every row of each week from `first`."""
    need = [*KEYS, "position", "season", "week_id", target, *cols]
    jobs = [
        (
            df.filter(c("position") == p).select(list(dict.fromkeys(need))),
            list(cols),
            kind,
            target,
            first,
        )
        for p in POSITIONS
    ]
    done = (pool.map if pool else map)(walk_position, jobs)
    return pl.concat(list(done))
