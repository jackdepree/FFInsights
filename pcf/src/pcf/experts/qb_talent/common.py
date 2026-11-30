"""qb-talent's shared pieces: the report, the pull (k from earlier seasons), the walk, the gain with
QBs resampled, and per-season gains (W13). Every fit for a target season t uses rows from seasons
before t only (decision 0061)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.validation import stabilize as st

c = pl.col
FLOOR, FLOOR2 = 200, 100
GAME_FLOOR = 15
DRAWS = 2000
TEST = tuple(range(2016, 2025))
EARLIER = tuple(range(2010, 2016))
MIN_FIT = 20  # earlier rows a walk fit needs
COPIES = 19
Z80 = 1.2815515655446004
PROJECT_DIR = Path(__file__).resolve().parents[4] / "projects" / "qb-talent"


def report_dir() -> Path:
    p = PROJECT_DIR / "build"
    p.mkdir(parents=True, exist_ok=True)
    return p


class Report:
    """Lines printed and kept, written to `projects/qb-talent/build/<name>.txt`, with metrics."""

    def __init__(self, name: str):
        self.name = name
        self.lines: list[str] = []
        self.metrics: dict[str, float] = {}

    def __call__(self, *lines: str) -> None:
        for line in lines or ("",):
            print(line, flush=True)
            self.lines.append(line)

    def metric(self, key: str, value: float) -> None:
        self.metrics[key] = float(value)

    def save(self) -> Path:
        path = report_dir() / f"{self.name}.txt"
        path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        return path


def rng(offset: int = 0) -> np.random.Generator:
    return np.random.default_rng(get_config().seed + offset)


# ---------------------------------------------------------------- the pull
def centred(s: pl.DataFrame, num: str, den: str, floor: float, floor_col: str = "db") -> pl.DataFrame:
    """Season rows passing the floor: rate, its season mean over those rows (mu), x = rate - mu."""
    r = s.filter(c(floor_col) >= floor, c(den) > 0).with_columns(rate=c(num) / c(den), den_=c(den))
    return r.with_columns(mu=(c(num).sum() / c(den).sum()).over("season")).with_columns(
        x=c("rate") - c("mu")
    )


class Pull:
    """Stabilization's k for one rate, fit on QB seasons up to a season (cached), and the season
    means over the floor's rows."""

    def __init__(self, g: pl.DataFrame, s: pl.DataFrame, num: str, den: str, floor: float = FLOOR,
                 floor_col: str = "db"):  # fmt: skip
        self.g, self.num, self.den = g, num, den
        self.rows = centred(s, num, den, floor, floor_col)
        self.mu = dict(self.rows.group_by("season").agg(c("mu").first()).iter_rows())
        self._k: dict[int, float] = {}
        self._s2: dict[int, float] = {}

    def k(self, through: int) -> float:
        if through not in self._k:
            rows = self.rows.filter(c("season") <= through).with_columns(den=c("den_"))
            games = (
                self.g.filter(c("season") <= through, c(self.den) > 0)
                .join(rows.select("season", "id", "rate"), on=["season", "id"])
                .with_columns(num=c(self.num), den=c(self.den))
                .with_columns(n_games=pl.len().over("season", "id"))
            )
            if rows.height < 10 or games.height < 20:
                self._k[through], self._s2[through] = float("nan"), float("nan")
            else:
                s2, t2 = st.components(rows, games, key=("id", "season"))
                self._k[through], self._s2[through] = st.k_of(s2, t2), s2
        return self._k[through]

    def sigma2(self, through: int) -> float:
        self.k(through)
        return self._s2[through]

    def mu_of(self, season: int) -> float:
        return self.mu.get(int(season), float("nan"))


# ---------------------------------------------------------------- the walk and the scores
def walk_ols(X, y, w, tgt, min_rows: int = MIN_FIT, intercept: bool = False) -> np.ndarray:
    """Each target season's forecast from a weighted least squares fit on earlier targets' rows
    (finite rows only)."""
    y = np.asarray(y, float)
    X = np.asarray(X, float).reshape(len(y), -1)
    if intercept:
        X = np.column_stack([np.ones(len(y)), X])
    w, tgt = np.asarray(w, float), np.asarray(tgt)
    ok = np.isfinite(X).all(1) & np.isfinite(y) & np.isfinite(w)
    fc = np.full(len(y), np.nan)
    for t in np.unique(tgt):
        tr, te = ok & (tgt < t), (tgt == t) & np.isfinite(X).all(1)
        if tr.sum() < min_rows:
            continue
        b = st.wls(X[tr], y[tr], w[tr])
        fc[te] = X[te] @ b
    return fc


