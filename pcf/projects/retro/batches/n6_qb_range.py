"""N6: I244, a drift term for qb-talent's rest-of-season range."""

import numpy as np
import polars as pl
from n6_common import LAST, Out, c, history, interval, range_score

from pcf.core.seal import seal
from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D

seal()
out = Out("n6_qb_range")
h = history("qb-talent", "talent").filter(c("quantity") == "rest_epa_per_dropback")
g = D.qb_games().filter(c("season") <= LAST).sort("season", "id", "kickoff")
over = ["season", "id"]
g = g.with_columns(
    rest_db=c("db").cum_sum(reverse=True).over(over),
    rest_epa=c("epa_x").cum_sum(reverse=True).over(over),
)
d = h.join(
    g.select("game_id", gsis_id="id", db="db", rest_db="rest_db", rest_epa="rest_epa"),
    on=["game_id", "gsis_id"],
).filter((c("db") >= K.GAME_FLOOR) & (c("rest_db") > 0)).drop_nulls(["mean", "q10", "q90"])
y = (d["rest_epa"] / d["rest_db"]).to_numpy()
mean = d["mean"].to_numpy()
sd = ((d["q90"] - d["q10"]) / (2 * K.Z80)).to_numpy()
season, week = d["season"].to_numpy(), d["week"].to_numpy()
resid2 = (y - mean) ** 2
new = np.full(len(y), np.nan)
for s in range(2016, LAST + 1):
    past = season < s
    # the extra variance the earlier seasons' misses show beyond the range's own
    drift = max(float(np.mean(resid2[past] - sd[past] ** 2)), 0.0)
    scale = float(np.mean(resid2[past] / sd[past] ** 2))
    new[season == s] = np.sqrt(sd[season == s] ** 2 + drift)
    out(f"{s}: drift sd {np.sqrt(drift):.3f} EPA a dropback (earlier misses are {scale:.2f}x the range's variance)")
test = season >= 2016


def score(width):
    lo, hi = mean - K.Z80 * width, mean + K.Z80 * width
    return (y >= lo) & (y <= hi), range_score(y, lo, mean, hi)


c0, l0 = score(sd)
c1, l1 = score(new)
t = test
block = season[t] * 100 + week[t]
m, lo, hi = interval(l1[t] - l0[t], block)
m2, lo2, hi2 = interval(l1[t] - l0[t], season[t])
base = l0[t].mean()
out(f"rows {t.sum()} (QB games with 15+ dropbacks, 2016-2024)")
out(f"80% coverage: as shipped {c0[t].mean():.1%}, with drift {c1[t].mean():.1%}")
out(f"range score change with drift: {-100 * m / base:+.2f}% better (weeks: {-100 * hi / base:+.2f} to {-100 * lo / base:+.2f}; seasons: {-100 * hi2 / base:+.2f} to {-100 * lo2 / base:+.2f})")
for s in range(2016, LAST + 1):
    k = season == s
    out.seasons.append({"season": s, "rows": int(k.sum()), "cover_before": float(c0[k].mean()), "cover_after": float(c1[k].mean()), "range_score_gain_pct": float(100 * (1 - l1[k].sum() / l0[k].sum()))})
    out(f"  {s}: coverage {c0[k].mean():.1%} -> {c1[k].mean():.1%}")
# an early-season row has more weeks left to drift over than a late one
for name, k in (("weeks 1-6", t & (week <= 6)), ("weeks 7-12", t & (week > 6) & (week <= 12)), ("weeks 13+", t & (week > 12))):
    out(f"{name}: coverage {c0[k].mean():.1%} -> {c1[k].mean():.1%} on {k.sum()}")

# added after seeing the first result (labelled in N6.md): the drift sized so earlier seasons'
# rows would have covered 80%, instead of matching the earlier misses' variance
cov = np.full(len(y), np.nan)
for s in range(2016, LAST + 1):
    past = season < s
    lo_, hi_ = 0.0, 0.2
    for _ in range(40):
        mid = (lo_ + hi_) / 2
        w = np.sqrt(sd[past] ** 2 + mid**2)
        lo_, hi_ = (mid, hi_) if np.mean(np.abs(y[past] - mean[past]) <= K.Z80 * w) < 0.8 else (lo_, mid)
    cov[season == s] = np.sqrt(sd[season == s] ** 2 + mid**2)
c2, l2 = score(cov)
m, lo, hi = interval(l2[t] - l0[t], block)
m2, lo2, hi2 = interval(l2[t] - l0[t], season[t])
out("")
out(f"ADDED FORM (drift matched to 80% coverage on earlier seasons): coverage {c2[t].mean():.1%}")
out(f"range score {-100 * m / base:+.2f}% better (weeks: {-100 * hi / base:+.2f} to {-100 * lo / base:+.2f}; seasons: {-100 * hi2 / base:+.2f} to {-100 * lo2 / base:+.2f})")
for name, k in (("weeks 1-6", t & (week <= 6)), ("weeks 7-12", t & (week > 6) & (week <= 12)), ("weeks 13+", t & (week > 12))):
    out(f"  {name}: coverage {c2[k].mean():.1%}")
for row in out.seasons:
    row["cover_added_form"] = float(c2[season == row["season"]].mean())
out("  by season: " + ", ".join(f"{r['season']}:{r['cover_added_form']:.1%}" for r in out.seasons))
out.save()
