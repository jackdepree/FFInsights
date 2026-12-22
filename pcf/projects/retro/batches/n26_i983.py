# ruff: noqa: E501
"""N26, I983: a passing range as wide as the player's own usual misses. Rules: N26_bets.md.
Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data python projects/retro/batches/n26_i983.py"""

from __future__ import annotations

import numpy as np
import glob

import polars as pl

import n26_common as N  # noqa: F401  (seal)
import n10b_measures as T
from n17_common import LAST, c
from pcf.config import get_config

Z90 = 1.2816
TESTS = list(range(2020, N.LAST + 1))
KS = (4, 8, 16, 32, 64, 128, np.inf)  # inf: no multiplier
DRAWS = 2000
# D13's loader and pinball, copied: importing that script runs it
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


out = N.Out("n26_i983")
out(f"== N26, I983. Started {N.now()}")

df = load("passing_next_lasso", "passing_next", "player")
feats = pl.scan_parquet(N.data_dir() / "outputs" / "crude-forecaster" / "boards" / "passing_next" / "features.parquet").select(unit="gsis_id", game_id="game_id", team="team").collect()
st = T.part("player_game", "stats", range(2019, N.LAST + 1)).select(unit="gsis_id", game_id="game_id", attempts="attempts")
df = df.join(feats, on=["unit", "game_id"], how="left").join(st, on=["unit", "game_id"], how="left").sort("unit", "as_of", "game_id")
out(f"  {df.height:,} forecasts, {df['unit'].n_unique()} passers, seasons {df['season'].min()}-{df['season'].max()}; threw a pass in {float((df['attempts'].fill_null(0) > 0).mean()):.3f} of rows")


def arrays(d):
    y, q10, q50, q90 = (d[k].to_numpy().astype(float) for k in ("y", "q10", "q50", "q90"))
    _, unit = np.unique(d["unit"].to_numpy(), return_inverse=True)
    return y, q10, q50, q90, d["season"].to_numpy(), unit


def before(a, unit):
    """Each row's count and mean of the same player's earlier rows (rows sorted by player, then time)."""
    first = np.r_[0, np.flatnonzero(unit[1:] != unit[:-1]) + 1]
    start = first[np.searchsorted(first, np.arange(len(a)), side="right") - 1]
    cum = np.r_[0.0, np.cumsum(a)]
    n = np.arange(len(a)) - start
    mean = (cum[np.arange(len(a))] - cum[start]) / np.maximum(n, 1)
    return n, mean


def scale(n, mean, base, k):
    if not np.isfinite(k):
        return np.ones(len(n))
    r = np.where(n > 0, mean / base, 1.0)
    return np.clip(1 + n / (n + k) * (r - 1), 0.3, 3)


def run(d, y=None, shuffle_seed=None):
    """Walk-forward by season. Returns base loss, new loss, covered (new), covered (base), test mask, k by season."""
    y0, q10, q50, q90, season, unit = arrays(d)
    y = y0 if y is None else y
    a = np.abs(y - q50) / ((q90 - q10) / 2)
    hist = a
    if shuffle_seed is not None:  # misses moved across players, within a season
        rng, hist = np.random.default_rng(shuffle_seed), a.copy()
        for s in np.unique(season):
            ix = np.flatnonzero(season == s)
            hist[ix] = a[rng.permutation(ix)]
    n, mean = before(hist, unit)
    loss_b, loss_n = pinball(y, q10, q90), np.full(len(y), np.nan)
    cov_n, cov_b, ks = np.zeros(len(y), bool), (y >= q10) & (y <= q90), {}
    for s in TESTS:
        tr, te = season < s, season == s
        base = a[tr].mean()

        def bounds(m, mask):
            return q50[mask] - m * (q50[mask] - q10[mask]), q50[mask] + m * (q90[mask] - q50[mask])

        ks[s] = min(KS, key=lambda k: pinball(y[tr], *bounds(scale(n[tr], mean[tr], base, k), tr)).sum())
        lo, hi = bounds(scale(n[te], mean[te], base, ks[s]), te)
        loss_n[te], cov_n[te] = pinball(y[te], lo, hi), (y[te] >= lo) & (y[te] <= hi)
    test = np.isin(season, TESTS)
    return loss_b, loss_n, cov_n, cov_b, test, ks


