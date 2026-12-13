"""The calling policy: a forecast of each call of season s from earlier seasons (decision 0097,
calls 6, 8 and 9). Every rung is an offset on the league situation model's logit (`p`), except the
trees. A call frame needs `season`, `week`, `y`, `p`, the key column, `oc`, the situation."""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier

from pcf.experts.coaching_choices import situation as S
from pcf.experts.coaching_choices.data import SITUATION
from pcf.validation.compare import block_interval

c = pl.col
HELD = range(2019, 2025)
EARLIER = range(2010, 2019)
DECAYS = (0.5, 0.8, 1.0)
LAM0 = (10.0, 30.0, 100.0, 300.0)
LAMS = (30.0, 100.0, 300.0, 1000.0)
COPIES = 19


def design(d: pl.DataFrame, kind: str) -> np.ndarray:
    """The columns a unit's effect multiplies."""
    one = np.ones(d.height)
    if kind == "mean":
        return one[:, None]
    if kind == "slopes":
        return np.column_stack(
            [one, d["score_differential"].to_numpy() / 10,
             (d["game_seconds_remaining"].to_numpy() - 1800) / 1800,
             (d["yardline_100"].to_numpy() - 50) / 50]
        )  # fmt: skip
    if kind == "bins":  # I400: an effect per down and distance bin
        down = np.clip(d["down"].to_numpy().astype(int), 1, 4)
        dist = np.digitize(d["ydstogo"].to_numpy(), [3.5, 7.5])
        four = bool((down == 4).all())
        cell = (
            np.digitize(d["ydstogo"].to_numpy(), [1.5, 3.5, 6.5])
            if four
            else ((down - 1) * 3 + dist)
        )
        return np.column_stack([one] + [(cell == k).astype(float) for k in range(4 if four else 9)])
    raise ValueError(kind)


def fit_effects(x, z, y, g, n_groups, lam, w, iters: int = 5) -> np.ndarray:
    """(groups, columns): each group's ridge-penalized logistic effects beside the offset `z`."""
    k = x.shape[1]
    beta = np.zeros((n_groups, k))
    for _ in range(iters):
        q = S.expit(z + np.einsum("ij,ij->i", x, beta[g]))
        resid, curve = w * (q - y), w * q * (1 - q)
        grad = np.stack([np.bincount(g, resid * x[:, i], n_groups) for i in range(k)], 1)
        grad += lam * beta
        hess = np.empty((n_groups, k, k))
        for i in range(k):
            for j in range(i, k):
                hess[:, i, j] = hess[:, j, i] = np.bincount(g, curve * x[:, i] * x[:, j], n_groups)
        hess += np.diag(lam)
        beta -= np.linalg.solve(hess, grad[..., None])[..., 0]
    return beta


class Frame:
    """A call frame as arrays, with units coded once."""

    def __init__(self, d: pl.DataFrame, key: str):
        self.d = d
        self.season = d["season"].to_numpy()
        self.week = d["week"].to_numpy()
        self.y = d["y"].to_numpy().astype(float)
        self.z = S.logit(d["p"].to_numpy())
        self.key_names = d[key].fill_null("?").to_numpy().astype(str)
        self.oc_names = d["oc"].fill_null("?").to_numpy().astype(str)
        names, codes = np.unique(np.concatenate([self.key_names, self.oc_names]),
                                 return_inverse=True)  # fmt: skip
        self.n_units = len(names)
        self.g = codes[: d.height]
        self.o = codes[d.height :]
        self.unknown = int(np.searchsorted(names, "?")) if "?" in names else -1
        self._x: dict[str, np.ndarray] = {}

    def x(self, kind):
        if kind not in self._x:
            self._x[kind] = design(self.d, kind)
        return self._x[kind]


def predict(f: Frame, s: int, kind: str, decay: float, lam0: float, lams: float,
            y: np.ndarray | None = None, oc: bool = False) -> np.ndarray:  # fmt: skip
    """The chance of each call in season `s` from a fit on every season before it."""
    y = f.y if y is None else y
    tr, te = f.season < s, f.season == s
    w = decay ** (s - 1 - f.season[tr])
    x = f.x(kind)
    lam = np.array([lam0] + [lams] * (x.shape[1] - 1))
    g, o, n = f.g[tr], f.o[tr], f.n_units
    off_g, off_o = np.zeros(tr.sum()), np.zeros(tr.sum())
    beta = fit_effects(x[tr], f.z[tr], y[tr], g, n, lam, w)
    gamma = np.zeros((n, 1))
    if oc:
        one = np.ones((tr.sum(), 1))
        for _ in range(3):
            off_g = np.einsum("ij,ij->i", x[tr], beta[g])
            gamma = fit_effects(
                one, f.z[tr] + off_g, y[tr], o, n, np.array([lam0]), w * (o != f.unknown)
            )
            off_o = gamma[o, 0]
            beta = fit_effects(x[tr], f.z[tr] + off_o, y[tr], g, n, lam, w)
    eff = beta[f.g[te]]
    seen = np.zeros(n, bool)
    seen[g] = True
    eta = f.z[te] + np.einsum("ij,ij->i", x[te], eff)
    if oc:
        known_o = f.o[te] != f.unknown
        eta = eta + gamma[f.o[te], 0] * known_o
        # a key never seen borrows the man's own effect as a coordinator
        borrow = ~seen[f.g[te]]
        eta = eta + np.where(borrow, gamma[f.g[te], 0], 0.0)
    return S.expit(eta)


