"""I1082: the winner's curse. A mover plays worse next season than a re-signed player of the same pay, age and last-season value."""
import numpy as np, pandas as pd, common as C, dealprep as D
from sklearn.linear_model import LinearRegression
v, pcols, rcols, rc, base, strong = D.load()
v = v[(v.Y <= 2023) & v.mover.notna()].copy()
v["y"] = v.z_n.fillna(v.z0_n if "z0_n" in v else 0.0)
# missing = no snaps in the signing season: replacement level (the group's z of zero points)
ps = pd.read_pickle(C.OUT + "/player_season.pkl"); z0 = ps.groupby(["group", "season"]).z0.first()
v["y"] = v.z_n; miss = v.y.isna(); v.loc[miss, "y"] = [z0.get((g, Y), 0.0) for g, Y in zip(v.group_1[miss], v.Y[miss])]
v["lpay"] = np.log(v[D.T].clip(lower=0.05)); v["played"] = (~miss).astype(int)
print("deals", len(v), "| movers", int(v.mover.sum()), "| re-signed", int((1 - v.mover).sum()), "| missing next-season rows (replacement)", int(miss.sum()))
ctl = pcols + ["age", "age2", "z_1", "lplays_1", "lpay", D.T]
def coef(x, target="y", extra=()):
    m = LinearRegression().fit(x[ctl + list(extra) + ["mover"]], x[target]); return m.coef_[-1]
def boot(x, target="y", B=500, seed=0, extra=()):
    X = x[ctl + list(extra) + ["mover"]].values
    return np.quantile(D.wls_boot(X, x[target].values, x.gsis_id.values, lambda b: b[-1], B, seed), [.05, .95])
def rep(lab, x, target="y"):
    c = coef(x, target); lo, hi = boot(x, target, B=400); print(f"  {lab}: mover effect {c:+.3f} sd of value (90% {lo:+.3f} to {hi:+.3f}), n {len(x)}")
rep("all deals", v); rep("without QB", v[v.pos != "QB"])
rep("only players who played in the signing season", v[v.played == 1])
rep("deals of 1% of the cap or more", v[v[D.T] >= 1.0])
rep("deals of 3% of the cap or more", v[v[D.T] >= 3.0])
print("by signing year:", {int(Y): round(coef(x), 3) for Y, x in v.groupby("Y")})
print("raw gap, no controls: movers %.3f vs re-signed %.3f sd of value" % (v[v.mover == 1].y.mean(), v[v.mover == 0].y.mean()))
# matched: within position and pay decile
v["dec"] = v.groupby("pos")[D.T].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)); v["cell"] = v.pos + "_" + v.dec.astype(str)
cm = v.groupby(["cell", "mover"]).y.mean().unstack(); n = v.groupby("cell").size(); dd = (cm[1] - cm[0]).dropna()
print("matched on position and pay quintile: weighted mover gap %+.3f" % np.average(dd, weights=n.reindex(dd.index)))
# placebo and planted
print("\n--- shuffled and planted checks ---")
r = np.random.default_rng(1)
nl = []
for s in range(200):
    x = v.copy(); x["mover"] = x.groupby(["pos", "Y"]).mover.transform(lambda a: r.permutation(a.values)); nl.append(coef(x))
print(f"  mover label shuffled within position-year, nothing planted: mean {np.mean(nl):+.3f}, 5th to 95th pct {np.quantile(nl,.05):+.3f} to {np.quantile(nl,.95):+.3f}")
for delta in [-0.10, -0.25]:
    x = v.copy(); x["y_p"] = x.y + delta * x.mover; cs = [coef(x, "y_p")]
    print(f"  planted {delta:+.2f} on top of the real effect: found {cs[0]:+.3f} (real {coef(v):+.3f}, so expected {coef(v)+delta:+.3f})")
