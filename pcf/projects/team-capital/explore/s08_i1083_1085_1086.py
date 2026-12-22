"""I1083 (all the capital), I1085 (a front office has a type), I1086 (money arrives late): position-level and team-level tests."""
import numpy as np, pandas as pd, common as C
from scipy.stats import spearmanr
from sklearn.isotonic import IsotonicRegression
rng = np.random.default_rng(1083)
POS = C.POS14; POSNQ = [p for p in POS if p != "QB"]
d = pd.read_pickle(C.OUT + "/deals.pkl"); pm = C.pos_map(d)
mp = pd.read_pickle(C.OUT + "/money_signed.pkl"); ps = pd.read_pickle(C.OUT + "/player_season.pkl")
ps = ps[ps.season.between(2017, 2024)].copy(); ps["position"] = ps.gsis_id.map(pm); ps = ps[ps.position.isin(POS)]
ps["val"] = ps.fwd.clip(lower=0) / 35.9
ps = ps.merge(mp[["gsis_id", "season", "apy", "cap_pct"]], on=["gsis_id", "season"], how="left"); ps["apy"] = ps.apy.fillna(0.0); ps["cap_pct"] = ps.cap_pct.fillna(0.0)
def sh(df, col, pl_): s = df.groupby("position")[col].sum().reindex(pl_).fillna(0.0); return s / s.sum()
def rho(a, b): return spearmanr(a, b).statistic

# ================= I1083 =================
print("=== I1083: all the capital, not only the cash ===")
dp = pd.read_parquet(C.D + "/raw/nflverse/draft_picks/draft_picks.parquet")[["season", "round", "pick", "gsis_id", "position"]]
dp["position"] = dp.gsis_id.map(pm)
print("draft picks", len(dp), "| matched to a contract position", f"{dp.position.notna().mean():.1%}")
# price of a slot: rookie deal's share of the cap, monotone in the pick (fit on drafts through 2023)
rk = d[d.rookie & d.draft_overall.notna() & (d.year_signed == d.draft_year) & (d.year_signed <= 2023)]
iso = IsotonicRegression(increasing=False, out_of_bounds="clip").fit(rk.draft_overall, rk.cap_pct)
dp["price"] = iso.predict(dp.pick.clip(upper=262))
print("slot price (cap points of a rookie deal): pick 1 %.2f, 10 %.2f, 32 %.2f, 64 %.2f, 100 %.2f, 200 %.2f" % tuple(iso.predict([1, 10, 32, 64, 100, 200])))
pk = {}
for s in range(2017, 2025):
    a = dp[dp.season.between(s - 3, s) & dp.position.isin(POS)]       # the four classes on a rookie deal: picks already spent by season s
    pk[s] = a.groupby("position").price.sum().reindex(POS).fillna(0.0)
pk = pd.DataFrame(pk)                               # position x season, cap points of slot prices
vet = ps.groupby(["season", "position"]).cap_pct.sum().unstack().reindex(columns=POS).fillna(0.0).T     # position x season
val = ps.groupby(["season", "position"]).val.sum().unstack().reindex(columns=POS).fillna(0.0).T
def season_rho(M, pl_):
    return {s: rho((M[s] / M[s].loc[pl_].sum()).loc[pl_].values, (val[s] / val[s].loc[pl_].sum()).loc[pl_].values) for s in range(2017, 2025)}
def one(alpha_pick, pl_, pkmat=pk):
    comb = vet + alpha_pick * pkmat
    return season_rho(comb, pl_)
def boot_diff(a, b, B=4000, seed=0):
    dd = np.array([b[s] - a[s] for s in sorted(a)]); r = np.random.default_rng(seed)
    bs = np.array([dd[r.integers(0, len(dd), len(dd))].mean() for _ in range(B)]); return dd.mean(), np.quantile(bs, .05), np.quantile(bs, .95), dd
