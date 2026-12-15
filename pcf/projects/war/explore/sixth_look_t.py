# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's sixth look, T (2026-12-14): the line and the QB by proxies. I811: each lineman's slot credit from the
side of the run (depth-chart slot; runs toward his slot minus runs away, EPA over expected). I812: QB process
WAR (time to throw, sacks per pressure, CPOE) turned into points by a team-season fit on earlier seasons.
Pass rules committed in 90b107d.
Run from pcf/:  python -u projects/war/explore/sixth_look_t.py > projects/war/explore/sixth_look_t.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler

from common import FR, RAW, SIT, c, ci, load, out, voe_values

rng = np.random.default_rng(20261216)
pbp, plays, on = load()
X_ = pl.concat([pl.scan_parquet(x).select("game_id", c("play_id").cast(pl.Int64), "qb_dropback", "shotgun", "run_location", "run_gap", "passer_player_id", "sack", "cpoe").collect()
                for s in range(2016, 2025) for x in glob.glob(RAW + f"pbp/season={s}/*.parquet")], how="vertical_relaxed")
pa = pl.concat([pl.scan_parquet(x).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Int64), box=c("defenders_in_box").cast(pl.Float64), ttt=c("time_to_throw").cast(pl.Float64), prs=c("was_pressure").cast(pl.Float64)).collect()
                for s in range(2016, 2025) for x in glob.glob(RAW + f"participation/season={s}/*.parquet")])
P = plays.select("row", "game_id", "play_id", "season", "week", "posteam", "play_type", "epa", *SIT).join(X_, on=["game_id", "play_id"], how="left").join(pa, on=["game_id", "play_id"], how="left")

# ================================================================ I811: slot credit
out("== I811: each lineman's slot credit (runs toward his slot minus runs away, EPA over expected a run) ==")
R = P.filter((c("play_type") == "run") & (c("qb_dropback").fill_null(0) == 0) & c("run_location").is_not_null())
R = R.with_columns(c("shotgun").fill_null(0), l_mid=(c("run_location") == "middle").cast(pl.Float64), g_end=(c("run_gap") == "end").cast(pl.Float64), g_tackle=(c("run_gap") == "tackle").cast(pl.Float64))
FE = [*SIT, "shotgun", "l_mid", "g_end", "g_tackle", "box"]
Xr = R.select([c(f).cast(pl.Float64).fill_null(c(f).cast(pl.Float64).mean()).fill_nan(0) for f in FE]).to_numpy(); yr = R["epa"].to_numpy(); sr = R["season"].to_numpy(); pr = np.zeros(len(yr))
for s in range(2016, 2025):
    tr = sr < s if s > 2016 else sr == 2016
    sc = StandardScaler().fit(Xr[tr]); pr[sr == s] = LinearRegression().fit(sc.transform(Xr[tr]), yr[tr]).predict(sc.transform(Xr[sr == s]))
R = R.with_columns(eoe=pl.Series(yr - pr))
dc = pl.concat([pl.read_parquet(x).select(c("season").cast(pl.Int32), team=c("club_code").cast(pl.Utf8), pid=c("gsis_id").cast(pl.Utf8), slot=c("depth_position").cast(pl.Utf8))
                for s in range(2016, 2025) for x in glob.glob(RAW + f"depth_charts/season={s}/*.parquet")]).with_columns(c("team").replace(FR)).filter(c("slot").is_in(["LT", "LG", "C", "RG", "RT"]))
slot = dc.group_by("season", "team", "pid").agg(c("slot").mode().first())
NEAR = {"left": ["LT", "LG"], "middle": ["LG", "C", "RG"], "right": ["RG", "RT"]}
near = pl.lit(False)
for loc, ss in NEAR.items():
    near = near | ((c("run_location") == loc) & c("slot").is_in(ss))
OL = on.filter((c("side") == "o") & (c("grp") == "OL")).join(R.select("row", "run_location", "eoe"), on="row").join(slot, on=["season", "team", "pid"]).with_columns(near=near)
out(f"  lineman run snaps with a slot: {OL.height:,}; toward his slot {OL['near'].mean():.0%}")


def slot_credit(O_, plant=None):
    O_ = O_ if plant is None else O_.with_columns(eoe=c("eoe") + pl.when(c("pid").is_in(plant) & c("near")).then(0.1).otherwise(0.0))
    return O_.group_by("pid", "season").agg(team=c("team").mode().first(), n_t=c("near").sum(), n_a=(~c("near")).sum(), sc=c("eoe").filter(c("near")).mean() - c("eoe").filter(~c("near")).mean())


