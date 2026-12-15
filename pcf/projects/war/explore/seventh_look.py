# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's seventh look (2026-12-14): V (a synthetic league tuned to the real one), W (the causal loop: the same
league with a slump before absences) and U (the credit policy: a symbolic split rule learned on transfer).
The plan and pass rules were committed before this ran (24c9256, BRIEF.md).
Run from pcf/:  python -u projects/war/explore/seventh_look.py > projects/war/explore/seventh_look.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl

from common import GROUPS, RAW, c, ci, fit, load, out, voe_values

rng = np.random.default_rng(20261220)
pbp, plays, on = load()
plays = plays.sort("row"); assert (plays["row"].to_numpy() == np.arange(plays.height)).all()
NP = plays.height
NAMED = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id", "tackle_with_assist_1_player_id", "tackle_with_assist_2_player_id",
         "pass_defense_1_player_id", "pass_defense_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id",
         "interception_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id", "forced_fumble_player_1_player_id", "forced_fumble_player_2_player_id"]
X_ = pl.concat([pl.scan_parquet(x).select("game_id", c("play_id").cast(pl.Int64), "qb_dropback", "shotgun", "air_yards", "down", "passer_player_id", "receiver_player_id", "rusher_player_id", *NAMED).collect()
                for s in range(2016, 2025) for x in glob.glob(RAW + f"pbp/season={s}/*.parquet")], how="vertical_relaxed")
P = plays.select("row", "game_id", "play_id", "season", "week", "posteam", "defteam", "epa").join(X_, on=["game_id", "play_id"], how="left").sort("row")
assert P.height == NP
named = P.select("row", nm=pl.concat_list(NAMED)).explode("nm").drop_nulls().unique().with_columns(isn=pl.lit(True))
db = (P["qb_dropback"].fill_null(0) == 1).to_numpy(); sg_ = (P["shotgun"].fill_null(0) == 1).to_numpy(); deep = (P["air_yards"].fill_null(0) >= 15).to_numpy() & db
late = (P["down"].fill_null(1) >= 3).to_numpy()
EPA = P["epa"].to_numpy().astype(float); SEA = P["season"].to_numpy(); WEEK = P["week"].to_numpy()

# player-plays with roles
B = on.filter(c("grp").is_not_null()).join(P.select("row", "passer_player_id", "receiver_player_id", "rusher_player_id"), on="row")
B = B.join(named, left_on=["row", "pid"], right_on=["row", "nm"], how="left").with_columns(c("isn").fill_null(False))
B = B.with_columns(role=pl.when(c("side") == "o").then(
    pl.when((c("pid") == c("passer_player_id"))).then(pl.lit("passer")).when(c("pid") == c("receiver_player_id")).then(pl.lit("target"))
    .when(c("pid") == c("rusher_player_id")).then(pl.lit("rusher")).when(c("grp") == "OL").then(pl.lit("OL")).otherwise(pl.lit("other_o")))
    .otherwise(pl.when(c("isn")).then(pl.lit("named_d")).when(c("grp").is_in(["DL", "LB", "DB"])).then(c("grp")).otherwise(pl.lit("other_d")))).drop("passer_player_id", "receiver_player_id", "rusher_player_id", "isn")
ROLES = ["passer", "target", "rusher", "OL", "other_o", "named_d", "DL", "LB", "DB", "other_d"]
B = B.with_columns(rc=c("role").replace_strict({r: k for k, r in enumerate(ROLES)}, return_dtype=pl.Int64), gc=c("grp").replace_strict({g: k for k, g in enumerate(GROUPS)}, return_dtype=pl.Int64))
PIDS = B["pid"].unique().sort().to_list(); PI = {p: k for k, p in enumerate(PIDS)}
B = B.with_columns(pc=c("pid").replace_strict(PI, return_dtype=pl.Int64))
row = B["row"].to_numpy(); sgn = np.where(B["side"].to_numpy() == "o", 1.0, -1.0); rc = B["rc"].to_numpy(); gc = B["gc"].to_numpy(); pc = B["pc"].to_numpy()
bsea = B["season"].to_numpy(); bweek = B["week"].to_numpy(); bdb = db[row]
isnamed = ((rc == 0) & (gc == 0) & bdb) | ((rc == 2) & (gc == 1)) | ((rc == 1) & np.isin(gc, [2, 3]))
gmode = B.group_by("pc").agg(c("gc").mode().first()).sort("pc")["gc"].to_numpy()
out(f"player-plays {len(row):,}; players {len(PIDS):,}; plays {NP:,}")