for name, pl_ in [("without QB (the rule)", POSNQ), ("with QB", POS)]:
    cash = one(0.0, pl_); allc = one(1.0, pl_); picks = season_rho(pk, pl_)
    m, lo, hi, dd = boot_diff(cash, allc)
    print(f"{name}: rank r with value, mean of 8 seasons: cash only {np.mean(list(cash.values())):+.2f}; cash + picks {np.mean(list(allc.values())):+.2f}; picks alone {np.mean(list(picks.values())):+.2f}")
    print(f"   difference (cash + picks) - cash: {m:+.3f} (90% {lo:+.3f} to {hi:+.3f}); by season " + ", ".join(f"{s}:{x:+.2f}" for s, x in zip(sorted(cash), dd)))
# the per-veteran version removes headcount: capital per rostered player (veterans + picks held)
print("  headcount check: a planted 'value' that is just the number of players at each position, ranked against cash vs cash+picks:")
cnt = ps.groupby(["season", "position"]).size().unstack().reindex(columns=POS).fillna(0).T
v_save = val.copy(); val = cnt.astype(float)
for name, pl_ in [("without QB", POSNQ)]:
    cash = one(0.0, pl_); allc = one(1.0, pl_); print(f"   {name}: cash {np.mean(list(cash.values())):+.2f}, cash+picks {np.mean(list(allc.values())):+.2f}")
val = v_save
# planted: value built from cash+picks (the claim true) and from cash only (claim false)
for lab, src in [("value built from cash + picks (+noise)", vet + pk), ("value built from cash only (+noise)", vet)]:
    ds = []
    for t in range(200):
        r = np.random.default_rng(t); val = src * np.exp(0.5 * r.standard_normal(src.shape))
        ds.append(boot_diff(one(0.0, POSNQ), one(1.0, POSNQ), B=10)[0])
    print(f"  planted: {lab}: mean difference {np.mean(ds):+.3f} (sd {np.std(ds):.3f})")
val = v_save
nul = []
for t in range(300):                                   # picks' positions shuffled: same total, no link to anything
    pks = pk.copy(); pks.iloc[:, :] = pk.values[rng.permutation(len(pk))]; nul.append(boot_diff(one(0.0, POSNQ), one(1.0, POSNQ, pks), B=10)[0])
print(f"  pick capital permuted across positions (nothing real in it): difference mean {np.mean(nul):+.3f}, 5th to 95th pct {np.quantile(nul,.05):+.3f} to {np.quantile(nul,.95):+.3f}")
tab = pd.DataFrame({"cash_share": (vet.sum(axis=1) / vet.sum().sum()), "pick_share": pk.sum(axis=1) / pk.sum().sum(), "value_share": val.sum(axis=1) / val.sum().sum()}) * 100
print(tab.round(1).sort_values("cash_share", ascending=False).to_string())

# ================= I1085 =================
print("\n=== I1085: a front office has a type (new veteran deals only) ===")
v = C.vet_deals(d, 2024); v = v[v.team_ab.notna() & ~v.team.str.contains("/") & v.position.isin(POS)]
v = v[v.year_signed.between(2015, 2024) & (v.cap_pct > 0)]
new = v.groupby(["team_ab", "year_signed", "grp"]).apy.sum().unstack().fillna(0.0)
GR = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]; new = new.reindex(columns=GR).fillna(0.0)
tot = new.sum(axis=1); sharet = new.div(tot, axis=0)
lg = new.groupby(level=1).sum(); lg = lg.div(lg.sum(axis=1), axis=0)
dev = sharet - lg.reindex(sharet.index.get_level_values(1)).values            # team share less the league's, per year
dev = dev.reset_index().melt(id_vars=["team_ab", "year_signed"], var_name="grp", value_name="dev")
print("team-years", dev.groupby("year_signed").team_ab.nunique().to_dict())
def lagcorr(dv, L, key=None):
    a = dv.copy(); b = dv.copy(); b["year_signed"] -= L
    m = a.merge(b, on=["team_ab", "year_signed", "grp"], suffixes=("", "_n")); return np.corrcoef(m.dev, m.dev_n)[0, 1], len(m)
