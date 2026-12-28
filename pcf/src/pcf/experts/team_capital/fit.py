"""Walk-forward fits and the pass rules' numbers. Every fit reads earlier seasons only."""

from collections.abc import Sequence

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

DRAWS = 2000
COPIES = 19


def ols_walk(x: np.ndarray, y: np.ndarray, season: np.ndarray, tests: Sequence[int]) -> np.ndarray:
    """Least squares (with an intercept) refit for each test season on the seasons before it.
    NaN outside the test seasons."""
    x1 = np.column_stack([np.ones(len(x)), x])
    out = np.full(len(y), np.nan)
    for t in tests:
        past, now = season < t, season == t
        coef = np.linalg.lstsq(x1[past], y[past], rcond=None)[0]
        out[now] = x1[now] @ coef
    return out


def trees_walk(
    x: np.ndarray,
    y: np.ndarray,
    season: np.ndarray,
    tests: Sequence[int],
    fits: int = 10,
    loss: str = "squared_error",
    alpha: float = 0.9,
) -> np.ndarray:
    """Boosted trees, the mean of `fits` differently seeded fits (tree results move by seed)."""
    out = np.full(len(y), np.nan)
    for t in tests:
        past, now = season < t, season == t
        preds = []
        for seed in range(fits):
            m = GradientBoostingRegressor(
                n_estimators=150, max_depth=3, learning_rate=0.05, subsample=0.8,
                min_samples_leaf=15, random_state=seed, loss=loss, alpha=alpha,
            )  # fmt: skip
            preds.append(m.fit(x[past], y[past]).predict(x[now]))
        out[now] = np.mean(preds, axis=0)
    return out


def clusters(ids: np.ndarray, draws: int = DRAWS, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Player-resampling weights: (draws x players) counts and each row's player index."""
    _, inv = np.unique(ids, return_inverse=True)
    n = inv.max() + 1
    rng = np.random.default_rng(seed)
    return rng.multinomial(n, np.full(n, 1 / n), size=draws), inv


def gain(
    y: np.ndarray, base: np.ndarray, new: np.ndarray, ids: np.ndarray, season: np.ndarray,
    mask: np.ndarray | None = None, draws: int = DRAWS,
) -> dict:  # fmt: skip
    """Percent of squared error `new` removes from `base` (positive: new is better), its 90%
    interval by player resampling, and the gain season by season."""
    ok = ~np.isnan(base) & ~np.isnan(new)
    if mask is not None:
        ok &= mask
    eb, en = (y[ok] - base[ok]) ** 2, (y[ok] - new[ok]) ** 2
    w, inv = clusters(ids[ok], draws)
    a = w @ np.bincount(inv, eb, w.shape[1])
    b = w @ np.bincount(inv, en, w.shape[1])
    lo, hi = np.percentile(100 * (1 - b / a), [5, 95])
    s = season[ok]
    by = {int(t): float(100 * (1 - en[s == t].sum() / eb[s == t].sum())) for t in np.unique(s)}
    return {
        "gain": float(100 * (1 - en.sum() / eb.sum())),
        "lo": float(lo),
        "hi": float(hi),
        "by": by,
        "rmse_base": float(np.sqrt(eb.mean())),
        "rmse_new": float(np.sqrt(en.mean())),
        "n": int(ok.sum()),
    }


def shuffle_within(x: np.ndarray, keys: np.ndarray, seed: int) -> np.ndarray:
    """Rows of `x` permuted among rows sharing a key: the same numbers, the wrong player."""
    rng = np.random.default_rng(seed)
    out = x.copy()
    for k in np.unique(keys):
        i = np.flatnonzero(keys == k)
        out[i] = x[rng.permutation(i)]
    return out


def show(g: dict) -> str:
    by = ", ".join(f"{k}: {v:+.1f}" for k, v in g["by"].items())
    return (
        f"{g['gain']:+.2f}% (90% {g['lo']:+.2f} to {g['hi']:+.2f}), RMSE {g['rmse_base']:.4f} -> "
        f"{g['rmse_new']:.4f}, n {g['n']}; by season {by}"
    )
