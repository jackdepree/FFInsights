"""The walk-forward by draft class, the ranges, and the scores.

For class C, everything is read as known at its draft: training rows are earlier classes'
seasons before C, the benchmarks come from seasons before C, and nothing after.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import polars as pl

from pcf.experts.draft_slot import data as D

c = pl.col
Rung = Callable[[pl.DataFrame, pl.DataFrame], np.ndarray]
NEIGHBOURS = 150
DRAWS = 2000


class Step:
    """One class's training and test rows, as known at its draft."""

    def __init__(self, frames: D.Frames, cls: int, vacancy: bool = False, last: int = D.LAST):
        every = frames.view()
        self.at = D.draft_moment(every, cls) if cls <= D.LAST else None
        view = frames.view(self.at) if self.at else every
        drafted = D.picks(view)
        ps = D.player_seasons(view)
        self.cls = cls
        self.bench = D.benchmarks(ps, drafted, cls)
        train = D.career_rows(drafted, ps, self.bench, last=min(cls - 1, D.LAST))
        train = train.filter(c("cls") < cls)
        self.train_end = view.table("player_game", seasons=[min(cls - 1, D.LAST)])["known_at"].max()
        # The test rows' outcomes come from a later view; they're for scoring only
        truth = D.player_seasons(every)
        test = D.career_rows(drafted.filter(c("cls") == cls), truth, self.bench, last=cls + 3)
        # forecast only career years the training rows hold; a season after `last` has no outcome
        test = test.filter(c("k") <= train["k"].max())
        seen = c("season") <= last
        test = test.with_columns(
            rel=pl.when(seen).then(c("rel")), u=pl.when(seen).then(c("u"))
        )
        if vacancy:
            contracts = view.table("contract")
            vacs = pl.concat(
                [D.room_vacancy(ps, contracts, s) for s in range(D.FIRST + 1, cls + 1)]
            )
            train = train.filter(c("cls") > D.FIRST).join(
                vacs, on=["cls", "team", "room"], how="left"
            )
            test = test.join(vacs, on=["cls", "team", "room"], how="left")
            train, test = train.with_columns(c("vac").fill_null(1.0)), test.with_columns(
                c("vac").fill_null(1.0)
            )
        self.train, self.test = train, test


def walk(steps: list[Step], rung: Rung, tweak: Callable | None = None) -> pl.DataFrame:
    """Every step's test rows with the rung's forecast `pred`. `tweak(train, test)` may change
    the rows first (shuffled copies)."""
    out = []
    for s in steps:
        train, test = tweak(s.train, s.test) if tweak else (s.train, s.test)
        out.append(test.with_columns(pred=pl.Series(rung(train, test), dtype=pl.Float64)))
    return pl.concat(out)


def inner_oos(train: pl.DataFrame, rung: Rung) -> pl.DataFrame:
    """Out-of-sample (pred, rel, k) on the training classes, each from seasons before it."""
    out = []
    for s in sorted(train["cls"].unique().to_list())[1:]:
        fit = train.filter(c("season") < s)
        te = train.filter(c("cls") == s)
        if fit.height >= 200 and te.height:
            out.append(te.with_columns(pred=pl.Series(rung(fit, te), dtype=pl.Float64)))
    if not out:  # the first class: only its own fit to go on
        return train.with_columns(pred=pl.Series(rung(train, train), dtype=pl.Float64))
    return pl.concat(out)


def ranges(pred: pl.DataFrame, past: pl.DataFrame) -> pl.DataFrame:
    """Each row's range from the past forecasts nearest its own (same career year when there are
    enough): the chance of any usage, q10/q50/q90 of the usage among those with some, and of all."""
    pp, py, pk = (past[x].to_numpy() for x in ("pred", "rel", "k"))
    cols = {k: [] for k in ("p_nonzero", "q10", "q50", "q90", "if_nonzero_mean",
                            "if_nonzero_q10", "if_nonzero_q50", "if_nonzero_q90")}  # fmt: skip
    for p, k in zip(pred["pred"].to_numpy(), pred["k"].to_numpy(), strict=True):
        pool = np.flatnonzero(pk == k)
        if len(pool) < NEIGHBOURS:
            pool = np.arange(len(pp))
        near = pool[np.argsort(np.abs(pp[pool] - p), kind="stable")[:NEIGHBOURS]]
        y = py[near]
        some = y[y > 0] if (y > 0).any() else np.zeros(1)
        share = float(max((y > 0).mean(), 1 / NEIGHBOURS))  # never 0: mean = share x if-nonzero
        cols["p_nonzero"].append(share)
        for q, name in ((0.1, "q10"), (0.5, "q50"), (0.9, "q90")):
            cols[name].append(float(np.quantile(y, q)))
            cols[f"if_nonzero_{name}"].append(float(np.quantile(some, q)))
        cols["if_nonzero_mean"].append(float(p / share))
    return pred.with_columns(pl.Series(k, v, dtype=pl.Float64) for k, v in cols.items())


def gain(base: np.ndarray, new: np.ndarray, cluster: np.ndarray, seed: int) -> tuple:
    """The share of `base`'s summed error that `new` removes, with a 90% interval resampling
    clusters (players, or team-seasons)."""
    _, ix = np.unique(cluster, return_inverse=True)
    b = np.bincount(ix, weights=base)
    n = np.bincount(ix, weights=new)
    draws = np.random.default_rng(seed).integers(0, len(b), (DRAWS, len(b)))
    boot = 1 - n[draws].sum(1) / b[draws].sum(1)
    lo, hi = np.percentile(boot, [5, 95])
    return float(1 - n.sum() / b.sum()), float(lo), float(hi)


def sq(frame: pl.DataFrame, col: str = "pred") -> np.ndarray:
    return ((frame["rel"] - frame[col]) ** 2).to_numpy()


def pinball(frame: pl.DataFrame) -> np.ndarray:
    """The range score: each row's mean pinball loss over q10, q50 and q90."""
    y = frame["rel"].to_numpy()
    total = 0.0
    for q, name in ((0.1, "q10"), (0.5, "q50"), (0.9, "q90")):
        e = y - frame[name].to_numpy()
        total = total + np.maximum(q * e, (q - 1) * e)
    return total / 3
