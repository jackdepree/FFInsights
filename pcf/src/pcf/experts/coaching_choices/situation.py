"""The league situation model and each unit-season's call profile against it.

- **Situation model:** boosted trees on the up to 4 seasons before (at least 3) → `p`.
- **Over expected:** a unit's calls minus `p`, averaged (pass rate or go rate over expected).
- **Surprise (readability):** the unit's log loss under the model after its own average (an
  intercept solved so its predicted rate equals its real one), minus the loss the model expects
  there. Negative: easier to read than the situation says."""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier

from pcf.experts.coaching_choices.data import SITUATION

c = pl.col
TREES = {"max_iter": 200, "learning_rate": 0.1, "max_leaf_nodes": 31, "min_samples_leaf": 100,
         "random_state": 0}  # fmt: skip
MIN_PRIOR, MAX_PRIOR = 3, 4


def expit(x):
    return 1.0 / (1.0 + np.exp(-x))


def logit(p):
    return np.log(p / (1 - p))


def log_loss(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def walk(df: pl.DataFrame, min_prior: int = MIN_PRIOR, feats=SITUATION) -> pl.DataFrame:
    """`df` (a `y` and the situation) with `p` from earlier seasons; seasons without enough
    history are dropped."""
    have = sorted(df["season"].unique().to_list())
    out = []
    for s in have:
        train = [t for t in have if t < s][-MAX_PRIOR:]
        if len(train) < min_prior:
            continue
        t, v = df.filter(c("season").is_in(train)), df.filter(c("season") == s)
        m = HistGradientBoostingClassifier(**TREES).fit(
            t.select(feats).to_numpy(), t["y"].to_numpy()
        )
        p = np.clip(m.predict_proba(v.select(feats).to_numpy())[:, 1], 1e-4, 1 - 1e-4)
        out.append(v.with_columns(p=pl.Series(p)))
    return pl.concat(out)


def intercepts(z: np.ndarray, y: np.ndarray, g: np.ndarray, n: int) -> np.ndarray:
    """Each group's own average, on the logit scale, beside `z`."""
    a = np.zeros(n)
    for _ in range(40):
        q = expit(z + a[g])
        a -= np.bincount(g, q - y, n) / np.maximum(np.bincount(g, q * (1 - q), n), 1e-9)
        a = np.clip(a, -10, 10)
    return a


def profile(df: pl.DataFrame, unit: str, y: np.ndarray | None = None) -> pl.DataFrame:
    """One row per (`unit`, season): `n`, `oe` (rate over expected) and its standard error,
    `surprise` and its standard error. `y` swaps in another set of calls (a copy)."""
    d = df.with_row_index("_i").filter(c(unit).is_not_null())
    calls = d["y"].to_numpy() if y is None else y[d["_i"].to_numpy()]
    key = d.select(k=c(unit) + "|" + c("season").cast(pl.String))["k"].to_numpy()
    codes, g = np.unique(key, return_inverse=True)
    size = len(codes)
    n = np.bincount(g, minlength=size)
    p = d["p"].to_numpy()
    z = logit(p)
    q = np.clip(expit(z + intercepts(z, calls, g, size)[g]), 1e-6, 1 - 1e-6)
    diff = log_loss(calls, q) + (q * np.log(q) + (1 - q) * np.log(1 - q))
    s = np.bincount(g, diff, size) / n
    s_var = np.bincount(g, (diff - s[g]) ** 2, size) / np.maximum(n - 1, 1) / n
    oe = np.bincount(g, calls - p, size) / n
    oe_var = np.bincount(g, p * (1 - p), size) / n**2
    parts = np.char.rpartition(codes.astype(str), "|")
    return pl.DataFrame(
        {
            "unit": parts[:, 0],
            "season": parts[:, 2].astype(np.int64),
            "n": n,
            "oe": oe,
            "oe_se": np.sqrt(oe_var),
            "surprise": s,
            "surprise_se": np.sqrt(s_var),
        }
    )


def draw(df: pl.DataFrame, unit: str | None, rng: np.random.Generator) -> np.ndarray:
    """A signal-free copy of `y`: drawn from the model. With `unit`, each unit-season keeps its
    own average (exactly as readable as the model says); without, no coach effect at all."""
    p = df["p"].to_numpy()
    if unit is not None:
        key = df.select(
            k=c(unit).fill_null("?") + "|" + c("season").cast(pl.String)
        )["k"].to_numpy()
        _, g = np.unique(key, return_inverse=True)
        z = logit(p)
        p = expit(z + intercepts(z, df["y"].to_numpy(), g, g.max() + 1)[g])
    return (rng.random(len(p)) < p).astype(float)
