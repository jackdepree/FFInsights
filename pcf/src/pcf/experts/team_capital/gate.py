"""The causal gate (I1143): do a player's snaps fall further once his guarantees are used up than
those of similar players whose guarantees still run?

A row is a player-season t under a veteran deal signed in an earlier year Y (two or more years,
covering t), with the player on the deal's team in t-1. **Treated**: t is the first season after
the cash paid from Y on reached what was guaranteed at signing. **Control**: the cash paid through
t-1 is still short of it. The outcome is his snap share in t for that team, 0 if he isn't on it.
"""

from collections.abc import Sequence

import numpy as np
import polars as pl

c = pl.col
EFFECT_MATCH = ("age", "lpay", "share_1", "share_2", "war_1", "war_2")
TREND_MATCH = ("age", "lpay", "share_3", "share_2", "war_2")


def standing(deals: pl.DataFrame, cash: pl.DataFrame, season: int) -> pl.DataFrame:
    """Each player's latest veteran deal signed before `season` that covers it, with the cash
    paid from its year through season-1 and season-2 (all teams)."""
    live = deals.filter(
        (c("season") < season) & (c("season") + c("years").fill_null(1) - 1 >= season)
    ).sort("gsis_id", "season", "signed_on", "apy", nulls_last=False)
    live = live.unique("gsis_id", keep="last", maintain_order=True).filter(
        (c("years") >= 2) & (c("guaranteed") > 0)
    )
    out = live.select("gsis_id", "group", "team", "cap_pct", "guaranteed", deal_season="season")
    for name, last in (("cum_1", season - 1), ("cum_2", season - 2)):
        paid = (
            out.select("gsis_id", "deal_season")
            .join(cash.select("gsis_id", "season", "cash_paid"), on="gsis_id")
            .filter((c("season") >= c("deal_season")) & (c("season") <= last))
            .group_by("gsis_id")
            .agg(c("cash_paid").sum().alias(name))
        )
        out = out.join(paid, on="gsis_id", how="left").with_columns(c(name).fill_null(0.0))
    return out.with_columns(
        season=pl.lit(season, pl.Int32),
        treated=(c("cum_1") >= c("guaranteed")) & (c("cum_2") < c("guaranteed")),
        control=c("cum_1") < c("guaranteed"),
    ).filter(c("treated") | c("control"))


def match(rows: pl.DataFrame, on: Sequence[str], k: int = 3, caliper: float = 2.0):
    """For each treated row, its k nearest controls of the same season and position group (in
    standard deviations of `on`; a treated row with none within `caliper` is dropped). Returns
    (treated row indexes, control indexes (n x k, -1 padded))."""
    x = rows.select(on).to_numpy().astype(float)
    x = (x - np.nanmean(x, 0)) / np.nanstd(x, 0)
    x = np.nan_to_num(x)
    treated = rows["treated"].to_numpy()
    cell = (rows["season"].cast(pl.String) + rows["group"]).to_numpy()
    ti, ci = [], []
    for i in np.flatnonzero(treated):
        pool = np.flatnonzero((~treated) & (cell == cell[i]))
        if not len(pool):
            continue
        d = np.sqrt(((x[pool] - x[i]) ** 2).mean(1))
        near = pool[np.argsort(d)][:k]
        near = near[np.sort(d)[: len(near)] <= caliper]
        if len(near):
            ti.append(i)
            ci.append(np.pad(near, (0, k - len(near)), constant_values=-1))
    return np.array(ti), np.array(ci)


def difference(value: np.ndarray, ti: np.ndarray, ci: np.ndarray) -> np.ndarray:
    """Treated minus the mean of its matched controls, one per treated row."""
    m = np.where(ci >= 0, value[np.where(ci >= 0, ci, 0)], np.nan)
    return value[ti] - np.nanmean(m, 1)


def mean_ci(d: np.ndarray, ids: np.ndarray, draws: int = 4000, seed: int = 0):
    """Mean of the differences, 90% interval resampling treated players."""
    _, inv = np.unique(ids, return_inverse=True)
    n = inv.max() + 1
    w = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=draws)
    a, b = np.bincount(inv, d, n), np.bincount(inv, minlength=n)
    lo, hi = np.percentile((w @ a) / (w @ b), [5, 95])
    return float(d.mean()), float(lo), float(hi)