def shuffled(dv, seed):
    r = np.random.default_rng(seed); x = dv.copy()
    x["team_ab"] = x.groupby(["year_signed", "grp"]).team_ab.transform(lambda s: r.permutation(s.values)); return x
# the planted type: each team gets a persistent share offset in a group, size sigma (share points)
def plant(dv, sig, seed):
    r = np.random.default_rng(seed); x = dv.copy(); teams = x.team_ab.unique()
    pref = pd.DataFrame(r.normal(0, sig, (len(teams), len(GR))), index=teams, columns=GR)
    x["dev"] = x.dev + [pref.loc[t, g] for t, g in zip(x.team_ab, x.grp)]; return x, pref
print("sd of a team's deviation (share points): %.3f" % dev.dev.std())
obs = {L: lagcorr(dev, L) for L in [1, 2]}
sh_ = {L: [lagcorr(shuffled(dev, s), L)[0] for s in range(200)] for L in [1, 2]}
for L in [1, 2]:
    r0 = obs[L][0]; print(f"  lag {L}: r {r0:+.3f} (n {obs[L][1]}); shuffled teams mean {np.mean(sh_[L]):+.3f}, 95th pct {np.quantile(sh_[L],.95):+.3f}, 5th {np.quantile(sh_[L],.05):+.3f}")
# interval: resample teams
def team_boot(dv, L, B=400, seed=0):
    r = np.random.default_rng(seed); teams = dv.team_ab.unique(); g = {t: x for t, x in dv.groupby("team_ab")}; o = []
    for _ in range(B):
        s = r.choice(teams, len(teams)); d2 = pd.concat([g[t].assign(team_ab=f"{t}_{i}") for i, t in enumerate(s)]); o.append(lagcorr(d2, L)[0])
    return np.quantile(o, [.05, .95])
lo, hi = team_boot(dev, 1); print(f"  lag 1 interval (teams resampled): {lo:+.3f} to {hi:+.3f}")
yr = {y: lagcorr(dev[dev.year_signed.isin([y, y + 1])], 1)[0] for y in range(2015, 2024)}; print("  lag-1 r by pair of years:", {k: round(v_, 2) for k, v_ in yr.items()})
# needs control: the team's existing stock of money in the group (deals signed before this year, in force) less the league's
stock = []
for Y in range(2015, 2025):
    a = v[(v.year_signed < Y) & (v.end_year >= Y)].groupby(["team_ab", "grp"]).apy.sum().unstack().reindex(columns=GR).fillna(0.0)
    s_ = a.div(a.sum(axis=1), axis=0); s_ = s_ - s_.mean(); s_["year_signed"] = Y; stock.append(s_.reset_index())
stock = pd.concat(stock).melt(id_vars=["team_ab", "year_signed"], var_name="grp", value_name="stock")
dv2 = dev.merge(stock, on=["team_ab", "year_signed", "grp"], how="left").dropna()
b = np.polyfit(dv2.stock, dv2.dev, 1); dv2["dev_res"] = dv2.dev - np.polyval(b, dv2.stock); print("  after taking out the team's existing stock in the group (slope %.2f):" % b[0])
d3 = dv2.rename(columns={"dev": "dev_raw"}).assign(dev=dv2.dev_res)[["team_ab", "year_signed", "grp", "dev"]]
r_res = lagcorr(d3, 1)[0]; sh_r = [lagcorr(shuffled(d3, s), 1)[0] for s in range(200)]
print(f"  lag 1 r {r_res:+.3f}; shuffled teams 95th pct {np.quantile(sh_r,.95):+.3f}")
print("planted check (a team type of sd sigma added to every year):")
for sg in [0.0, 0.03, 0.06]:
    f = []
    for s in range(20): x, _ = plant(dev, sg, s); f.append(lagcorr(x, 1)[0])
    var_dev = dev.dev.var(); exp = (obs[1][0] * var_dev + sg ** 2) / (var_dev + sg ** 2)
    print(f"  sigma {sg}: found r {np.mean(f):+.3f} (sd {np.std(f):.3f}); about {exp:+.3f} expected from the real r plus the planted part")
