# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's claims look, cheap half (2026-12-14): H251, H249, H253, I819, I820, I824 and H250 (simple).
Pass rules committed in 89f5b21 (BRIEF.md, "The claims look, cheap half").
Run from pcf/:  python -u projects/war/explore/claims_cheap.py > projects/war/explore/claims_cheap.txt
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

from common import CACHE, FR, RAW, SIT, c, ci, fit, load, out, voe_values

rng = np.random.default_rng(20261222)
pbp, plays, on = load()
X_ = pl.concat([pl.scan_parquet(x).select("game_id", c("play_id").cast(pl.Int64), "qb_dropback", "shotgun", "run_location", "run_gap", "passer_player_id", "receiver_player_id", "rusher_player_id",
                                          "qb_hit_1_player_id", "qb_hit_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id").collect()
                for s in range(2016, 2025) for x in glob.glob(RAW + f"pbp/season={s}/*.parquet")], how="vertical_relaxed")
box = pl.concat([pl.scan_parquet(x).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Int64), box=c("defenders_in_box").cast(pl.Float64)).collect()
                 for s in range(2016, 2025) for x in glob.glob(RAW + f"participation/season={s}/*.parquet")])
P = plays.select("row", "game_id", "play_id", "season", "week", "posteam", "defteam", "play_type", "epa", *SIT).join(X_, on=["game_id", "play_id"], how="left").join(box, on=["game_id", "play_id"], how="left")
meta = on.group_by("pid", "season", "side").agg(n=pl.len(), grp=c("grp").first(), team=c("team").mode().first())
ros = pl.concat([pl.scan_parquet(x).select(c("season").cast(pl.Int32), pid="gsis_id", pos="position", dcp="depth_chart_position", yx=c("years_exp").cast(pl.Int32)).collect() for s in range(2016, 2025) for x in glob.glob(RAW + f"weekly_rosters/season={s}/*.parquet")])
ros = ros.drop_nulls("pid").group_by("pid", "season").agg(c("pos").mode().first(), c("dcp").mode().first(), c("yx").max())


def carry(F, a, b, lag, nmin=200, nb=2000):
    """r of season s with s+lag for columns a and b (player-seasons with n >= nmin both); b minus a, 90% resampled by player; movers apart."""
    X = F.join(F.select("pid", season=c("season") - lag, a2=c(a), b2=c(b), n2=c("n"), team2=c("team")), on=["pid", "season"]).filter((c("n") >= nmin) & (c("n2") >= nmin)).drop_nulls([a, b, "a2", "b2"])
    def rr(d):
        return np.corrcoef(d[a], d["a2"])[0, 1], np.corrcoef(d[b], d["b2"])[0, 1]
    ids = X["pid"].unique().to_numpy(); grp = {p: i for i, p in enumerate(ids)}; gi = np.array([grp[p] for p in X["pid"]])
    idx = [np.where(gi == k)[0] for k in range(len(ids))]
    A, B, A2, B2 = (X[k].to_numpy() for k in (a, b, "a2", "b2"))
    bs = []
    for _ in range(nb):
        s_ = np.concatenate([idx[k] for k in rng.integers(0, len(ids), len(ids))])
        bs.append(np.corrcoef(B[s_], B2[s_])[0, 1] - np.corrcoef(A[s_], A2[s_])[0, 1])
    ra, rb = rr(X); mv = X.filter(c("team") != c("team2"))
    rm = rr(mv) if mv.height > 15 else (np.nan, np.nan)
    return dict(n=X.height, ra=ra, rb=rb, d=rb - ra, lo=ci(bs)[0], hi=ci(bs)[1], nm=mv.height, rma=rm[0], rmb=rm[1])


def say_carry(lab, r):
    out(f"  {lab}: {r['n']} pairs; raw/plain r {r['ra']:+.3f}, claim's r {r['rb']:+.3f}; difference {r['d']:+.3f} (90% {r['lo']:+.3f} to {r['hi']:+.3f}) -> {'holds' if r['lo'] > 0 else 'fails'}"
        f"; movers ({r['nm']}): {r['rma']:+.3f} against {r['rmb']:+.3f}")


def slope_boot(y, X, groups, k=1, nb=2000, w=None):
    """OLS coefficient k (column k of X, X has an intercept), 90% resampled by group."""
    w = np.ones(len(y)) if w is None else w
    def b(ix):
        sw = np.sqrt(w[ix]); return np.linalg.lstsq(X[ix] * sw[:, None], y[ix] * sw, rcond=None)[0][k]
    ug = np.unique(groups); idx = {g: np.where(groups == g)[0] for g in ug}
    bs = [b(np.concatenate([idx[g] for g in rng.choice(ug, len(ug))])) for _ in range(nb)]
    return b(np.arange(len(y))), ci(bs)


