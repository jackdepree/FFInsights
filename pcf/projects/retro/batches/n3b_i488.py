"""N3b, I488: is the plain before-and-after's r with the earlier rating regression to the mean?

VOE's N9 events and values, rebuilt with its own functions. Two checks:
1. the correlation of the plain loss with the earlier rating after the team's rate over the
   8 games before is taken out of both (partial correlation);
2. against donor teams: the same weeks' before-and-after for every other team-side, which gives
   the ordinary fall-back from a given starting rate; the event's loss beyond that fall-back is
   correlated with the rating.
Also: the share of the rating's link that is its link with the starting rate.

Run from pcf/: python projects/retro/batches/n3b_i488.py > projects/retro/batches/n3b_i488.txt
"""

from pcf.core.seal import seal

seal()

import warnings

import numpy as np
import polars as pl
from n3b_common import HERE

from pcf.experts.voe import data as D
from pcf.experts.voe import ladder as L
from pcf.experts.voe import n9

warnings.filterwarnings("ignore")
c = pl.col
d = D.load()
p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
inp = L.Inputs(p, d["on_field"])
v0 = L.ship_vals(inp)
ev = n9.events_vec(inp, p)
gr = n9.game_rates(p)
table = {(r["team"], r["side"], r["t"]): r["r"] for r in gr.iter_rows(named=True)}
teams = sorted(set(gr["team"].to_list()))


def mean_of(team, side, ts, need):
    v = [table[(team, side, t)] for t in ts if (team, side, t) in table]
    return float(np.mean(v)) if len(v) >= need else None


rows = []
for e in ev.iter_rows(named=True):
    job = n9.JOB[e["group"]]
    if job not in v0:
        continue
    rating = v0[job].filter((c("gsis_id") == e["gsis_id"]) & (c("season") == e["season"] - 1))["v"]
    if not rating.len():
        continue
    pre_t, post_t = e["pre_t"][-8:], e["post_t"]
    pre = mean_of(e["team"], e["side"], pre_t, 4)
    post = mean_of(e["team"], e["side"], post_t, 3)
    older = mean_of(e["team"], e["side"], e["pre_t"][:-8], 4)
    if pre is None or post is None:
        continue
    don = []
    for t in teams:
        if t == e["team"]:
            continue
        a, b = mean_of(t, e["side"], pre_t, 4), mean_of(t, e["side"], post_t, 3)
        if a is not None and b is not None:
            don.append((a, a - b))
    a, fall = np.array(don).T
    slope, icept = np.polyfit(a, fall, 1)
    rows.append({"group": e["group"], "season": e["season"], "rating": float(rating[0]), "pre": pre,
                 "older": older, "loss": pre - post, "excess": pre - post - (icept + slope * pre),
                 "donor_slope": slope, "donors": len(don)})
x = pl.DataFrame(rows)
print(f"events {x.height}; donor teams per event {x['donors'].mean():.1f}; donors' fall-back per unit of starting rate {x['donor_slope'].mean():.2f}")


def resid(y, z):
    X = np.column_stack([np.ones(len(z)), z])
    return y - X @ np.linalg.lstsq(X, y, rcond=None)[0]


def stats(f):
    r, pre, loss, ex = (f[k].to_numpy() for k in ("rating", "pre", "loss", "excess"))
    out = {"raw": np.corrcoef(loss, r)[0, 1],
           "partial": np.corrcoef(resid(loss, pre), resid(r, pre))[0, 1],
           "beyond donors' fall-back": np.corrcoef(ex, r)[0, 1],
           "rating with starting rate": np.corrcoef(r, pre)[0, 1]}
    old = f.filter(c("older").is_not_null())
    if old.height >= 20:
        out["partial on games 9-16 before"] = np.corrcoef(
            resid(old["loss"].to_numpy(), old["older"].to_numpy()),
            resid(old["rating"].to_numpy(), old["older"].to_numpy()))[0, 1]
    return out


rng = np.random.default_rng(0)
season_rows = []
for g in ("QB", "RB", "WR", "TE", "DL", "LB", "DB"):
    f = x.filter(c("group") == g)
    point = stats(f)
    boots = [stats(f[rng.integers(0, f.height, f.height)]) for _ in range(1000)]
    print(f"\n{g}: {f.height} events")
    for k, v in point.items():
        lo, hi = np.nanpercentile([b.get(k, np.nan) for b in boots], [5, 95])
        print(f"  {k}: r {v:+.2f} (90% {lo:+.2f} to {hi:+.2f})")
for g in ("QB", "RB"):
    for label, seasons in (("2017-2020", range(2017, 2021)), ("2021-2024", range(2021, 2025))):
        f = x.filter((c("group") == g) & c("season").is_in(list(seasons)))
        s = stats(f)
        print(f"{g} {label} ({f.height}): raw {s['raw']:+.2f}, partial {s['partial']:+.2f}, beyond donors {s['beyond donors' + chr(39) + ' fall-back']:+.2f}")
    for season in sorted(x["season"].unique().to_list()):
        f = x.filter((c("group") == g) & (c("season") == season))
        if f.height >= 5:
            s = stats(f)
            season_rows.append({"group": g, "season": season, "events": f.height, "raw_r": s["raw"],
                                "partial_r": s["partial"], "beyond_donors_r": s["beyond donors' fall-back"]})
pl.DataFrame(season_rows).write_csv(HERE / "n3b_i488_seasons.csv")
