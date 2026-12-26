# ruff: noqa: E501
"""The roster-change test (brief, "Terms"; the first look's yardstick, decision 0072 call 6).

A team-season's EPA over expected a play (offense; defense signed) from last season's own rate,
then plus the sum over the players it actually used of (his share of its plays x his last-season
value). Columns are fit walk-forward on earlier target seasons (2019-2024), or, for the
earlier-seasons check (2017-2018), on all the other target seasons (a look-ahead in the column
weights only; the values stay point-in-time). Teams are resampled for the 90% interval.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LassoCV, LinearRegression

c = pl.col
TEST = tuple(range(2019, 2025))
EARLIER = (2017, 2018)
DRAWS = 1000


def team_rates(p: pl.DataFrame) -> pl.DataFrame:
    off = (
        p.group_by(team=c("posteam"), season=c("season"))
        .agg(rate=c("resid").mean(), n=pl.len())
        .with_columns(side=pl.lit("offense"))
    )
    de = (
        p.group_by(team=c("defteam"), season=c("season"))
        .agg(rate=-c("resid").mean(), n=pl.len())
        .with_columns(side=pl.lit("defense"))
    )
    return pl.concat([off, de])


def roster_sum(on: pl.DataFrame, vals: pl.DataFrame, value: str = "v", replacement: float | None = None,
               weights: pl.DataFrame | None = None) -> pl.DataFrame:  # fmt: skip
    """team, season, side, roster, known: each player's value from the season before, weighted by
    his share of the team's plays in `season` (no value counts as 0)."""
    if (
        weights is None
    ):  # the true on-field map (retrospective); else (live) the chances: team, season, side, gsis_id, n_on, n_team
        used = on.group_by("team", "season", "side", "gsis_id", "group").agg(
            n_on=pl.len().cast(pl.Float64)
        )
        tot = on.group_by("team", "season", "side").agg(
            n_team=pl.struct("game_id", "play_id").n_unique().cast(pl.Float64)
        )
        x = used.join(tot, on=["team", "season", "side"])
    else:
        x = weights
    v = vals.select("gsis_id", season=c("season") + 1, v=c(value))
    x = x.join(v, on=["gsis_id", "season"], how="left")
    if (
        replacement is not None
    ):  # I458: a player with no value last season starts at his group's quantile
        q = vals.join(
            on.select("gsis_id", "season", "group").unique(["gsis_id", "season"]),
            on=["gsis_id", "season"],
        )
        q = (
            q.group_by("season", "group")
            .agg(q=c(value).quantile(replacement), k=pl.len())
            .filter(c("k") >= 50)
        )
        q = q.select(season=c("season") + 1, group="group", q="q")
        x = x.join(q, on=["season", "group"], how="left").with_columns(v=c("v").fill_null(c("q")))
    return x.group_by("team", "season", "side").agg(
        roster=(c("n_on") / c("n_team") * c("v").fill_null(0)).sum(),
        known=(c("n_on") * c("v").is_not_null()).sum() / c("n_on").sum())  # fmt: skip


def sums_of(on: pl.DataFrame, vals: dict[str, pl.DataFrame], replacement: float | None = None,
            weights: pl.DataFrame | None = None) -> pl.DataFrame:  # fmt: skip
    out = None
    for name, v in vals.items():
        rs = roster_sum(on, v, "v", replacement, weights).select(
            "team", "season", "side", c("roster").alias(name)
        )
        out = (
            rs
            if out is None
            else out.join(rs, on=["team", "season", "side"], how="full", coalesce=True)
        )
    return out


@dataclass
class Gain:
    gain: float
    lo: float
    hi: float
    by_season: dict[int, float]
    se0: np.ndarray = field(repr=False)
    se1: np.ndarray = field(repr=False)
    teams: np.ndarray = field(repr=False)
    seasons: np.ndarray = field(repr=False)

    def clear(self) -> bool:
        return self.lo > 0

    def reverses(self) -> bool:
        return self.hi < 0


def _model(kind: str):
    if kind == "lasso":
        return LassoCV(cv=5, random_state=0, max_iter=20000)
    if kind == "trees":
        return HistGradientBoostingRegressor(
            max_iter=60, learning_rate=0.05, max_depth=2, min_samples_leaf=10, random_state=0
        )
    return LinearRegression()


def _fit_predict(kind, a, b, cols):
    Xa, Xb = a.select(cols).to_numpy(), b.select(cols).to_numpy()
    if kind == "lasso":  # standardized inside the fold
        mu, sd = Xa.mean(0), Xa.std(0) + 1e-12
        Xa, Xb = (Xa - mu) / sd, (Xb - mu) / sd
    return _model(kind).fit(Xa, a["rate"].to_numpy()).predict(Xb)