# units (team-season-side) and player-season-team cells
B = B.with_columns(uk=c("team") + ":" + c("season").cast(pl.Utf8) + ":" + c("side"))
UK = B["uk"].unique().sort().to_list(); UI = {u: k for k, u in enumerate(UK)}
B = B.with_columns(uc=c("uk").replace_strict(UI, return_dtype=pl.Int64), pk=c("pid") + "|" + c("uk"))
PK = B["pk"].unique().sort().to_list(); PKI = {u: k for k, u in enumerate(PK)}
B = B.with_columns(pst=c("pk").replace_strict(PKI, return_dtype=pl.Int64))
uc = B["uc"].to_numpy(); pst = B["pst"].to_numpy()
# each play's offense and defense unit codes
pu = B.group_by("row", "side").agg(c("uc").first()).sort("row")
uo = np.full(NP, -1); ud = np.full(NP, -1)
x = pu.filter(c("side") == "o"); uo[x["row"].to_numpy()] = x["uc"].to_numpy()
x = pu.filter(c("side") == "d"); ud[x["row"].to_numpy()] = x["uc"].to_numpy()
ok_play = (uo >= 0) & (ud >= 0)
NU = len(UK); NPK = len(PK)
PKT = pl.DataFrame({"pk": PK}).with_columns(pid=c("pk").str.split("|").list.get(0), team=c("pk").str.split("|").list.get(1).str.split(":").list.get(0),
                                             season=c("pk").str.split("|").list.get(1).str.split(":").list.get(1).cast(pl.Int32), side=c("pk").str.split("|").list.get(1).str.split(":").list.get(2)).with_row_index("pst")
PKT = PKT.with_columns(gc=pl.Series(gmode[[PI[p] for p in PKT["pid"].to_list()]]), n=pl.Series(np.bincount(pst, minlength=NPK)))
PKT = PKT.with_columns(grp=c("gc").map_elements(lambda k: GROUPS[k], return_dtype=pl.Utf8))
UKT = pl.DataFrame({"uk": UK}).with_columns(team=c("uk").str.split(":").list.get(0), season=c("uk").str.split(":").list.get(1).cast(pl.Int32), side=c("uk").str.split(":").list.get(2)).with_row_index("uc")
un = np.bincount(np.concatenate([uo[ok_play], ud[ok_play]]), minlength=NU)
ucode = PKT.join(UKT.select("uc", "team", "season", "side"), on=["team", "season", "side"], how="left").sort("pst")["uc"].to_numpy()