def pooled(loss_b, loss_n, test, mask=None):
    m = test if mask is None else test & mask
    return 1 - loss_n[m].sum() / loss_b[m].sum()


def report(d, label, keep_as=None, mask=None):
    loss_b, loss_n, cov_n, cov_b, test, ks = run(d)
    m = test if mask is None else test & mask
    season = d["season"].to_numpy()
    _, inv = np.unique(d["game_id"].to_numpy()[m], return_inverse=True)
    sb, sn = np.bincount(inv, loss_b[m]), np.bincount(inv, loss_n[m])
    w = np.random.default_rng(N.SEED).multinomial(len(sb), np.full(len(sb), 1 / len(sb)), size=DRAWS)
    lo, hi = np.quantile(1 - (w @ sn) / (w @ sb), [0.05, 0.95])
    by = {int(s): float(pooled(loss_b, loss_n, test, m & (season == s))) for s in TESTS}
    g = (float(pooled(loss_b, loss_n, test, m)), float(lo), float(hi), by)
    cn = {s: round(100 * float(cov_n[m & (season == s)].mean()), 1) for s in TESTS}
    cb = {s: round(100 * float(cov_b[m & (season == s)].mean()), 1) for s in TESTS}
    out(f"\n== {label}: {int(m.sum()):,} rows")
    out(f"  range score gain {N.txt(g)}; {N.seas(by)}")
    out(f"  k by season: {ks}")
    out(f"  coverage new {cn}\n  coverage today {cb}")
    if keep_as:
        N.keep(out, keep_as, g)
    return g, cn


g, cov = report(df, "all rows (the rule)", "I983 all rows")
copies = []
for k in range(N.COPIES):
    loss_b, loss_n, *_, test, _ = run(df, shuffle_seed=N.SEED + k)
    copies.append(float(pooled(loss_b, loss_n, test)))
out(f"  19 copies (misses moved across players): best {N.pct(max(copies))}, mean {N.pct(float(np.mean(copies)))}")
ok = all(75 <= v <= 85 for v in cov.values())
out(f"  RULE: gain>=+0.3%: {g[0] >= 0.003}; interval>0: {g[1] > 0}; above copies: {g[0] > max(copies)}; coverage 75-85 every season: {ok} -> {'PASS' if g[0] >= 0.003 and g[1] > 0 and g[0] > max(copies) and ok else 'FAIL'}")

qb1 = df.select((c("q50") == c("q50").max().over("game_id", "team")).alias("q"))["q"].to_numpy()
report(df.filter(c("attempts").fill_null(0) > 0), "reading: only games where he threw a pass", "I983 threw a pass")
report(df.filter(pl.Series(qb1)), "reading: QB1s only (highest forecast of his team's game)", "I983 QB1s")

# ====================================================================== planted
out("\n== Planted: outcomes simulated from today's ranges, with and without a width of each player's own (log-normal SD 0.2)")
y0, q10, q50, q90, season, unit = arrays(df)
for label, sd in (("planted 0.2", 0.2), ("nothing planted", 0.0)):
    gains, lows = [], []
    for rep in range(5):
        rng = np.random.default_rng(N.SEED + 500 + rep)
        width = np.exp(sd * rng.standard_normal(unit.max() + 1))[unit]
        z = rng.standard_normal(len(y0))
        y = q50 + z / Z90 * width * np.where(z > 0, q90 - q50, q50 - q10)
        loss_b, loss_n, *_, test, _ = run(df, y=y)
        gains.append(float(pooled(loss_b, loss_n, test)))
        oracle = pinball(y, q50 - width * (q50 - q10), q50 + width * (q90 - q50))
        lows.append(float(pooled(loss_b, oracle, test)))
    out(f"  {label}: the pipeline gains {N.pct(float(np.mean(gains)))} (5 sims, {N.pct(min(gains))} to {N.pct(max(gains))}); knowing each width exactly would give {N.pct(float(np.mean(lows)))}")
out(f"\n== Finished {N.now()}")
out.save()