def table(tr: pl.DataFrame, sums: pl.DataFrame, side: str) -> pl.DataFrame:
    d = tr.join(
        tr.select("team", "side", season=c("season") + 1, last=c("rate")),
        on=["team", "season", "side"],
    )
    d = d.join(sums, on=["team", "season", "side"], how="left").fill_null(0.0)
    return d.filter(c("side") == side).sort("season", "team")


def gain(tr: pl.DataFrame, sums: pl.DataFrame, side: str, cols: list[str], *, kind: str = "ols",
         seasons=TEST, others: bool = False, seed: int = 0, base: tuple[str, ...] = ()) -> Gain:  # fmt: skip
    """The columns' gain over last season's rate alone: 1 - sum(se with) / sum(se without)."""
    ds = table(tr, sums, side)
    se0, se1, keys, ss = [], [], [], []
    for t in seasons:
        a = ds.filter(c("season") != t) if others else ds.filter(c("season") < t)
        b = ds.filter(c("season") == t)
        if b.height == 0 or a.height < 20:
            continue
        y = b["rate"].to_numpy()
        se0.append((y - _fit_predict("ols", a, b, ["last", *base])) ** 2)
        se1.append((y - _fit_predict(kind, a, b, ["last", *base, *cols])) ** 2)
        keys.append(b["team"].to_numpy())
        ss.append(np.full(b.height, t))
    se0, se1, keys, ss = (np.concatenate(x) for x in (se0, se1, keys, ss))
    return summarize(se0, se1, keys, ss, seed)


def summarize(se0, se1, keys, ss, seed: int = 0) -> Gain:
    rng = np.random.default_rng(seed)
    teams = np.unique(keys)
    idx = [np.flatnonzero(keys == k) for k in teams]
    bs = []
    for _ in range(DRAWS):
        pick = np.concatenate([idx[k] for k in rng.integers(0, len(teams), len(teams))])
        bs.append(1 - se1[pick].sum() / se0[pick].sum())
    lo, hi = np.percentile(bs, [5, 95])
    by = {int(t): float(1 - se1[ss == t].sum() / se0[ss == t].sum()) for t in np.unique(ss)}
    return Gain(float(1 - se1.sum() / se0.sum()), float(lo), float(hi), by, se0, se1, keys, ss)


def versus(a: Gain, b: Gain, seed: int = 0) -> tuple[float, float, float]:
    """Gain of `a` over `b` (same rows), in points of last season's error, with a 90% team interval."""
    rng = np.random.default_rng(seed)
    teams = np.unique(a.teams)
    idx = [np.flatnonzero(a.teams == k) for k in teams]
    d = []
    for _ in range(DRAWS):
        pick = np.concatenate([idx[k] for k in rng.integers(0, len(teams), len(teams))])
        d.append((b.se1[pick].sum() - a.se1[pick].sum()) / a.se0[pick].sum())
    lo, hi = np.percentile(d, [5, 95])
    return float((b.se1.sum() - a.se1.sum()) / a.se0.sum()), float(lo), float(hi)


def shuffled(
    vals: dict[str, pl.DataFrame], info: pl.DataFrame, seed: int
) -> dict[str, pl.DataFrame]:
    """The signal-free twin: each season's values dealt at random among the players with a value
    in that season and the same position group (counts and sizes kept)."""
    rng = np.random.default_rng(seed)
    out = {}
    for name, v in vals.items():
        v = v.join(info.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left")
        parts = []
        for _, g in v.group_by("season", "group"):
            x = g["v"].to_numpy().copy()
            rng.shuffle(x)
            parts.append(g.with_columns(v=pl.Series(x)))
        out[name] = pl.concat(parts)
    return out


def combined(a: Gain, b: Gain, seed: int = 0) -> tuple[float, float, float]:
    """The mean of two sides' gains ("both sides together"), 90% from resampling teams jointly."""
    rng = np.random.default_rng(seed)
    teams = np.unique(np.concatenate([a.teams, b.teams]))
    ia = {k: np.flatnonzero(a.teams == k) for k in teams}
    ib = {k: np.flatnonzero(b.teams == k) for k in teams}
    out = []
    for _ in range(DRAWS):
        pick = teams[rng.integers(0, len(teams), len(teams))]
        pa = np.concatenate([ia[k] for k in pick])
        pb = np.concatenate([ib[k] for k in pick])
        out.append(
            (1 - a.se1[pa].sum() / a.se0[pa].sum() + 1 - b.se1[pb].sum() / b.se0[pb].sum()) / 2
        )
    lo, hi = np.percentile(out, [5, 95])
    return float((a.gain + b.gain) / 2), float(lo), float(hi)
