"""H288's nearest version that survives the planted check: money and value PER VETERAN (headcount removed)."""
import numpy as np, pandas as pd, common as C
from scipy.stats import spearmanr
exec(open("s03_h288.py").read().split("# ---------- step 2")[0])   # reuse the player-season table and helpers
vet = ps[ps.has_deal].copy()
print("veteran player-seasons", len(vet), vet.groupby("position").size().to_dict())
def per_vet(df, pos_list):
    g = df.groupby("position").agg(m=("apy", "mean"), v=("val_pos", "mean")).reindex(pos_list)
    return g
def prho(df, pos_list):
    g = per_vet(df, pos_list); return rho(g.m.values, g.v.values)
def boot(df, pos_list, B=1000, seed=3):
    r = np.random.default_rng(seed); ids = df.gsis_id.unique(); grp = {k: x for k, x in df.groupby("gsis_id")}
    out = []
    pidx = {p: i for i, p in enumerate(pos_list)}
    base = df[df.position.isin(pos_list)].groupby("gsis_id").agg(position=("position", "first"), m=("apy", "sum"), v=("val_pos", "sum"), n=("apy", "size")).reset_index()
    pi = base.position.map(pidx).values; k = len(pos_list)
    for _ in range(B):
        i = r.integers(0, len(base), len(base))
        n = np.bincount(pi[i], weights=base.n.values[i], minlength=k); m = np.bincount(pi[i], weights=base.m.values[i], minlength=k)
        v = np.bincount(pi[i], weights=base.v.values[i], minlength=k)
        out.append(rho(m / n, v / n))
    return np.array(out)
print("\n=== per-veteran rank r (money per veteran-season vs value per veteran-season) ===")
for name, pl_ in [("without QB", POSNQ), ("with QB", POS)]:
    pt = prho(vet, pl_); b = boot(vet, pl_); lo, hi = ci(b)
    per = {s: prho(g, pl_) for s, g in vet.groupby("season")}
    print(f"{name}: pooled {pt:+.2f} (90% {lo:+.2f} to {hi:+.2f}); per season " + ", ".join(f"{s}:{v:+.2f}" for s, v in per.items()))
# planted + null for this version
print("planted check for the per-veteran version:")
for mix in [1.0, 0.7, 0.4, 0.0]:
    fs = []; ks = []
    for sd in range(30):
        r = np.random.default_rng(sd); g = per_vet(vet, POSNQ)
        rand = pd.Series(r.permutation(g.m.values), index=g.index)
        target = mix * g.m + (1 - mix) * rand; ks.append(rho(g.m.values, target.values))
        d2 = vet[vet.position.isin(POSNQ)].copy()
        noise = np.exp(0.8 * r.standard_normal(len(d2)))
        d2["val_pos"] = target.reindex(d2.position).values * noise / np.exp(0.32)
        fs.append(prho(d2, POSNQ))
    print(f"  planted mix {mix}: known {np.mean(ks):.2f}; found {np.mean(fs):.2f} (sd {np.std(fs):.2f})")
fs = []
for sd in range(300):
    d2 = vet.copy(); d2["val_pos"] = d2.groupby("season").val_pos.transform(lambda s: rng.permutation(s.values)); fs.append(prho(d2, POSNQ))
print(f"  nothing planted (values shuffled across veterans in a season): mean {np.mean(fs):+.2f}, 95th pct {np.quantile(fs,0.95):+.2f}")
print("\nper-veteran table ($M a season a veteran; WAR a veteran-season):")
g = per_vet(vet, POS); g["n"] = vet.groupby("position").size(); g["money_rank"] = g.m.rank(ascending=False); g["value_rank"] = g.v.rank(ascending=False)
print(g.round(2).sort_values("m", ascending=False).to_string())
# roles, per veteran
print("\n=== roles inside a position, per veteran-season ===")
r = C.load_roles()[["gsis_id", "season", "group", "role"]]
ro = vet.merge(r, on=["gsis_id", "season"])
ro = ro[ro.group.isin(["RB", "WR", "TE", "DL", "OLB", "ILB", "CB", "S"])]
def role_prho(df, perm=False, rr=None):
    out = {}
    for g_, x in df.groupby("group"):
        if perm: x = x.copy(); x["role"] = x.groupby("season").role.transform(lambda s: rr.permutation(s.values))
        t = x.groupby("role").agg(m=("apy", "mean"), v=("val_pos", "mean"), n=("apy", "size")); t = t[t.n >= 20]
        if len(t) >= 3: out[g_] = rho(t.m.values, t.v.values)
    return out
ob = role_prho(ro); om = np.mean(list(ob.values()))
nl = np.array([np.mean(list(role_prho(ro, True, np.random.default_rng(i)).values())) for i in range(200)])
print("per group:", {k: round(float(v), 2) for k, v in ob.items()}, f"| mean {om:+.2f}; shuffled labels mean {np.nanmean(nl):+.2f}, 95th pct {np.nanquantile(nl,0.95):+.2f}")
ro2 = ro.copy(); ro2["val_pos"] = ro2.apy * np.exp(0.8 * rng.standard_normal(len(ro2)))
pl = np.mean(list(role_prho(ro2).values())); nl2 = [np.mean(list(role_prho(ro2, True, np.random.default_rng(500 + i)).values())) for i in range(50)]
print(f"planted (value = money x noise): mean {pl:+.2f}; same data with shuffled labels mean {np.mean(nl2):+.2f}, 95th pct {np.quantile(nl2,0.95):+.2f}")
t = ro.groupby(["group", "role"]).agg(n=("apy", "size"), money=("apy", "mean"), value=("val_pos", "mean")).reset_index(); print(t[t.n >= 20].round(3).to_string(index=False))
