# ruff: noqa: E501, I001
"""D12, I787: a coach's repertoire narrows with tenure (D12_bets.md).

Odds: 35%; -1.5 thousandths a year (80% -4 to +1). Pass rule (written before the run): head coaches (team and
coach units) 2006-2024 whose first season on the team is 2000 or later, 200+ pass-or-run calls a season; readability
(the situation model's surprise, league-season level removed). Within-unit slope of readability on tenure year
(unit and season removed): passes if the slope is below 0 with a 90% interval below 0 (units resampled) and is more
negative than the best (most negative) of 19 signal-free copies' slopes (calls redrawn, each unit-season keeping its
own average). Reported: years 1-3 against later years; survivorship named.
"""

from pcf.core.seal import seal

seal()

import time  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from d12_common import D, Out, S, SEED, c, call_frames, demeaned, plays_ext, profile_table  # noqa: E402

out = Out("d12_i787")
out(f"I787 start {time.strftime('%H:%M')}")
pr = call_frames()["pass"]
p = plays_ext()
first = (
    p.with_columns(hc=c("coach_name").map_elements(D.person, return_dtype=pl.String))
    .filter(c("hc").is_not_null())
    .with_columns(unit=c("team") + "|" + c("hc"))
    .group_by("unit").agg(first=c("season").min(), last=c("season").max())
)
out(f"units: {first.height}; first seasons from {first['first'].min()}")


def table(df: pl.DataFrame, y=None) -> pl.DataFrame:
    t = profile_table(df, "unit", y, 200).join(first, on="unit")
    t = t.filter((c("first") >= 2000) & c("season").is_between(2006, 2024)).with_columns(tenure=(c("season") - c("first") + 1).cast(pl.Float64))
    return demeaned(t, ["surprise"])


def slope(t: pl.DataFrame, units=None) -> float:
    """Within-unit least-squares slope of surprise (x1000) on tenure; the season mean is already removed."""
    d = t.with_columns((c("surprise") - c("surprise").mean().over("unit")).alias("sy"), (c("tenure") - c("tenure").mean().over("unit")).alias("sx"))
    sx, sy = d["sx"].to_numpy(), d["sy"].to_numpy()
    return float(1000 * (sx @ sy) / (sx @ sx))


def slope_boot(t: pl.DataFrame, draws: int = 1000) -> tuple[float, float, float]:
    rng = np.random.default_rng(SEED)
    groups = [g for _, g in t.group_by("unit")]
    vals = []
    for _ in range(draws):
        idx = rng.integers(0, len(groups), len(groups))
        # a resampled unit is its own unit even when drawn twice
        sx = np.concatenate([(groups[i]["tenure"] - groups[i]["tenure"].mean()).to_numpy() for i in idx])
        sy = np.concatenate([(groups[i]["surprise"] - groups[i]["surprise"].mean()).to_numpy() for i in idx])
        vals.append(1000 * (sx @ sy) / (sx @ sx))
    return slope(t), float(np.quantile(vals, 0.05)), float(np.quantile(vals, 0.95))


t = table(pr)
multi = t.group_by("unit").len().filter(c("len") >= 2)["unit"]
t = t.filter(c("unit").is_in(multi))
out(f"unit-seasons used {t.height}, units with 2+ seasons {t['unit'].n_unique()}, tenure 1 to {int(t['tenure'].max())}")
obs = slope_boot(t)
out(f"within-unit slope of readability on tenure year: {obs[0]:+.2f} thousandths a year (90% {obs[1]:+.2f} to {obs[2]:+.2f})")
rng = np.random.default_rng(SEED + 1)
cps = []
for _ in range(19):
    y = S.draw(pr, "unit", rng)
    tc = table(pr, y)
    tc = tc.filter(c("unit").is_in(multi))
    cps.append(slope(tc))
out(f"19 signal-free copies' slopes: most negative {min(cps):+.2f}, most positive {max(cps):+.2f}, mean {np.mean(cps):+.2f}")
early, late = t.filter(c("tenure") <= 3), t.filter(c("tenure") > 3)
out(f"readability (season level removed) tenure years 1-3: {early['surprise'].mean() * 1000:+.2f} thousandths ({early.height} unit-seasons); years 4+: {late['surprise'].mean() * 1000:+.2f} ({late.height})")
# per-era slopes (gains per season stand-in)
rows = []
for lo, hi in ((2006, 2011), (2012, 2017), (2018, 2024)):
    d = t.filter(c("season").is_between(lo, hi))
    ok = d.group_by("unit").len().filter(c("len") >= 2)["unit"]
    d = d.filter(c("unit").is_in(ok))
    s = slope(d) if d.height > 10 else float("nan")
    out(f"  seasons {lo}-{hi}: slope {s:+.2f} ({d.height} unit-seasons)")
    rows.append({"test": "slope by era", "season": hi, "gain": s})
# planted-effect check: calls sharpened by 4% a tenure year (a narrowing repertoire)
ten = pr.select("unit", "season").join(table(pr).select("unit", "season", "tenure"), on=["unit", "season"], how="left")["tenure"].fill_null(1.0).to_numpy()
z = S.logit(pr["p"].to_numpy())
rng = np.random.default_rng(SEED + 2)
yp = (rng.random(pr.height) < S.expit(z * (1 + 0.04 * (ten - 1)))).astype(float)
tp = table(pr, yp).filter(c("unit").is_in(multi))
yn = (rng.random(pr.height) < S.expit(z)).astype(float)
tn = table(pr, yn).filter(c("unit").is_in(multi))
out(f"planted-effect check (W37): calls sharpened 4% a tenure year -> slope {slope(tp):+.2f}; nothing planted -> {slope(tn):+.2f}; copies' range {min(cps):+.2f} to {max(cps):+.2f}")
passed = obs[2] < 0 and obs[0] < min(cps)
out(f"\nPASS RULE (slope below 0, 90% interval below 0, below every copy): {'YES' if passed else 'no'}")
pl.DataFrame(rows).write_csv("d12_i787_seasons.csv")
out(f"I787 end {time.strftime('%H:%M')}")
out.save()
