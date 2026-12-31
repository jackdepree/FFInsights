"""The four rungs, walk-forward: each test season is forecast from earlier seasons only.

- **R0** the unit's own last season, one slope.
- **R1** a fixed blend: own, the head coach's history, the coordinator's; weights in [0, 2].
- **R2** R1 with the two men's weights moving with the head coach's side, the coordinator's
  tenure and each history's length; the moves are pulled to zero by a ridge penalty.
- **R3** the latent class: each unit-season is the coordinator's or the head coach's.

Errors are the unit-season's mean squared error over its measures, in z-scores."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import lsq_linear

from pcf.experts.play_caller.rows import Rows

W_MAX = 2.0
UNDEFINED = 0.05  # both weights under this: no share (brief)
LAMBDAS = (1.0, 3.0, 10.0, 30.0, 100.0, 1e6)  # 1e6: R2 is R1
MIN_TRAIN = 10  # unit-seasons of history before a season's weights are fit
PI_GRID = np.linspace(0.0, 1.0, 201)
RUNGS = ("R0", "R1", "R2", "R3")


def nan0(x):
    return np.nan_to_num(x)


def solve(X: np.ndarray, y: np.ndarray, lo, hi) -> np.ndarray:
    return lsq_linear(X, y, bounds=(lo, hi), method="bvls").x


def pooled(rows: Rows, mask: np.ndarray, cols: list[np.ndarray]):
    """(X, y) over every counted unit-season and measure; a unit-season counts once in all."""
    count = np.maximum(mask.sum(1), 1)[:, None]
    w = np.broadcast_to(np.sqrt(1.0 / count), mask.shape)[mask]
    X = np.column_stack([nan0(x)[mask] for x in cols]) * w[:, None]
    return X, nan0(rows.z)[mask] * w


def fit_blend(rows: Rows, mask, cols) -> np.ndarray:
    X, y = pooled(rows, mask, cols)
    k = X.shape[1]
    return solve(X, y, np.zeros(k), np.full(k, W_MAX))


def error(pred: np.ndarray, rows: Rows, mask: np.ndarray) -> np.ndarray:
    """Per unit-season (NaN where nothing counts)."""
    n = mask.sum(1)
    e = np.where(mask, (nan0(rows.z) - pred) ** 2, 0.0).sum(1)
    return np.divide(e, n, out=np.full(len(n), np.nan), where=n > 0)


# ------------------------------------------------------------------ R0, R1
def fit_r0(rows, mask):
    return fit_blend(rows, mask, [rows.own])


def predict_r0(w, rows):
    return w[0] * nan0(rows.own)


def fit_r1(rows, mask):
    return fit_blend(rows, mask, [rows.own, rows.hh, rows.hco])


def predict_r1(w, rows):
    return w[0] * nan0(rows.own) + w[1] * nan0(rows.hh) + w[2] * nan0(rows.hco)


def ratio(w_coord, w_hc):
    """The coordinator's share; NaN where both weights are under UNDEFINED."""
    w_coord, w_hc = np.maximum(w_coord, 0), np.maximum(w_hc, 0)
    total = w_coord + w_hc
    ok = (w_coord >= UNDEFINED) | (w_hc >= UNDEFINED)
    return np.divide(w_coord, total, out=np.full(np.shape(total), np.nan), where=ok)


# ------------------------------------------------------------------ R2
def modifiers(rows: Rows) -> np.ndarray:
    """(n, 4): side, tenure, the head coach's history length, the coordinator's."""
    return np.column_stack(
        [rows.side, np.log1p(rows.tenure), np.log1p(rows.nh.max(1)), np.log1p(rows.nc.max(1))]
    ).astype(float)