# ================================================================ the gate's pieces (gate WAR, VOE, units), cached
gf = CACHE / "gate_G.parquet"
if gf.exists():
    G = pl.read_parquet(gf)
else:
    tq = P.filter(c("qb_dropback") == 1).select("season", pid="passer_player_id", epa="epa")
    tr = P.filter(c("qb_dropback") != 1).select("season", pid="rusher_player_id", epa="epa")
    tt = P.filter(c("qb_dropback") == 1).select("season", pid="receiver_player_id", epa="epa")
    tch = []
    for g, T in (("QB", tq), ("RB", tr), ("WR", tt), ("TE", tt)):
        tch.append(T.drop_nulls("pid").group_by("pid", "season").agg(k=pl.len(), e=c("epa").mean()).join(meta.filter((c("side") == "o") & (c("grp") == g)), on=["pid", "season"]))
    TC = pl.concat(tch)
    rp = TC.filter(c("k") >= 50).group_by("season", "grp").agg(rp=c("e").quantile(0.25))
    TC = TC.join(rp, on=["season", "grp"]).with_columns(rate=(c("e") - c("rp")) * c("k") / c("n")).select("pid", "season", "side", "rate")
    pm = []
    for s in range(2016, 2025):
        one = fit(plays, on, [s]).with_columns(season=pl.lit(s, pl.Int32))
        pool = fit(plays, on, [x for x in (s - 2, s - 1, s) if x >= 2016]).with_columns(season=pl.lit(s, pl.Int32))
        pm.append(one.join(meta.filter(c("grp").is_in(["OL", "DL"])), on=["pid", "season", "side"]).select("pid", "season", "side", rate="value"))
        pm.append(pool.drop("plays").join(meta.filter(c("grp").is_in(["LB", "DB"])), on=["pid", "season", "side"]).select("pid", "season", "side", rate="value"))
        out(f"  ridge fits for {s} done")
    G = pl.concat([TC, *pm], how="vertical_relaxed").join(meta.select("pid", "season", "side", "grp"), on=["pid", "season", "side"]).with_columns(g=c("rate") - c("rate").mean().over("season", "grp")).select("pid", "season", "side", "g")
    G.write_parquet(gf)
V = voe_values(on).with_columns(v=c("own") / c("plays")).with_columns(v=c("v") - c("v").mean().over("season", "grp")).select("pid", "season", "side", "v")
cell = on.group_by("pid", "season", "side", "team").agg(n=pl.len())
un = pl.concat([plays.group_by(team="posteam", season="season").agg(N=pl.len(), uv=c("epa").mean()).with_columns(side=pl.lit("o")),
                plays.group_by(team="defteam", season="season").agg(N=pl.len(), uv=-c("epa").mean()).with_columns(side=pl.lit("d"))])
cell = cell.join(un.select("team", "season", "side", "N"), on=["team", "season", "side"]).with_columns(sh=c("n") / c("N"))
mainS = cell.sort("n", descending=True).unique(["pid", "season", "side"], keep="first").select("pid", "side", sh0="sh", season=c("season") + 1)
cell = cell.join(mainS, on=["pid", "season", "side"], how="left").with_columns(c("sh0").fill_null(0))


def project(Rt, col):
    """Roster projection of a rate frame (pid, season, side, col): last season's rate times this season's share (and times last season's share, known pre-kickoff)."""
    prev = Rt.select("pid", "side", x=c(col), season=c("season") + 1)
    return cell.join(prev, on=["pid", "season", "side"], how="left").with_columns(c("x").fill_null(0)).group_by("team", "season", "side").agg(X=(c("x") * c("sh")).sum(), X0=(c("x") * c("sh0")).sum())


D = un.join(project(G, "g").rename({"X": "Pg", "X0": "Pg0"}), on=["team", "season", "side"]).join(project(V, "v").rename({"X": "Pv", "X0": "Pv0"}), on=["team", "season", "side"])
D = D.join(un.select("team", "side", uv0="uv", season=c("season") + 1), on=["team", "season", "side"]).filter(c("season") >= 2017)


