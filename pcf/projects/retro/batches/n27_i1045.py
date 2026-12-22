# ruff: noqa: E501
"""N27, I1045: QB rest-of-season thrown-touchdown ranges from a negative binomial. Rules: N27_B_bets.md.
Run from pcf/: PYTHONPATH=src python projects/retro/batches/n27_i1045.py
The shipped variant (`thrown_rest_volume`, now with its spread) is walked on the build's saved features and
set against the saved run eb589a2b (2016-2024); 2014-2015 have no saved run, so the Poisson side there is the
same walk's means."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

from pcf.config import get_config  # noqa: E402
from pcf.experts.td_expert import model as M  # noqa: E402
from pcf.experts.td_expert.checks import walk_saved  # noqa: E402
from pcf.validation import backtest, calibration  # noqa: E402
from pcf.validation.scores import negbin_at_least  # noqa: E402

c = pl.col
HERE = Path(__file__).resolve().parent
SEED, DRAWS = get_config().seed, 2000
OLD_RUN = "eb589a2ba02e4111a69c7a6c49c31d41"
EARLY, TEST = [2014, 2015], list(range(2016, 2025))
lines: list[str] = []


def out(text: str = "") -> None:
    print(text, flush=True)
    lines.append(text)
    (HERE / "n27_i1045.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


feats, outs = backtest.load_features(get_config().zone("interim") / "td_expert" / "saved_thrown_rest")
assert feats["step_season"].max() <= 2024
ex = M.VARIANTS["thrown_rest_volume"]()
assert ex.spread
keys = ex.keys()
pred = walk_saved(ex, feats, outs, EARLY + TEST, int(feats["step_season"].min()))
pred = pred.join(feats.select(*keys, "depth", "games_left").unique(keys), on=keys, how="left")

# the old side: Poisson around the mean, checked to be exactly what the saved run published
pois = M.ranges(pred["mean"].to_numpy())
pred = pred.with_columns(**{f"old_{q}": pl.Series(v) for q, v in pois.items()})
saved = pl.read_parquet(get_config().zone("outputs") / "td-expert" / "thrown_rest_volume" / OLD_RUN / "history.parquet")
saved = saved.select(*keys, s_mean="mean", s_q10="q10", s_q50="q50", s_q90="q90")
j = pred.join(saved, on=keys, how="inner")
out(f"== N27, I1045. Rows scored {pred.height:,}; matched to the saved run {j.height:,} of its {saved.join(outs, on=keys, how='semi').height:,} with an outcome")
out(f"  largest mean difference from the saved run {(j['mean'] - j['s_mean']).abs().max():.2e}; "
    + "; ".join(f"{q} differs on {int((j[f'old_{q}'] != j[f's_{q}']).sum())} rows" for q in ("q10", "q50", "q90")))
pred = pred.join(saved, on=keys, how="left").with_columns(
    **{f"old_{q}": pl.coalesce(f"s_{q}", f"old_{q}") for q in ("q10", "q50", "q90")})

y, mu, season = pred["y"].to_numpy().astype(float), pred["mean"].to_numpy(), pred["season"].to_numpy()
block = (pred["gsis_id"] + "|" + pred["season"].cast(pl.String)).to_numpy()


def pin(q: str, lvl: float) -> np.ndarray:
    d = y - pred[q].to_numpy()
    return np.maximum(lvl * d, (lvl - 1) * d)


def covered(prefix: str) -> np.ndarray:
    return (y >= pred[f"{prefix}q10"].to_numpy()) & (y <= pred[f"{prefix}q90"].to_numpy())


new_rs = (pin("q10", 0.1) + pin("q90", 0.9)) / 2
old_rs = (pin("old_q10", 0.1) + pin("old_q90", 0.9)) / 2
new_3 = (pin("q10", 0.1) + pin("q50", 0.5) + pin("q90", 0.9)) / 3
old_3 = (pin("old_q10", 0.1) + pin("old_q50", 0.5) + pin("old_q90", 0.9)) / 3


def gain(new: np.ndarray, old: np.ndarray, mask: np.ndarray) -> tuple[float, float, float]:
    _, inv = np.unique(block[mask], return_inverse=True)
    a, b = np.bincount(inv, new[mask]), np.bincount(inv, old[mask])
    w = np.random.default_rng(SEED).multinomial(len(a), np.full(len(a), 1 / len(a)), size=DRAWS)
    lo, hi = np.quantile(1 - (w @ a) / (w @ b), [0.05, 0.95])
    return float(1 - a.sum() / b.sum()), float(lo), float(hi)


def line(label: str, mask: np.ndarray) -> None:
    g, g3 = gain(new_rs, old_rs, mask), gain(new_3, old_3, mask)
    out(f"  {label:<22} n {int(mask.sum()):>6,} | covered {covered('old_')[mask].mean():.1%} -> {covered('')[mask].mean():.1%} | "
        f"range score {old_rs[mask].mean():.4f} -> {new_rs[mask].mean():.4f}, gain {g[0]:+.2%} ({g[1]:+.2%} to {g[2]:+.2%}) | "
        f"with q50 {g3[0]:+.2%} ({g3[1]:+.2%} to {g3[2]:+.2%})")


out("\n== ranges: saved Poisson -> negative binomial (gain: share of the range score removed, 90%, QB-seasons)")
test, early = np.isin(season, TEST), np.isin(season, EARLY)
line("2016-2024 (the test)", test)
line("2014-2015 (earlier)", early)
for s in EARLY + TEST:
    line(str(s), season == s)
g, ge = gain(new_rs, old_rs, test), gain(new_rs, old_rs, early)
cov = covered("")[test].mean()
out(f"\n  RULE: coverage 78-85%: {0.78 <= cov <= 0.85} ({cov:.1%}); range-score interval above zero: {g[1] > 0} "
    f"-> {'PASS' if 0.78 <= cov <= 0.85 and g[1] > 0 else 'FAIL'}; reverses on 2014-2015 (W14): {ge[2] < 0}")

out("\n== readings: where the ranges come from (2016-2024)")
left, depth = pred["games_left"].to_numpy(), pred["depth"].fill_null(3.0).to_numpy()
line("starters (depth 1)", test & (depth == 1))
line("backups", test & (depth != 1))
for a, b in ((1, 5), (6, 11), (12, 18)):
    line(f"{a}-{b} games left", test & (left >= a) & (left <= b))
for col in ("alpha", "power"):
    if col in pred.columns:
        out(f"  {col}: median {pred.filter(c('season').is_in(TEST))[col].median():.3f}")

out("\n== reading: the chance of 1+ thrown touchdowns from the same distribution (not published)")
p_new = negbin_at_least(mu, pred["alpha"].to_numpy(), 1, pred["power"].to_numpy())
p_old = 1 - np.exp(-np.maximum(mu, M.MIN_RATE))
event = (y >= 1).astype(float)


def ll(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(event * np.log(p) + (1 - event) * np.log(1 - p))


for label, mask in (("2016-2024", test), ("2014-2015", early), ("starters 2016-2024", test & (depth == 1))):
    g = gain(ll(p_new), ll(p_old), mask)
    out(f"  {label}: log loss {ll(p_old)[mask].mean():.4f} -> {ll(p_new)[mask].mean():.4f}, gain {g[0]:+.2%} ({g[1]:+.2%} to {g[2]:+.2%})")
    for name, p in (("Poisson", p_old), ("negative binomial", p_new)):
        d = pl.DataFrame({"mean": np.clip(p[mask], 1e-6, 1 - 1e-6), "y": event[mask]})
        out(f"    {name}: slope {calibration.calibration_slope(d, p='mean', y='y'):.2f}, error "
            f"{calibration.calibration_error(calibration.probability_table(d)):.1f} points, says {p[mask].mean():.1%}, happens {event[mask].mean():.1%}")
out("\n== reading added after the result: the randomized PIT, which reads a count's coverage without the whole-number slack")
u = np.random.default_rng(SEED).random(len(y))
for name, alpha, power in (("Poisson", np.zeros(len(y)), np.full(len(y), 2.0)),
                           ("negative binomial", pred["alpha"].to_numpy(), pred["power"].to_numpy())):
    m = np.maximum(mu, M.MIN_RATE)
    cdf = lambda k: 1 - np.array([negbin_at_least(m[i : i + 1], alpha[i : i + 1], int(k[i]) + 1, power[i : i + 1])[0] if k[i] >= 0 else 1.0 for i in range(len(k))])
    lo_, hi_ = cdf(y - 1), cdf(y)
    pit = lo_ + u * (hi_ - lo_)
    for label, mask in (("2016-2024", test), ("2014-2015", early)):
        out(f"  {name}, {label}: inside 10-90% {np.mean((pit[mask] >= 0.1) & (pit[mask] <= 0.9)):.1%} (80% if calibrated); "
            f"below 10% {np.mean(pit[mask] < 0.1):.1%}, above 90% {np.mean(pit[mask] > 0.9):.1%}")
pred.select(*keys, "season", "games_left", "depth", "mean", "alpha", "power", "q10", "q50", "q90", "old_q10", "old_q50", "old_q90", "y").write_parquet(
    get_config().zone("interim") / "td_expert" / "n27_i1045.parquet")