def fit_r2(rows, mask, lam) -> np.ndarray:
    mod = modifiers(rows)
    cols = [rows.own, rows.hh, rows.hco]
    cols += [rows.hh * mod[:, [j]] for j in range(mod.shape[1])]
    cols += [rows.hco * mod[:, [j]] for j in range(mod.shape[1])]
    X, y = pooled(rows, mask, cols)
    k, extra = X.shape[1], X.shape[1] - 3
    ridge = np.hstack([np.zeros((extra, 3)), np.sqrt(lam) * np.eye(extra)])
    lo = np.r_[np.zeros(3), np.full(extra, -W_MAX)]
    return solve(np.vstack([X, ridge]), np.r_[y, np.zeros(extra)], lo, np.full(k, W_MAX))


def r2_weights(w, rows) -> tuple[np.ndarray, np.ndarray]:
    """Per unit-season: (head coach's, coordinator's)."""
    mod = modifiers(rows)
    a, b = w[3 : 3 + mod.shape[1]], w[3 + mod.shape[1] :]
    return np.maximum(w[1] + mod @ a, 0), np.maximum(w[2] + mod @ b, 0)


def predict_r2(w, rows):
    hc, co = r2_weights(w, rows)
    return w[0] * nan0(rows.own) + hc[:, None] * nan0(rows.hh) + co[:, None] * nan0(rows.hco)


def choose_lambda(train: Rows, mask: np.ndarray) -> float:
    """The penalty with the lowest error on each training season forecast from those before it."""
    total = {lam: 0.0 for lam in LAMBDAS}
    used = 0
    for s in np.unique(train.season):
        before, at = train.season < s, train.season == s
        if before.sum() < MIN_TRAIN:
            continue
        used += 1
        a, b = train.take(before), train.take(at)
        for lam in LAMBDAS:
            total[lam] += np.nansum(error(predict_r2(fit_r2(a, mask[before], lam), b), b, mask[at]))
    if not used:
        return LAMBDAS[-1]
    return min(LAMBDAS, key=lambda lam: (total[lam], -lam))


# ------------------------------------------------------------------ R3
def loglik(rows: Rows, mask: np.ndarray) -> np.ndarray:
    """(n, 2): the log density of each unit-season under the coordinator, the head coach."""
    tau = rows.tau
    k = (1 - tau) / tau
    out = []
    for h, n in ((rows.hco, rows.nc), (rows.hh, rows.nh)):
        v = (1 - tau) + tau * k / (n + k)
        ll = -0.5 * (np.log(2 * np.pi * v) + (nan0(rows.z) - nan0(h)) ** 2 / v)
        out.append(np.where(mask, ll, 0.0).sum(1))
    return np.column_stack(out)


def fit_pi(L: np.ndarray) -> float:
    d = np.clip(L[:, 1] - L[:, 0], -50, 50)
    score = np.log(PI_GRID[:, None] + (1 - PI_GRID[:, None]) * np.exp(d)[None, :] + 1e-300)
    return float(PI_GRID[np.argmax(score.sum(1))])


def posterior(L: np.ndarray, pi: float) -> np.ndarray:
    top = L.max(1)
    a = pi * np.exp(L[:, 0] - top)
    b = (1 - pi) * np.exp(L[:, 1] - top)
    return np.divide(a, a + b, out=np.full(len(a), pi), where=(a + b) > 0)


def prior_chance(train: Rows, test: Rows, pi: float) -> np.ndarray:
    """Each test unit-season's chance of being the coordinator's before it is played: the
    posterior from the pair's earlier seasons together at this team, else `pi`."""
    out = np.full(len(test), pi)
    if not len(train):
        return out
    L = loglik(train, train.mask())
    for i in range(len(test)):
        together = (
            (train.team == test.team[i])
            & (train.hc == test.hc[i])
            & (train.coord == test.coord[i])
            & (train.season < test.season[i])
        )
        if together.any():
            s = L[together].sum(0)
            out[i] = posterior(s[None, :], pi)[0]
    return out


def mix(rows: Rows, p: np.ndarray) -> np.ndarray:
    return p[:, None] * nan0(rows.hco) + (1 - p[:, None]) * nan0(rows.hh)