def partial(D_, y, base, add, nb=2000):
    def pr(d):
        Xb = np.column_stack([np.ones(d.height), (d["side"] == "o").to_numpy().astype(float)] + [d[b].to_numpy() for b in base])
        ry = d[y].to_numpy() - Xb @ np.linalg.lstsq(Xb, d[y].to_numpy(), rcond=None)[0]
        ra = d[add].to_numpy() - Xb @ np.linalg.lstsq(Xb, d[add].to_numpy(), rcond=None)[0]
        return np.corrcoef(ry, ra)[0, 1]
    teams = D_["team"].unique().to_list(); parts = {t: D_.filter(c("team") == t) for t in teams}
    bs = [pr(pl.concat([parts[t] for t in rng.choice(teams, len(teams))])) for _ in range(nb)]
    return pr(D_), ci(bs)


def pays(lab, Rt, col, side):
    """The pays rule: the claim's projection adds to the unit's last value, VOE's and gate WAR's projections."""
    Rt = Rt.with_columns((c(col) - c(col).mean().over("season")).alias(col))
    Dx = D.filter(c("side") == side).join(project(Rt, col), on=["team", "season", "side"])
    r_, (lo, hi) = partial(Dx, "uv", ["uv0", "Pv", "Pg"], "X")
    r0, (lo0, hi0) = partial(Dx, "uv", ["uv0", "Pv0", "Pg0"], "X0", 1000)
    rv, _ = partial(Dx, "uv", ["uv0", "Pv"], "X", 200)
    out(f"  PAYS {lab}: beyond the gate's best, partial r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f}) -> {'pays' if lo > 0 else 'does not pay'}; given VOE only {rv:+.3f}; pre-kickoff shares {r0:+.3f} ({lo0:+.3f} to {hi0:+.3f})")


out(f"gate frame: {D.height} unit-transitions")

# ================================================================ receivers' targets
T = P.filter((c("qb_dropback") == 1) & c("receiver_player_id").is_not_null()).select("season", "week", "game_id", "posteam", "defteam", "epa", qb="passer_player_id", pid="receiver_player_id")
rec = meta.filter((c("side") == "o") & c("grp").is_in(["WR", "TE"])).select("pid", "season", "n", "grp", "team")
pc = T.group_by("pid", "season", "posteam").agg(k=pl.len(), tot=c("epa").sum())
tm = T.join(rec.select("pid", "season"), on=["pid", "season"]).group_by("season", "posteam").agg(K=pl.len(), TOT=c("epa").sum())
pc = pc.join(tm, on=["season", "posteam"]).with_columns(mate=(c("TOT") - c("tot")) / (c("K") - c("k")))
RC = pc.group_by("pid", "season").agg(k=c("k").sum(), e=c("tot").sum() / c("k").sum(), mate=(c("mate") * c("k")).sum() / c("k").sum()).with_columns(rel=c("e") - c("mate"))
RC = RC.join(rec, on=["pid", "season"])

out("\n== H251: a receiver's value over his teammates carries better than his own (s against s+3) ==")
r251 = carry(RC.filter(c("k") >= 20), "e", "rel", 3)
say_carry("EPA a target (raw) against over-teammates", r251)
say_carry("  same at s+1 (reported)", carry(RC.filter(c("k") >= 20), "e", "rel", 1, nb=500))


def rec_reader(F, col):
    rp = F.filter(c("k") >= 50).group_by("season", "grp").agg(rp=c(col).quantile(0.25))
    return F.join(rp, on=["season", "grp"]).with_columns(x=(c(col) - c("rp")) * c("k") / c("n"), side=pl.lit("o")).select("pid", "season", "side", "x")


pays("H251 receivers over teammates (WR, TE)", rec_reader(RC, "rel"), "x", "o")
pays("  (control: the raw receiver reader, same build)", rec_reader(RC, "e"), "x", "o")