S = slot_credit(OL)
nx = S.select("pid", season=c("season") - 3, sc2="sc", t2="team", nt2="n_t", na2="n_a")
q = S.join(nx, on=["pid", "season"]).filter((c("n_t") >= 50) & (c("n_a") >= 50) & (c("nt2") >= 50) & (c("na2") >= 50)).with_columns(mover=c("team") != c("t2"))
a, b, m = q["sc"].to_numpy(), q["sc2"].to_numpy(), q["mover"].to_numpy()
rr = np.corrcoef(a, b)[0, 1]; bs = [np.corrcoef(a[k], b[k])[0, 1] for k in rng.integers(0, len(a), (1000, len(a)))]
cop = [np.corrcoef(a, rng.permutation(b))[0, 1] for _ in range(19)]
rs, rm = np.corrcoef(a[~m], b[~m])[0, 1], np.corrcoef(a[m], b[m])[0, 1]
ok = rr > max(cop) and rm / rs >= 0.5 if rs > 0 else False
out(f"  carry s against s+3: r {rr:+.3f} (90% {ci(bs)[0]:+.3f} to {ci(bs)[1]:+.3f}), {len(a)} pairs; best of 19 shuffled {max(cop):+.3f}; stayers {rs:+.3f}, movers {rm:+.3f} (kept {rm / rs if rs > 0 else np.nan:.0%}) -> I811 {'holds' if ok else 'fails'}")
q1 = S.join(S.select("pid", season=c("season") - 1, sc1="sc", nt1="n_t", na1="n_a"), on=["pid", "season"]).filter((c("n_t") >= 50) & (c("n_a") >= 50) & (c("nt1") >= 50) & (c("na1") >= 50))
out(f"  (unscored) s against s+1: r {np.corrcoef(q1['sc'], q1['sc1'])[0, 1]:+.3f}, {q1.height} pairs; slot credit sd {S.filter((c('n_t') >= 50) & (c('n_a') >= 50))['sc'].std():.3f} EPA a run")
pk = rng.choice(S.filter((c("season") == 2018) & (c("n_t") >= 50))["pid"].to_numpy(), 30, replace=False)
S2 = slot_credit(OL.filter(c("season") == 2018), plant=pk).join(S.filter(c("season") == 2018).select("pid", sc0="sc"), on="pid")
out(f"  W37: +0.10 planted on runs toward 30 random linemen (2018): their credit moves {S2.filter(c('pid').is_in(pk)).select((c('sc') - c('sc0')).mean()).item():+.3f}, others {S2.filter(~c('pid').is_in(pk)).select((c('sc') - c('sc0')).mean()).item():+.3f}")
# the obvious input: is slot credit just the side's teammates (the same pairs read by the other lineman on his side)?

# ================================================================ I812: QB process WAR
out("\n== I812: QB process WAR (time to throw, sacks per pressure, CPOE), points from a team-season fit on earlier seasons ==")
D = P.filter(c("qb_dropback") == 1)
out(f"  dropbacks with time to throw {D['ttt'].is_not_null().mean():.0%}, with pressure {D['prs'].is_not_null().mean():.0%}, with CPOE {D['cpoe'].is_not_null().mean():.0%}")
qs = D.group_by(pid="passer_player_id", season="season").agg(n=pl.len(), team=c("posteam").mode().first(), ttt=c("ttt").mean(), sp=c("sack").filter(c("prs") == 1).mean(), cpoe=c("cpoe").mean(), epa=c("epa").mean())
qs = qs.filter(c("pid").is_not_null()).with_columns([c(k).fill_null(c(k).mean().over("season")) for k in ("ttt", "sp", "cpoe")])
ts = D.group_by(team="posteam", season="season").agg(tepa=c("epa").mean())
main = qs.sort("n", descending=True).unique(["team", "season"], keep="first").join(ts, on=["team", "season"])
FQ = ["ttt", "sp", "cpoe"]
qs = qs.with_columns(proc=pl.lit(None, pl.Float64))
pv = []
for s in range(2016, 2025):
    tr = main.filter((c("season") < s) if s > 2016 else (c("season") == 2016))
    lr = LinearRegression().fit(tr.select(FQ).to_numpy(), tr["tepa"].to_numpy())
    x = qs.filter(c("season") == s); pv.append(x.with_columns(proc=pl.Series(lr.predict(x.select(FQ).to_numpy()))))
    if s == 2024:
        out("  fit on 2016-2023: " + "; ".join(f"{k} {v:+.3f}" for k, v in zip(FQ, lr.coef_)) + " EPA a dropback per unit")
qs = pl.concat(pv)
V = voe_values(on).filter((c("side") == "o") & (c("grp") == "QB")).with_columns(vc=c("own") / c("plays")).select("pid", "season", "vc")
qs = qs.join(V, on=["pid", "season"], how="left").with_columns(proc=c("proc") - c("proc").mean().over("season"), vc=c("vc") - c("vc").mean().over("season"))
nx = qs.select("pid", season=c("season") - 3, p2="proc", v2="vc", n2="n")
q = qs.join(nx, on=["pid", "season"]).filter((c("n") >= 200) & (c("n2") >= 200) & c("vc").is_not_null() & c("v2").is_not_null())
r = lambda u, v, w=None: np.cov(u, v, aweights=w)[0, 1] / np.sqrt(np.cov(u, u, aweights=w)[0, 1] * np.cov(v, v, aweights=w)[0, 1])
x1, x2, y1, y2 = q["proc"].to_numpy(), q["p2"].to_numpy(), q["vc"].to_numpy(), q["v2"].to_numpy()
up_, inv = np.unique(q["pid"].to_numpy(), return_inverse=True); ds = []
for _ in range(2000):
    wt = np.bincount(rng.integers(0, len(up_), len(up_)), minlength=len(up_))[inv].astype(float); ds.append(r(x1, x2, wt) - r(y1, y2, wt))
out(f"  carry s against s+3 ({q.height} QB pairs, 200+ dropbacks): process r {r(x1, x2):+.3f}, VOE r {r(y1, y2):+.3f}; difference {r(x1, x2) - r(y1, y2):+.3f} (90% {ci(ds)[0]:+.3f} to {ci(ds)[1]:+.3f}) -> I812 {'holds' if ci(ds)[0] > 0 else 'fails'}")
out("  (unscored) each piece's own carry: " + "; ".join(f"{k} r {np.corrcoef(*[qs.join(qs.select('pid', season=c('season') - 3, z=k, n2='n'), on=['pid', 'season']).filter((c('n') >= 200) & (c('n2') >= 200))[col].to_numpy() for col in (k, 'z')])[0, 1]:+.2f}" for k in FQ))
out(f"  (unscored) process against VOE, same season: r {np.corrcoef(q['proc'], q['vc'])[0, 1]:+.2f}")