def chances(rows: Rows) -> np.ndarray:
    """Each unit-season's chance from the seasons before it (for R3's training rows)."""
    p = np.full(len(rows), 0.5)
    for s in np.unique(rows.season):
        before, at = rows.season < s, rows.season == s
        train = rows.take(before)
        pi = fit_pi(loglik(train, train.mask())) if before.sum() >= MIN_TRAIN else 0.5
        p[at] = prior_chance(train, rows.take(at), pi)
    return p


# ------------------------------------------------------------------ the walk
@dataclass
class Walk:
    """Per rung and unit-season of a test season: forecasts (n, measures) and errors."""

    rows: Rows
    mask: np.ndarray
    pred: dict[str, np.ndarray]
    resid: dict[str, np.ndarray]  # training residuals' q10, q50, q90: (n, measures, 3)
    share: dict[str, np.ndarray]  # the coordinator's share the weights gave (n,)
    lam: dict[int, float]

    def err(self, rung: str) -> np.ndarray:
        return error(self.pred[rung], self.rows, self.mask)


def residual_quantiles(pred, rows: Rows, mask) -> np.ndarray:
    """(measures, 3): q10, q50 and q90 of the training residuals."""
    out = np.zeros((rows.z.shape[1], 3))
    for j in range(rows.z.shape[1]):
        r = (nan0(rows.z) - pred)[mask[:, j], j]
        out[j] = np.quantile(r, [0.1, 0.5, 0.9]) if len(r) >= 5 else (-1.28, 0.0, 1.28)
    return out


def walk(rows: Rows, seasons, rungs=RUNGS, keep=None, p_all: np.ndarray | None = None) -> Walk:
    """Forecast each season in `seasons` with weights fit on the unit-seasons before it.
    `rows` must be walk rows (histories from earlier seasons only). `keep`: measure indexes."""
    mask = rows.mask(keep=keep)
    usable = mask.any(1)
    rows, mask = rows.take(usable), mask[usable]
    if "R3" in rungs and p_all is None:
        p_all = chances(rows)
    test_idx, pred, resid, share, lam = [], {r: [] for r in rungs}, {r: [] for r in rungs}, {}, {}
    share = {r: [] for r in rungs if r != "R0"}
    for s in seasons:
        before, at = rows.season < s, rows.season == s
        if before.sum() < MIN_TRAIN or not at.any():
            continue
        a, b, ma = rows.take(before), rows.take(at), mask[before]
        test_idx.append(np.flatnonzero(at))
        fitted = {}
        if "R0" in rungs:
            w = fit_r0(a, ma)
            fitted["R0"] = (predict_r0(w, a), predict_r0(w, b), None)
        if "R1" in rungs:
            w = fit_r1(a, ma)
            sh = np.full(len(b), ratio(w[2], w[1]))
            fitted["R1"] = (predict_r1(w, a), predict_r1(w, b), sh)
        if "R2" in rungs:
            lam[int(s)] = choose_lambda(a, ma)
            w = fit_r2(a, ma, lam[int(s)])
            hc, co = r2_weights(w, b)
            fitted["R2"] = (predict_r2(w, a), predict_r2(w, b), ratio(co, hc))
        if "R3" in rungs:
            pa, pb = p_all[before], p_all[at]
            w = fit_blend(a, ma, [a.own, mix(a, pa)])
            fitted["R3"] = (
                w[0] * nan0(a.own) + w[1] * mix(a, pa),
                w[0] * nan0(b.own) + w[1] * mix(b, pb),
                pb,
            )
        for r, (train_pred, test_pred, sh) in fitted.items():
            q = residual_quantiles(train_pred, a, ma)
            pred[r].append(test_pred)
            resid[r].append(np.broadcast_to(q, (len(b), *q.shape)))
            if sh is not None:
                share[r].append(sh)
    idx = np.concatenate(test_idx)
    return Walk(
        rows.take(idx),
        mask[idx],
        {r: np.concatenate(v) for r, v in pred.items()},
        {r: np.concatenate(v) for r, v in resid.items()},
        {r: np.concatenate(v) for r, v in share.items()},
        lam,
    )


