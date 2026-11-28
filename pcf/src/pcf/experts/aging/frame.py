"""The rows and inputs every rung reads (the brief's terms; decision 0056, calls 3-8).

**A row** is a player-season s on a regular-season game-day roster, for one kind of usage share
(`touch` or `snap`), with:
- `u`: his share this season; `mu`: his position's mean share that season, over players with 2%+
  (the centring that takes out the era);
- `x`, `l1`, `l2`: his share this season and the two before, centred and pulled toward the mean by
  k (attempts = his team's opportunities over his roster games), k fit on seasons up to s only;
- `y`: next season's share less this season's mean, with a player out of the league as 0
  (`gone`); `yraw` the share itself;
- `w`: his team's opportunities over his roster games this season, in thousands (the brief's
  "weighted by the team's opportunities"; least squares and the gains ignore the scale);
- career stage (`yrs`, `age`), mileage (`cm_pass`, `cm_rush`, `pre_pbp`), `star` (a top-5 PPR
  season at his position up to s) and `T` = s + 1, the target season.

Rows with s = 2024 have no target (their `y` is null): they are the forecasts for 2025, made
from 2024 and earlier only, and nothing reads a 2025 outcome.
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.aging import common as K

c = pl.col
SPECS = {
    "plain": ("plain",),
    "years": ("plain", "years"),
    "age": ("plain", "years", "age"),
}
ADDONS = ("years", "age", "mileage", "stars")
MIN_SHARE = 0.02


def kind_cols(kind: str) -> tuple[str, str]:
    return {"touch": ("t_num", "t_den"), "snap": ("s_num", "s_den"), "eff": ("e_num", "e_den")}[kind]


def k_fit(games: pl.DataFrame, seasons: pl.DataFrame, kind: str, pos: str, before: int) -> float:
    """k: the noise per opportunity over the true spread of the share around each position-season
    mean, on seasons before `before` (the exploration's `k_of`, decision 0056, call 4)."""
    num, den = kind_cols(kind)
    ss = seasons.filter((c("pos") == pos) & (c("season") < before) & (c(den) >= 10))
    if ss.height < 30:
        return float("nan")
    ps = ss.group_by("season").agg(mu=c(num).sum() / c(den).sum())
    ss = ss.join(ps, on="season").with_columns(xx=c(num) / c(den) - c("mu"), n=c(den))
    gg = games.filter((c("pos") == pos) & (c("season") < before) & (c(den) > 0)).join(
        ss.select("gsis_id", "season", rate=c("xx") + c("mu")), on=["gsis_id", "season"]
    )
    gg = gg.with_columns(dev=c(den) * (c(num) / c(den) - c("rate")) ** 2)
    per = gg.group_by("gsis_id", "season").agg(ss_=c("dev").sum(), G=pl.len()).filter(c("G") >= 2)
    sigma2 = float((per["ss_"] / (per["G"] - 1)).mean())
    x, n = ss["xx"].to_numpy(), ss["n"].to_numpy()
    w = n / n.sum()
    tau2 = float(np.sum(w * x**2) - sigma2 * np.sum(w / n))
    return sigma2 / max(tau2, 1e-12)


def base_rows(seasons: pl.DataFrame, kind: str) -> pl.DataFrame:
    """Every player-season with this kind's share (all positions it covers), its mean and its
    next season (k-free; `pulled` adds the pull for one k per position)."""
    num, den = kind_cols(kind)
    first = K.FIRST_OF[kind]
    s = seasons.filter(
        c("pos").is_in(list(K.KINDS[kind])) & (c("season") >= first) & (c(den) > 0)
    ).with_columns(u=c(num) / c(den), n=c(den))
    mu = s.filter(c("u") >= MIN_SHARE).group_by("pos", "season").agg(mu=c("u").mean())
    s = s.join(mu, on=["pos", "season"], how="left").with_columns(c("mu").fill_null(0.0))
    on = seasons.select("gsis_id", season=c("season") - 1, on_next=pl.lit(True)).unique()
    nxt = s.select("gsis_id", season=c("season") - 1, u_next="u", team_next="team")
    s = s.join(on, on=["gsis_id", "season"], how="left").join(
        nxt, on=["gsis_id", "season"], how="left"
    )
    open_ = c("season") == K.LAST
    s = s.with_columns(
        gone=pl.when(open_).then(None).otherwise(c("on_next").is_null()),
        yraw=pl.when(open_).then(None).otherwise(c("u_next").fill_null(0.0)),
        moved=pl.when(open_).then(None).otherwise(
            c("team_next").is_not_null() & (c("team_next") != c("team"))
        ),
        T=c("season") + 1,
        yrs=(c("season") - c("entry")).clip(0, 25).cast(pl.Float64),
    ).with_columns(y=c("yraw") - c("mu"))
    s = s.with_columns(w=c("n") / 1000.0)  # his team's opportunities, in thousands
    stars = seasons.sort("gsis_id", "season").with_columns(
        star=(c("rank") <= 5).cast(pl.Int8).cum_max().over("gsis_id")
    )
    s = s.join(stars.select("gsis_id", "season", "star"), on=["gsis_id", "season"], how="left")
    return s.drop("on_next", "u_next", "team_next").sort("pos", "gsis_id", "season")


def pulled(rows: pl.DataFrame, ks: dict[str, float]) -> pl.DataFrame:
    """x, l1, l2: the centred share pulled by each position's k (his share, the two before)."""
    kk = pl.col("pos").replace_strict(ks, default=None, return_dtype=pl.Float64)
    r = rows.with_columns(x=c("n") / (c("n") + kk) * (c("u") - c("mu")))
    lag = r.select("gsis_id", "season", "x")
    r = r.join(lag.select("gsis_id", season=c("season") + 1, l1="x"), on=["gsis_id", "season"],
               how="left").join(lag.select("gsis_id", season=c("season") + 2, l2="x"),
                                on=["gsis_id", "season"], how="left")  # fmt: skip
    return r


def agez(age: np.ndarray) -> list[np.ndarray]:
    z = (np.clip(np.nan_to_num(age, nan=27.0), 21, 38) - 27) / 5
    return [z, z**2, z**3]


FIELDS = ("x", "l1", "l2", "yrs", "age", "cm_pass", "cm_rush", "pre_pbp", "star")


def arrays(r: pl.DataFrame) -> dict[str, np.ndarray]:
    """A frame's inputs as arrays (nulls kept as NaN for the lags)."""
    d = {f: r[f].cast(pl.Float64).to_numpy() for f in FIELDS if f not in ("pre_pbp", "star")}
    d["pre_pbp"] = r["pre_pbp"].cast(pl.Float64).fill_null(0).to_numpy()
    d["star"] = r["star"].cast(pl.Float64).fill_null(0).to_numpy()
    return d


def design_np(d: dict[str, np.ndarray], spec: tuple[str, ...]) -> np.ndarray:
    """The columns of a spec from arrays (no intercept; standardized by the caller)."""
    cols: list[np.ndarray] = []
    if "plain" in spec:
        l1, l2 = d["l1"], d["l2"]
        cols += [d["x"], np.nan_to_num(l1), np.nan_to_num(l2), np.isnan(l1).astype(float),
                 np.isnan(l2).astype(float)]  # fmt: skip
    if "years" in spec:
        cols += [d["yrs"], d["yrs"] ** 2]
    if "age" in spec:
        cols += agez(d["age"])
    if "mileage" in spec:
        cols += [np.log1p(d["cm_pass"]), np.log1p(d["cm_rush"]), d["pre_pbp"]]
    if "stars" in spec:
        a = np.nan_to_num(d["age"], nan=27.0)
        cols += [d["star"] * ((a >= lo) & (a < hi)) for lo, hi in K.AGE_BANDS]
    return np.column_stack(cols).astype(float)


def design(r: pl.DataFrame, spec: tuple[str, ...]) -> np.ndarray:
    """The columns of a spec (no intercept; standardized by the caller)."""
    return design_np(arrays(r), spec)


def stage_columns(spec: tuple[str, ...]) -> list[int]:
    """The column indexes of years and age in a spec's design (what the shuffled-stage null
    moves)."""
    i, out = 0, []
    for part, width in (("plain", 5), ("years", 2), ("age", 3), ("mileage", 3), ("stars", 3)):
        if part in spec:
            if part in ("years", "age"):
                out += list(range(i, i + width))
            i += width
    return out


class Scaler:
    def __init__(self, A: np.ndarray):
        self.mu = A.mean(0)
        self.sd = A.std(0) + 1e-9

    def __call__(self, A: np.ndarray) -> np.ndarray:
        return np.clip((A - self.mu) / self.sd, -5, 5)


def wls(X: np.ndarray, y: np.ndarray, w: np.ndarray, ridge: float = 1e-2) -> np.ndarray:
    """Weighted least squares with an intercept (first column of the returned coefficients) and a
    small ridge on the standardized inputs (the exploration's 0.01)."""
    A = np.column_stack([np.ones(len(y)), X])
    W = w / w.sum()
    P = ridge * np.eye(A.shape[1])
    P[0, 0] = 0.0
    return np.linalg.solve(A.T @ (A * W[:, None]) + P, A.T @ (W * y))


def apply(b: np.ndarray, X: np.ndarray) -> np.ndarray:
    return b[0] + X @ b[1:]
