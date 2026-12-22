# ruff: noqa: E501
"""N26, I968: recalibrate the QB rest-of-season chance of 1+ thrown touchdowns. Rules: N26_bets.md.
Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data python projects/retro/batches/n26_i968.py"""

from __future__ import annotations

import numpy as np
import polars as pl
from scipy.optimize import minimize
from scipy.special import expit, logit

import n26_common as N  # noqa: F401  (seal)
from pcf.experts.td_expert.model import fit_spreads, spread_cells
from pcf.validation import calibration
from pcf.validation.scores import negbin_at_least

c = pl.col
FIRST_TEST, DRAWS, EPS = 2018, 2000, 1e-6
out = N.Out("n26_i968")
out(f"== N26, I968. Started {N.now()}")
D = N.data_dir() / "interim" / "td_expert"
walk = pl.read_parquet(D / "walk_thrown_rest_volume.parquet").filter(c("season") <= N.LAST)
feats = pl.read_parquet(D / "saved_thrown_rest" / "features.parquet").select("gsis_id", "game_id", "depth", "games_left")
df = walk.join(feats, on=["gsis_id", "game_id"], how="inner").filter(c("mean").is_not_null() & c("y").is_not_null() & (c("games_left") > 0))
df = df.with_columns(depth=c("depth").fill_null(3.0))
m = np.maximum(df["mean"].to_numpy().astype(float), 1e-6)
y = df["y"].to_numpy().astype(float)
season, left = df["season"].to_numpy(), df["games_left"].to_numpy()
block = (df["gsis_id"] + "|" + df["season"].cast(pl.String)).to_numpy()
cells = spread_cells(df.with_columns(position=pl.lit("QB")))
event = (y >= 1).astype(float)

# the base: N24's negative-binomial chance, spread fit on earlier seasons (2017 on: 2016 has none before it)
base = np.full(len(y), np.nan)
for t in range(2017, N.LAST + 1):
    tr, te = season < t, season == t
    sp = fit_spreads(m[tr], y[tr], cells[tr])
    base[te] = negbin_at_least(m[te], np.array([sp[str(k)][0] for k in cells[te]]), 1, np.array([sp[str(k)][1] for k in cells[te]]))
poisson = 1 - np.exp(-m)
test = season >= FIRST_TEST


def recal(p, e):
    """logit p' = a + b logit p, a and b fit on earlier seasons' rows (2017 on) only."""
    x = logit(np.clip(p, EPS, 1 - EPS))
    new, ab = np.full(len(p), np.nan), {}
    for t in range(FIRST_TEST, N.LAST + 1):
        tr, te = (season < t) & (season >= 2017), season == t

        def nll(th, tr=tr):
            z = th[0] + th[1] * x[tr]
            return float(np.mean(np.logaddexp(0, z) - e[tr] * z))

        th = minimize(nll, [0.0, 1.0], method="BFGS").x
        new[te], ab[t] = expit(th[0] + th[1] * x[te]), th
    return new, ab


def ll(p, e):
    p = np.clip(p, EPS, 1 - EPS)
    return -(e * np.log(p) + (1 - e) * np.log(1 - p))


def compare(label, new, old, e, keep=None, mask=test):
    la, lb = ll(new, e)[mask], ll(old, e)[mask]
    _, inv = np.unique(block[mask], return_inverse=True)
    sa, sb = np.bincount(inv, la), np.bincount(inv, lb)
    w = np.random.default_rng(N.SEED).multinomial(len(sa), np.full(len(sa), 1 / len(sa)), size=DRAWS)
    lo, hi = np.quantile(1 - (w @ sa) / (w @ sb), [0.05, 0.95])
    by = {int(t): float(1 - la[season[mask] == t].sum() / lb[season[mask] == t].sum()) for t in np.unique(season[mask])}
    g = (float(1 - la.sum() / lb.sum()), float(lo), float(hi), by)
    out(f"  {label}: log loss gain {N.txt(g)}; {N.seas(by)}; loss {lb.mean():.4f} -> {la.mean():.4f}, n {int(mask.sum()):,}")
    if keep:
        N.keep(out, keep, g)
    return g


def bar(label, p, e, mask=test):
    pp = np.clip(p[mask], EPS, 1 - EPS)
    d = pl.DataFrame({"mean": pp, "y": e[mask]})
    sl = float(calibration.calibration_slope(d, p="mean", y="y"))
    er = float(calibration.calibration_error(calibration.probability_table(d)))
    out(f"    {label}: slope {sl:.3f}, error {er:.2f} points, mean chance {pp.mean():.3f} against rate {e[mask].mean():.3f}")
    return sl, er


new, ab = recal(base, event)
out("  a, b by season: " + ", ".join(f"{t} {a:+.2f} {b:.2f}" for t, (a, b) in ab.items()))
g = compare("recalibrated against base", new, base, event, keep="I968 recalibrated")
bar("base", base, event)
sl, er = bar("recalibrated", new, event)
neg = sum(v < 0 for v in g[3].values())
out(f"  RULE: interval above zero: {g[1] > 0}; {neg} negative seasons (at most 2) -> {'PASS' if g[1] > 0 and neg <= 2 else 'FAIL'}; publishable (slope 0.9-1.1 and error < 3): {0.9 <= sl <= 1.1 and er < 3}")
out("\n  by games left:")
for lo_, hi_ in ((1, 5), (6, 11), (12, 18)):
    w = test & (left >= lo_) & (left <= hi_)
    out(f"  {lo_}-{hi_} games left")
    compare("recalibrated against base", new, base, event, mask=w)
    bar("base", base, event, w)
    bar("recalibrated", new, event, w)

out("\n== reading: the Poisson chance from today's mean")
pn, _ = recal(poisson, event)
compare("Poisson recalibrated against Poisson", pn, poisson, event)
compare("base (negative binomial) against Poisson", base, poisson, event)
compare("Poisson recalibrated against base", pn, base, event)
bar("Poisson", poisson, event)
bar("Poisson recalibrated", pn, event)

out("\n== planted: outcomes drawn from the base chance")
x = logit(np.clip(np.where(np.isfinite(base), base, 0.5), EPS, 1 - EPS))
for label, slope in (("slope bent to 0.74", 0.74), ("as is", 1.0)):
    gains, slopes = [], []
    for rep in range(5):
        e = (np.random.default_rng(N.SEED + rep).random(len(y)) < expit(slope * x)).astype(float)
        p, _ = recal(base, e)
        gains.append(1 - ll(p, e)[test].sum() / ll(base, e)[test].sum())
        d = pl.DataFrame({"mean": np.clip(p[test], EPS, 1 - EPS), "y": e[test]})
        slopes.append(float(calibration.calibration_slope(d, p="mean", y="y")))
    out(f"  {label}: log loss gain {N.pct(float(np.mean(gains)))} ({N.pct(min(gains))} to {N.pct(max(gains))}, 5 draws); slope after {np.mean(slopes):.2f}")
out(f"\n== Finished {N.now()}")
out.save()
