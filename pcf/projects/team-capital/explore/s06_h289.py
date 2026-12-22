"""H289: where pay and our value disagree most (widest fifth), does pay add to our value for next season's results?
Row = player-season s (2019-2024). Pay = latest veteran deal signed in an EARLIER year (<= s-1) and in force in s.
Ours = last season's sized WAR (z within position group), plays, age, the season before. y = season s's z (a missing season = replacement).
Walk-forward: fit on seasons < s."""
import numpy as np, pandas as pd, common as C, fitlib as F
from scipy.stats import rankdata
pd.set_option("display.width", 250)
rng = np.random.default_rng(289)
d = pd.read_pickle(C.OUT + "/deals.pkl"); ps = pd.read_pickle(C.OUT + "/player_season.pkl")
pl = C.load_players()[["gsis_id", "birth_date"]].drop_duplicates("gsis_id")
v = C.vet_deals(d, 2023)
rows = []
for s in range(2019, 2025):
    m = C.money_panel(v[v.year_signed <= s - 1], [s])
    a = m.merge(ps[ps.season == s - 1][["gsis_id", "z", "plays", "group"]].rename(columns={"z": "z_1", "plays": "plays_1"}), on="gsis_id")
    a = a.merge(ps[ps.season == s - 2][["gsis_id", "z"]].rename(columns={"z": "z_2"}), on="gsis_id", how="left")
    a = a.merge(ps[ps.season == s][["gsis_id", "z", "plays", "z0"]].rename(columns={"z": "y", "plays": "plays_s"}), on="gsis_id", how="left")
    g0 = ps[ps.season == s - 1].groupby("group").z0.first()
    a["y"] = a.y.fillna(a.group.map(g0))     # no snaps in s: replacement level
    a["played"] = a.plays_s.notna().astype(int)
    a["s"] = s
    rows.append(a)
h = pd.concat(rows, ignore_index=True)
h = h.merge(pl, on="gsis_id", how="left"); h["age"] = (pd.to_datetime(h.s.astype(str) + "-03-01") - h.birth_date).dt.days / 365.25
h["z_2"] = h.z_2.fillna(0); h["lplays_1"] = np.log1p(h.plays_1)
h["pos"] = h.position.replace({"FB": "RB"})
# percentiles inside position and season, among veterans with a deal in force
h["pay_pct"] = h.groupby(["s", "grp"]).cap_pct.rank(pct=True)
h["val_pct"] = h.groupby(["s", "grp"]).z_1.rank(pct=True)
h["lpay"] = np.log(h.cap_pct.clip(lower=0.05))
P = pd.get_dummies(h.grp, prefix="g", dtype=float); h = pd.concat([h, P], axis=1); pcols = list(P.columns)
# the disagreement: pay percentile less the value percentile that earlier seasons say goes with it (fit on seasons < s)
h["gap"] = np.nan
for s in range(2019, 2025):
    tr = h[h.s < s] if s > 2019 else h[h.s == s]
    b = np.polyfit(tr.val_pct, tr.pay_pct, 1); te = h.s == s
    h.loc[te, "gap"] = h.loc[te, "pay_pct"] - np.polyval(b, h.loc[te, "val_pct"])
h["wide"] = h.groupby("s").gap.transform(lambda g: g.abs() >= g.abs().quantile(0.8)).astype(int)
print("rows", len(h), h.groupby("s").size().to_dict(), "| widest fifth rows", int(h.wide.sum()))
print("share played in s: all %.2f, widest fifth %.2f" % (h.played.mean(), h[h.wide == 1].played.mean()))
ours = pcols + ["z_1", "lplays_1", "z_2", "age"]
pay = ours + ["lpay", "pay_pct"]
TEST = [2021, 2022, 2023, 2024]    # first two seasons (2019, 2020) are the training start
h = h.reset_index(drop=True)

def run(df, target="y", kind="ridge", seed=0, nulls=None):
    pa = F.walk(df, ours, target, "s", TEST, kind, seed)
    pb = F.walk(df, pay if nulls is None else nulls, target, "s", TEST, kind, seed)
    return pa, pb

def cluster_gain(df, pa, pb, target="y", B=1000, mask=None, seed=0):
    ok = pa.notna() & pb.notna() & (mask if mask is not None else True)
    x = df[ok]; ea = ((x[target] - pa[ok]) ** 2).values; eb = ((x[target] - pb[ok]) ** 2).values
    g = x.gsis_id.values; ug, inv = np.unique(g, return_inverse=True)
    sa = np.bincount(inv, ea, len(ug)); sb = np.bincount(inv, eb, len(ug)); r = np.random.default_rng(seed); out = []
    for _ in range(B):
        i = r.integers(0, len(ug), len(ug)); out.append(100 * (sa[i].sum() - sb[i].sum()) / sa[i].sum())
    pooled = 100 * (ea.sum() - eb.sum()) / ea.sum()
    by = {int(k): 100 * (ea[x.s.values == k].sum() - eb[x.s.values == k].sum()) / ea[x.s.values == k].sum() for k in sorted(x.s.unique())}
    return pooled, np.quantile(out, .05), np.quantile(out, .95), by, int(ok.sum())

def show(lab, r):
    p, lo, hi, by, n = r
    print(f"  {lab}: {p:+.2f}% of squared error (90% {lo:+.2f} to {hi:+.2f}), n {n}; by season " + ", ".join(f"{k}:{v:+.1f}" for k, v in by.items()))

