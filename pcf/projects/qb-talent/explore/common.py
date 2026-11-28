# ruff: noqa: E501
"""qb-talent's exploration helpers: QB seasons, season pairs, the pull, the walk and the gain.

Every fit for a target season t uses rows from seasons before t only (EXPLORATION.md, "The target
and the scoring").
"""

from __future__ import annotations

import numpy as np
import polars as pl

import data
from pcf.config import get_config
from pcf.validation import stabilize as st

c = pl.col
FLOOR = 200
GAME_FLOOR = 15
DRAWS = 2000
TARGETS = list(range(2018, 2025))
MIN_FIT = 20  # earlier pairs a walk fit needs (2018 has 26 pairs before it at the 200 floor)
rng = np.random.default_rng(get_config().seed)


def num_den(name: str) -> tuple[str, str]:
    return data.STATS[name][1], data.den_of(name)


def sum_cols(g: pl.DataFrame) -> list[str]:
    keep = {"db", "epa_noyac_x", "epa_raw"}
    for k in data.STATS:
        keep |= set(num_den(k))
    return sorted(x for x in keep if x in g.columns)


def seasons(g: pl.DataFrame, floor: int = FLOOR) -> pl.DataFrame:
    """One row per QB season with 'floor'+ dropbacks: sums, the main team, games."""
    cols = sum_cols(g)
    main = (
        g.group_by("season", "id", "posteam").agg(n=c("db").sum())
        .sort("n", descending=True).group_by("season", "id").agg(team=c("posteam").first())
    )  # fmt: skip
    s = g.group_by("season", "id").agg(*[c(x).sum() for x in cols], n_games=pl.len())
    return s.join(main, on=["season", "id"]).filter(c("db") >= floor)


def halves(g: pl.DataFrame, keep: pl.DataFrame) -> pl.DataFrame:
    """Odd-week and even-week sums for the kept QB seasons."""
    cols = sum_cols(g)
    h = g.with_columns(odd=c("week") % 2 == 1).group_by("season", "id", "odd").agg(*[c(x).sum() for x in cols])
    return h.join(keep.select("season", "id"), on=["season", "id"])


def rate(df: pl.DataFrame, name: str) -> pl.Expr:
    n, d = num_den(name)
    return pl.when(c(d) > 0).then(c(n) / c(d))


def centred(s: pl.DataFrame, name: str) -> pl.DataFrame:
    """Season rows with x = rate less the season's pooled mean (over the kept rows), n = den."""
    n, d = num_den(name)
    r = s.filter(c(d) > 0).with_columns(rate=c(n) / c(d), den=c(d))
    mu = (c(n).sum() / c(d).sum()).over("season")
    return r.with_columns(x=c("rate") - mu)


def k_for(g: pl.DataFrame, s: pl.DataFrame, name: str, through: int) -> float:
    """Stabilization's k for one stat, from seasons up to 'through' (st.components)."""
    n, d = num_den(name)
    rows = centred(s.filter(c("season") <= through), name)
    games = (
        g.filter(c("season") <= through, c(d) > 0)
        .join(rows.select("season", "id", "rate"), on=["season", "id"])
        .with_columns(num=c(n), den=c(d))
        .with_columns(n_games=pl.len().over("season", "id"))
    )
    if rows.height < 10 or games.height < 20:
        return float("nan")
    sigma2, tau2 = st.components(rows, games, key=("id", "season"))
    return st.k_of(sigma2, tau2)


def pairs(s: pl.DataFrame) -> pl.DataFrame:
    """Season s and s+1 for the same QB: '_a' (s) and '_b' (s+1) columns, and the mover flag."""
    a = s.rename({x: f"{x}_a" for x in s.columns if x not in ("season", "id")})
    b = s.with_columns(c("season") - 1).rename({x: f"{x}_b" for x in s.columns if x not in ("season", "id")})
    p = a.join(b, on=["season", "id"]).with_columns(target=c("season") + 1, mover=c("team_a") != c("team_b"))
    return p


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