# ================================================================ QB quality on throws to others
qs = T.group_by("qb", "season").agg(qn=pl.len(), qt=c("epa").sum())
qp = T.group_by("qb", "pid", "season").agg(pn=pl.len(), pt=c("epa").sum())
qp = qp.join(qs, on=["qb", "season"]).with_columns(qx=(c("qt") - c("pt")) / (c("qn") - c("pn")))
main = qp.sort("pn", descending=True).unique(["pid", "season"], keep="first").select("pid", "season", mqb="qb", mq="qx")
out("\n== I819: a receiver's value is partly his QB's (his change in EPA a target when his main QB changes) ==")
Y = RC.join(main, on=["pid", "season"]).filter(c("k") >= 30)
Y2 = Y.join(Y.select("pid", season=c("season") - 1, e2="e", mqb2="mqb", mq2="mq"), on=["pid", "season"]).with_columns(de=c("e2") - c("e"), dq=c("mq2") - c("mq"))
Y2 = Y2.drop_nulls(["de", "dq"]).filter(c("dq").is_finite())
chg, stay = Y2.filter(c("mqb") != c("mqb2")), Y2.filter(c("mqb") == c("mqb2"))
for lab, d in (("main QB changed", chg), ("same QB (reported)", stay)):
    X = np.column_stack([np.ones(d.height), d["dq"].to_numpy()])
    b, (lo, hi) = slope_boot(d["de"].to_numpy(), X, d["pid"].to_numpy())
    out(f"  {lab}: {d.height} receiver transitions; slope of his change on the QB change {b:+.3f} (90% {lo:+.3f} to {hi:+.3f}); r {np.corrcoef(d['de'], d['dq'])[0, 1]:+.3f}" + (f" -> {'holds' if lo > 0 else 'fails'}" if 'changed' in lab else ""))
X = np.column_stack([np.ones(chg.height), chg["dq"].to_numpy()])
bp, _ = slope_boot(chg["de"].to_numpy() + 0.5 * chg["dq"].to_numpy(), X, chg["pid"].to_numpy(), nb=200)
bn, _ = slope_boot(rng.permutation(chg["de"].to_numpy()), X, chg["pid"].to_numpy(), nb=200)
out(f"  W37: planted +0.5 share of the QB change -> slope {bp:+.3f} (should be about the real slope + 0.5); changes shuffled -> {bn:+.3f} (about 0)")
# reader: EPA a target minus b x his main QB's quality, b from transitions before the season (W27)
YY = Y.with_columns(adj=pl.lit(None, pl.Float64))
parts = []
for s in range(2016, 2025):
    tr = chg.filter(c("season") + 1 < s)
    b = 0.0 if tr.height < 30 else float(np.polyfit(tr["dq"].to_numpy(), tr["de"].to_numpy(), 1)[0])
    parts.append(RC.filter(c("season") == s).join(main, on=["pid", "season"], how="left").with_columns(adj=c("e") - b * c("mq").fill_nan(None).fill_null(0)))  # NaN guard added on the rerun (a QB whose only receiver was this one)
pays("I819 receivers net of their QB", rec_reader(pl.concat(parts), "adj"), "x", "o")

# ================================================================ H249: seasons together
out("\n== H249: a QB plays better with playmakers he has a long history with ==")
pr_ = qp.filter(c("pn") >= 20).join(rec.select("pid", "season"), on=["pid", "season"]).sort("season")
pr_ = pr_.with_columns(ten=c("season").cum_count().over("qb", "pid")).with_columns(e=c("pt") / c("pn")).join(ros.select("pid", "season", "yx"), on=["pid", "season"], how="left").drop_nulls(["yx", "qx"])
pr_ = pr_.filter(c("qx").is_finite()).with_columns(yx=c("yx").clip(0, 10))
nrec = pr_.group_by("pid").agg(nq=c("qb").n_unique()).filter(c("nq") >= 2)
out(f"  pair-seasons with 20+ targets: {pr_.height}; receivers with 2+ QBs (who identify it): {nrec.height}; seasons together: " + ", ".join(f"{t}: {k}" for t, k in pr_.group_by("ten").len().sort("ten").rows()))


def tenure_fit(F, plant=0.0, nb=1000):
    y = F["e"].to_numpy() + plant * F["ten"].to_numpy(); w = F["pn"].to_numpy().astype(float)
    ex = np.column_stack([(F["yx"].to_numpy() == k).astype(float) for k in range(1, 11)])
    Z = np.column_stack([F["ten"].to_numpy().astype(float), F["qx"].to_numpy(), ex])
    g = F["pid"].to_numpy(); ug, gi = np.unique(g, return_inverse=True)
    def dm(A):
        sw = np.bincount(gi, weights=w); m = np.stack([np.bincount(gi, weights=A[:, j] * w) / sw for j in range(A.shape[1])], 1) if A.ndim > 1 else np.bincount(gi, weights=A * w) / sw
        return A - m[gi]
    yd, Zd = dm(y), dm(Z)
    X = np.column_stack([np.zeros(len(yd)), Zd])
    return slope_boot(yd, X, g, k=1, nb=nb, w=w)