# ---- noise ceiling for this target ----
print("\n=== noise ceiling (next season's value, z) ===")
t = h[h.s.isin(TEST)]
print("  sd of y %.2f; last season's z vs y: r %.2f; hindsight (add season s plays as an oracle): see below" % (t.y.std(), np.corrcoef(t.z_1, t.y)[0, 1]))
pa_ = F.walk(h, ours, "y", "s", TEST, "ridge"); e = ((h.y - pa_) ** 2)[pa_.notna()].sum(); print("  ours alone, ridge: R2 %.3f" % (1 - e / ((t.y - t.y.mean()) ** 2).sum()))
h2 = h.copy(); h2["lplays_s"] = np.log1p(h2.plays_s.fillna(0)); ours_or = ours + ["lplays_s"]
po = F.walk(h2, ours_or, "y", "s", TEST, "ridge"); e = ((h2.y - po) ** 2)[po.notna()].sum(); print("  oracle that knows who plays in s: R2 %.3f (the room playing time holds)" % (1 - e / ((t.y - t.y.mean()) ** 2).sum()))
sd_ = []
for sd in range(6):
    hs = h.sample(frac=1, random_state=sd).sort_values("s", kind="stable"); a1, b1 = run(hs, kind="gbm", seed=sd)
    sd_.append(cluster_gain(hs, a1, b1, B=50, mask=(hs.wide == 1))[0])
print("  fitting noise of the widest-fifth gain, trees, 6 seeds+orders: mean %.2f, sd %.2f" % (np.mean(sd_), np.std(sd_)))

# ---- planted checks ----
print("\n=== planted checks ===")
def plant(delta, shuffle=False, seed=0):
    r = np.random.default_rng(seed); x = h.copy()
    # planted: next season's z gets +delta sd per sd of the pay-percentile part NOT explained by our value (so the claim 'pay knows something we do not' is true by construction)
    res = x.pay_pct - np.polyval(np.polyfit(x.val_pct, x.pay_pct, 1), x.val_pct); res = (res - res.mean()) / res.std()
    x["yp"] = x.y + delta * res
    if shuffle:
        x["pay_pct"] = x.groupby(["s", "grp"]).pay_pct.transform(lambda s_: r.permutation(s_.values)); x["lpay"] = x.groupby(["s", "grp"]).lpay.transform(lambda s_: r.permutation(s_.values))
    a, b = run(x, "yp")
    return cluster_gain(x, a, b, "yp", B=200, mask=(x.wide == 1)), cluster_gain(x, a, b, "yp", B=200)
for dl in [0.0, 0.1, 0.2]:
    w_, a_ = plant(dl)
    # expected gain from the planted term in the widest fifth: delta^2 * var(res | wide) / mse_base (approx)
    x = h[h.wide == 1]; res = x.pay_pct - np.polyval(np.polyfit(h.val_pct, h.pay_pct, 1), x.val_pct)
    sr = (h.pay_pct - np.polyval(np.polyfit(h.val_pct, h.pay_pct, 1), h.val_pct)).std()
    exp_w = 100 * dl ** 2 * (res / sr).var() / ((h.y - pa_)[pa_.notna()] ** 2).mean()
    print(f"  planted +{dl} sd per sd of unexplained pay: widest fifth {w_[0]:+.2f}% (90% {w_[1]:+.2f} to {w_[2]:+.2f}), all rows {a_[0]:+.2f}%; rough expected in the fifth ~{exp_w:+.2f}% from the planted part alone (plus the real +2.1% already there)")
nul = [plant(0.0, True, sd)[0][0] for sd in range(10)]
print(f"  pay shuffled within position-season, nothing planted: widest-fifth gain mean {np.mean(nul):+.2f}% , range {min(nul):+.2f} to {max(nul):+.2f}")
nul2 = [plant(0.2, True, sd)[0][0] for sd in range(5)]
print(f"  pay shuffled, +0.2 planted on the real pay (should be lost): mean {np.mean(nul2):+.2f}%")

# ---- H289 ----
print("\n=== H289 (pass rule: pay adds to ours in the widest fifth, held-out seasons, interval above zero) ===")
for kind in ["ridge", "gbm"]:
    a, b = run(h, kind=kind)
    show(f"[{kind}] widest fifth", cluster_gain(h, a, b, mask=(h.wide == 1)))
    show(f"[{kind}] all rows", cluster_gain(h, a, b))
    show(f"[{kind}] the other four fifths", cluster_gain(h, a, b, mask=(h.wide == 0)))
    show(f"[{kind}] widest fifth, pay above value", cluster_gain(h, a, b, mask=((h.wide == 1) & (h.gap > 0))))
    show(f"[{kind}] widest fifth, pay below value", cluster_gain(h, a, b, mask=((h.wide == 1) & (h.gap < 0))))
a, b = run(h, kind="ridge")
print("by position (ridge, widest fifth):")
for g in sorted(h.grp.unique()):
    r = cluster_gain(h, a, b, mask=((h.wide == 1) & (h.grp == g)), B=300); show(g, r)
print("without quarterbacks, widest fifth:"); show("no QB", cluster_gain(h, a, b, mask=((h.wide == 1) & (h.grp != "QB"))))
# who plays: is it the playing-time channel? y restricted to players who played in s
hp = h[h.played == 1]
a2, b2 = run(h.assign(y=h.y.where(h.played == 1)).dropna(subset=["y"]).reset_index(drop=True))
h3 = h.assign(y=h.y.where(h.played == 1)).dropna(subset=["y"]).reset_index(drop=True); a2, b2 = run(h3)
show("only players who played in s, widest fifth", cluster_gain(h3, a2, b2, mask=(h3.wide == 1)))
# the nearest: who the widest fifth are (pay above value)
x = h[(h.wide == 1) & (h.s == 2023)].sort_values("gap")
h.to_pickle(C.OUT + "/h289_panel.pkl")