def boot_r(ids, x, y, draws: int = DRAWS) -> tuple[float, float]:
    ids, x, y = np.asarray(ids), np.asarray(x, float), np.asarray(y, float)
    u = np.unique(ids)
    idx = {k: np.where(ids == k)[0] for k in u}
    out = []
    for _ in range(draws):
        pick = np.concatenate([idx[k] for k in rng.choice(u, len(u))])
        out.append(r(x[pick], y[pick]))
    return tuple(np.nanpercentile(out, [5, 95]))


def stat_frame(g: pl.DataFrame, s: pl.DataFrame, name: str) -> pl.DataFrame:
    """Per QB season: x (centred rate), n (den), and M1 (pulled with k from seasons through that
    season's own end, which is known before s+1)."""
    rows = centred(s, name).select("season", "id", "x", c("den").alias("n"))
    out = []
    for yr in sorted(rows["season"].unique()):
        k = k_for(g, s, name, yr)
        out.append(rows.filter(c("season") == yr).with_columns(k=pl.lit(k)).with_columns(m1=st.shrink_expr("x", "n", "k") if np.isfinite(k) else c("x")))
    return pl.concat(out)


def target_frame(s: pl.DataFrame, col: str = "epa_x") -> pl.DataFrame:
    """The target per QB season: EPA per dropback over the situation, centred by season."""
    t = s.with_columns(y=c(col) / c("db"))
    return t.with_columns(y=c("y") - (c(col).sum() / c("db").sum()).over("season")).select("season", "id", "y", w=c("db"))


def design(g, s, names, ycol="epa_x") -> pl.DataFrame:
    """Pairs (s -> s+1): each stat's M1 at s, the target y at s+1 and its weight w."""
    p = pairs(s).select("season", "id", "target", "mover")
    for nm in names:
        f = stat_frame(g, s, nm).select("season", "id", c("m1").alias(nm))
        p = p.join(f, on=["season", "id"], how="left", maintain_order="left")
    t = target_frame(s, ycol).rename({"season": "target"})
    return p.join(t, on=["target", "id"]).sort("target", "id")  # a fixed order for positional arrays


def walk_ols(X, y, w, tgt, min_rows=MIN_FIT, intercept=False):
    """Each target season's forecast from a weighted least squares fit on earlier targets."""
    X = np.asarray(X, float).reshape(len(y), -1)
    if intercept:
        X = np.column_stack([np.ones(len(y)), X])
    fc = np.full(len(y), np.nan)
    for t in np.unique(tgt):
        tr, te = tgt < t, tgt == t
        if tr.sum() < min_rows:
            continue
        b = st.wls(X[tr], y[tr], w[tr])
        fc[te] = X[te] @ b
    return fc


def gain(y, w, base, model, ids, draws: int = DRAWS) -> dict:
    """1 - weighted squared error of model / baseline, with a 90% interval resampling QBs."""
    y, w, base, model, ids = map(np.asarray, (y, w, base, model, ids))
    ok = np.isfinite(base) & np.isfinite(model) & np.isfinite(y)
    y, w, base, model, ids = y[ok], w[ok], base[ok], model[ok], ids[ok]
    eb, em = w * (y - base) ** 2, w * (y - model) ** 2
    g0 = 1 - em.sum() / eb.sum()
    u = np.unique(ids)
    idx = {k: np.where(ids == k)[0] for k in u}
    out = []
    for _ in range(draws):
        pick = np.concatenate([idx[k] for k in rng.choice(u, len(u))])
        out.append(1 - em[pick].sum() / eb[pick].sum())
    lo, hi = np.percentile(out, [5, 95])
    return {"gain": g0, "lo": lo, "hi": hi, "n": int(ok.sum())}


def fmt(gd: dict) -> str:
    return f"{100 * gd['gain']:+.2f}% ({100 * gd['lo']:+.2f} to {100 * gd['hi']:+.2f}), n {gd['n']}"