def walk_coefs(X, y, w, tgt, min_rows: int = MIN_FIT) -> dict[int, np.ndarray]:
    y = np.asarray(y, float)
    X = np.asarray(X, float).reshape(len(y), -1)
    ok = np.isfinite(X).all(1) & np.isfinite(y)
    out = {}
    for t in np.unique(tgt):
        tr = ok & (tgt < t)
        if tr.sum() >= min_rows:
            out[int(t)] = st.wls(X[tr], y[tr], np.asarray(w, float)[tr])
    return out


def r(x, y, w=None) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 5:
        return float("nan")
    if w is None:
        return float(np.corrcoef(x[ok], y[ok])[0, 1])
    w = np.asarray(w, float)[ok]
    x, y = x[ok], y[ok]
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    cov = np.average((x - mx) * (y - my), weights=w)
    return float(cov / np.sqrt(np.average((x - mx) ** 2, weights=w) * np.average((y - my) ** 2, weights=w)))


def boot_r(ids, x, y, draws: int = DRAWS, seed: int = 0) -> tuple[float, float]:
    ids, x, y = np.asarray(ids), np.asarray(x, float), np.asarray(y, float)
    u, inv = np.unique(ids, return_inverse=True)
    idx = [np.where(inv == k)[0] for k in range(len(u))]
    g = rng(seed)
    out = []
    for _ in range(draws):
        pick = np.concatenate([idx[k] for k in g.integers(0, len(u), len(u))])
        out.append(r(x[pick], y[pick]))
    return tuple(np.nanpercentile(out, [5, 95]))


def boot_kept(ids_s, xs, ys, ids_m, xm, ym, draws: int = DRAWS, seed: int = 0):
    """Movers' r over stayers' r, with a 90% interval resampling QBs within each group."""
    def one(ids, x, y, g):
        ids, x, y = np.asarray(ids), np.asarray(x, float), np.asarray(y, float)
        u, inv = np.unique(ids, return_inverse=True)
        idx = [np.where(inv == k)[0] for k in range(len(u))]
        pick = np.concatenate([idx[k] for k in g.integers(0, len(u), len(u))])
        return r(x[pick], y[pick])

    g = rng(seed)
    out = []
    for _ in range(draws):
        a, b = one(ids_s, xs, ys, g), one(ids_m, xm, ym, g)
        out.append(b / a if a and np.isfinite(a) and abs(a) > 1e-9 else np.nan)
    return tuple(np.nanpercentile(out, [5, 95]))


def gain(y, w, base, model, ids, draws: int = DRAWS, seed: int = 0) -> dict:
    """1 - weighted squared error of model / base, with a 90% interval resampling QBs."""
    y, w, base, model, ids = (np.asarray(a) for a in (y, w, base, model, ids))
    ok = np.isfinite(base.astype(float)) & np.isfinite(model.astype(float)) & np.isfinite(y.astype(float))
    y, w, base, model, ids = y[ok].astype(float), w[ok].astype(float), base[ok].astype(float), model[ok].astype(float), ids[ok]
    if len(y) == 0:
        return {"gain": np.nan, "lo": np.nan, "hi": np.nan, "n": 0}
    eb, em = w * (y - base) ** 2, w * (y - model) ** 2
    _, inv = np.unique(ids, return_inverse=True)
    a, b = np.bincount(inv, em), np.bincount(inv, eb)
    idx = rng(seed).integers(0, len(a), (draws, len(a)))
    gs = 1 - a[idx].sum(1) / b[idx].sum(1)
    lo, hi = np.percentile(gs, [5, 95])
    return {"gain": float(1 - em.sum() / eb.sum()), "lo": float(lo), "hi": float(hi), "n": int(ok.sum())}


def fmt(gd: dict) -> str:
    return f"{100 * gd['gain']:+.2f}% ({100 * gd['lo']:+.2f} to {100 * gd['hi']:+.2f}), n {gd['n']}"


def clear(gd: dict) -> bool:
    return bool(np.isfinite(gd["lo"]) and gd["lo"] > 0)


def per_season(y, w, base, model, season) -> dict[int, float]:
    y, w, base, model, season = (np.asarray(a, float) for a in (y, w, base, model, season))
    out = {}
    for t in np.unique(season):
        m = (season == t) & np.isfinite(base) & np.isfinite(model) & np.isfinite(y)
        if m.sum():
            out[int(t)] = float(1 - np.sum(w[m] * (y[m] - model[m]) ** 2) / np.sum(w[m] * (y[m] - base[m]) ** 2))
    return out


def per_season_txt(d: dict[int, float]) -> str:
    return "; ".join(f"{t} {100 * v:+.1f}%" for t, v in d.items())


def shuffled_copies(x: np.ndarray, season: np.ndarray, copies: int = COPIES, seed: int = 0):
    """`copies` versions of x, each shuffled among rows of the same season (the shuffled null)."""
    g = rng(1000 + seed)
    out = []
    for _ in range(copies):
        z = np.array(x, float, copy=True)
        for t in np.unique(season):
            m = np.where(season == t)[0]
            z[m] = z[g.permutation(m)]
        out.append(z)
    return out
