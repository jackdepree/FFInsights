"""player-opportunity's ladder, walk, ranges and scores (decision 0066, calls 10-24).

The ladder (the brief's; the tie goes to the simpler rung):
0. his last-8 counts;
1. snaps × opportunities per snap × the team's plays: participation's snap share given he
   plays, × his recency-weighted, pulled share per snap, × the team's last-8 targets (carries);
2. rung 1 with the team's volume forecast from the line and the opponent;
3. rung 2 with designed and undesigned targets apart (receivers and tight ends, 2022 on).

Each rung's raw product is calibrated by a walk-forward least-squares line per position, fit on
earlier seasons' games he played; the unconditional forecast is that times his chance of a snap.
Ranges: a negative binomial around the mean (its dispersion fit on earlier seasons), mixed with a
point at zero for the chance he doesn't play.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import polars as pl
from scipy import stats

from pcf.validation import stabilize as S

c = pl.col
QS = (0.1, 0.5, 0.9)
GRID = np.arange(0, 81)


# ---------------------------------------------------------------- the pull (opportunities per snap)
def pull_params(d: pl.DataFrame, share: str, train: Sequence[int]) -> dict[str, tuple[float, float]]:
    """Per position: (mu, k) for a share per snap, from earlier seasons' games he played: mu the
    position's pooled share per snap, k = sigma2 / tau2 (`pcf.validation.stabilize`), with a game's
    snap share as its attempts."""
    g = d.filter(c("played") & c("season").is_in(list(train)) & (c("snap_share") > 0))
    g = g.with_columns(num=c(share), den=c("snap_share"))
    out = {}
    for pos in ("RB", "WR", "TE"):
        x = g.filter(c("pos") == pos)
        if x.height == 0:
            continue
        mu = float(x["num"].sum() / x["den"].sum())
        season = x.group_by("gsis_id", "season").agg(
            num=c("num").sum(), den=c("den").sum(), n_games=pl.len()
        )
        season = season.with_columns(rate=c("num") / c("den"), x=c("num") / c("den") - mu)
        games = x.join(season.select("gsis_id", "season", "rate", "n_games"), on=["gsis_id", "season"])
        sigma2, tau2 = S.components(season, games)
        out[pos] = (mu, S.k_of(sigma2, tau2))
    return out


def pulled(d: pl.DataFrame, num: str, den: str, params: dict[str, tuple[float, float]],
           name: str) -> pl.DataFrame:  # fmt: skip
    """`name` = mu + n / (n + k) (num / den - mu), with n = den (snap-games, weighted)."""
    mu = c("pos").replace_strict({p: v[0] for p, v in params.items()}, return_dtype=pl.Float64)
    k = c("pos").replace_strict({p: v[1] for p, v in params.items()}, return_dtype=pl.Float64)
    n = c(den).fill_null(0.0)
    raw = pl.when(n > 0).then(c(num) / n).otherwise(mu)
    return d.with_columns((mu + n / (n + k) * (raw - mu)).alias(name))


# ---------------------------------------------------------------- the walk
def ols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.linalg.lstsq(np.column_stack([np.ones(len(y)), X]), y, rcond=None)[0]


def predict(b: np.ndarray, X: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones(len(X)), X]) @ b


def walk(
    d: pl.DataFrame,
    y: str,
    feats: Sequence[str] | Callable[[int], Sequence[str]],
    test: Sequence[int],
    train_from: int,
    by_pos: bool = True,
    prepare: Callable[[pl.DataFrame, int], pl.DataFrame] | None = None,
    train_where: pl.Expr | None = None,
) -> pl.DataFrame:
    """Walk-forward least squares by season: each test season fit on games he played in
    `train_from`..season-1, then applied to every row of the test season (played or not). Returns
    the test rows with `pred` (given he plays). `prepare(frame, season)` builds season-dependent
    columns (the pull) from training seasons only. `train_where` replaces "he played" as the
    training rows' rule (the rest-of-season forecasts train on every rostered row)."""
    out = []
    rule = c("played") if train_where is None else train_where
    for s in test:
        part = d.filter(c("season").is_between(train_from, s))
        if prepare is not None:
            part = prepare(part, s)
        f = list(feats(s) if callable(feats) else feats)
        tr = part.filter((c("season") < s) & rule)
        te = part.filter(c("season") == s)
        groups = ("RB", "WR", "TE") if by_pos else (None,)
        for pos in groups:
            a = tr if pos is None else tr.filter(c("pos") == pos)
            e = te if pos is None else te.filter(c("pos") == pos)
            if e.height == 0:
                continue
            b = ols(a.select(f).to_numpy().astype(float), a[y].to_numpy().astype(float))
            pred = np.clip(predict(b, e.select(f).to_numpy().astype(float)), 0.0, None)
            out.append(e.with_columns(pred=pl.Series(pred)))
    return pl.concat(out)


