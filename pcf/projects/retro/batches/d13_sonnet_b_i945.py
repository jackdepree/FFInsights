# ruff: noqa: E501, I001, B905
"""D13 Sonnet part B, I945: do forecast misses cluster, so a range should widen after a wild stretch? (rules: D13_sonnet_b_bets.md)."""

from __future__ import annotations

import glob

import numpy as np
import polars as pl

from n17_common import Out, c, LAST
from pcf.config import get_config

SEED, COPIES, DRAWS = 20261218, 19, 1000
GRID = [0.0, 0.25, 0.5, 0.75, 1.0]
TESTS = range(2020, LAST + 1)
Z90 = 1.2816
out = Out("d13_sonnet_b_i945")


def load(name: str, board: str, key: str) -> pl.DataFrame:
    d = get_config().zone("outputs") / "crude-forecaster"
    h = pl.scan_parquet(glob.glob(str(d / name / "*" / "history.parquet"))[0]).filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST).collect()
    if key == "team":
        h = h.filter(c("quantity") == "team_yards_gained").rename({"team": "unit"})
        o = pl.scan_parquet(d / "boards" / board / "outcomes.parquet").filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST).collect().rename({"team": "unit"})
    else:
        h = h.rename({"gsis_id": "unit"}) if "gsis_id" in h.columns else h
        o = pl.scan_parquet(d / "boards" / board / "outcomes.parquet").filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST).collect().rename({"gsis_id": "unit"})
    df = (
        h.select("unit", "game_id", "as_of", "q10", "q50", "q90")
        .join(o.select("unit", "game_id", "y"), on=["unit", "game_id"], how="inner")
        .with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32))
        .filter((c("season") <= LAST) & (c("q90") > c("q10")))
        .unique(["unit", "game_id"])
        .sort("unit", "as_of")
    )
    return df


def pinball(y, lo, hi):
    return 0.5 * (np.maximum(0.1 * (y - lo), -0.9 * (y - lo)) + np.maximum(0.9 * (y - hi), -0.1 * (y - hi)))


def features(a: np.ndarray, unit: np.ndarray, lag: int = 4, half: float = 3.0) -> np.ndarray:
    """EW mean of the unit's own previous `lag` normalised absolute misses; nan with fewer than 2."""
    f = np.full(len(a), np.nan)
    w = 0.5 ** (np.arange(lag) / half)
    starts = np.r_[0, np.flatnonzero(unit[1:] != unit[:-1]) + 1, len(a)]
    for s, e in zip(starts[:-1], starts[1:]):
        for i in range(s + 2, e):
            v = a[max(s, i - lag) : i][::-1]
            f[i] = (w[: len(v)] * v).sum() / w[: len(v)].sum()
    return f


def run(df: pl.DataFrame, feat_fn, rng_seed: int):
    """Walk-forward: b chosen on earlier test-period seasons; returns rows (season, base loss, new loss, covered, n)."""
    y, q10, q50, q90 = (df[k].to_numpy() for k in ("y", "q10", "q50", "q90"))
    season = df["season"].to_numpy()
    hw = (q90 - q10) / 2
    a = np.abs(y - q50) / hw
    r_raw = feat_fn(a)
    res, bs = [], {}
    base_loss = pinball(y, q10, q90)
    for s in TESTS:
        tr = (season < s) & (season >= 2019)
        te = season == s
        mu = np.nanmean(r_raw[tr])
        r = np.where(np.isnan(r_raw), 1.0, r_raw / mu)
        best, bl = 0.0, None
        for b in GRID:
            m = 1 + b * (r[tr] - 1)
            m = np.clip(m, 0.3, 3)
            l = pinball(y[tr], q50[tr] - m * (q50[tr] - q10[tr]), q50[tr] + m * (q90[tr] - q50[tr])).sum()
            if bl is None or l < bl:
                best, bl = b, l
        bs[s] = best
        m = np.clip(1 + best * (r[te] - 1), 0.3, 3)
        lo, hi = q50[te] - m * (q50[te] - q10[te]), q50[te] + m * (q90[te] - q50[te])
        res.append((s, base_loss[te], pinball(y[te], lo, hi), ((y[te] >= lo) & (y[te] <= hi)).mean(), np.flatnonzero(te)))
    return res, bs


def summarise(res):
    bl = np.concatenate([r[1] for r in res])
    nl = np.concatenate([r[2] for r in res])
    return 100 * (1 - nl.sum() / bl.sum()), {r[0]: 100 * (1 - r[2].sum() / r[1].sum()) for r in res}, {r[0]: 100 * r[3] for r in res}


def boot(res, df, seed=SEED):
    """Resample games (clusters by game_id) for the pooled gain's 90% interval."""
    idx = np.concatenate([r[4] for r in res])
    bl = np.concatenate([r[1] for r in res])
    nl = np.concatenate([r[2] for r in res])
    g = df["game_id"].to_numpy()[idx]
    _, inv = np.unique(g, return_inverse=True)
    sb, sn = np.bincount(inv, bl), np.bincount(inv, nl)
    rng = np.random.default_rng(seed)
    n = len(sb)
    w = rng.multinomial(n, np.full(n, 1 / n), size=DRAWS)
    gain = 100 * (1 - (w @ sn) / (w @ sb))
    return np.quantile(gain, [0.05, 0.95])


def shuffle_within(a, unit, rng):
    out = a.copy()
    starts = np.r_[0, np.flatnonzero(unit[1:] != unit[:-1]) + 1, len(a)]
    for s, e in zip(starts[:-1], starts[1:]):
        out[s:e] = a[s:e][rng.permutation(e - s)]
    return out