b, (lo, hi) = tenure_fit(pr_)
out(f"  EPA a target per season together (receiver held, experience curve, QB's quality on others): {b:+.4f} (90% {lo:+.4f} to {hi:+.4f}) -> {'holds' if lo > 0 else 'fails'}")
bp, _ = tenure_fit(pr_, plant=0.05, nb=100)
bn, _ = tenure_fit(pr_.with_columns(ten=pl.Series(rng.permutation(pr_["ten"].to_numpy()))), nb=100)
out(f"  W37: planted +0.05 a season -> {bp:+.4f} (about real + 0.05); seasons together shuffled -> {bn:+.4f} (about 0)")

# ================================================================ H253: run side over the line's average
out("\n== H253: run blocking carries when run EPA is credited to the run's side, over the line's average (s against s+3) ==")
R = P.filter((c("play_type") == "run") & (c("qb_dropback").fill_null(0) == 0) & c("run_location").is_not_null())
R = R.with_columns(c("shotgun").fill_null(0), l_mid=(c("run_location") == "middle").cast(pl.Float64), g_end=(c("run_gap") == "end").cast(pl.Float64), g_tackle=(c("run_gap") == "tackle").cast(pl.Float64))
FE = [*SIT, "shotgun", "l_mid", "g_end", "g_tackle", "box"]
Xr = R.select([c(f).cast(pl.Float64).fill_null(c(f).cast(pl.Float64).mean()).fill_nan(0) for f in FE]).to_numpy(); yr = R["epa"].to_numpy(); sr = R["season"].to_numpy(); pr = np.zeros(len(yr))
for s in range(2016, 2025):
    tr = sr < s if s > 2016 else sr == 2016
    sc = StandardScaler().fit(Xr[tr]); pr[sr == s] = LinearRegression().fit(sc.transform(Xr[tr]), yr[tr]).predict(sc.transform(Xr[sr == s]))
R = R.with_columns(eoe=pl.Series(yr - pr))
lineavg = R.group_by("posteam", "season").agg(lavg=c("eoe").mean()).rename({"posteam": "team"})
dc = pl.concat([pl.read_parquet(x).select(c("season").cast(pl.Int32), team=c("club_code").cast(pl.Utf8), pid=c("gsis_id").cast(pl.Utf8), slot=c("depth_position").cast(pl.Utf8))
                for s in range(2016, 2025) for x in glob.glob(RAW + f"depth_charts/season={s}/*.parquet")]).with_columns(c("team").replace(FR)).filter(c("slot").is_in(["LT", "LG", "C", "RG", "RT"]))
slot = dc.group_by("season", "team", "pid").agg(c("slot").mode().first())
NEAR = {"left": ["LT", "LG"], "middle": ["LG", "C", "RG"], "right": ["RG", "RT"]}
near = pl.lit(False)
for loc, ss in NEAR.items():
    near = near | ((c("run_location") == loc) & c("slot").is_in(ss))
