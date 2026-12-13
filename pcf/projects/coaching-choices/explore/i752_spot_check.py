"""Spot-check of I752 (the coaching-choices causal gate), the CEO's pick 2026-12-13."""
import time
import numpy as np
import polars as pl
from pcf.core.seal import seal
from pcf.experts.coaching_choices import data as D, gate as G, situation as S

seal()
c = pl.col
t0 = time.time()
st = D.staff(); p = D.swing(D.plays()); pr, f4 = D.calls(p, st)
pr, f4 = S.walk(pr), S.walk(f4)
print(f"loaded {time.time()-t0:.0f}s", flush=True)
f = G.frame(pr, f4)
rng = np.random.default_rng(752)
M = G.MEASURES

def z(x): return (x - x.mean()) / x.std()
def beta(now, own, new):
    X = np.column_stack([np.ones(len(now)), z(own), z(new)])
    b = np.linalg.lstsq(X, z(now), rcond=None)[0]
    return b[1], b[2]
def boot(fn, *arrs, draws=2000):
    n = len(arrs[0]); out = []
    for _ in range(draws):
        i = rng.integers(0, n, n); out.append(fn(*[a[i] for a in arrs]))
    out = np.array(out)
    return np.percentile(out, [5, 95], axis=0)

def block(e, label):
    print(f"\n-- {label} (n {e.height}) --")
    for m in M:
        now, own, new = (e[x].to_numpy() for x in (m, f"{m}_own", f"new_{m}"))
        gap = G._gap(now, own, new)
        bo, bn = beta(now, own, new)
        lo, hi = boot(lambda a, b, d: beta(a, b, d)[1], now, own, new)
        ch = np.corrcoef(now - own, new - own)[0, 1]
        clo, chi = boot(lambda a, b, d: np.corrcoef(a - b, d - b)[0, 1], now, own, new)
        print(f"  {m:15} A gap {gap:+.2f} | B weight on newcomer {bn:+.2f} ({lo:+.2f} to {hi:+.2f}), on own {bo:+.2f} | C change toward newcomer r {ch:+.2f} ({clo:+.2f} to {chi:+.2f})")

ev = G.changed(f)
block(ev, "all changes")
block(G.changed(f, "hc"), "head coaches")
block(G.changed(f, "oc"), "coordinators")

# D: where the head-coach newcomer's earlier card came from (as head coach vs as coordinator)
hcp = S.profile(pr, "hc").filter(c("n") >= G.MIN_CALLS["pr"]).select("unit", "season")
hce = G.changed(f, "hc")
was_hc = (hce.select("team", "season", "newcomer").join(hcp, left_on="newcomer", right_on="unit", suffix="_p")
          .filter(c("season_p") < c("season")).select("team", "season").unique())
block(hce.join(was_hc, on=["team", "season"], how="semi"), "head coaches who were head coaches before")
block(hce.join(was_hc, on=["team", "season"], how="anti"), "head coaches whose card is from coordinator jobs")

# E: unchanged teams, how well last season forecasts (the bar the newcomer faced)
u = f.filter(c("kind").is_null()).drop_nulls(["readability", "readability_own", "aggressiveness", "aggressiveness_own"])
for m in M:
    print(f"  E unchanged teams {m}: own-season r {np.corrcoef(u[m].to_numpy(), u[f'{m}_own'].to_numpy())[0,1]:+.2f} (n {u.height})")
# F: era split
for lo_, hi_ in ((2006, 2014), (2015, 2024)):
    block(ev.filter(c("season").is_between(lo_, hi_)), f"all changes {lo_}-{hi_}")
#print(f"done {time.time()-t0:.0f}s")

# G: shuffled-newcomer null for B and C (newcomer cards permuted within season, 500 copies)
def null(e, label, copies=500):
    season = e["season"].to_numpy()
    for m in M:
        now, own, new = (e[x].to_numpy() for x in (m, f"{m}_own", f"new_{m}"))
        bs, cs = [], []
        for _ in range(copies):
            nn = new.copy()
            for s in np.unique(season):
                i = np.flatnonzero(season == s); nn[i] = nn[rng.permutation(i)]
            bs.append(beta(now, own, nn)[1]); cs.append(np.corrcoef(now - own, nn - own)[0, 1])
        print(f"  G {label} {m:15}: null B 95th {np.percentile(bs,95):+.2f}; null C mean {np.mean(cs):+.2f}, 95th {np.percentile(cs,95):+.2f}")
null(ev, "all")
null(G.changed(f, "hc"), "hc")
null(hce.join(was_hc, on=["team", "season"], how="semi"), "hc-was-hc")
