"""Step 2b: the noise ceiling for a veteran's next deal (share of the cap), before any idea is tested."""
import numpy as np, pandas as pd, common as C, fitlib as F
from scipy.stats import pearsonr
pd.set_option("display.width", 250)
v = pd.read_pickle(C.OUT + "/deal_panel.pkl")
v = v[v.position.notna()]
v["pos"] = v.position.replace({"FB": "RB"})
P = pd.get_dummies(v.pos, prefix="p", dtype=float); v = pd.concat([v, P], axis=1); pcols = list(P.columns)
v["z_1"] = v.z_1.fillna(0); v["age2"] = v.age ** 2
v["lplays_1"] = np.log1p(v.plays_1)
base = pcols + ["age", "age2", "z_1", "lplays_1"]
strong = base + ["undrafted", "draft_overall", "prior_cap"]
TEST = [2020, 2021, 2022, 2023, 2024]
T = "cap_pct"
print("deals", len(v), "| test years", TEST, "| test rows", int(v.Y.isin(TEST).sum()))
print("target (share of cap, points): mean %.2f sd %.2f; 90th pct %.1f; top 5%% of deals hold %.0f%% of the money" % (
    v[T].mean(), v[T].std(), v[T].quantile(.9), 100 * v[T].nlargest(int(.05 * len(v))).sum() / v[T].sum()))
t = v[v.Y.isin(TEST)]
sst = ((t[T] - t[T].mean()) ** 2).sum()
for name, cols in [("position only", pcols), ("obvious input: position + age + last season's value + plays", base), ("stronger: + draft slot + prior deal's pay", strong)]:
    for kind in ["ridge", "gbm"]:
        p = F.walk(v, cols, T, "Y", TEST, kind)
        ok = p.notna(); e = ((v.loc[ok, T] - p[ok]) ** 2).sum()
        print(f"  {name} [{kind}]: R2 {1 - e / sst:.3f}, RMSE {np.sqrt(e / ok.sum()):.3f} cap points")
# hindsight oracle: everything above plus what the player did in the signing season (the team did not know it) and the team, fit out of fold across all years
from sklearn.model_selection import KFold
vv = v.dropna(subset=["z_n"]).copy()
vv["lplays_n"] = np.log1p(vv.plays_n)
team = pd.get_dummies(vv.team_ab, prefix="t", dtype=float)
vv = pd.concat([vv, team], axis=1)
orc0 = strong + ["z_n", "lplays_n"] + list(team.columns)
orc = orc0 + ["years", "guaranteed"]
for lab, cols in [("strong baseline, 5-fold random split", strong), ("hindsight oracle: + signing-season value and playing time + team", orc0), ("oracle with the deal's own length and guarantees (nearly the answer; shown only as the top)", orc)]:
    pred = pd.Series(np.nan, index=vv.index)
    for tr, te in KFold(5, shuffle=True, random_state=0).split(vv):
        m = F.make_gbm(0); med = vv.iloc[tr][cols].median()
        m.fit(vv.iloc[tr][cols].fillna(med), vv.iloc[tr][T]); pred.iloc[te] = m.predict(vv.iloc[te][cols].fillna(med))
    e = ((vv[T] - pred) ** 2).sum(); print(f"  {lab}: out-of-fold R2 {1 - e / ((vv[T] - vv[T].mean()) ** 2).sum():.3f}")
# model's own fitting noise: seeds and row order on the strong baseline, trees
gs = []
for sd in range(8):
    vs = v.sample(frac=1, random_state=sd).sort_values("Y", kind="stable")
    p = F.walk(vs, strong, T, "Y", TEST, "gbm", seed=sd)
    ok = p.notna(); gs.append(1 - ((vs.loc[ok, T] - p[ok]) ** 2).sum() / ((vs.loc[ok, T] - vs.loc[ok, T].mean()) ** 2).sum())
print("  fitting noise: R2 over 8 seeds+row orders (trees, strong baseline): mean %.3f, sd %.3f" % (np.mean(gs), np.std(gs)))
# the same player's deal-to-deal repeat
x = v.dropna(subset=["prior_cap"]); print("  a player's deal against his previous deal's cap share: r %.2f (n %d)" % (pearsonr(x.cap_pct, x.prior_cap)[0], len(x)))
# how much of the next season's value is knowable: last z vs next z
y = v.dropna(subset=["z_n"]); print("  last season's value vs the signing season's value: r %.2f (n %d)" % (pearsonr(y.z_1.fillna(0), y.z_n)[0], len(y)))