x, _ = plant(dev, 0.06, 0); fs = [lagcorr(shuffled(x, s), 1)[0] for s in range(100)]; print(f"  planted 0.06 but teams shuffled: mean {np.mean(fs):+.3f}")
print("by group (lag 1 r of team deviation):")
for g_ in GR:
    z = dev[dev.grp == g_]; print(f"   {g_}: {lagcorr(z, 1)[0]:+.3f}", end=";")
print("\n  exclude the last year and one-year pairs 2020-21 (cap shock): ", f"{lagcorr(dev[~dev.year_signed.isin([2020, 2021])], 1)[0]:+.3f}")

# ================= I1086 =================
print("\n=== I1086: money arrives late (2017-2024 only: value comes from WAR) ===")
newp = v.groupby(["year_signed", "position"]).apy.sum().unstack().reindex(columns=POS).fillna(0.0).T
newp = newp / newp.sum()
valp = val / val.sum()
yrs = list(range(2017, 2025))
def pairs(L, direction):
    out = []
    for p in POS:
        for s in yrs:
            dv_ = valp.loc[p, s] - valp.loc[p, s - 1] if s - 1 in yrs else np.nan
            if direction == "fwd": t0, t1 = s, s + L
            else: t0, t1 = s - L, s            # the change in new-deal share over the L years before s
            if t0 in newp.columns and t1 in newp.columns and not np.isnan(dv_): out.append((p, s, dv_, newp.loc[p, t1] - newp.loc[p, t0]))
    return pd.DataFrame(out, columns=["pos", "s", "dv", "dn"])
def slope(x): b = np.polyfit(x.dv * 100, x.dn * 100, 1)[0]; return b, np.corrcoef(x.dv, x.dn)[0, 1]
def posboot(x, B=1000, seed=0):
    r = np.random.default_rng(seed); g = {p: z for p, z in x.groupby("pos")}; ps_ = list(g); o = []
    for _ in range(B):
        z = pd.concat([g[p].assign(pos=f"{p}{i}") for i, p in enumerate(r.choice(ps_, len(ps_)))]); o.append(slope(z)[0])
    return np.quantile(o, [.05, .95])
for L in [1, 2, 3]:
    f = pairs(L, "fwd"); bk = pairs(L, "bwd")
    sf, rf = slope(f); sb, rb = slope(bk)
    lf, hf = posboot(f); lb, hb = posboot(bk)
    print(f"  {L} year(s): forward slope {sf:+.3f} (r {rf:+.2f}, n {len(f)}, 90% {lf:+.3f} to {hf:+.3f}) | backward slope {sb:+.3f} (r {rb:+.2f}, n {len(bk)}, 90% {lb:+.3f} to {hb:+.3f}) | forward minus backward {sf-sb:+.3f}")
f3 = pairs(3, "fwd"); print("  without QB, 3 years:", f"{slope(f3[f3.pos != 'QB'])[0]:+.3f}")
# planted: new-deal share follows value-share change with slope 0.2 after one year
print("  planted check:")
for sl in [0.0, 0.2]:
    sf_ = []
    for t in range(100):
        r = np.random.default_rng(t); n2 = newp.copy()
        for p in POS:
            for s in yrs[1:-1]:
                n2.loc[p, s + 1] = newp.loc[p, s + 1] + sl * (valp.loc[p, s] - valp.loc[p, s - 1]) + r.normal(0, 0.003)
        newp_b = newp; newp = n2; sf_.append(slope(pairs(1, "fwd"))[0]); newp = newp_b
    print(f"    planted {sl}: found forward slope (1 year) {np.mean(sf_):+.3f} (sd {np.std(sf_):.3f})")
f1 = pairs(1, "fwd"); ns = []
for t in range(500):
    x = f1.copy(); x["dn"] = x.groupby("pos").dn.transform(lambda s: rng.permutation(s.values)); ns.append(slope(x)[0])
print(f"    new-deal changes shuffled within position: slope mean {np.mean(ns):+.3f}, 95th pct {np.quantile(ns,.95):+.3f}")
