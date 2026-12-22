"""Steps 2 (share noise ceiling), 3 (planted checks) and 4 (H288), in the kickoff's order.
Money = signed veteran terms (apy) of players who played that season; value = WAR's sized board (forward_points),
positive part (value above replacement). Groups = 14 OTC positions."""
import numpy as np, pandas as pd, common as C
from scipy.stats import spearmanr
pd.set_option("display.width", 250)
rng = np.random.default_rng(288)
POS = C.POS14
POSNQ = [p for p in POS if p != "QB"]
d = pd.read_pickle(C.OUT + "/deals.pkl"); pm = C.pos_map(d)
mp = pd.read_pickle(C.OUT + "/money_signed.pkl"); w = pd.read_pickle(C.OUT + "/war_pos.pkl")
w = w[w.season.between(2017, 2024)]
# player-season table: money (signed apy, $M) and value (sized WAR points; positive part and net)
ps = w.groupby(["gsis_id", "season"]).agg(points=("points", "sum"), fwd=("forward_points", "sum"), plays=("plays", "sum")).reset_index()
ps["position"] = ps.gsis_id.map(pm)
ps = ps[ps.position.isin(POS)]
ps = ps.merge(mp[["gsis_id", "season", "apy", "cap_pct"]], on=["gsis_id", "season"], how="left")
ps["has_deal"] = ps.apy.notna()
ps["apy"] = ps.apy.fillna(0.0)
ps["val_pos"] = ps.fwd.clip(lower=0) / 35.9          # wins above replacement, sized, positive part
ps["val_net"] = ps.fwd / 35.9
# money: veteran deals only; a player on a rookie deal (no veteran deal in force) carries 0 and is reported apart
print("player-seasons", len(ps), "| with a veteran deal in force", ps.has_deal.mean().round(3))
print("money $M per season (veteran deals of players who played):", ps.groupby("season").apy.sum().round(0).to_dict())
print("value WAR (sized, positive part) per season:", ps.groupby("season").val_pos.sum().round(1).to_dict())

def shares(df, col, pos_list):
    s = df.groupby("position")[col].sum().reindex(pos_list).fillna(0.0)
    return s / s.sum()

def rho(a, b):
    return spearmanr(a, b).statistic

def pooled(df, pos_list, mcol="apy", vcol="val_pos"):
    return rho(shares(df, mcol, pos_list).values, shares(df, vcol, pos_list).values)

def per_season(df, pos_list, mcol="apy", vcol="val_pos"):
    return {s: rho(shares(g, mcol, pos_list).values, shares(g, vcol, pos_list).values) for s, g in df.groupby("season")}

def cluster_boot(df, pos_list, mcol="apy", vcol="val_pos", B=1000, seed=0):
    """resample players (all their seasons together); pooled shares; returns rho draws"""
    g = df.groupby(["gsis_id", "position"])[[mcol, vcol]].sum().reset_index()
    pidx = pd.Categorical(g.position, categories=pos_list).codes
    ok = pidx >= 0
    g, pidx = g[ok].reset_index(drop=True), pidx[ok]
    r = np.random.default_rng(seed); out = []
    n = len(g); m = g[mcol].values; v = g[vcol].values; k = len(pos_list)
    for _ in range(B):
        i = r.integers(0, n, n)
        sm = np.bincount(pidx[i], weights=m[i], minlength=k); sv = np.bincount(pidx[i], weights=v[i], minlength=k)
        out.append(rho(sm, sv))
    return np.array(out)

def ci(x, lvl=0.90):
    a = (1 - lvl) / 2
    return np.quantile(x, a), np.quantile(x, 1 - a)