def arch_coef(a, unit):
    """Slope of a squared normalised miss on the unit's previous one, pooled."""
    sq = a**2
    ok = np.r_[False, unit[1:] == unit[:-1]]
    x, yv = sq[:-1][ok[1:]], sq[1:][ok[1:]]
    return float(np.polyfit(x, yv, 1)[0])


def board(name, label, key, bd):
    df = load(name, bd, key)
    unit = df["unit"].to_numpy()
    out(f"\n## {label}: {df.height} forecasts, {df['unit'].n_unique()} units, seasons {df['season'].min()}-{df['season'].max()}")
    a_all = None
    f = lambda a: features(a, unit)  # noqa: E731
    res, bs = run(df, f, 0)
    g, gs, cov = summarise(res)
    lo, hi = boot(res, df)
    out(f"range score gain {g:+.3f}% (90% {lo:+.3f} to {hi:+.3f}); b by season {bs}")
    out("by season gain:", {k: round(v, 2) for k, v in gs.items()}, "| coverage:", {k: round(v, 1) for k, v in cov.items()})
    out.season(label, gs)
    y, q10, q50, q90 = (df[k].to_numpy() for k in ("y", "q10", "q50", "q90"))
    a = np.abs(y - q50) / ((q90 - q10) / 2)
    out(f"pooled ARCH(1) slope of squared normalised misses on the previous one: {arch_coef(a, unit):+.3f}")
    copies = []
    rng = np.random.default_rng(SEED)
    for k in range(COPIES):
        sh = shuffle_within(a, unit, np.random.default_rng(SEED + k))
        r2, _ = run(df, lambda _a, sh=sh: features(sh, unit), 0)
        copies.append(summarise(r2)[0])
    out(f"19 shuffled-miss copies: max {max(copies):+.3f}%, mean {np.mean(copies):+.3f}%")
    # placebo: another unit's feature from the same season-week
    wk = df["game_id"].str.slice(0, 7).to_numpy()
    r_real = features(a, unit)
    pl_g = []
    for k in range(5):
        rg = np.random.default_rng(SEED + 100 + k)
        perm = np.arange(len(a))
        for w in np.unique(wk):
            ii = np.flatnonzero(wk == w)
            perm[ii] = ii[rg.permutation(len(ii))]
        r3, _ = run(df, lambda _a, perm=perm: r_real[perm], 0)
        pl_g.append(summarise(r3)[0])
    out(f"another unit's misses (5 placebos): mean {np.mean(pl_g):+.3f}%, max {max(pl_g):+.3f}%")
    ok_cov = all(75 <= v <= 85 for v in cov.values())
    passed = g >= 0.5 and lo > 0 and ok_cov and g > max(copies)
    out(f"PASS RULE ({label}): gain>=0.5: {g >= 0.5}; interval>0: {lo > 0}; coverage 75-85 every season: {ok_cov}; beats copies: {g > max(copies)} -> {'PASS' if passed else 'FAIL'}")
    return g, lo, hi, passed


def planted():
    out("\n## Planted-effect check (W37)")
    d = load("team_next_lasso", "team_next", "team")
    unit = d["unit"].to_numpy()
    q10, q50, q90 = (d[k].to_numpy() for k in ("q10", "q50", "q90"))
    s = (q90 - q10) / (2 * Z90)
    starts = np.r_[0, np.flatnonzero(unit[1:] != unit[:-1]) + 1, len(unit)]
    for coef in (0.3, 0.0):
        rows = []
        for rep in range(5):
            rng = np.random.default_rng(SEED + 500 + rep)
            e = np.zeros(len(unit))
            for st, en in zip(starts[:-1], starts[1:]):
                h_prev = 1.0
                ep = 0.0
                for i in range(st, en):
                    h = (1 - coef) + coef * ep**2
                    e[i] = np.sqrt(h) * rng.standard_normal()
                    ep = e[i]
            y = q50 + s * e
            sim = d.with_columns(y=pl.Series(y))
            ys = np.abs(y - q50) / ((q90 - q10) / 2)
            res, _ = run(sim, lambda a_: features(a_, unit), 0)
            rows.append((summarise(res)[0], arch_coef(ys, unit) * 1.0))
        g = np.mean([r[0] for r in rows])
        # slope of squared normalised miss on previous: scale back to the unit-variance e
        k = np.mean([r[1] for r in rows])
        out(f"planted ARCH(1) {coef}: pipeline gain {g:+.3f}% (5 sims), raw pooled slope {k:+.3f}")
    # exact ARCH estimate on e itself
    rng = np.random.default_rng(SEED + 900)
    e = np.zeros(len(unit))
    for st, en in zip(starts[:-1], starts[1:]):
        ep = 0.0
        for i in range(st, en):
            e[i] = np.sqrt(0.7 + 0.3 * ep**2) * rng.standard_normal()
            ep = e[i]
    ok = np.r_[False, unit[1:] == unit[:-1]]
    out(f"ARCH coefficient recovered on the simulated residuals themselves (regress e^2 on previous e^2): {np.polyfit(e[:-1][ok[1:]]**2, e[1:][ok[1:]]**2, 1)[0]:+.3f} (planted 0.30)")


results = {}
for name, label, key, bd in [
    ("team_next_lasso", "TEAM YARDS GAINED next game", "team", "team_next"),
    ("passing_next_lasso", "PASSING YARDS next game (by player)", "player", "passing_next"),
    ("rushing_next_lasso", "RUSHING YARDS next game (by player)", "player", "rushing_next"),
]:
    results[label] = board(name, label, key, bd)
planted()
out.save()