OL = on.filter((c("side") == "o") & (c("grp") == "OL")).join(R.select("row", "run_location", "eoe"), on="row").join(slot, on=["season", "team", "pid"]).with_columns(near=near)
planted = set(rng.choice(OL["pid"].unique().to_numpy(), OL["pid"].n_unique() // 3, replace=False).tolist())


def side_credit(O_, plant=False):
    if plant:
        O_ = O_.with_columns(eoe=c("eoe") + pl.when(c("pid").is_in(list(planted)) & c("near")).then(0.1).otherwise(0.0))
    s_ = O_.group_by("pid", "season").agg(team=c("team").mode().first(), nr=c("near").sum(), tow=c("eoe").filter(c("near")).mean(), all_=c("eoe").mean())
    return s_.join(lineavg, on=["team", "season"]).with_columns(over=c("tow") - c("lavg")).join(meta.filter(c("side") == "o").select("pid", "season", "n"), on=["pid", "season"])


S3 = side_credit(OL).filter(c("nr") >= 50)
say_carry("all his runs' EPA over expected (plain) against toward his side over the line's average", carry(S3, "all_", "over", 3))
r3 = carry(S3, "all_", "over", 3, nb=10)
out(f"  the claim's own carry, s against s+3: r {r3['rb']:+.3f}; its interval:")
X3 = S3.join(S3.select("pid", season=c("season") - 3, o2="over", n2="n"), on=["pid", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).drop_nulls(["over", "o2"])
ids = X3["pid"].to_numpy(); ug = np.unique(ids); ix = {u: np.where(ids == u)[0] for u in ug}
o1, o2 = X3["over"].to_numpy(), X3["o2"].to_numpy()
bs = [np.corrcoef(o1[s_], o2[s_])[0, 1] for s_ in (np.concatenate([ix[u] for u in rng.choice(ug, len(ug))]) for _ in range(2000))]
out(f"    r {np.corrcoef(o1, o2)[0, 1]:+.3f} (90% {ci(bs)[0]:+.3f} to {ci(bs)[1]:+.3f}) over {X3.height} pairs -> {'holds' if ci(bs)[0] > 0 else 'fails'}")
Sp = side_credit(OL, plant=True).filter(c("nr") >= 50)
Xp = Sp.join(Sp.select("pid", season=c("season") - 3, o2="over", n2="n"), on=["pid", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).drop_nulls(["over", "o2"])
out(f"  W37: +0.1 on runs toward a third of linemen -> r {np.corrcoef(Xp['over'], Xp['o2'])[0, 1]:+.3f} (should rise clearly)")
pays("H253 linemen by run side over the line's average", side_credit(OL).with_columns(x=c("over") * c("nr") / c("n"), side=pl.lit("o")).select("pid", "season", "side", "x"), "x", "o")

# ================================================================ I820 and I824: rushers
out("\n== I820: pass rushers are worth their hits, not their sacks (s to s+1) ==")
dbk = P.filter(c("qb_dropback") == 1)
ids_ = []
for col in ("qb_hit_1_player_id", "qb_hit_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id"):
    ids_.append(dbk.select("row", pid=c(col)).drop_nulls())
hs = pl.concat(ids_).unique()
sk = pl.concat([dbk.select("row", pid="sack_player_id", w=pl.lit(1.0)), dbk.select("row", pid="half_sack_1_player_id", w=pl.lit(0.5)), dbk.select("row", pid="half_sack_2_player_id", w=pl.lit(0.5))]).drop_nulls("pid")
rush = on.filter((c("side") == "d") & c("grp").is_in(["DL", "LB"])).join(dbk.select("row"), on="row")
RS = rush.group_by("pid", "season").agg(ps=pl.len(), team=c("team").mode().first(), grp=c("grp").first())
RS = RS.join(hs.join(rush.select("row", "pid", "season"), on=["row", "pid"]).group_by("pid", "season").agg(nh=pl.len()), on=["pid", "season"], how="left")
RS = RS.join(sk.join(rush.select("row", "pid", "season"), on=["row", "pid"]).group_by("pid", "season").agg(ns=c("w").sum()), on=["pid", "season"], how="left")
RS = RS.with_columns(c("nh").fill_null(0), c("ns").fill_null(0)).with_columns(hr=c("nh") / c("ps"), sr=c("ns") / c("ps"), n=c("ps"))
for g in ("DL", "LB", None):
    F = RS if g is None else RS.filter(c("grp") == g)
    say_carry(f"{g or 'DL and LB'}: sacks a pass snap against hits-or-sacks a pass snap", carry(F, "sr", "hr", 1))
pays("I820 rushers by hits-or-sacks a pass snap (DL, LB)", RS.with_columns(x=(c("hr") - c("hr").mean().over("season", "grp")) * c("ps") / c("n"), side=pl.lit("d")).select("pid", "season", "side", "x"), "x", "d")

out("\n== I824: coverage lifts the pass rush (a rusher's hits-or-sacks rate on his team's coverage quality, his own last rate held) ==")
dbg = G.join(meta.filter(c("grp") == "DB").select("pid", "season", "side"), on=["pid", "season", "side"])
cov = project(dbg, "g").filter(c("side") == "d").select("team", "season", cov="X")
I4 = RS.filter(c("ps") >= 200).join(cov, on=["team", "season"]).join(RS.filter(c("ps") >= 200).select("pid", hr0="hr", season=c("season") + 1), on=["pid", "season"]).drop_nulls(["cov", "hr0"])
covz = (I4["cov"] - I4["cov"].mean()) / I4["cov"].std()
X = np.column_stack([np.ones(I4.height), covz.to_numpy(), I4["hr0"].to_numpy()])
b, (lo, hi) = slope_boot(I4["hr"].to_numpy(), X, I4["team"].to_numpy())
out(f"  {I4.height} rusher-seasons (200+ pass snaps both); hits-or-sacks a snap per sd of coverage quality {b:+.4f} (90% {lo:+.4f} to {hi:+.4f}); mean rate {I4['hr'].mean():.4f} -> {'holds' if lo > 0 else 'fails'}")
bp, _ = slope_boot(I4["hr"].to_numpy() + 0.004 * covz.to_numpy(), X, I4["team"].to_numpy(), nb=200)
bn, _ = slope_boot(rng.permutation(I4["hr"].to_numpy()), X, I4["team"].to_numpy(), nb=200)
out(f"  W37: planted +0.004 per sd -> {bp:+.4f} (about real + 0.004); rates shuffled -> {bn:+.4f} (about 0 after the last-rate term)")
covall = RS.join(cov, on=["team", "season"], how="left").with_columns(c("cov").fill_null(0))
parts = []
for s in range(2017, 2025):
    tr = I4.filter(c("season") < s)
    bb = 0.0 if tr.height < 50 else float(np.linalg.lstsq(np.column_stack([np.ones(tr.height), tr["cov"].to_numpy(), tr["hr0"].to_numpy()]), tr["hr"].to_numpy(), rcond=None)[0][1])
    parts.append(covall.filter(c("season") == s).with_columns(adj=c("hr") - bb * c("cov")))
parts.append(covall.filter(c("season") == 2016).with_columns(adj=c("hr")))
pays("I824 rushers' rate net of their coverage (DL, LB)", pl.concat(parts).with_columns(x=(c("adj") - c("adj").mean().over("season", "grp")) * c("ps") / c("n"), side=pl.lit("d")).select("pid", "season", "side", "x"), "x", "d")

# ================================================================ H250 simple: the top receiver against a top corner
out("\n== H250 (simple): opposing coaches counter stars: the top receiver's share against a defense with a top corner ==")
tg = T.group_by("pid", "game_id", "season", "posteam", "defteam").agg(kg=pl.len(), eg=c("epa").sum())
team_g = T.group_by("game_id", "posteam").agg(Kg=pl.len(), EPg=c("epa").mean(), Dbg=pl.len())
seasonk = T.group_by("pid", "season", "posteam").agg(ks=pl.len())
teamk = T.group_by("season", "posteam").agg(Ks=pl.len())
top = seasonk.join(teamk, on=["season", "posteam"]).with_columns(shs=c("ks") / c("Ks")).sort("shs", descending=True).unique(["season", "posteam"], keep="first").select("season", "posteam", top="pid")
gp = on.filter(c("side") == "o").group_by("pid", "game_id").agg(np_=pl.len())
TG = top.join(team_g.join(P.select("game_id", "season", "posteam", "defteam").unique(), on=["game_id", "posteam"]), on=["season", "posteam"])
TG = TG.join(gp, left_on=["top", "game_id"], right_on=["pid", "game_id"]).join(tg.select("pid", "game_id", "kg"), left_on=["top", "game_id"], right_on=["pid", "game_id"], how="left").with_columns(c("kg").fill_null(0))
TG = TG.join(seasonk.rename({"pid": "top"}), on=["top", "season", "posteam"]).join(teamk, on=["season", "posteam"])
TG = TG.with_columns(gsh=c("kg") / c("Kg"), ush=(c("ks") - c("kg")) / (c("Ks") - c("Kg"))).with_columns(dsh=c("gsh") - c("ush"))
cb = ros.filter(c("dcp") == "CB").select("pid", "season")  # fixed after the first run: rosters say DB; the depth-chart position says CB
cbv = G.join(meta.select("pid", "season", "side", "n"), on=["pid", "season", "side"]).filter(c("side") == "d").join(cb, on=["pid", "season"]).filter(c("n") >= 300)
thr = cbv.group_by("season").agg(t=c("g").quantile(0.9))
topcb = cbv.join(thr, on="season").filter(c("g") >= c("t")).select("pid", season=c("season") + 1)
dg = on.filter(c("side") == "d").group_by("pid", "game_id", "season", "team").agg(k=pl.len())
dN = plays.group_by("game_id", "defteam").agg(Nd=pl.len())
hasTop = dg.join(topcb, on=["pid", "season"]).join(dN, left_on=["game_id", "team"], right_on=["game_id", "defteam"]).filter(c("k") >= 0.5 * c("Nd")).select("game_id", defteam="team").unique().with_columns(tc=pl.lit(1.0))
dq = P.filter(c("qb_dropback") == 1).group_by("defteam", "season").agg(dq=c("epa").mean())
oq = P.filter(c("qb_dropback") == 1).group_by("posteam", "season").agg(oq=c("epa").mean())
H5 = TG.filter(c("season") >= 2017).join(hasTop, on=["game_id", "defteam"], how="left").with_columns(c("tc").fill_null(0.0)).join(dq, on=["defteam", "season"]).join(oq, on=["posteam", "season"]).drop_nulls(["dsh"])
out(f"  {H5.height} top-receiver games (he was on the field), {int(H5['tc'].sum())} against a top corner")
X = np.column_stack([np.ones(H5.height), H5["tc"].to_numpy(), H5["dq"].to_numpy()])
b, (lo, hi) = slope_boot(H5["dsh"].to_numpy(), X, H5["defteam"].to_numpy())
out(f"  top receiver's game share less his usual, against a top corner: {b * 100:+.2f} points (90% {lo * 100:+.2f} to {hi * 100:+.2f}) -> {'holds' if hi < 0 else 'fails'}")
bp, _ = slope_boot(H5["dsh"].to_numpy() - 0.02 * H5["tc"].to_numpy(), X, H5["defteam"].to_numpy(), nb=200)
bn, _ = slope_boot(H5["dsh"].to_numpy(), np.column_stack([np.ones(H5.height), rng.permutation(H5["tc"].to_numpy()), H5["dq"].to_numpy()]), H5["defteam"].to_numpy(), nb=200)
out(f"  W37: planted -2 points -> {bp * 100:+.2f} (about real - 2); top corner shuffled -> {bn * 100:+.2f} (about 0)")
X = np.column_stack([np.ones(H5.height), H5["tc"].to_numpy(), H5["dq"].to_numpy(), H5["oq"].to_numpy()])
b, (lo, hi) = slope_boot(H5["EPg"].to_numpy(), X, H5["defteam"].to_numpy(), nb=1000)
out(f"  W32's outcome below: the offense's EPA a target that game against a top corner (its own and the defense's season levels held): {b:+.3f} (90% {lo:+.3f} to {hi:+.3f})")

# ---------------------------------------------------------------- appended after reading the run (no earlier number changes)
out("\n== appended: I820's obvious-input check (the team's own hits-or-sacks rate last season) and its seasons ==")
tr_ = dbk.join(hs.select("row").unique().with_columns(h=pl.lit(1.0)), on="row", how="left").with_columns(c("h").fill_null(0)).group_by(team="defteam", season="season").agg(th=c("h").mean())
Rx = RS.with_columns(x=(c("hr") - c("hr").mean().over("season", "grp")) * c("ps") / c("n"), side=pl.lit("d")).select("pid", "season", "side", "x")
Rx = Rx.with_columns(c("x") - c("x").mean().over("season"))
Dx = D.filter(c("side") == "d").join(project(Rx, "x"), on=["team", "season", "side"]).join(tr_.select("team", th0="th", season=c("season") + 1), on=["team", "season"])
r_, (lo, hi) = partial(Dx, "uv", ["uv0", "Pv", "Pg", "th0"], "X")
out(f"  rushers' projection beyond the gate's best AND the team's own last-season hits-or-sacks rate: partial r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f})")
r_, (lo, hi) = partial(Dx, "uv", ["uv0", "Pv", "Pg"], "th0")
out(f"  the team's own last rate alone, beyond the gate's best: {r_:+.3f} ({lo:+.3f} to {hi:+.3f})")
for s_ in range(2017, 2025):
    d_ = Dx.filter(c("season") == s_)
    Xb = np.column_stack([np.ones(d_.height), d_["uv0"].to_numpy(), d_["Pv"].to_numpy(), d_["Pg"].to_numpy()])
    ry = d_["uv"].to_numpy() - Xb @ np.linalg.lstsq(Xb, d_["uv"].to_numpy(), rcond=None)[0]; ra = d_["X"].to_numpy() - Xb @ np.linalg.lstsq(Xb, d_["X"].to_numpy(), rcond=None)[0]
    out(f"    {s_}: partial r {np.corrcoef(ry, ra)[0, 1]:+.2f}")
Dp = Dx.with_columns(uv=c("uv") + 0.3 * Dx["uv"].std() * (c("X") - c("X").mean()) / c("X").std())
out(f"  W37: planted +0.3 sd -> {partial(Dp, 'uv', ['uv0', 'Pv', 'Pg'], 'X', 200)[0]:+.3f}; shuffled -> {partial(Dx.with_columns(X=c('X').shuffle(seed=5)), 'uv', ['uv0', 'Pv', 'Pg'], 'X', 200)[0]:+.3f}")
