"""Build the deal panel (one veteran deal signed in year Y, known before Y's season) and the player-season panel."""
import numpy as np, pandas as pd, common as C
d = pd.read_pickle(C.OUT + "/deals.pkl")
w = C.load_war()
w = w[w.season.between(2017, 2024)]
# player-season value: sum over rows; group and team of the row with most plays
w = w.sort_values("plays")
ps = w.groupby(["gsis_id", "season"]).agg(fwd=("forward_points", "sum"), pts=("points", "sum"), plays=("plays", "sum"),
                                          group=("group", "last"), team=("team", "last"), rate=("rate", "last")).reset_index()
gm = ps.groupby(["group", "season"]).fwd.agg(["mean", "std"]).reset_index()
ps = ps.merge(gm, on=["group", "season"]); ps["z"] = (ps.fwd - ps["mean"]) / ps["std"]
ps["z0"] = (0 - ps["mean"]) / ps["std"]            # what a replacement-level absence is worth in z
ps = ps.drop(columns=["mean", "std"])
pm = C.pos_map(d)
pl = C.load_players()
ps.to_pickle(C.OUT + "/player_season.pkl")
# roles at season end (known after the season)
r = C.load_roles()
rcols = ["gsis_id", "season", "role", "coarse", "sure", "z0", "z1", "z2", "z3", "z4", "z5"]
r = r[rcols].rename(columns={"z0": "r0", "z1": "r1", "z2": "r2", "z3": "r3", "z4": "r4", "z5": "r5"}).drop_duplicates(["gsis_id", "season"])
# veteran deals, one per player-year (largest apy), known before season Y's games
v = C.vet_deals(d, 2024)
v = v[v.year_signed.between(2018, 2024)].sort_values(["gsis_id", "year_signed", "apy"]).drop_duplicates(["gsis_id", "year_signed"], keep="last")
v = v.rename(columns={"year_signed": "Y"})
v["multi_team"] = v.team.str.contains("/")
# last season (Y-1) production and role
p1 = ps.rename(columns=lambda c: c + "_1" if c not in ("gsis_id", "season") else c); p1["Y"] = p1.season + 1
p2 = ps.rename(columns=lambda c: c + "_2" if c not in ("gsis_id", "season") else c); p2["Y"] = p2.season + 2
v = v.merge(p1.drop(columns="season"), on=["gsis_id", "Y"], how="inner")        # must have played in Y-1
v = v.merge(p2.drop(columns="season")[["gsis_id", "Y", "z_2", "plays_2"]], on=["gsis_id", "Y"], how="left")
rr = r.copy(); rr["Y"] = rr.season + 1; v = v.merge(rr.drop(columns="season"), on=["gsis_id", "Y"], how="left")
# the season of the deal (outcome, hindsight): value in Y
pn = ps.rename(columns=lambda c: c + "_n" if c not in ("gsis_id", "season") else c); pn["Y"] = pn.season
v = v.merge(pn.drop(columns="season")[["gsis_id", "Y", "z_n", "plays_n", "z0_n"]], on=["gsis_id", "Y"], how="left")
v["z_n_f"] = v.z_n.fillna(v.z0_1 if "z0_1" in v else 0)
# age at March 1 of Y
v = v.merge(pl[["gsis_id", "birth_date"]].drop_duplicates("gsis_id"), on="gsis_id", how="left")
v["age"] = (pd.to_datetime(v.Y.astype(str) + "-03-01") - v.birth_date).dt.days / 365.25
v["draft_overall"] = v.draft_overall.fillna(300.0)
v["undrafted"] = (v.draft_overall >= 300).astype(int)
# prior deal (any kind, earlier year): its cap share
allp = d[d.gsis_id.notna() & (d.ctype != "Practice")][["gsis_id", "year_signed", "cap_pct", "apy"]].sort_values(["gsis_id", "year_signed", "apy"])
prior = []
for row in v[["gsis_id", "Y"]].itertuples():
    pass
ap = allp.groupby("gsis_id")
pc = {}
for gid, x in ap:
    pc[gid] = x[["year_signed", "cap_pct"]].values
pri = []
for gid, Y in zip(v.gsis_id, v.Y):
    a = pc.get(gid)
    if a is None: pri.append(np.nan); continue
    m = a[a[:, 0] < Y]
    pri.append(m[-1, 1] if len(m) else np.nan)
v["prior_cap"] = pri
v["mover"] = (v.team_ab != v.team_1).astype(int)
v.loc[v.multi_team, "mover"] = np.nan
v["position"] = v.position
v.to_pickle(C.OUT + "/deal_panel.pkl")
print("deal panel rows", len(v)); print(v.groupby("Y").size().to_dict())
print(v.groupby("position").size().to_dict())
print(v[["cap_pct", "age", "z_1", "plays_1", "prior_cap", "mover", "z_n", "plays_n"]].describe().round(2).to_string())
print("role missing:", v.role.isna().mean().round(3), " age missing:", v.age.isna().mean().round(3))
