"""I1081: teams pay for what repeats. last season's value = A (what earlier seasons predict) + U (the surprise). A earns more per unit than U?"""
import numpy as np, pandas as pd, common as C, fitlib as F, dealprep as D
from sklearn.linear_model import LinearRegression
v, pcols, rcols, rc, base, strong = D.load()
ps = pd.read_pickle(C.OUT + "/player_season.pkl")
# pairs (z_{s-1}, plays_{s-1} -> z_s) by group, fit through season Y-2 for a deal in year Y
a = ps.rename(columns={"z": "z_prev", "plays": "plays_prev"})[["gsis_id", "season", "z_prev", "plays_prev"]]; a["season"] += 1
pr = ps.merge(a, on=["gsis_id", "season"])
pr = pr.dropna(subset=["z", "z_prev"]); pr["lp"] = np.log1p(pr.plays_prev)
G = pd.get_dummies(pr.group, dtype=float); pr = pd.concat([pr, G], axis=1)
def fitA(upto):
    tr = pr[pr.season <= upto]; X = tr[["z_prev", "lp"] + list(G.columns)]; return LinearRegression().fit(X, tr.z), list(X.columns)
v["A"] = np.nan; v["beta"] = np.nan
for Y in sorted(v.Y.unique()):
    if Y < 2020: continue
    m, cols = fitA(Y - 2)   # outcomes through the season before last season: nothing from last season or later
    x = v[v.Y == Y].copy()
    X = pd.DataFrame({"z_prev": x.z_2.fillna(0), "lp": np.log1p(x.plays_2.fillna(0))}); 
    for g in G.columns: X[g] = (x.group_1 == g).astype(float)
    A = m.predict(X[cols]); has = x.z_2.notna()
    # players with no season before last season: A = the group's average (zero in z), U = all of z_1
    A = np.where(has, A, m.predict(X[cols].assign(z_prev=0.0, lp=0.0)))
    v.loc[x.index, "A"] = A; v.loc[x.index, "beta"] = m.coef_[0]
v = v[v.Y >= 2020].copy(); v["U"] = v.z_1 - v.A
print("rows", len(v), "| mean beta (z_{s-1} -> z_s) %.2f | sd of A %.2f, sd of U %.2f, corr(A,U) %.2f" % (v.beta.mean(), v.A.std(), v.U.std(), v[["A", "U"]].corr().iloc[0, 1]))
v["rel"] = v[D.T] / v.groupby(["pos", "Y"])[D.T].transform("mean")    # pay relative to the position-year's mean deal
ctl = pcols + ["age", "age2", "lplays_1"]
def coefs(x, target):
    m = LinearRegression().fit(x[ctl + ["A", "U"]], x[target]); i = len(ctl); return m.coef_[i], m.coef_[i + 1]
def boot(x, target, B=500, seed=0):
    X = x[ctl + ["A", "U"]].values; i = len(ctl) + 1
    o = D.wls_boot(X, x[target].values, x.gsis_id.values, lambda b: (b[i] - b[i + 1], b[i] / b[i + 1] if abs(b[i + 1]) > 1e-6 else np.nan), B, seed)
    return np.quantile(o[:, 0], [.05, .95]), np.nanquantile(o[:, 1], [.05, .95])
def report(lab, x, target):
    a, u = coefs(x, target); (dlo, dhi), (rlo, rhi) = boot(x, target, B=400)
    print(f"  {lab}: per unit (one sd of value) A {a:+.3f}, U {u:+.3f}; difference {a-u:+.3f} (90% {dlo:+.3f} to {dhi:+.3f}); ratio {a/u:.2f} (90% {rlo:.2f} to {rhi:.2f})")
print("\n--- relative pay (deal / position-year mean deal) ---")
report("all", v, "rel"); report("without QB", v[v.pos != "QB"], "rel")
for Y in [2020, 2021, 2022, 2023, 2024]:
    a, u = coefs(v[v.Y == Y], "rel"); print(f"    {Y}: A {a:+.3f}, U {u:+.3f}, difference {a-u:+.3f}")
print("--- cap points, without QB ---"); report("cap points", v[v.pos != "QB"], D.T)
print("--- with last season's plays removed from the controls (volume is the repeating part) skipped; split by group:")
for g in ["WR", "RB", "TE", "OL", "DL", "LB", "DB"]:
    x = v[v.group_1 == g]
    if len(x) > 150:
        a, u = coefs(x, "rel"); print(f"    {g}: A {a:+.3f}, U {u:+.3f}, difference {a-u:+.3f} (n {len(x)})")
# does the A/U split help the forecast of the pay beside z_1 itself? (walk-forward, trees and ridge)
for kind in ["ridge", "gbm"]:
    pa = F.walk(v, base, D.T, "Y", [2021, 2022, 2023, 2024], kind); pb = F.walk(v, base + ["A"], D.T, "Y", [2021, 2022, 2023, 2024], kind)
    print(f"  forecast of the deal, [{kind}] adding A (z_1 already in): {D.fg(D.cgain(v, pa, pb))}")
# planted checks: pay generated from z_1 only (no preference for what repeats) and pay that pays 1.5x for the repeating part
print("\n--- planted check ---")
sd = v.rel.std()
for lab, (ca, cu) in {"pay depends on last value only (A and U equal)": (0.3, 0.3), "planted: A earns 1.5x U": (0.45, 0.30), "planted: A earns 3x U": (0.9, 0.3)}.items():
    rr = []
    for s in range(20):
        r = np.random.default_rng(s); x = v.copy()
        x["rel_p"] = ca * x.A + cu * x.U + 0.5 * r.standard_normal(len(x))
        a, u = coefs(x, "rel_p"); rr.append((a - u, a / u))
    rr = np.array(rr); print(f"  {lab}: difference mean {rr[:,0].mean():+.3f} (planted {ca-cu:+.2f}); ratio mean {np.nanmean(rr[:,1]):.2f} (planted {ca/cu:.2f})")
