"""line-play's shared pieces: the report, the walk (every fit for a target season uses earlier
seasons only), the gain with team-seasons resampled, per-season gains (W13), the shuffled copies
(the line's values shuffled among teams in the same week) and the range score (decision 0064)."""

# ruff: noqa: E501

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.validation import stabilize as st

c = pl.col
DRAWS = 2000
COPIES = 19
MIN_FIT = 200
Z80 = 1.2815515655446004
PROJECT_DIR = Path(__file__).resolve().parents[4] / "projects" / "line-play"


def report_dir() -> Path:
    p = PROJECT_DIR / "build"
    p.mkdir(parents=True, exist_ok=True)
    return p


class Report:
    """Lines printed and kept, written to `projects/line-play/build/<name>.txt`."""

    def __init__(self, name: str):
        self.name = name
        self.lines: list[str] = []

    def __call__(self, *lines: str) -> None:
        for line in lines or ("",):
            print(line, flush=True)
            self.lines.append(line)

    def save(self) -> Path:
        path = report_dir() / f"{self.name}.txt"
        path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        return path


def save_verdicts(d: dict) -> None:
    p = report_dir() / "verdicts.json"
    old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    old.update(d)
    p.write_text(json.dumps(old, indent=1, default=float), encoding="utf-8")


def rng(offset: int = 0) -> np.random.Generator:
    return np.random.default_rng(get_config().seed + offset)


# ---------------------------------------------------------------- the walk
def walk_ols(X, y, w, tgt, min_rows: int = MIN_FIT, intercept: bool = False) -> np.ndarray:
    """Each target season's forecast from a weighted least squares fit on earlier seasons' rows."""
    y = np.asarray(y, float)
    X = np.asarray(X, float).reshape(len(y), -1)
    if intercept:
        X = np.column_stack([np.ones(len(y)), X])
    w, tgt = np.asarray(w, float), np.asarray(tgt)
    ok = np.isfinite(X).all(1) & np.isfinite(y) & np.isfinite(w) & (w > 0)
    fc = np.full(len(y), np.nan)
    for t in np.unique(tgt):
        tr, te = ok & (tgt < t), (tgt == t) & np.isfinite(X).all(1)
        if tr.sum() < min_rows:
            continue
        fc[te] = X[te] @ st.wls(X[tr], y[tr], w[tr])
    return fc


def walk_coefs(X, y, w, tgt, min_rows: int = MIN_FIT) -> dict[int, np.ndarray]:
    y = np.asarray(y, float)
    X = np.asarray(X, float).reshape(len(y), -1)
    w = np.asarray(w, float)
    ok = np.isfinite(X).all(1) & np.isfinite(y) & (w > 0)
    out = {}
    for t in np.unique(tgt):
        tr = ok & (np.asarray(tgt) < t)
        if tr.sum() >= min_rows:
            out[int(t)] = st.wls(X[tr], y[tr], w[tr])
    return out


# ---------------------------------------------------------------- scores
def gain(y, w, base, model, ids, draws: int = DRAWS, seed: int = 0) -> dict:
    """1 - weighted squared error of `model` over `base`, with a 90% interval resampling `ids`."""
    y, w, base, model, ids = (np.asarray(a) for a in (y, w, base, model, ids))
    ok = (
        np.isfinite(base.astype(float))
        & np.isfinite(model.astype(float))
        & np.isfinite(y.astype(float))
        & (w > 0)
    )
    y, w, base, model, ids = (
        y[ok].astype(float),
        w[ok].astype(float),
        base[ok].astype(float),
        model[ok].astype(float),
        ids[ok],
    )
    if len(y) == 0:
        return {"gain": np.nan, "lo": np.nan, "hi": np.nan, "n": 0}
    eb, em = w * (y - base) ** 2, w * (y - model) ** 2
    _, inv = np.unique(ids, return_inverse=True)
    a, b = np.bincount(inv, em), np.bincount(inv, eb)
    idx = rng(seed).integers(0, len(a), (draws, len(a)))
    gs = 1 - a[idx].sum(1) / b[idx].sum(1)
    lo, hi = np.percentile(gs, [5, 95])
    return {
        "gain": float(1 - em.sum() / eb.sum()),
        "lo": float(lo),
        "hi": float(hi),
        "n": int(ok.sum()),
    }


def fmt(gd: dict) -> str:
    return (
        f"{100 * gd['gain']:+.2f}% ({100 * gd['lo']:+.2f} to {100 * gd['hi']:+.2f}), n {gd['n']:,}"
    )


def clear(gd: dict) -> bool:
    return bool(np.isfinite(gd["lo"]) and gd["lo"] > 0)


def below(gd: dict) -> bool:
    return bool(np.isfinite(gd["hi"]) and gd["hi"] < 0)


def per_season(y, w, base, model, season) -> dict[int, float]:
    y, w, base, model, season = (np.asarray(a, float) for a in (y, w, base, model, season))
    out = {}
    for t in np.unique(season):
        m = (season == t) & np.isfinite(base) & np.isfinite(model) & np.isfinite(y) & (w > 0)
        if m.sum():
            out[int(t)] = float(
                1 - np.sum(w[m] * (y[m] - model[m]) ** 2) / np.sum(w[m] * (y[m] - base[m]) ** 2)
            )
    return out


def per_season_txt(d: dict[int, float]) -> str:
    return "; ".join(f"{t} {100 * v:+.1f}%" for t, v in d.items())


def shuffle_within(X: np.ndarray, groups: np.ndarray, seed: int) -> np.ndarray:
    """X's rows shuffled together within each group (a season-week: the line's values among teams
    in the same week)."""
    g = rng(1000 + seed)
    Z = np.array(X, float, copy=True).reshape(len(groups), -1)
    _, inv = np.unique(groups, return_inverse=True)
    order = np.argsort(inv, kind="stable")
    bounds = np.flatnonzero(np.diff(inv[order])) + 1
    for part in np.split(order, bounds):
        Z[part] = Z[g.permutation(part)]
    return Z


def pinball(y, mean, sd, w) -> float:
    """The range score: the mean pinball loss of the 10%, 50% and 90% points of a normal range,
    weighted by `w` (lower is better)."""
    y, mean, sd, w = (np.asarray(a, float) for a in (y, mean, sd, w))
    tot = 0.0
    for q, z in ((0.1, -Z80), (0.5, 0.0), (0.9, Z80)):
        e = y - (mean + z * sd)
        tot += np.sum(w * np.maximum(q * e, (q - 1) * e))
    return float(tot / (3 * np.sum(w)))


def range_sd(y, fc, n, w, tgt, min_rows: int = MIN_FIT) -> np.ndarray:
    """Each row's spread: a + b / n fit by least squares on earlier seasons' squared misses (the
    model's own error plus the per-dropback noise at this row's size), floored above 0."""
    y, fc, n, w = (np.asarray(a, float) for a in (y, fc, n, w))
    tgt = np.asarray(tgt)
    out = np.full(len(y), np.nan)
    e2 = (y - fc) ** 2
    ok = np.isfinite(e2) & (n > 0)
    for t in np.unique(tgt):
        tr = ok & (tgt < t)
        te = (tgt == t) & (n > 0)
        if tr.sum() < min_rows:
            continue
        X = np.column_stack([np.ones(tr.sum()), 1 / n[tr]])
        a, b = np.linalg.lstsq(X, e2[tr], rcond=None)[0]
        v = a + b / n[te]
        out[te] = np.sqrt(np.maximum(v, 1e-8))
    return out