# ---------------------------------------------------------------- ranges
def dispersion(y: np.ndarray, m: np.ndarray) -> float:
    """phi in Var = m + phi m^2, by moments on earlier seasons' games played (floored at 0)."""
    m = np.clip(m, 1e-6, None)
    return float(max(0.0, (np.mean((y - m) ** 2) - np.mean(m)) / np.mean(m**2)))


def cdf(m: np.ndarray, phi: float, p_play: np.ndarray | None = None) -> np.ndarray:
    """The forecast's CDF on GRID (rows × values): a negative binomial with mean m and dispersion
    phi (Poisson when phi is 0), mixed with a point at 0 of weight 1 - p_play."""
    m = np.clip(m, 1e-6, None)[:, None]
    if phi <= 1e-9:
        F = stats.poisson.cdf(GRID[None, :], m)
    else:
        r = 1.0 / phi
        F = stats.nbinom.cdf(GRID[None, :], r, r / (r + m))
    if p_play is not None:
        p = np.clip(p_play, 0.0, 1.0)[:, None]
        F = (1 - p) + p * F
    return F


def quantiles(F: np.ndarray, qs: Sequence[float] = QS) -> np.ndarray:
    """Rows × len(qs): the smallest grid value whose CDF reaches each q."""
    return np.stack([GRID[np.argmax(F >= q - 1e-12, axis=1)] for q in qs], axis=1).astype(float)


def coverage(F: np.ndarray, y: np.ndarray, seed: int = 0) -> tuple[float, float]:
    """The 80% range's coverage: inclusive ([q10, q90] counts a tie at a bound), and randomized
    (the randomized PIT within 0.1-0.9, which splits ties at a bound fairly)."""
    q = quantiles(F, (0.1, 0.9))
    inc = float(np.mean((y >= q[:, 0]) & (y <= q[:, 1])))
    yi = np.clip(y.astype(int), 0, GRID[-1])
    hi = F[np.arange(len(y)), yi]
    lo = np.where(yi > 0, F[np.arange(len(y)), np.clip(yi - 1, 0, None)], 0.0)
    u = lo + np.random.default_rng(seed).random(len(y)) * (hi - lo)
    return inc, float(np.mean((u >= 0.1) & (u <= 0.9)))


def pinball(q: np.ndarray, y: np.ndarray, qs: Sequence[float] = QS) -> np.ndarray:
    """Per row: the mean pinball loss over the quantiles (the range score; lower is better)."""
    d = y[:, None] - q
    t = np.asarray(qs)[None, :]
    return np.mean(np.maximum(t * d, (t - 1) * d), axis=1)


# ---------------------------------------------------------------- scores
def gain(ea: np.ndarray, eb: np.ndarray, cluster: np.ndarray, seed: int, draws: int = 1000):
    """Share of b's loss that a removes (positive: a is better), with a 90% interval from
    resampled clusters (team-seasons)."""
    u, inv = np.unique(cluster, return_inverse=True)
    sa, sb = np.bincount(inv, ea), np.bincount(inv, eb)
    rng = np.random.default_rng(seed)
    w = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), size=draws)
    boot = 1 - (w @ sa) / (w @ sb)
    lo, hi = np.quantile(boot, [0.05, 0.95])
    return float(1 - sa.sum() / sb.sum()), float(lo), float(hi)


def by_season(ea: np.ndarray, eb: np.ndarray, season: np.ndarray) -> dict[int, float]:
    return {int(s): float(1 - ea[season == s].sum() / eb[season == s].sum()) for s in np.unique(season)}


def shuffle_within(d: pl.DataFrame, cols: Sequence[str], by: Sequence[str], seed: int) -> pl.DataFrame:
    """The columns moved together to another row of the same group (a copy with no link to its
    row). Repeatable: rows are sorted first and the group order is kept."""
    d = d.with_row_index("_i")
    order = d.sort([*by, "_i"])
    rng = np.random.default_rng(seed)
    gid = order.select(pl.struct(by).rank("dense").alias("g"))["g"].to_numpy()
    perm = np.arange(order.height)
    starts = np.flatnonzero(np.r_[True, gid[1:] != gid[:-1]])
    ends = np.r_[starts[1:], order.height]
    for a, b in zip(starts, ends, strict=True):
        perm[a:b] = a + rng.permutation(b - a)
    moved = order.select(cols)[perm]
    out = order.drop(cols).with_columns(moved).sort("_i").drop("_i")
    return out.select(d.drop("_i").columns)


__all__ = [
    "by_season", "cdf", "coverage", "dispersion", "gain", "ols", "pinball", "predict",
    "pull_params", "pulled", "quantiles", "shuffle_within", "walk",
]  # fmt: skip
