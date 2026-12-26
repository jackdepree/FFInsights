# ruff: noqa: E501
"""QB_SEAT_RULES.md part 3: next season's quarterback, WAR's own forecast against qb-talent's.

    python -u projects/war/qb_seat/part3.py <war run folder (today's)> <out folder>
"""

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.experts.war import data as D
from pcf.experts.war import ratings as R

c = pl.col
TEST = range(2018, 2025)
war = Path(sys.argv[1])
out = Path(sys.argv[2])

view = Gateway().view(END_OF_TIME, "retrospective", {"qb-talent/next_season": 3})
nxt = view.output("qb-talent/next_season").filter(c("quantity") == "epa_per_dropback_next_season")
qb = nxt.select(pid="gsis_id", season=c("season").cast(pl.Int32), qbf="mean")

ratings = pl.read_parquet(war / "ratings.parquet").filter((c("grp") == "QB") & (c("side") == "o"))
wf = ratings.select("pid", season=c("season") + 1, warf="mean").drop_nulls("warf")
later = ratings.select("pid", "season", war_rate=c("rate") - c("gmean"))

f = D.frames()
on = R.on_field(f).filter(c("side") == "o")
y = on.join(f.plays.select("game_id", "play_id", "epa"), on=["game_id", "play_id"])
y = y.group_by("pid", "season").agg(plays=pl.len(), y=c("epa").mean()).filter(c("plays") >= 200)

pairs = wf.join(qb, on=["pid", "season"]).join(y, on=["pid", "season"]).join(later, on=["pid", "season"], how="left")
pairs = pairs.filter(c("season").is_between(2017, 2024)).sort("season", "pid")
n_war = wf.join(y, on=["pid", "season"]).filter(c("season").is_in(list(TEST))).height


def walk(df, cols, target):
    """a + b x cols, fit on target seasons before each test season."""
    X = np.column_stack([np.ones(df.height), *[df[k].to_numpy() for k in cols]])
    t, s = df[target].to_numpy().astype(float), df["season"].to_numpy()
    pred = np.full(df.height, np.nan)
    for T in TEST:
        tr = (s < T) & np.isfinite(t)
        pred[s == T] = X[s == T] @ np.linalg.lstsq(X[tr], t[tr], rcond=None)[0]
    return pred


def gain(df, a, b, target, draws=2000, seed=1):
    """Share of a's squared error b removes on the test seasons, players resampled."""
    m = df["season"].is_in(list(TEST)).to_numpy() & np.isfinite(df[target].to_numpy().astype(float))
    t = df[target].to_numpy().astype(float)[m]
    _, who = np.unique(df["pid"].to_numpy()[m], return_inverse=True)
    ea, eb = np.bincount(who, (t - a[m]) ** 2), np.bincount(who, (t - b[m]) ** 2)
    idx = np.random.default_rng(seed).integers(0, len(ea), (draws, len(ea)))
    boot = 1 - eb[idx].sum(1) / ea[idx].sum(1)
    return 1 - eb.sum() / ea.sum(), np.percentile(boot, 5), np.percentile(boot, 95), int(m.sum()), len(ea)


def pct(g):
    return f"{100 * g[0]:+.1f}% less error (90% {100 * g[1]:+.1f} to {100 * g[2]:+.1f}; {g[3]} pairs, {g[4]} players)"


a, b = walk(pairs, ["warf"], "y"), walk(pairs, ["qbf"], "y")
print(f"pairs with WAR's forecast and a target, test seasons: {n_war}; of them with both forecasts: {gain(pairs, a, b, 'y')[3]}")
print(f"DECIDES, qb-talent against WAR's own: {pct(gain(pairs, a, b, 'y'))}")
print("  by season " + " ".join(f"{s} {100 * gain(pairs.filter(c('season') == s), a[pairs['season'] == s], b[pairs['season'] == s], 'y')[0]:+.1f}" for s in TEST))
test = pairs["season"].is_in(list(TEST)).to_numpy()
for name, p in (("WAR's own", a), ("qb-talent", b)):
    print(f"  {name}: mean miss {np.abs(pairs['y'].to_numpy()[test] - p[test]).mean():.4f} EPA a play, correlation {np.corrcoef(p[test], pairs['y'].to_numpy()[test])[0, 1]:.2f}")
copies = []
for s in range(19):
    x = pairs.with_columns(qbf=c("qbf").shuffle(seed=s).over("season"))
    copies.append(gain(x, a, walk(x, ["qbf"], "y"), "y")[0])
real = gain(pairs, a, b, "y")[0]
print(f"  beats {sum(real > v for v in copies)} of 19 copies with qb-talent shuffled within season (best copy {100 * max(copies):+.1f}%)")
print(f"  both forecasts together against WAR's own: {pct(gain(pairs, a, walk(pairs, ['warf', 'qbf'], 'y'), 'y'))}")
a2, b2 = walk(pairs, ["warf"], "war_rate"), walk(pairs, ["qbf"], "war_rate")
print(f"  target = next season's WAR rate: {pct(gain(pairs, a2, b2, 'war_rate'))}")
z = np.random.default_rng(7).standard_normal(pairs.height)
p = pairs.with_columns(z=pl.Series(z), y2=c("y") + 0.3 * pairs["y"].std() * pl.Series(z))
for name, t in (("planted 0.3 sd", "y2"), ("nothing planted", "y")):
    print(f"  planted check, {name}: {pct(gain(p, walk(p, ['warf'], t), walk(p, ['warf', 'z'], t), t))}")

# the board candidate: 2025's next_rate for 2024's quarterbacks, in WAR's rate units
fit = wf.join(qb, on=["pid", "season"]).join(later, on=["pid", "season"]).filter(c("season").is_between(2017, 2024))
X = np.column_stack([np.ones(fit.height), fit["qbf"].to_numpy()])
coef = np.linalg.lstsq(X, fit["war_rate"].to_numpy(), rcond=None)[0]
err = fit["war_rate"].to_numpy() - X @ coef
cand = qb.filter(c("season") == 2025).with_columns(mean=coef[0] + coef[1] * c("qbf"))
cand = cand.with_columns(q10=c("mean") + float(np.quantile(err, 0.1)), q90=c("mean") + float(np.quantile(err, 0.9)))
cand.select("pid", "mean", "q10", "q90").write_parquet(out / "qb_next.parquet")
print(f"board candidate: WAR rate = {coef[0]:+.4f} {coef[1]:+.3f} x qb-talent's (fit on {fit.height} pairs); 2025 rows {cand.height}")

# Added after the result, deciding nothing: how large a plant this test can see.
for k in (0.4, 0.5, 0.7):
    p = pairs.with_columns(z=pl.Series(z), y2=c("y") + k * pairs["y"].std() * pl.Series(z))
    print(f"  (after) planted {k} sd: {pct(gain(p, walk(p, ['warf'], 'y2'), walk(p, ['warf', 'z'], 'y2'), 'y2'))}")
late = pairs.filter(c("season") >= 2019)
m = (pairs["season"] >= 2019).to_numpy()
print(f"  (after) without 2018, whose map is fit on one season: {pct(gain(late, a[m], b[m], 'y'))}")