def tune(f: Frame, s: int, kind: str, oc: bool = False) -> tuple[float, float, float]:
    """(decay, intercept penalty, slope penalty) that forecast season s-1 best."""
    v = f.season == s - 1
    best, out = np.inf, (0.8, 30.0, 100.0)
    slopes = LAMS if kind != "mean" else (100.0,)
    for decay in DECAYS:
        for lam0 in LAM0:
            for lams in slopes:
                loss = S.log_loss(f.y[v], predict(f, s - 1, kind, decay, lam0, lams, oc=oc)).mean()
                if loss < best:
                    best, out = loss, (decay, lam0, lams)
    return out


def walk(f: Frame, kind: str, seasons, oc: bool = False, y=None, hyper: dict | None = None):
    """Out-of-season chances for every row of `seasons` (NaN elsewhere), and each season's
    hyperparameters."""
    out = np.full(len(f.y), np.nan)
    hyper = dict(hyper or {})
    for s in seasons:
        if s not in hyper:
            hyper[s] = tune(f, s, kind, oc)
        out[f.season == s] = predict(f, s, kind, *hyper[s], y=y, oc=oc)
    return out, hyper


def trees(f: Frame, seasons, prior: np.ndarray) -> np.ndarray:
    """Rung 4: boosted trees on the situation, the league chance and the walk-forward card
    (`prior`: rows x features, made from seasons before each row's)."""
    x = np.column_stack([f.d.select(SITUATION).to_numpy(), f.z, prior])
    out = np.full(len(f.y), np.nan)
    for s in seasons:
        tr = (f.season < s) & (f.season >= s - 4) & ~np.isnan(prior[:, 0])
        m = HistGradientBoostingClassifier(**S.TREES).fit(x[tr], f.y[tr])
        out[f.season == s] = np.clip(m.predict_proba(x[f.season == s])[:, 1], 1e-4, 1 - 1e-4)
    return out


def card_features(f: Frame, seasons, decay: float = 0.8) -> np.ndarray:
    """Per row, from seasons before its own: the key's mean effect, its slopes, the
    coordinator's effect, the key's surprise and its calls seen."""
    out = np.full((len(f.y), 7), np.nan)
    prof = S.profile(f.d.with_columns(_k=pl.Series(f.key_names)), "_k")
    for s in seasons:
        tr, te = f.season < s, f.season == s
        if not tr.any():
            continue
        w = decay ** (s - 1 - f.season[tr])
        x = f.x("slopes")
        beta = fit_effects(x[tr], f.z[tr], f.y[tr], f.g[tr], f.n_units,
                           np.array([30.0, 100.0, 100.0, 100.0]), w)  # fmt: skip
        oc = fit_effects(np.ones((tr.sum(), 1)), f.z[tr], f.y[tr], f.o[tr], f.n_units,
                         np.array([30.0]), w)  # fmt: skip
        past = (
            prof.filter(c("season") < s)
            .group_by("unit")
            .agg(v=(c("surprise") * c("n")).sum() / c("n").sum())
        )
        surprise = dict(zip(past["unit"].to_list(), past["v"].to_list(), strict=True))
        calls = np.bincount(f.g[tr], minlength=f.n_units)
        out[te, :4] = beta[f.g[te]]
        out[te, 4] = np.where(f.o[te] == f.unknown, 0.0, oc[f.o[te], 0])
        out[te, 5] = [surprise.get(k, 0.0) for k in f.key_names[te]]
        out[te, 6] = np.log1p(calls[f.g[te]])
    return out


def gain(f: Frame, base: np.ndarray, new: np.ndarray, seasons, rows=None) -> dict:
    """The percent of `base`'s log loss that `new` removes, with its 90% interval (season-weeks
    resampled)."""
    m = np.isin(f.season, list(seasons))
    if rows is not None:
        m &= rows
    a, b = S.log_loss(f.y[m], base[m]), S.log_loss(f.y[m], new[m])
    _, idx = np.unique(f.season[m] * 100 + f.week[m], return_inverse=True)
    sums = np.bincount(idx, a - b)
    counts = np.bincount(idx).astype(float)
    lo, hi = block_interval(sums, counts, 2000, 0)
    ref = a.mean()
    return {"pct": 100 * (a - b).mean() / ref, "lo": 100 * lo / ref, "hi": 100 * hi / ref,
            "n": int(m.sum())}  # fmt: skip


def per_season(f: Frame, base, new, seasons) -> dict[int, float]:
    return {s: gain_point(f, base, new, f.season == s) for s in seasons}


def gain_point(f: Frame, base, new, m) -> float:
    a, b = S.log_loss(f.y[m], base[m]), S.log_loss(f.y[m], new[m])
    return float(100 * (a - b).sum() / a.sum())
