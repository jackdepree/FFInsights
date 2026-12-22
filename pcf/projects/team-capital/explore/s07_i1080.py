"""I1080: the role sets the price. Role (named role + six usage coordinates) added beside position, age, production [and beside the stronger base]."""
import sys, numpy as np, pandas as pd, common as C, fitlib as F, dealprep as D
v, pcols, rcols, rc, base, strong = D.load()
rolef = rcols + rc + ["role_missing"]
print("deals", len(v), "| role known for", f"{1 - v.role_missing.mean():.1%}", "| test years", D.TEST)
v[rc] = v[rc]  # NaN stays; imputed inside the fit
res = {}
for bname, bcols in [("obvious input (position, age, last value, plays)", base), ("stronger (+ draft slot, prior pay)", strong)]:
    for kind in ["ridge", "gbm"]:
        pa = F.walk(v, bcols, D.T, "Y", D.TEST, kind); pb = F.walk(v, bcols + rolef, D.T, "Y", D.TEST, kind)
        g = D.cgain(v, pa, pb); print(f"\n[{bname}] [{kind}] role added: {D.fg(g)}"); res[(bname, kind)] = (pa, pb, g)
        # without quarterbacks and linemen (no role columns for them)
        m = ~v.pos.isin(["QB", "LT", "LG", "C", "RG", "RT"])
        print(f"   only players that have roles (WR, TE, RB, defense): {D.fg(D.cgain(v, pa, pb, mask=m))}")
# shuffled roles: 19 copies, ridge on the obvious input, and 5 with trees
print("\n--- shuffled-role copies (roles permuted among players of the same position and signing year) ---")
real_r = res[("obvious input (position, age, last value, plays)", "ridge")][2][0]
sh = []
for sd in range(19):
    x = D.shuffle_within(v, rolef, sd)
    pa = F.walk(x, base, D.T, "Y", D.TEST, "ridge"); pb = F.walk(x, base + rolef, D.T, "Y", D.TEST, "ridge")
    sh.append(D.cgain(x, pa, pb, B=20)[0])
print(f"ridge, obvious input: real {real_r:+.2f}% ; 19 shuffled copies mean {np.mean(sh):+.2f}, max {max(sh):+.2f}, real beats {sum(real_r > s for s in sh)} of 19")
real_g = res[("obvious input (position, age, last value, plays)", "gbm")][2][0]; sh = []
for sd in range(6):
    x = D.shuffle_within(v, rolef, 100 + sd)
    pa = F.walk(x, base, D.T, "Y", D.TEST, "gbm"); pb = F.walk(x, base + rolef, D.T, "Y", D.TEST, "gbm")
    sh.append(D.cgain(x, pa, pb, B=20)[0])
print(f"trees, obvious input: real {real_g:+.2f}% ; 6 shuffled copies mean {np.mean(sh):+.2f}, max {max(sh):+.2f}, real beats {sum(real_g > s for s in sh)} of 6")
# planted check
print("\n--- planted check (W37): +1.0 cap point added to every 'pass rusher' deal; nothing added ---")
for delta in [0.0, 1.0]:
    x = v.copy(); x[D.T] = x[D.T] + delta * (x.role == "pass rusher").astype(float)
    pa = F.walk(x, base, D.T, "Y", D.TEST, "ridge"); pb = F.walk(x, base + rolef, D.T, "Y", D.TEST, "ridge")
    te = x.Y.isin(D.TEST) & (x.role == "pass rusher")
    print(f"  planted +{delta}: gain {D.fg(D.cgain(x, pa, pb, B=200))}; mean prediction lift for pass rushers {np.nanmean((pb - pa)[te]):+.2f} cap points (planted {delta})")
    xs = D.shuffle_within(x, rolef, 7)
    pa = F.walk(xs, base, D.T, "Y", D.TEST, "ridge"); pb = F.walk(xs, base + rolef, D.T, "Y", D.TEST, "ridge")
    print(f"     same data, roles shuffled: gain {D.cgain(xs, pa, pb, B=20)[0]:+.2f}%")
# what the roles buy: biggest role effects within a position (ridge refit on all years, standardised coefficients are not used; mean residual by role)
pa = res[("obvious input (position, age, last value, plays)", "ridge")][0]
x = v[pa.notna()].copy(); x["resid"] = x[D.T] - pa[pa.notna()]
t = x.groupby(["pos", "role"]).agg(n=("resid", "size"), mean_resid=("resid", "mean"), mean_pay=(D.T, "mean")).reset_index()
print("\nmean miss of the obvious-input forecast by role (cap points; positive = role paid more than position, age, value say):")
print(t[t.n >= 25].sort_values("mean_resid").round(2).to_string(index=False))
