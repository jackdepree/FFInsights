"""I1084: money in the room forecasts the room. A unit's share of its team's veteran money (signed before the season) vs next season's unit EPA a play."""
import numpy as np, pandas as pd, common as C, fitlib as F
from sklearn.linear_model import RidgeCV
d = pd.read_pickle(C.OUT + "/deals.pkl")
u = pd.read_parquet(C.WAR_RUN + "/units.parquet")
season = u.groupby(["team", "side", "season"]).agg(y=("actual", "mean"), n=("actual", "size")).reset_index()
wk1 = u[u.week == 1].groupby(["team", "side", "season"]).agg(pg1=("Pg", "mean"), pv1=("Pv", "mean")).reset_index()
season = season.merge(wk1, on=["team", "side", "season"], how="left")
prev = season[["team", "side", "season", "y"]].copy(); prev["season"] += 1; prev = prev.rename(columns={"y": "y_prev"})
t = season.merge(prev, on=["team", "side", "season"], how="inner").dropna(subset=["pg1", "y_prev"])
v = C.vet_deals(d, 2023); v = v[v.team_ab.notna() & ~v.team.str.contains("/")]
UN = {"QB": "qb", "RB": "rb", "WR": "rec", "TE": "rec", "OL": "line", "DL": "rush", "LB": "lb", "DB": "sec"}
rows = []
for s in range(2019, 2025):
    a = v[(v.year_signed <= s - 1) & (v.end_year >= s)].sort_values(["gsis_id", "year_signed"]).drop_duplicates("gsis_id", keep="last")
    a["unit"] = a.grp.map(UN); tot = a.groupby("team_ab").apy.sum()
    sh = a.groupby(["team_ab", "unit"]).apy.sum().unstack().fillna(0.0)
    sh = sh.div(tot, axis=0); sh["season"] = s; rows.append(sh.reset_index().rename(columns={"team_ab": "team"}))
cap = pd.concat(rows)
t = t.merge(cap, on=["team", "season"], how="inner")
print("team-seasons by side:", t.groupby("side").size().to_dict(), "| seasons", sorted(t.season.unique()))
SIDE = {"o": ["qb", "rb", "rec", "line"], "d": ["rush", "lb", "sec"]}
TEST = [2021, 2022, 2023, 2024]
def walk(df, cols):
    pred = pd.Series(np.nan, index=df.index)
    for Y in TEST:
        tr = df[df.season < Y]; te = df[df.season == Y]
        m = RidgeCV(alphas=np.logspace(-2, 3, 16)).fit(tr[cols], tr.y); pred[te.index] = m.predict(te[cols])
    return pred
def gain(df, pa, pb, B=1000, seed=0):
    ok = pa.notna(); x = df[ok]; ea = ((x.y - pa[ok]) ** 2).values; eb = ((x.y - pb[ok]) ** 2).values
    ug, inv = np.unique(x.team.values, return_inverse=True); sa = np.bincount(inv, ea, len(ug)); sb = np.bincount(inv, eb, len(ug)); r = np.random.default_rng(seed)
    o = [100 * (sa[i].sum() - sb[i].sum()) / sa[i].sum() for i in (r.integers(0, len(ug), len(ug)) for _ in range(B))]
    by = {int(k): 100 * (ea[x.season.values == k].sum() - eb[x.season.values == k].sum()) / ea[x.season.values == k].sum() for k in sorted(x.season.unique())}
    return 100 * (ea.sum() - eb.sum()) / ea.sum(), np.quantile(o, .05), np.quantile(o, .95), by, np.sqrt(ea.mean()), np.sqrt(eb.mean())
def show(lab, g): print(f"  {lab}: {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f}); RMSE {g[4]:.4f} -> {g[5]:.4f} EPA a play; by season " + ", ".join(f"{k}:{v_:+.1f}" for k, v_ in g[3].items()))
out = {}
for side, cols in SIDE.items():
    x = t[t.side == side].reset_index(drop=True)
    for c in cols: x[c] = (x[c] - x[c].mean()) / x[c].std()
    print(f"\n=== side {side} ({'offense' if side=='o' else 'defense'}) | sd of unit EPA a play {x.y.std():.3f} | last season's value vs this season's r {np.corrcoef(x.y_prev, x.y)[0,1]:+.2f}; week-1 projection r {np.corrcoef(x.pg1, x.y)[0,1]:+.2f}")
    base = ["y_prev", "pg1"]
    pa = walk(x, base); r2 = 1 - ((x.y - pa) ** 2)[pa.notna()].sum() / ((x.y - x.y.mean()) ** 2)[pa.notna()].sum(); print(f"  obvious input (last season + WAR's week-1 projection): R2 {r2:.3f}")
    pb = walk(x, base + cols); show("cap shares added", gain(x, pa, pb))
    for c in cols:
        show(f"  {c} alone", gain(x, pa, walk(x, base + [c])))
    # shuffled: shares permuted across teams within season
    sh = []
    for sd in range(100):
        r = np.random.default_rng(sd); z = x.copy(); z[cols] = z.groupby("season")[cols].transform(lambda a: r.permutation(a.values)); sh.append(gain(z, pa, walk(z, base + cols), B=10)[0])
    print(f"  shuffled across teams within season (nothing planted): mean {np.mean(sh):+.2f}, 95th pct {np.quantile(sh,.95):+.2f}; real beats {int(np.sum(gain(x, pa, pb, B=10)[0] > np.array(sh)))} of 100")
    # planted: +0.02 EPA a play per sd of the first unit's share (noise-free), recovered
    for dl in [0.0, 0.02, 0.04]:
        z = x.copy(); z["y"] = z.y + dl * z[cols[-1]]; pa2 = walk(z, base); pb2 = walk(z, base + cols)
        print(f"  planted {dl:+.2f} EPA a play per sd of '{cols[-1]}' share: gain {gain(z, pa2, pb2, B=100)[0]:+.2f}% (planted part alone would be ~{100*dl**2/ (((x.y-pa)**2)[pa.notna()].mean()):+.2f}%)")
    out[side] = x
# pooled sides with side-specific fits is the sum; the combined squared-error gain
print("\nthe share's sign and size (offense, ridge fit on all years, per sd of share):")
for side, cols in SIDE.items():
    x = out[side]; m = RidgeCV(alphas=np.logspace(-2, 3, 16)).fit(x[["y_prev", "pg1"] + cols], x.y); print(side, dict(zip(["y_prev", "pg1"] + cols, np.round(m.coef_, 4))))