# ================================================================ the simple stats (same on real and synthetic plays)
def simple(y, half=None):
    """Per player-season: QB EPA a dropback, RB a carry, WR/TE a target; OL/DL/LB/DB on minus off. half: 'odd'/'even' weeks."""
    m = np.ones(len(row), bool) if half is None else ((bweek % 2 == 1) if half == "odd" else (bweek % 2 == 0))
    k = 2 if half else 1
    v = sgn * y[row]
    # named
    mm = m & isnamed
    key = pc[mm] * 16 + (bsea[mm] - 2016)
    n = np.bincount(key, minlength=len(PIDS) * 16); s = np.bincount(key, weights=v[mm], minlength=len(PIDS) * 16)
    idx = np.nonzero(n >= 50 / k)[0]
    A = pl.DataFrame({"pc": idx // 16, "season": (idx % 16 + 2016).astype(np.int32), "stat": s[idx] / n[idx], "n": n[idx]})
    A = A.with_columns(gc=pl.Series(gmode[A["pc"].to_numpy()])).filter(c("gc") <= 3)
    # on minus off, by the player's cell; the unit totals from plays in the same weeks
    pm = np.ones(NP, bool) if half is None else ((WEEK % 2 == 1) if half == "odd" else (WEEK % 2 == 0))
    pm = pm & ok_play
    us = np.bincount(np.concatenate([uo[pm], ud[pm]]), weights=np.concatenate([y[pm], -y[pm]]), minlength=NU)
    unn = np.bincount(np.concatenate([uo[pm], ud[pm]]), minlength=NU)
    mo = m & np.isin(gc, [4, 5, 6, 7])
    nn = np.bincount(pst[mo], minlength=NPK); ss = np.bincount(pst[mo], weights=v[mo], minlength=NPK)
    U_ = PKT.select("pst", "pid", "season", "gc", "team", "side").with_columns(n_on=pl.Series(nn), s_on=pl.Series(ss))
    U_ = U_.with_columns(n_u=pl.Series(unn[ucode]), s_u=pl.Series(us[ucode])).filter((c("gc") >= 4) & (c("n_on") >= 100 / k) & (c("n_u") - c("n_on") >= 50 / k))
    U_ = U_.with_columns(stat=c("s_on") / c("n_on") - (c("s_u") - c("s_on")) / (c("n_u") - c("n_on"))).sort("n_on", descending=True).unique(["pid", "season"], keep="first")
    U_ = U_.with_columns(pc=c("pid").replace_strict(PI, return_dtype=pl.Int64)).select("pc", "season", "stat", n="n_on", gc="gc")
    return pl.concat([A.select("pc", "season", "stat", "n", "gc"), U_.select("pc", c("season").cast(pl.Int32), "stat", c("n").cast(pl.Int64), c("gc"))], how="vertical_relaxed")


def corr_by(F, a, b, gcol="gc"):
    return {g: (np.corrcoef(q[a], q[b])[0, 1] if q.height >= 20 else np.nan) for g in range(8) if (q := F.filter(c(gcol) == g)) is not None}


def summary(y, boot=0):
    """Split-half r and carry r (s against s+3) by group; with boot, 90% intervals resampled by player."""
    S = simple(y); h = simple(y, "odd").join(simple(y, "even").select("pc", "season", s2="stat"), on=["pc", "season"])
    cr = S.join(S.select("pc", season=c("season") - 3, s2="stat"), on=["pc", "season"])
    res = {"split": corr_by(h, "stat", "s2"), "carry": corr_by(cr, "stat", "s2")}
    if boot:
        for nm_, F in (("split", h), ("carry", cr)):
            iv = {}
            for g in range(8):
                q = F.filter(c("gc") == g); a, b, p_ = q["stat"].to_numpy(), q["s2"].to_numpy(), q["pc"].to_numpy()
                up_, inv = np.unique(p_, return_inverse=True); bs = []
                for _ in range(boot):
                    w = np.bincount(rng.integers(0, len(up_), len(up_)), minlength=len(up_))[inv].astype(float)
                    bs.append(np.cov(a, b, aweights=w)[0, 1] / np.sqrt(np.cov(a, a, aweights=w)[0, 1] * np.cov(b, b, aweights=w)[0, 1]))
                iv[g] = ci(bs)
            res[nm_ + "_ci"] = iv
    return res, S


REAL, S_real = summary(EPA, boot=300)
out("\n== the real league: split-half r and carry r by group (90% resampled by player) ==")
for g in range(8):
    out(f"  {GROUPS[g]}: split {REAL['split'][g]:+.2f} ({REAL['split_ci'][g][0]:+.2f} to {REAL['split_ci'][g][1]:+.2f}); carry {REAL['carry'][g]:+.2f} ({REAL['carry_ci'][g][0]:+.2f} to {REAL['carry_ci'][g][1]:+.2f})")

# ================================================================ absences, the knockout slope and the slump (same on both)
gpl = B.group_by("pid", "pc", "side", "season", "team", "week", "gc").agg(n=pl.len(), game=c("row").first())
gpl = gpl.join(P.select(game=c("row"), game_id="game_id"), on="game", how="left").drop("game")
tgp = pl.concat([P.group_by(team="posteam", season="season", week="week").agg(tp=pl.len()).with_columns(side=pl.lit("o")), P.group_by(team="defteam", season="season", week="week").agg(tp=pl.len()).with_columns(side=pl.lit("d"))])
regs = gpl.select("pid", "pc", "side", "season", "team", "gc").unique()
grid = tgp.join(regs, on=["season", "team", "side"]).join(gpl.select("pid", "side", "season", "team", "week", "n"), on=["pid", "side", "season", "team", "week"], how="left").with_columns(c("n").fill_null(0))
grid = grid.with_columns(sh=c("n") / c("tp")).sort("pid", "side", "season", "team", "week").with_columns(prior=c("sh").shift(1).rolling_mean(3).over("pid", "side", "season", "team"), ng=c("sh").shift(1).cum_count().over("pid", "side", "season", "team"))
AB = grid.filter((c("ng") >= 3) & (c("prior") >= 0.6) & (c("sh") == 0) & (c("week") > 3) & (c("season") >= 2017))
out(f"\nabsences of regulars 2017-2024: {AB.height:,} (offense skill {AB.filter(c('gc') <= 3).height:,})")
# play-level slump flags: the regular's plays in his 3 games before each absence
pre = AB.select("pc", "season", w0="week").with_columns(wk=pl.int_ranges(c("w0") - 3, c("w0"))).explode("wk").select("pc", "season", week="wk").unique()
fl = B.select("pc", "season", "week").with_row_index("i").join(pre.with_columns(f=pl.lit(True)), on=["pc", "season", "week"], how="left")
slumpflag = fl.sort("i")["f"].fill_null(False).to_numpy()
# offense game values a unit-game
og = P.select("row", team="posteam", season="season", week="week")
ogk = og.with_columns(gk=c("team") + ":" + c("season").cast(pl.Utf8) + ":" + c("week").cast(pl.Utf8))
GK = ogk["gk"].unique().sort().to_list(); GKI = {k: i for i, k in enumerate(GK)}
gcode = ogk["gk"].replace_strict(GKI, return_dtype=pl.Int64).to_numpy()
GKT = pl.DataFrame({"gk": GK}).with_columns(team=c("gk").str.split(":").list.get(0), season=c("gk").str.split(":").list.get(1).cast(pl.Int32), week=c("gk").str.split(":").list.get(2).cast(pl.Int32))
ABo = AB.filter(c("gc") <= 3).with_columns(gk=c("team") + ":" + c("season").cast(pl.Utf8) + ":" + c("week").cast(pl.Utf8))
# events a game for named groups: his named events / games played last season
ev_g = B.filter(pl.Series(isnamed)).group_by("pc", "season").agg(ne=pl.len(), gp=c("week").n_unique()).with_columns(epg=c("ne") / c("gp"), season=c("season") + 1).select("pc", "season", "epg")


def knock(y, S, nb=300):
    """Unit's game value on the absent offensive regulars' predicted loss (last season's stat over the 25th percentile x events a game), form controlled."""
    e = np.bincount(gcode, weights=y, minlength=len(GK))
    G = GKT.with_columns(e=pl.Series(e)).sort("team", "season", "week").with_columns(form=c("e").shift(1).rolling_mean(3, min_samples=1).over("team", "season"))
    prev = S.with_columns(season=c("season") + 1).join(S.group_by("season", "gc").agg(rp=c("stat").quantile(0.25)).with_columns(season=c("season") + 1), on=["season", "gc"])
    A = ABo.join(prev.select("pc", "season", "stat", "rp"), on=["pc", "season"], how="left").join(ev_g, on=["pc", "season"], how="left")
    A = A.with_columns(c("stat").fill_null(c("rp")), c("epg").fill_null(0)).with_columns(pred=((c("stat") - c("rp")) * c("epg")).fill_null(0))
    m = A.group_by("gk").agg(pred=c("pred").sum())
    G = G.join(m, on="gk", how="left").with_columns(c("pred").fill_null(0)).filter(c("form").is_not_null())
    G = G.with_columns([(c(k) - c(k).mean().over("team", "season")).alias(k) for k in ("e", "form", "pred")])
    X = np.column_stack([G["pred"].to_numpy(), G["form"].to_numpy()]); yy = G["e"].to_numpy()
    b0 = -np.linalg.lstsq(X, yy, rcond=None)[0][0]
    bs = [-np.linalg.lstsq(X[k], yy[k], rcond=None)[0][0] for k in rng.integers(0, len(yy), (nb, len(yy)))]
    return b0, ci(bs)


def slump(y, S, nb=300):
    """Offensive regulars' named stat in the 3 games before an absence against the rest of the season, in sd of the group's season stat."""
    v = sgn * y[row]; mm = isnamed
    ff = pl.DataFrame({"pc": pc[mm], "season": bsea[mm], "week": bweek[mm], "v": v[mm]})
    pg = ff.group_by("pc", "season", "week").agg(s=c("v").sum(), n=pl.len())
    A = ABo.select("pc", "season", w0="week").unique()
    J = A.join(pg, on=["pc", "season"]).with_columns(pre=(c("week") >= c("w0") - 3) & (c("week") < c("w0")))
    E = J.group_by("pc", "season", "w0").agg(sp=c("s").filter(c("pre")).sum(), np_=c("n").filter(c("pre")).sum(), sr=c("s").filter(~c("pre")).sum(), nr=c("n").filter(~c("pre")).sum())
    E = E.filter((c("np_") >= 10) & (c("nr") >= 30)).with_columns(gc=pl.Series(gmode[E.filter((c("np_") >= 10) & (c("nr") >= 30))["pc"].to_numpy()]))
    sd = S.group_by("gc").agg(sd=c("stat").std())
    E = E.join(sd, on="gc").with_columns(d=(c("sp") / c("np_") - c("sr") / c("nr")) / c("sd"))
    d = E["d"].to_numpy()
    return d.mean(), ci([d[k].mean() for k in rng.integers(0, len(d), (nb, len(d)))]), len(d)


KR = knock(EPA, S_real); SR = slump(EPA, S_real)
out(f"  real knockout slope (points lost per point predicted, a game): {KR[0]:+.2f} ({KR[1][0]:+.2f} to {KR[1][1]:+.2f})")
out(f"  real slump before an absence: {SR[0]:+.3f} sd ({SR[1][0]:+.3f} to {SR[1][1]:+.3f}), {SR[2]} absences")

# ================================================================ V: the synthetic league
EPS_SD = EPA.std()
TRUE_T = {}


def league(a_named, a_on, rho, d=0.0, seed=0):
    """Real skeleton, synthetic outcomes. a_named, a_on, rho: arrays by group. Returns y and talent (players x 9 seasons)."""
    r_ = np.random.default_rng(seed)
    T = np.zeros((len(PIDS), 9)); T[:, 0] = r_.standard_normal(len(PIDS))
    rp = rho[gmode]
    for s in range(1, 9):
        T[:, s] = rp * T[:, s - 1] + np.sqrt(1 - rp ** 2) * r_.standard_normal(len(PIDS))
    t = T[pc, bsea - 2016] - d * slumpflag
    a = np.where(isnamed, a_named[gc], a_on[gc])
    sig = np.bincount(row, weights=sgn * a * t, minlength=NP)
    luck = np.empty(NP)
    for s in range(2016, 2025):
        m = SEA == s; luck[m] = r_.permutation(EPA[m] - EPA[m].mean())
    k = np.sqrt(max(EPS_SD ** 2 - sig.var(), 0.05 * EPS_SD ** 2)) / EPS_SD
    return sig + k * luck + EPA.mean(), T, a


AN = np.array([0.03, 0.06, 0.1, 0.15, 0.22, 0.3]); AO = np.array([0.003, 0.006, 0.01, 0.02, 0.035, 0.06]); RH = np.array([0.3, 0.5, 0.7, 0.85, 0.95])
out("\n== V: tuning the synthetic league (each group takes the grid cell nearest its real split-half and carry r) ==")
GRID = {}
for i in range(len(AN)):
    for j in range(len(RH)):
        y, _, _ = league(np.full(8, AN[i]), np.full(8, AO[i]), np.full(8, RH[j]), seed=100 + i * 10 + j)
        GRID[(i, j)] = summary(y)[0]
best = {}
for g in range(8):
    dist = {k: (v["split"][g] - REAL["split"][g]) ** 2 + (v["carry"][g] - REAL["carry"][g]) ** 2 for k, v in GRID.items() if not np.isnan(v["split"][g]) and not np.isnan(v["carry"][g])}
    best[g] = min(dist, key=dist.get)
a_named = np.array([AN[best[g][0]] for g in range(8)]); a_on = np.array([AO[best[g][0]] for g in range(8)]); rho = np.array([RH[best[g][1]] for g in range(8)])
for g in range(8):
    v = GRID[best[g]]
    out(f"  {GROUPS[g]}: impact {'named ' + str(a_named[g]) if g <= 3 else 'on-field ' + str(a_on[g])} EPA a play per sd of talent, persistence {rho[g]}; league split {v['split'][g]:+.2f} (real {REAL['split'][g]:+.2f}), carry {v['carry'][g]:+.2f} (real {REAL['carry'][g]:+.2f})")

out("\n== V and W: the tuned league with a slump of d sd before absences ==")
RUNS = {}
for d in (0.0, 0.25, 0.5, 1.0):
    y, T, a = league(a_named, a_on, rho, d=d, seed=7)
    sm, S_ = summary(y); kk = knock(y, S_); sl = slump(y, S_)
    inside = [g for g in range(8) if REAL["carry_ci"][g][0] <= sm["carry"][g] <= REAL["carry_ci"][g][1]]
    k_in = KR[1][0] <= kk[0] <= KR[1][1]; s_in = SR[1][0] <= sl[0] <= SR[1][1]
    RUNS[d] = (y, T, a, len(inside), k_in, s_in)
    out(f"  d {d}: carry inside the real interval in {len(inside)} of 8 ({', '.join(GROUPS[g] for g in inside)}); knockout slope {kk[0]:+.2f} ({'inside' if k_in else 'outside'}); slump {sl[0]:+.3f} sd ({'inside' if s_in else 'outside'})")
v0 = RUNS[0.0]
out(f"  I815 (no slump: carry inside in 6+ of 8 and the knockout slope inside) -> {'holds' if v0[3] >= 6 and v0[4] else 'fails'}")
wd = [d for d, r_ in RUNS.items() if r_[3] >= 6 and r_[4] and r_[5]]
out(f"  I816 (one d puts the slump, the knockout slope and carry 6+ of 8 inside at once) -> {'holds at d ' + str(wd) if wd else 'fails'}")
dbest = min(RUNS, key=lambda d: (not RUNS[d][5], -RUNS[d][3]))
y_syn, T_syn, a_syn = RUNS[dbest][:3]
out(f"  the bench uses d {dbest}")

# ================================================================ the bench: each method against the known talent
out("\n== the bench: r of each method's season value with the true talent, by group (players with 200+ plays) ==")
ns = PKT.group_by("pid", "season").agg(n=c("n").sum(), gc=c("gc").first()).with_columns(pc=c("pid").replace_strict(PI, return_dtype=pl.Int64))
ns = ns.with_columns(T=pl.Series(T_syn[ns["pc"].to_numpy(), ns["season"].to_numpy() - 2016])).filter(c("n") >= 200)
Ss = simple(y_syn).join(ns.select("pc", "season", "T"), on=["pc", "season"])
BEN = {"simple stats": corr_by(Ss, "stat", "T")}
ps = plays.with_columns(epa=pl.Series(y_syn))
one, pool = [], []
for s in range(2016, 2025):
    one.append(fit(ps, on, [s]).with_columns(season=pl.lit(s, pl.Int32)))
    if s >= 2018:
        pool.append(fit(ps, on, [s - 2, s - 1, s]).with_columns(season=pl.lit(s, pl.Int32)))
for lab, L in (("one-season ridge plus-minus", one), ("three seasons pooled (M)", pool)):
    F = pl.concat(L).group_by("pid", "season").agg(c("value").sum()).with_columns(pc=c("pid").replace_strict(PI, default=None, return_dtype=pl.Int64)).drop_nulls("pc").join(ns.select("pc", "season", "T", "gc"), on=["pc", "season"])
    BEN[lab] = corr_by(F, "value", "T")

# ================================================================ U: the credit policy
FT = [("role", None)] + [("pass", db), ("shotgun", sg_), ("deep", deep), ("late", late)]
# the grammar: a role intercept (OL and DL fixed at 0, the references) plus pass x role; shotgun for passer and OL; deep for passer and target; late downs for passer, target, rusher
TERMS = [(f"{r}", k, None) for k, r in enumerate(ROLES) if r not in ("OL", "DL")] + [(f"{r} x pass", k, db) for k, r in enumerate(ROLES)] + \
        [("passer x shotgun", 0, sg_), ("OL x shotgun", 3, sg_), ("passer x deep", 0, deep), ("target x deep", 1, deep), ("passer x late", 0, late), ("target x late", 1, late), ("rusher x late", 2, late)]
COLS = [((rc == k) * (1.0 if f is None else f[row])).astype(np.float32) for _, k, f in TERMS]
side_ix = row * 2 + (sgn < 0)
PKg = PKT["gc"].to_numpy(); PKs = PKT["season"].to_numpy()


def credits(beta, y):
    lg = np.zeros(len(row), np.float32)
    for b_, col in zip(beta, COLS):
        if b_ != 0:
            lg += np.float32(b_) * col
    w = np.exp(lg - lg.max()); den = np.bincount(side_ix, weights=w, minlength=NP * 2)
    return (y[row] * sgn) * w / den[side_ix]  # value: offense shares +EPA, defense shares -EPA


def rates(cr):
    n = np.bincount(pst, minlength=NPK); r_ = np.bincount(pst, weights=cr, minlength=NPK) / np.maximum(n, 1)
    key = PKs * 8 + PKg; ok_ = n >= 100
    mu = np.bincount(key[ok_], weights=r_[ok_], minlength=2030 * 8) / np.maximum(np.bincount(key[ok_], minlength=2030 * 8), 1)
    return r_ - mu[key]


# transfer structure: unit change a play from s to s+1; arrivals and departures
uval = lambda y: np.bincount(np.concatenate([uo[ok_play], ud[ok_play]]), weights=np.concatenate([y[ok_play], -y[ok_play]]), minlength=NU) / np.maximum(un, 1)
main = PKT.sort("n", descending=True).unique(["pid", "season"], keep="first").select("pid", "season", mteam="team", mpst="pst", mn="n")
PU = PKT.join(UKT.select("uc", "team", "season", "side").with_columns(un=pl.Series(un)), on=["team", "season", "side"]).with_columns(share=c("n") / c("un"))
nxt = UKT.select(uc2="uc", team="team", side="side", season=c("season") - 1)
UT = UKT.select("uc", "team", "season", "side").join(nxt, on=["team", "season", "side"])
arr = PU.join(main.with_columns(season=c("season") + 1).rename({"mteam": "oteam", "mpst": "opst", "mn": "on_"}), on=["pid", "season"]).filter((c("oteam") != c("team")) & (c("on_") >= 100) & (c("share") >= 0.1))
arr = arr.join(UT.select(uc="uc2", base="uc"), on="uc")  # arriving into unit uc (season s+1); its base unit at s
dep = PU.filter(c("share") >= 0.1).join(main.with_columns(season=c("season") - 1).rename({"mteam": "nteam"}).select("pid", "season", "nteam"), on=["pid", "season"], how="left").filter(c("nteam").is_null() | (c("nteam") != c("team")))
dep = dep.join(UT.select("uc", "uc2"), on="uc")
A_base, A_pst, A_sh = arr["base"].to_numpy(), arr["opst"].to_numpy(), arr["share"].to_numpy()
D_base, D_pst, D_sh = dep["uc"].to_numpy(), dep["pst"].to_numpy(), dep["share"].to_numpy()
UTb, UTn, UTs = UT["uc"].to_numpy(), UT["uc2"].to_numpy(), UT["season"].to_numpy()
TRAIN, TEST = UTs <= 2019, UTs >= 2020


def transfer(rate, y, mask, both=False):
    uv = uval(y); dlt = uv[UTn] - uv[UTb]
    pr = np.bincount(A_base, weights=rate[A_pst] * A_sh, minlength=NU) - np.bincount(D_base, weights=rate[D_pst] * D_sh, minlength=NU)
    x_, y_ = pr[UTb][mask], dlt[mask]
    return (np.corrcoef(x_, y_)[0, 1], x_, y_) if both else np.corrcoef(x_, y_)[0, 1]


def search(y, gens=30, lam=10, seed=1, quiet=False):
    r_ = np.random.default_rng(seed); beta = np.zeros(len(TERMS)); best = transfer(rates(credits(beta, y)), y, TRAIN); sig = 0.5
    for gen in range(gens):
        kids = [beta + sig * r_.standard_normal(len(TERMS)) for _ in range(lam)]
        sc = [transfer(rates(credits(k, y)), y, TRAIN) for k in kids]
        j = int(np.argmax(sc))
        if sc[j] > best:
            beta, best, sig = kids[j], sc[j], sig * 1.2
        else:
            sig *= 0.85
        if not quiet and gen % 5 == 4:
            out(f"    generation {gen + 1}: train transfer r {best:+.3f}, step {sig:.2f}")
    beta = np.where(np.abs(beta) < 0.1, 0.0, beta)
    return beta, best


out("\n== U: the credit policy, learned on transfer (2016-17 to 2019-20), scored on 2020-21 to 2023-24 ==")
beta, tr = search(EPA)
cr = credits(beta, EPA); rate = rates(cr)
out("  the rules (|weight| 0.1+; a share grows by e^weight): " + "; ".join(f"{nm_} {b_:+.2f}" for (nm_, _, _), b_ in zip(TERMS, beta) if b_ != 0))
r0 = rates(credits(np.zeros(len(TERMS)), EPA))
V = voe_values(on).with_columns(r=c("own") / c("plays")).select("pid", "season", "side", "r")
vr = PKT.join(V, on=["pid", "season", "side"], how="left").with_columns(c("r").fill_null(0)).sort("pst")["r"].to_numpy()
vkey = PKs * 8 + PKg; okv = PKT["n"].to_numpy() >= 100
vr = vr - (np.bincount(vkey[okv], weights=vr[okv], minlength=2030 * 8) / np.maximum(np.bincount(vkey[okv], minlength=2030 * 8), 1))[vkey]
tU, xU, yU = transfer(rate, EPA, TEST, True); tV, xV, _ = transfer(vr, EPA, TEST, True); tE = transfer(r0, EPA, TEST)
bs = []
for _ in range(1000):
    k = rng.integers(0, len(yU), len(yU)); bs.append(np.corrcoef(xU[k], yU[k])[0, 1] - np.corrcoef(xV[k], yU[k])[0, 1])
out(f"  test transfer r: U {tU:+.3f}, VOE credited {tV:+.3f}, equal split {tE:+.3f}; U minus VOE {tU - tV:+.3f} (90% {ci(bs)[0]:+.3f} to {ci(bs)[1]:+.3f}), {len(yU)} unit-transitions")
yU_sh = rng.permutation(yU); out(f"  W37: transfer r with the unit changes shuffled {np.corrcoef(xU, yU_sh)[0, 1]:+.3f} (should be about 0)")


def carry(F, col, gap=3, lab=""):
    nx = F.select("pid", "side", season=c("season") - gap, v2=col, team2="team", n2="n")
    Pp = F.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).with_columns(mover=c("team") != c("team2"))
    res = {}
    for g in GROUPS:
        q = Pp.filter(c("grp") == g); a, b_, m = q[col].to_numpy(), q["v2"].to_numpy(), q["mover"].to_numpy()
        if len(a) < 20:
            res[g] = dict(r=np.nan, kept=np.nan, ok=False); continue
        rr = np.corrcoef(a, b_)[0, 1]; bs_ = [np.corrcoef(a[k], b_[k])[0, 1] for k in rng.integers(0, len(a), (500, len(a)))]
        cop = [np.corrcoef(a, rng.permutation(b_))[0, 1] for _ in range(19)]
        rs, rm = np.corrcoef(a[~m], b_[~m])[0, 1], np.corrcoef(a[m], b_[m])[0, 1]; kept = rm / rs if rs > 0 else np.nan
        res[g] = dict(r=rr, kept=kept, ok=bool(ci(bs_)[0] > 0 and rr > max(cop) and kept >= 0.5))
    out(f"  {lab}: {sum(x['ok'] for x in res.values())} of 8 | " + "; ".join(f"{g} r {x['r']:+.2f} kept {x['kept']:.0%}{'*' if x['ok'] else ''}" for g, x in res.items()))
    return res


FU = PKT.with_columns(u=pl.Series(rate), e=pl.Series(r0), v=pl.Series(vr)).sort("n", descending=True).unique(["pid", "season", "side"], keep="first")
CU = carry(FU, "u", lab="U, the credit policy")
carry(FU, "e", lab="equal split (no rules, unscored)")
carry(FU.filter(c("grp").is_in(["QB", "RB", "WR", "TE", "DL", "LB", "DB"])), "v", lab="VOE credited (the base)")
# the planted check: U learned on the synthetic league, its credit against the true contribution a play
out("\n  on the synthetic league (the bench):")
beta_s, _ = search(y_syn, gens=15, quiet=True)
rs_ = rates(credits(beta_s, y_syn))
truec = np.bincount(pst, weights=a_syn * (T_syn[pc, bsea - 2016]), minlength=NPK) / np.maximum(np.bincount(pst, minlength=NPK), 1)
okp = PKT["n"].to_numpy() >= 200
slope_ = np.polyfit(truec[okp] - truec[okp].mean(), rs_[okp], 1)[0]
out(f"  U's credit a play on the true contribution a play (all groups pooled): slope {slope_:+.2f} (1.00 = all of it found)")
FT_ = PKT.with_columns(u=pl.Series(rs_), T=pl.Series(T_syn[[PI[p] for p in PKT["pid"].to_list()], PKs - 2016])).filter(c("n") >= 200)
BEN["U, the credit policy"] = corr_by(FT_, "u", "T")
nU = sum(x["ok"] for x in CU.values())
out(f"  I814 (carries in 7+ of 8, slope 0.50+, beats VOE on transfer) -> carries in {nU}, slope {slope_:+.2f}, transfer {tU - tV:+.3f} ({ci(bs)[0]:+.3f}) -> {'holds' if nU >= 7 and slope_ >= 0.5 and ci(bs)[0] > 0 else 'fails'}")

out("\n== the bench (r with the true talent; higher is better) ==")
out("  " + " " * 30 + "  ".join(f"{g:>5s}" for g in GROUPS))
for k, v in BEN.items():
    out(f"  {k:30s}" + "  ".join(f"{v.get(g, np.nan):+5.2f}" for g in range(8)))

# ---------------------------------------------------------------- appended after reading the run (no earlier number changes)
out("\n== appended: is the transfer reward regression to the mean? ==")
uv = uval(EPA); dlt = uv[UTn] - uv[UTb]
out(f"  test transitions: r of the unit's change with minus its own value the season before {np.corrcoef(-uv[UTb][TEST], dlt[TEST])[0, 1]:+.3f}")
for lab, rr_ in (("U", rate), ("equal split", r0), ("VOE", vr)):
    _, x_, y_ = transfer(rr_, EPA, TEST, True)
    X = np.column_stack([np.ones(len(y_)), -uv[UTb][TEST]]); res_ = y_ - X @ np.linalg.lstsq(X, y_, rcond=None)[0]
    out(f"  {lab}: transfer r {np.corrcoef(x_, y_)[0, 1]:+.3f}; with the unit's own last value held out, r {np.corrcoef(x_, res_)[0, 1]:+.3f}")
