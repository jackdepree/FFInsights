# ruff: noqa: E501
"""war version 6: a defense's weekly forecast knows who it is playing (I1275, I1276; decision 0130).

A last step on the unit-game forecast, for defenses only, fitted on earlier seasons' saved
forecasts: actual on the defense's own forecast plus the opposing offense's own forecast and the
opposing quarterback's seat value (the starter expected on Saturday, the `qb` column). An offense
keeps version 5's forecast: the step ties it there, and a tie goes to the simpler model. Both
inputs are the other unit's pre-kickoff forecast for the same game, so nothing later than the
unit's own forecast is read. It changes no player's value.

`own`, `own_q10`, `own_q50`, `own_q90` keep the unit's forecast without the opponent: team
strength. Anything that pairs two units itself must read those, or it counts the opponent twice.
"""

from __future__ import annotations

import numpy as np
import polars as pl

c = pl.col
KEYS = ["game_id", "team", "side"]
# thin early seasons, a rule set before this was built and not tuned (decision 0130)
FIRST_OPPONENT = 2019  # one earlier season of saved forecasts (2018)
FIRST_QB = 2020  # two: with one it made 2019 worse, which was seen before this rule was set
SIDES = ("d",)  # the sides that take the step (the CEO, 2026-12-26)
QUANTILES = {"q10": 0.1, "q50": 0.5, "q90": 0.9}
OWN = ["own", "own_q10", "own_q50", "own_q90"]


def attach(fc: pl.DataFrame) -> pl.DataFrame:
    """`fc` with its own forecast copied to `own*`, `opp` (the other team's other unit's forecast
    for the game) and, on a defense, `opp_qb`; both null where the opponent has no forecast."""
    other = fc.select(
        "game_id",
        t2="team",
        side=pl.when(c("side") == "o").then(pl.lit("d")).otherwise(pl.lit("o")),
        opp="mean",
        opp_qb="qb",
    )
    found = (
        fc.select(KEYS)
        .join(other, on=["game_id", "side"])
        .filter(c("team") != c("t2"))
        .drop("t2")
        .with_columns(opp_qb=pl.when(c("side") == "d").then(c("opp_qb")))
    )
    own = fc.with_columns(own=c("mean"), own_q10=c("q10"), own_q50=c("q50"), own_q90=c("q90"))
    return own.join(found, on=KEYS, how="left", maintain_order="left", validate="1:1")


def add(fc: pl.DataFrame, shuffle: int | None = None, sides: tuple[str, ...] = SIDES) -> pl.DataFrame:
    """`fc` (game_id, team, side, season, uvg, qb, mean, q10, q50, q90) with the step applied to
    `mean` and the quantiles of the units on `sides`, the unit's own kept in `own*`. A side, season
    or unit-game the step doesn't reach keeps its own forecast (`sides` other than the default is
    for reporting what a side would have got). `shuffle` (a seed): the null, opponents permuted among
    the unit-games of the same season and side."""
    x = attach(fc)
    season, side = x["season"].to_numpy(), x["side"].to_numpy()
    y, own = x["uvg"].to_numpy().astype(float), x["own"].to_numpy().astype(float)
    opp = x["opp"].to_numpy().astype(float).copy()
    qb = x["opp_qb"].fill_null(0).to_numpy().astype(float).copy()
    if shuffle is not None:
        rng = np.random.default_rng(shuffle)
        for s in np.unique(season):
            for a in np.unique(side):
                q = np.flatnonzero((season == s) & (side == a) & ~np.isnan(opp))
                p = rng.permutation(q)
                opp[q], qb[q] = opp[p], qb[p]
    new = {k: x[k].to_numpy().astype(float).copy() for k in ("mean", *QUANTILES)}
    for a in sides:
        for s in np.unique(season[season >= FIRST_OPPONENT]):
            cols = [own, opp] + ([qb] if a == "d" and s >= FIRST_QB else [])
            X = np.column_stack([np.ones(len(y)), *cols])
            known = (side == a) & ~np.isnan(opp)
            tr, te = known & (season < s), known & (season == s)
            if not tr.any() or not te.any():
                continue
            b = np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
            miss = y[tr] - X[tr] @ b
            new["mean"][te] = X[te] @ b
            for name, level in QUANTILES.items():
                new[name][te] = new["mean"][te] + np.quantile(miss, level)
    return x.with_columns([pl.Series(k, v) for k, v in new.items()])


def gain(d: pl.DataFrame, base: str = "own", new: str = "mean", draws: int = 2000, seed: int = 5):
    """(share of squared error `new` removes from `base`, 5%, 95%), season-weeks resampled."""
    g = (
        d.group_by("season", "week")
        .agg(a=((c("uvg") - c(base)) ** 2).sum(), b=((c("uvg") - c(new)) ** 2).sum())
        .sort("season", "week")
    )
    a, b = g["a"].to_numpy(), g["b"].to_numpy()
    pick = np.random.default_rng(seed).integers(0, len(a), (draws, len(a)))
    lo, hi = np.quantile(1 - b[pick].sum(1) / a[pick].sum(1), [0.05, 0.95])
    return float(1 - b.sum() / a.sum()), float(lo), float(hi)