# ------------------------------------------------------------------ intervals
def team_draws(team: np.ndarray, draws: int, seed: int):
    """Each draw: row indexes with whole teams resampled."""
    rng = np.random.default_rng(seed)
    ids = [np.flatnonzero(team == t) for t in np.unique(team)]
    for _ in range(draws):
        yield np.concatenate([ids[i] for i in rng.integers(0, len(ids), len(ids))])


def gain(err_upper: np.ndarray, err_lower: np.ndarray) -> float:
    """Percent of the lower rung's squared error the upper one cuts."""
    ok = ~np.isnan(err_upper) & ~np.isnan(err_lower)
    return float(100 * (1 - err_upper[ok].mean() / err_lower[ok].mean()))


def gain_interval(err_upper, err_lower, team, draws: int = 1000, seed: int = 0):
    """(gain, q05, q95)."""
    g = [gain(err_upper[i], err_lower[i]) for i in team_draws(team, draws, seed)]
    lo, hi = np.quantile(g, [0.05, 0.95])
    return gain(err_upper, err_lower), float(lo), float(hi)


# ------------------------------------------------------------------ attribution shares
@dataclass
class Shares:
    """The description of finished seasons: per unit-season share and its 80% interval, and the
    side's (the mean over unit-seasons)."""

    share: np.ndarray
    q10: np.ndarray
    q90: np.ndarray
    side: float
    side_q10: float
    side_q90: float
    weights: np.ndarray | None = None


def fit_shares(rows: Rows, mask: np.ndarray, rung: str, lam: float = 10.0):
    """(per unit-season share, weights) from all of `rows`."""
    if rung == "R1":
        w = fit_r1(rows, mask)
        return np.full(len(rows), ratio(w[2], w[1])), w
    if rung == "R2":
        w = fit_r2(rows, mask, lam)
        hc, co = r2_weights(w, rows)
        return ratio(co, hc), w
    L = loglik(rows, mask)
    pi = fit_pi(L)
    return posterior(L, pi), np.array([pi])


def _mean(x: np.ndarray) -> float:
    return float(x[~np.isnan(x)].mean()) if (~np.isnan(x)).any() else np.nan


def shares(rows: Rows, rung: str, draws: int = 1000, seed: int = 0, lam: float = 10.0) -> Shares:
    """Shares from all seasons, intervals from teams resampled (the latent class refits its
    share of coordinator seasons in each draw)."""
    mask = rows.mask(own=False)
    share, w = fit_shares(rows, mask, rung, lam)
    boot_unit, boot_side = [], []
    L = loglik(rows, mask) if rung == "R3" else None
    for idx in team_draws(rows.team, draws, seed):
        if rung == "R3":
            p = posterior(L, fit_pi(L[idx]))
            boot_unit.append(p)
            boot_side.append(p[idx].mean())
        else:
            a, ma = rows.take(idx), mask[idx]
            if rung == "R1":
                v = fit_r1(a, ma)
                p = np.full(len(rows), ratio(v[2], v[1]))
            else:
                hc, co = r2_weights(fit_r2(a, ma, lam), rows)
                p = ratio(co, hc)
            boot_unit.append(p)
            boot_side.append(_mean(p[idx]))
    boot_unit, boot_side = np.array(boot_unit), np.array(boot_side)
    q10, q90 = np.full(len(rows), np.nan), np.full(len(rows), np.nan)
    for i in range(len(rows)):
        x = boot_unit[:, i]
        x = x[~np.isnan(x)]
        if len(x):
            q10[i], q90[i] = np.quantile(x, [0.1, 0.9])
    ok = boot_side[~np.isnan(boot_side)]
    s10, s90 = np.quantile(ok, [0.1, 0.9]) if len(ok) else (np.nan, np.nan)
    return Shares(share, q10, q90, _mean(share), float(s10), float(s90), w)