# ---------- step 2: noise ceiling for shares ----------
print("\n=== NOISE CEILING (shares) ===")
def split_half(df, pos_list, mcol, vcol, B=200):
    rm, rv = [], []
    ids = df.gsis_id.unique()
    for b in range(B):
        half = set(rng.choice(ids, len(ids) // 2, replace=False))
        a = df[df.gsis_id.isin(half)]; c = df[~df.gsis_id.isin(half)]
        rm.append(rho(shares(a, mcol, pos_list).values, shares(c, mcol, pos_list).values))
        rv.append(rho(shares(a, vcol, pos_list).values, shares(c, vcol, pos_list).values))
    return np.mean(rm), np.mean(rv)
for name, pl_ in [("with QB", POS), ("without QB", POSNQ)]:
    hm, hv = split_half(ps, pl_, "apy", "val_pos")
    # Spearman-Brown to full length
    rm = 2 * hm / (1 + hm); rv = 2 * hv / (1 + hv)
    print(f"{name}: split-half rank r of money shares {hm:.2f} (full-length {rm:.2f}); value shares {hv:.2f} ({rv:.2f}); "
          f"ceiling for money-vs-value rho ~ sqrt(product) = {np.sqrt(rm*rv):.2f}")
for name, pl_ in [("with QB", POS), ("without QB", POSNQ)]:
    a = []; b = []
    for s in range(2017, 2024):
        x = ps[ps.season == s]; y = ps[ps.season == s + 1]
        a.append(rho(shares(x, "apy", pl_).values, shares(y, "apy", pl_).values))
        b.append(rho(shares(x, "val_pos", pl_).values, shares(y, "val_pos", pl_).values))
    print(f"{name}: year-to-year rank r of money shares {np.mean(a):.2f}, of value shares {np.mean(b):.2f}")

# ---------- step 3: planted checks ----------
print("\n=== PLANTED CHECKS (W37) ===")
def planted(df, mix, pos_list, seed=1):
    """value* = money x scale x position-level factor, where the position factors blend 'follows money' (mix=1) with random;
    player noise lognormal. The known rho is that of the position-level construction (money shares vs value shares before player noise)."""
    r = np.random.default_rng(seed)
    d2 = df.copy()
    ms = shares(d2, "apy", pos_list)
    rand = pd.Series(r.permutation(ms.values), index=ms.index)
    target = mix * ms + (1 - mix) * rand      # planted position value shares
    known = rho(ms.values, target.values)
    pm_ = d2.groupby("position").apy.sum()
    n_pos = d2.groupby("position").apy.size()
    # distribute the planted position total over its players in proportion to money, with lognormal player noise
    wt = d2.apy * np.exp(0.8 * r.standard_normal(len(d2)))
    tot = wt.groupby(d2.position).transform("sum")
    d2["val_pl"] = (target.reindex(d2.position).values * 100.0) * wt / tot
    d2 = d2[d2.position.isin(pos_list)]
    found = pooled(d2, pos_list, "apy", "val_pl")
    return known, found
for mix in [1.0, 0.7, 0.4, 0.0]:
    ks, fs = [], []
    for sd in range(30):
        k, f = planted(ps, mix, POSNQ, seed=sd); ks.append(k); fs.append(f)
    print(f"planted mix {mix}: known rho (no QB) mean {np.mean(ks):.2f}; found {np.mean(fs):.2f} (sd {np.std(fs):.2f})")
# nothing planted: shuffle value across players within season
fs = []
for sd in range(300):
    d2 = ps.copy(); d2["val_pos"] = d2.groupby("season").val_pos.transform(lambda s: rng.permutation(s.values))
    fs.append(pooled(d2, POSNQ))
print(f"values shuffled across players inside a season (nothing planted): rho mean {np.mean(fs):+.2f}, 95th pct {np.quantile(fs,0.95):+.2f}")
fs = [rho(shares(ps, 'apy', POSNQ).values, rng.permutation(shares(ps, 'val_pos', POSNQ).values)) for _ in range(5000)]
print(f"positions' value shares permuted (13 positions): rho mean {np.mean(fs):+.2f}, 95th pct {np.quantile(fs,0.95):+.2f}")

# ---------- step 4: H288 ----------
print("\n=== H288 ===")
res = {}
for name, pl_ in [("without QB (the rule)", POSNQ), ("with QB", POS)]:
    point = pooled(ps, pl_); bt = cluster_boot(ps, pl_); lo, hi = ci(bt)
    ps_ = per_season(ps, pl_)
    print(f"{name}: pooled rho {point:+.2f} (90% {lo:+.2f} to {hi:+.2f}); per season " + ", ".join(f"{s}:{v:+.2f}" for s, v in ps_.items()) + f"; mean {np.mean(list(ps_.values())):+.2f}")
# variants
for lab, kw in [("value net of replacement (negatives kept)", dict(vcol="val_net")), ("unsized-points value", None)]:
    if kw is None:
        x = ps.copy(); x["val_u"] = x.points.clip(lower=0) / 35.9
        print(lab, "without QB", f"{pooled(x, POSNQ, 'apy', 'val_u'):+.2f}", "with QB", f"{pooled(x, POS, 'apy', 'val_u'):+.2f}")
    else:
        print(lab, "without QB", f"{pooled(ps, POSNQ, 'apy', kw['vcol']):+.2f}", "with QB", f"{pooled(ps, POS, 'apy', kw['vcol']):+.2f}")
# money variants: all alive deals (including players who did not play), cap table (what it became), cap_pct
mall = mp.copy(); mall["position"] = mall.position
allm = mall[mall.position.isin(POS)].groupby("position").apy.sum().reindex(POS).fillna(0); allm = allm / allm.sum()
vsh = shares(ps, "val_pos", POS)
print("money = all alive veteran deals (also players who did not play), 2017-24 pooled: rho w/o QB",
      f"{rho(allm[POSNQ].values, vsh[POSNQ].values):+.2f}", "with QB", f"{rho(allm.values, vsh.values):+.2f}")
ct = pd.read_pickle(C.OUT + "/cap_table.pkl")
ct = ct[ct.position.isin(POS)]
cs = (ct.groupby("position").cap_number.sum().reindex(POS).fillna(0)); cs = cs / cs.sum()
print("money = cap number inside the row (what it became), pooled: rho w/o QB", f"{rho(cs[POSNQ].values, vsh[POSNQ].values):+.2f}", "with QB", f"{rho(cs.values, vsh.values):+.2f}")
tab = pd.DataFrame({"money_share": shares(ps, "apy", POS), "value_share": vsh, "money_rank": shares(ps, "apy", POS).rank(ascending=False),
                    "value_rank": vsh.rank(ascending=False), "money_alldeals": allm, "money_captable": cs})
tab["gap_rank"] = tab.money_rank - tab.value_rank
print((tab * [100, 100, 1, 1, 100, 100, 1]).round(1).sort_values("money_share", ascending=False).to_string())
tab.to_pickle(C.OUT + "/h288_table.pkl")
# rookie deals reported apart: share of rookie-scale (drafted) cap money
rk = d[(d.rookie) & d.position.isin(POS) & d.year_signed.between(2014, 2024)].copy()
rows = []
for s in range(2017, 2025):
    a = rk[(rk.year_signed <= s) & (rk.year_signed + rk.years.fillna(4) - 1 >= s)]
    rows.append(a.groupby("position").apy.sum().rename(s))
rkm = pd.concat(rows, axis=1).fillna(0).sum(axis=1).reindex(POS).fillna(0); rkm = rkm / rkm.sum()
print("rookie-deal money share (apy, drafted, alive), pooled; rho with value w/o QB", f"{rho(rkm[POSNQ].values, vsh[POSNQ].values):+.2f}", "with QB", f"{rho(rkm.values, vsh.values):+.2f}")
print((rkm * 100).round(1).to_dict())

# ---- roles inside a position ----
print("\n--- roles inside a position ---")
r = C.load_roles()[["gsis_id", "season", "group", "role", "snaps"]]
ro = ps.merge(r, on=["gsis_id", "season"], how="inner")
ro = ro[ro.group.isin(["RB", "WR", "TE", "DL", "OLB", "ILB", "CB", "S"])]
def role_rho(df, perm=False, rr=None):
    out = {}
    for g, x in df.groupby("group"):
        if perm:
            x = x.copy(); x["role"] = x.groupby("season").role.transform(lambda s: rr.permutation(s.values))
        m = x.groupby("role").apy.sum(); v = x.groupby("role").val_pos.sum()
        keep = x.groupby("role").size() >= 20
        m, v = m[keep], v[keep]
        if len(m) >= 3:
            out[g] = rho(m.values, v.values)
    return out
obs = role_rho(ro)
print("observed role-level rank r by position group (roles with 20+ player-seasons):", {k: round(v, 2) for k, v in obs.items()})
obs_m = np.mean(list(obs.values()))
nulls = []
for i in range(200):
    o = role_rho(ro, perm=True, rr=np.random.default_rng(i)); nulls.append(np.mean(list(o.values())) if len(o) else np.nan)
nulls = np.array(nulls)
print(f"mean over groups {obs_m:+.2f}; shuffled role labels (within season) mean {np.nanmean(nulls):+.2f}, 95th pct {np.nanquantile(nulls,0.95):+.2f} -> {'beyond copies' if obs_m>np.nanquantile(nulls,0.95) else 'NOT beyond copies'}")
# planted check for the role test: roles' value planted to follow money
ro2 = ro.copy(); ro2["val_pos"] = ro2.apy * np.exp(0.8 * rng.standard_normal(len(ro2)))
pl = role_rho(ro2); print("planted (value = money x noise inside role): mean role r", f"{np.mean(list(pl.values())):+.2f}")
nl = []
for i in range(50):
    o = role_rho(ro2, perm=True, rr=np.random.default_rng(1000 + i)); nl.append(np.mean(list(o.values())))
print(f"  same planted data, labels shuffled: mean {np.mean(nl):+.2f}, 95th pct {np.quantile(nl,0.95):+.2f}")
# role table for the write-up
rt = ro.groupby(["group", "role"]).agg(n=("apy", "size"), money=("apy", "sum"), value=("val_pos", "sum")).reset_index()
rt["money_share_in_group"] = rt.money / rt.groupby("group").money.transform("sum"); rt["value_share_in_group"] = rt.value / rt.groupby("group").value.transform("sum")
print(rt[rt.n >= 20].round(3).to_string(index=False))
