"""Consistency of the new measures. The shared tool (pcf.validation.consistency) splits a measure by game weeks; ours are per player-season or
team-season, with no weekly version, so only the season-to-season half applies: the measure in season s against the same unit in s+1, with the
90% interval from Fisher's z. A measure that is partly about who the unit is repeats; one that is luck or timing does not."""
import numpy as np, pandas as pd, common as C
from pcf.validation.consistency import _interval
def s2s(df, key, col, lab):
    a = df[[*key, "season", col]].dropna().copy(); b = a.copy(); b["season"] -= 1
    m = a.merge(b, on=[*key, "season"], suffixes=("", "_n")).dropna(); r = np.corrcoef(m[col], m[col + "_n"])[0, 1]; lo, hi = _interval(r, len(m))
    print(f"  {lab}: season-to-season r {r:+.2f} (90% {lo:+.2f} to {hi:+.2f}), n {len(m)} -> {'trait' if lo > 0 else 'noise or state'}")
ms = pd.read_pickle(C.OUT + "/money_signed.pkl"); ps = pd.read_pickle(C.OUT + "/player_season.pkl")
ms = ms.sort_values("apy", ascending=False).drop_duplicates(["gsis_id", "season"])
x = ms.merge(ps[["gsis_id", "season", "z", "group"]], on=["gsis_id", "season"]).dropna(subset=["z"])
x["rel"] = x.cap_pct / x.groupby(["grp", "season"]).cap_pct.transform("mean")
# the gap: relative pay minus relative value, both as within-group-season ranks
x["gap"] = x.groupby(["grp", "season"]).rel.rank(pct=True) - x.groupby(["grp", "season"]).z.rank(pct=True)
print("player measures (veteran, played):")
s2s(x, ["gsis_id"], "gap", "pay rank minus value rank (per-veteran gap)"); s2s(x, ["gsis_id"], "z", "value z (for scale)"); s2s(x, ["gsis_id"], "rel", "relative pay (for scale)")
# team measures: cap share by unit and the share of money that is new this season
t = ms.merge(ps[["gsis_id", "season", "group"]], on=["gsis_id", "season"], how="left")
t["unit"] = t.grp; tot = t.groupby(["team_ab", "season"]).cap_pct.sum().rename("tot")
sh = t.groupby(["team_ab", "season", "unit"]).cap_pct.sum().reset_index().merge(tot.reset_index(), on=["team_ab", "season"]); sh["share"] = sh.cap_pct / sh.tot
print("team measures (share of veteran money):")
for u in ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]:
    d = sh[sh.unit == u]; s2s(d, ["team_ab"], "share", f"{u} share of veteran money")
new = t.assign(new=(t.year_signed == t.season)).groupby(["team_ab", "season"]).apply(lambda d: d.loc[d.new, "cap_pct"].sum() / d.cap_pct.sum()).rename("newshare").reset_index()
s2s(new, ["team_ab"], "newshare", "share of money signed this season (I1086's measure)")
