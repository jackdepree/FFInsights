# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's claims look, hard half (2026-12-14): H252, H254, H250 (side), I817, I818, I821, I822 and the week-by-week gate.
Pass rules committed in 93ef058 (BRIEF.md, "The claims look, hard half"). The gate's pieces come from the cheap
half's cache (gate_G.parquet).
Run from pcf/:  python -u projects/war/explore/claims_hard.py > projects/war/explore/claims_hard.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl

from common import CACHE, RAW, c, ci, load, out, voe_values

rng = np.random.default_rng(20261223)
pbp, plays, on = load()
NM = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id", "pass_defense_1_player_id", "pass_defense_2_player_id"]
X_ = pl.concat([pl.scan_parquet(x).select("game_id", c("play_id").cast(pl.Int64), "qb_dropback", "sack", "pass_location", "passer_player_id", "receiver_player_id", "rusher_player_id",
                                          "qb_hit_1_player_id", "qb_hit_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", *NM).collect()
                for s in range(2016, 2025) for x in glob.glob(RAW + f"pbp/season={s}/*.parquet")], how="vertical_relaxed")
tt = pl.concat([pl.scan_parquet(x).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Int64), ttt=c("time_to_throw").cast(pl.Float64)).collect()
                for s in range(2016, 2025) for x in glob.glob(RAW + f"participation/season={s}/*.parquet")])
P = plays.select("row", "game_id", "play_id", "season", "week", "posteam", "defteam", "play_type", "epa").join(X_, on=["game_id", "play_id"], how="left").join(tt, on=["game_id", "play_id"], how="left")
meta = on.group_by("pid", "season", "side").agg(n=pl.len(), grp=c("grp").first(), team=c("team").mode().first())
ros = pl.concat([pl.scan_parquet(x).select(c("season").cast(pl.Int32), pid="gsis_id", dcp="depth_chart_position").collect() for s in range(2016, 2025) for x in glob.glob(RAW + f"weekly_rosters/season={s}/*.parquet")])
ros = ros.drop_nulls("pid").group_by("pid", "season").agg(c("dcp").mode().first())
G = pl.read_parquet(CACHE / "gate_G.parquet")
Gm = G.join(meta.select("pid", "season", "side", "grp"), on=["pid", "season", "side"])
V = voe_values(on).with_columns(v=c("own") / c("plays")).with_columns(v=c("v") - c("v").mean().over("season", "grp")).select("pid", "season", "side", "v")


# ---------------------------------------------------------------- helpers (as in claims_cheap.py)
def boot_idx(groups, nb):
    ug = np.unique(groups); ix = {g: np.where(groups == g)[0] for g in ug}
    for _ in range(nb):
        yield np.concatenate([ix[g] for g in rng.choice(ug, len(ug))])


def carry(F, a, b, lag, nmin=200, nb=2000):
    X = F.join(F.select("pid", season=c("season") - lag, a2=c(a), b2=c(b), n2=c("n"), team2=c("team")), on=["pid", "season"]).filter((c("n") >= nmin) & (c("n2") >= nmin)).drop_nulls([a, b, "a2", "b2"])
    A, B, A2, B2 = (X[k].to_numpy() for k in (a, b, "a2", "b2"))
    bs = [np.corrcoef(B[s_], B2[s_])[0, 1] - np.corrcoef(A[s_], A2[s_])[0, 1] for s_ in boot_idx(X["pid"].to_numpy(), nb)]
    ra, rb = np.corrcoef(A, A2)[0, 1], np.corrcoef(B, B2)[0, 1]
    return dict(n=X.height, ra=ra, rb=rb, d=rb - ra, lo=ci(bs)[0], hi=ci(bs)[1])


def r_boot(x, y, groups, nb=2000):
    bs = [np.corrcoef(x[s_], y[s_])[0, 1] for s_ in boot_idx(groups, nb)]
    return np.corrcoef(x, y)[0, 1], ci(bs)


def slope_boot(y, X, groups, k=1, nb=2000):
    b = lambda ix: np.linalg.lstsq(X[ix], y[ix], rcond=None)[0][k]
    return b(np.arange(len(y))), ci([b(s_) for s_ in boot_idx(groups, nb)])


cell = on.group_by("pid", "season", "side", "team").agg(n=pl.len())
un = pl.concat([plays.group_by(team="posteam", season="season").agg(N=pl.len(), uv=c("epa").mean()).with_columns(side=pl.lit("o")),
                plays.group_by(team="defteam", season="season").agg(N=pl.len(), uv=-c("epa").mean()).with_columns(side=pl.lit("d"))])
cell = cell.join(un.select("team", "season", "side", "N"), on=["team", "season", "side"]).with_columns(sh=c("n") / c("N"))
mainS = cell.sort("n", descending=True).unique(["pid", "season", "side"], keep="first").select("pid", "side", sh0="sh", season=c("season") + 1)
cell = cell.join(mainS, on=["pid", "season", "side"], how="left").with_columns(c("sh0").fill_null(0))


def project(Rt, col):
    prev = Rt.select("pid", "side", x=c(col), season=c("season") + 1)
    return cell.join(prev, on=["pid", "season", "side"], how="left").with_columns(c("x").fill_null(0)).group_by("team", "season", "side").agg(X=(c("x") * c("sh")).sum(), X0=(c("x") * c("sh0")).sum())


D = un.join(project(G, "g").rename({"X": "Pg", "X0": "Pg0"}), on=["team", "season", "side"]).join(project(V, "v").rename({"X": "Pv", "X0": "Pv0"}), on=["team", "season", "side"])
D = D.join(un.select("team", "side", uv0="uv", season=c("season") + 1), on=["team", "season", "side"]).filter(c("season") >= 2017)


def partial(D_, y, base, add, nb=2000, side=True):
    def pr(d):
        Xb = np.column_stack([np.ones(d.height)] + ([(d["side"] == "o").to_numpy().astype(float)] if side else []) + [d[b].to_numpy() for b in base])
        ry = d[y].to_numpy() - Xb @ np.linalg.lstsq(Xb, d[y].to_numpy(), rcond=None)[0]
        ra = d[add].to_numpy() - Xb @ np.linalg.lstsq(Xb, d[add].to_numpy(), rcond=None)[0]
        return np.corrcoef(ry, ra)[0, 1]
    teams = D_["team"].unique().to_list(); parts = {t: D_.filter(c("team") == t) for t in teams}
    bs = [pr(pl.concat([parts[t] for t in rng.choice(teams, len(teams))])) for _ in range(nb)]
    return pr(D_), ci(bs)


def pays(lab, Rt, col, side):
    Rt = Rt.with_columns((c(col) - c(col).mean().over("season")).alias(col))
    Dx = D.filter(c("side") == side).join(project(Rt, col), on=["team", "season", "side"])
    r_, (lo, hi) = partial(Dx, "uv", ["uv0", "Pv", "Pg"], "X")
    r0, (lo0, hi0) = partial(Dx, "uv", ["uv0", "Pv0", "Pg0"], "X0", 1000)
    out(f"  PAYS {lab}: beyond the gate's best, partial r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f}) -> {'pays' if lo > 0 else 'does not pay'}; pre-kickoff shares {r0:+.3f} ({lo0:+.3f} to {hi0:+.3f})")
    return Rt


# ---------------------------------------------------------------- rushers (I820's frame)
dbk = P.filter(c("qb_dropback") == 1).with_columns(long=(c("ttt") >= 2.5) | (c("sack").fill_null(0) == 1))
hs = pl.concat([dbk.select("row", pid=c(k)).drop_nulls() for k in ("qb_hit_1_player_id", "qb_hit_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id")]).unique().with_columns(h=pl.lit(1.0))
rush = on.filter((c("side") == "d") & c("grp").is_in(["DL", "LB"])).join(dbk.select("row", "long", "ttt", "sack"), on="row").join(hs, on=["row", "pid"], how="left").with_columns(c("h").fill_null(0))
RS = rush.group_by("pid", "season").agg(ps=pl.len(), team=c("team").mode().first(), grp=c("grp").first(), hr=c("h").mean(), nl=c("long").sum(), hrl=c("h").filter(c("long")).mean()).with_columns(n=c("ps"))
dbg = Gm.filter(c("grp") == "DB")
cov = project(dbg, "g").filter(c("side") == "d").select("team", "season", cov="X")

# ================================================================ H252
out("== H252: pass rushers show their talent only when the coverage holds and they get time ==")
avail = dbk.filter(c("sack").fill_null(0) == 0).group_by("season").agg(k=c("ttt").is_not_null().mean()).sort("season")
out("  time to throw known on non-sack dropbacks: " + ", ".join(f"{s}: {k:.0%}" for s, k in avail.rows()))
okS = [s for s, k in avail.rows() if k > 0.5]
r = carry(RS.filter(c("season").is_in(okS)), "hr", "hrl", 1)
out(f"  (a) all-play rate against long-play (2.5s+, sacks counted long) rate, s to s+1, seasons {okS[0]}-{okS[-1]}: {r['n']} pairs; all {r['ra']:+.3f}, long {r['rb']:+.3f}; difference {r['d']:+.3f} (90% {r['lo']:+.3f} to {r['hi']:+.3f}) -> {'holds' if r['lo'] > 0 else 'fails'}")
out(f"      long plays a rusher-season: median {RS.filter(c('season').is_in(okS) & (c('ps') >= 200))['nl'].median():.0f} of {RS.filter(c('season').is_in(okS) & (c('ps') >= 200))['ps'].median():.0f} pass snaps")
Q = RS.join(cov, on=["team", "season"]).with_columns(hi_cov=c("cov") >= c("cov").median().over("season"))
Xq = Q.join(Q.select("pid", season=c("season") - 1, hr2="hr", n2="n"), on=["pid", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).drop_nulls(["hr2"])
hi_, lo_ = Xq.filter(c("hi_cov")), Xq.filter(~c("hi_cov"))
def rdiff(ix_h, ix_l):
    return np.corrcoef(hi_["hr"].to_numpy()[ix_h], hi_["hr2"].to_numpy()[ix_h])[0, 1] - np.corrcoef(lo_["hr"].to_numpy()[ix_l], lo_["hr2"].to_numpy()[ix_l])[0, 1]
bs = [rdiff(a, b) for a, b in zip(boot_idx(hi_["pid"].to_numpy(), 2000), boot_idx(lo_["pid"].to_numpy(), 2000))]
d0 = rdiff(np.arange(hi_.height), np.arange(lo_.height))
out(f"  (b) carry s to s+1 in the better-coverage half against the worse: {hi_.height} and {lo_.height} pairs; r {d0 + np.corrcoef(lo_['hr'], lo_['hr2'])[0, 1]:+.3f} against {np.corrcoef(lo_['hr'], lo_['hr2'])[0, 1]:+.3f}; difference {d0:+.3f} (90% {ci(bs)[0]:+.3f} to {ci(bs)[1]:+.3f}) -> {'holds' if ci(bs)[0] > 0 else 'fails'}")
Xa = RS.filter(c("season").is_in(okS)).with_columns(hrl=c("hr") + pl.Series(rng.normal(0, 0.002, RS.filter(c("season").is_in(okS)).height)))
out(f"  W37 for (a): long rate replaced by the all-play rate plus small noise -> difference {carry(Xa, 'hr', 'hrl', 1, nb=200)['d']:+.3f} (about 0)")
x252 = RS.with_columns(hrx=pl.when(c("season").is_in(okS)).then(c("hrl")).otherwise(c("hr")).fill_null(0)).with_columns(x=(c("hrx") - c("hrx").mean().over("season", "grp")) * c("nl") / c("n"), side=pl.lit("d"))
pays("H252 rushers' long-play rate (DL, LB)", x252.select("pid", "season", "side", "x"), "x", "d")
x820 = RS.with_columns(x=(c("hr") - c("hr").mean().over("season", "grp")), side=pl.lit("d")).select("pid", "season", "side", "x")
out(f"  (I820's reader, rebuilt here as a rate a pass snap, for the weekly gate)")

# ================================================================ H254
out("\n== H254: corners' sides from the plays they're named on, and by elimination ==")
cbs = ros.filter(c("dcp") == "CB").select("pid", "season")
start = meta.filter((c("side") == "d") & (c("n") >= 400)).join(cbs, on=["pid", "season"]).select("pid", "season")
gpl = on.filter(c("side") == "d").group_by("pid", "game_id", "season", "team").agg(k=pl.len())
gN = plays.group_by("game_id", "defteam").agg(Nd=pl.len())
gcb = gpl.join(start, on=["pid", "season"]).join(gN, left_on=["game_id", "team"], right_on=["game_id", "defteam"]).filter(c("k") >= 0.5 * c("Nd")).select("pid", "game_id", "season", "team")
lr = P.filter(c("pass_location").is_in(["left", "right"]))
named = pl.concat([lr.select("row", "game_id", "season", team="defteam", loc="pass_location", pid=c(k)).drop_nulls("pid") for k in NM]).unique(["row", "pid"])
ev = named.join(gcb.select("pid", "game_id"), on=["pid", "game_id"])  # events by starting corners in games they played half of


def sides(ev_):
    own = ev_.group_by("pid", "season").agg(oL=(c("loc") == "left").sum(), oR=(c("loc") == "right").sum())
    m = gcb.join(ev_.rename({"pid": "mate"}).select("game_id", "mate", "loc"), on="game_id").join(gcb.select("game_id", "team", mate="pid"), on=["game_id", "mate", "team"]).filter(c("mate") != c("pid"))
    mt = m.group_by("pid", "season").agg(mL=(c("loc") == "right").sum(), mR=(c("loc") == "left").sum())
    s_ = own.join(mt, on=["pid", "season"], how="full", coalesce=True).fill_null(0).with_columns(L=c("oL") + c("mL"), R=c("oR") + c("mR")).with_columns(tot=c("L") + c("R"), lsh=c("L") / (c("L") + c("R")))
    return s_.with_columns(sh=pl.max_horizontal(c("lsh"), 1 - c("lsh")), side=pl.when(c("lsh") >= 0.5).then(pl.lit("left")).otherwise(pl.lit("right")))


S = sides(ev).filter(c("tot") >= 20)
f70 = (S["sh"] >= 0.7).mean()
out(f"  starting corner-seasons (400+ plays, 20+ events): {S.height}; events a season median {S['tot'].median():.0f}; side share median {S['sh'].median():.2f}; 70%+ on one side: {f70:.0%}")
out(f"    own named plays only (no elimination): 70%+ for {(sides(ev).with_columns(o=pl.max_horizontal(c('oL'), c('oR')) / (c('oL') + c('oR'))).filter((c('oL') + c('oR')) >= 10)['o'] >= 0.7).mean():.0%}")
sh_null = []
for k in range(19):
    perm = ev.with_columns(pid=c("pid").shuffle(seed=100 + k).over("game_id", "team"))
    sh_null.append((sides(perm).filter(c("tot") >= 20)["sh"] >= 0.7).mean())
out(f"  19 shuffles of names within team and game: 70%+ for {min(sh_null):.0%} to {max(sh_null):.0%} -> real {'beats all' if f70 > max(sh_null) else 'does not beat all'}")
pids = S["pid"].unique().to_numpy(); pp = set(rng.choice(pids, len(pids) // 3, replace=False).tolist())
evp = ev.with_columns(loc=pl.when(c("pid").is_in(list(pp))).then(pl.lit("left")).otherwise(c("loc")))
Sp = sides(evp).filter((c("tot") >= 20) & c("pid").is_in(list(pp)))
rec_ = (Sp["side"] == "left").mean()
ok254 = f70 > 0.5 and f70 > max(sh_null) and rec_ >= 0.8
out(f"  planted: a third of corners' names all moved to the left -> recovered as left for {rec_:.0%} -> H254 {'holds' if ok254 else 'fails'} (rule: most starters 70%+, beats all 19 shuffles, planted 80%+)")
S2 = S.join(S.select("pid", season=c("season") - 1, side2="side", sh2="sh"), on=["pid", "season"])
out(f"  same side next season (reported): {(S2['side'] == S2['side2']).mean():.0%} of {S2.height}")

# ================================================================ H250 side version
out("\n== H250 (side): the top corner's side gets fewer throws than an ordinary corner's ==")
SS = S.filter(c("sh") >= 0.7).select("pid", "season", "side")
cbv = Gm.join(meta.select("pid", "season", "side", "n"), on=["pid", "season", "side"]).filter(c("side") == "d").join(cbs, on=["pid", "season"]).filter(c("n") >= 300)
thr = cbv.group_by("season").agg(t=c("g").quantile(0.9))
topcb = cbv.join(thr, on="season").filter(c("g") >= c("t")).select("pid", season=c("season") + 1).with_columns(top=pl.lit(1.0))
thg = lr.group_by("game_id", "posteam", "defteam", "season").agg(nL=(c("pass_location") == "left").sum(), nR=(c("pass_location") == "right").sum())
ths = thg.group_by("posteam", "season").agg(sL=c("nL").sum(), sR=c("nR").sum())
CG = gcb.join(SS, on=["pid", "season"]).join(thg, left_on=["game_id", "team"], right_on=["game_id", "defteam"]).join(ths, on=["posteam", "season"])
CG = CG.with_columns(gsh=pl.when(c("side") == "left").then(c("nL")).otherwise(c("nR")) / (c("nL") + c("nR")),
                     ush=pl.when(c("side") == "left").then(c("sL") - c("nL")).otherwise(c("sR") - c("nR")) / (c("sL") + c("sR") - c("nL") - c("nR")))
CG = CG.with_columns(d=c("gsh") - c("ush")).join(topcb, on=["pid", "season"], how="left").with_columns(c("top").fill_null(0.0)).filter(c("season") >= 2017).drop_nulls("d")
X = np.column_stack([np.ones(CG.height), CG["top"].to_numpy()])
b, (lo, hi) = slope_boot(CG["d"].to_numpy(), X, CG["team"].to_numpy())
out(f"  {CG.height} corner-games with a side ({int(CG['top'].sum())} by top corners); ordinary corners' side {CG.filter(c('top') == 0)['d'].mean() * 100:+.2f} points against the offense's usual; top minus ordinary {b * 100:+.2f} points (90% {lo * 100:+.2f} to {hi * 100:+.2f}) -> {'holds' if hi < 0 else 'fails'}")
b2, _ = slope_boot(CG["d"].to_numpy() - 0.02 * CG["top"].to_numpy(), X, CG["team"].to_numpy(), nb=200)
out(f"  W37: planted -2 points on top corners -> {b2 * 100:+.2f} (about real - 2)")

# ================================================================ I822
out("\n== I822: a good corner is the throw that never comes (his side's share of throws, repeating) ==")
AV = CG.group_by("pid", "season").agg(av=((c("gsh") - 0.5) * (c("nL") + c("nR"))).sum() / (c("nL") + c("nR")).sum(), gms=pl.len(), team=c("team").mode().first())
A2 = AV.join(AV.select("pid", season=c("season") - 1, av2="av"), on=["pid", "season"]).filter(c("gms") >= 6)
r_, (lo, hi) = r_boot(A2["av"].to_numpy(), A2["av2"].to_numpy(), A2["pid"].to_numpy())
out(f"  avoidance (his side's share of throws less 50%) carries s to s+1: {A2.height} pairs, r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f}) -> {'holds' if lo > 0 else 'fails'}")
AVv = AV.join(cbv.select("pid", "season", "g"), on=["pid", "season"])
out(f"  (reported) avoidance against his own gate DB value, same season: r {np.corrcoef(AVv['av'], AVv['g'])[0, 1]:+.3f}")
pays("I822 corners' avoidance (less is better)", AV.with_columns(x=-c("av"), side=pl.lit("d")).select("pid", "season", "side", "x"), "x", "d")

# ================================================================ I817
out("\n== I817: the QB is the offense (his projection on the offense's next-season run EPA) ==")
run = plays.filter(c("play_type") == "run").join(P.select("row", "qb_dropback"), on="row").filter(c("qb_dropback").fill_null(0) == 0).group_by(team="posteam", season="season").agg(ru=c("epa").mean())
proj_g = {g: project(Gm.filter(c("grp") == g), "g").filter(c("side") == "o").select("team", "season", c("X").alias(g), c("X0").alias(g + "0")) for g in ("QB", "RB", "OL")}
RU = run.join(run.select("team", ru0="ru", season=c("season") + 1), on=["team", "season"])
for g in ("QB", "RB", "OL"):
    RU = RU.join(proj_g[g], on=["team", "season"])
RU = RU.filter(c("season") >= 2017).with_columns(side=pl.lit("o"))
r_, (lo, hi) = partial(RU, "ru", ["ru0", "RB", "OL"], "QB", side=False)
out(f"  {RU.height} offense-seasons: the QB's projection on next run EPA a play, beyond last run EPA and the RB and OL projections: partial r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f}) -> {'holds' if lo > 0 else 'fails'}")
out(f"    pre-kickoff shares: {partial(RU, 'ru', ['ru0', 'RB0', 'OL0'], 'QB0', 1000, side=False)[0]:+.3f}")
Rp = RU.with_columns(ru=c("ru") + 0.3 * RU["ru"].std() * (c("QB") - c("QB").mean()) / c("QB").std())
out(f"  W37: planted +0.3 sd -> {partial(Rp, 'ru', ['ru0', 'RB', 'OL'], 'QB', 200, side=False)[0]:+.3f}; shuffled -> {partial(RU.with_columns(QB=c('QB').shuffle(seed=3)), 'ru', ['ru0', 'RB', 'OL'], 'QB', 200, side=False)[0]:+.3f}")
pays("I817 the QB's projection, more weight", Gm.filter(c("grp") == "QB").select("pid", "season", "side", "g"), "g", "o")

# ================================================================ I818
out("\n== I818: coaches see talent first (chances a snap predict next season's EPA a chance beyond this season's) ==")
onO = on.filter((c("side") == "o") & c("grp").is_in(["RB", "WR", "TE"])).join(P.select("row", "qb_dropback", "receiver_player_id", "rusher_player_id", "epa"), on="row")
ch = onO.with_columns(db=c("qb_dropback").fill_null(0) == 1, t=(c("receiver_player_id") == c("pid")).fill_null(False), cr=(c("rusher_player_id") == c("pid")).fill_null(False) & (c("qb_dropback").fill_null(0) == 0))
CH = ch.group_by("pid", "season").agg(grp=c("grp").first(), team=c("team").mode().first(), n=pl.len(),
                                       chances=pl.when(c("grp").first() == "RB").then(c("cr").sum()).otherwise(c("t").sum()),
                                       opps=pl.when(c("grp").first() == "RB").then((~c("db")).sum()).otherwise(c("db").sum()),
                                       e=pl.when(c("grp").first() == "RB").then(c("epa").filter(c("cr")).mean()).otherwise(c("epa").filter(c("t")).mean()))
CH = CH.filter(c("opps") > 0).with_columns(c("e").fill_nan(None)).with_columns(rate=c("chances") / c("opps")).with_columns(chc=c("rate") - c("rate").mean().over("season", "grp", "team"))  # NaN guard added on the rerun
Y = CH.filter(c("chances") >= 30).join(CH.filter(c("chances") >= 30).select("pid", season=c("season") + 1, e0="e", ch0="chc"), on=["pid", "season"]).drop_nulls(["e", "e0", "ch0"]).filter(c("e").is_finite() & c("e0").is_finite() & c("ch0").is_finite())
for g in ("WR", "TE", "RB", None):
    d = Y if g is None else Y.filter(c("grp") == g)
    def pr(ix, d=d):
        Xb = np.column_stack([np.ones(len(ix)), d["e0"].to_numpy()[ix]])
        ry = d["e"].to_numpy()[ix] - Xb @ np.linalg.lstsq(Xb, d["e"].to_numpy()[ix], rcond=None)[0]
        ra = d["ch0"].to_numpy()[ix] - Xb @ np.linalg.lstsq(Xb, d["ch0"].to_numpy()[ix], rcond=None)[0]
        return np.corrcoef(ry, ra)[0, 1]
    bs = [pr(s_) for s_ in boot_idx(d["pid"].to_numpy(), 1000 if g else 2000)]
    v = pr(np.arange(d.height))
    out(f"  {g or 'all three'}: {d.height} pairs; partial r {v:+.3f} (90% {ci(bs)[0]:+.3f} to {ci(bs)[1]:+.3f})" + (f" -> {'holds' if ci(bs)[0] > 0 else 'fails'}" if g is None else ""))
pays("I818 chances a snap (RB, WR, TE)", CH.with_columns(side=pl.lit("o")).select("pid", "season", "side", x=c("chc").fill_null(0)), "x", "o")

# ================================================================ I821
out("\n== I821: the line's value shows when one is missing ==")
olc = cell.filter((c("side") == "o")).join(meta.filter(c("grp") == "OL").select("pid", "season", "side"), on=["pid", "season", "side"])
st5 = olc.sort("n", descending=True).group_by("team", "season").head(5).select("pid", "team", "season")
tg = plays.group_by(team="posteam", game_id="game_id", season="season").agg(ge=c("epa").mean(), gn=pl.len())
pg = on.filter(c("side") == "o").group_by("pid", "game_id").agg(k=pl.len())
miss = st5.join(tg.select("team", "game_id", "season"), on=["team", "season"]).join(pg, on=["pid", "game_id"], how="left").with_columns(out_=c("k").is_null())
mg = miss.group_by("team", "game_id", "season").agg(nm=c("out_").sum())
TG = tg.join(mg, on=["team", "game_id", "season"]).with_columns(ged=c("ge") - c("ge").mean().over("team", "season"), nmd=c("nm") - c("nm").mean().over("team", "season"))
X = np.column_stack([np.ones(TG.height), TG["nmd"].to_numpy().astype(float)])
b, (lo, hi) = slope_boot(TG["ged"].to_numpy(), X, TG["team"].to_numpy())
out(f"  {TG.height} team-games; {int((TG['nm'] > 0).sum())} missing 1+ starters; EPA a play per missing starter (team-season held) {b:+.4f} (90% {lo:+.4f} to {hi:+.4f}) -> {'holds' if hi < 0 else 'fails'}")
b2, _ = slope_boot(TG["ged"].to_numpy() - 0.02 * TG["nmd"].to_numpy(), X, TG["team"].to_numpy(), nb=200)
out(f"  W37: planted -0.02 a missing starter -> {b2:+.4f} (about real - 0.02)")
olg = Gm.filter(c("grp") == "OL").select("pid", season=c("season") + 1, gp="g")
q10 = olg.group_by("season").agg(q=c("gp").quantile(0.1))
top5g = on.filter((c("side") == "o") & (c("grp") == "OL")).group_by("pid", "game_id", "season", "team").agg(k=pl.len()).sort("k", descending=True).group_by("game_id", "team").head(5)
top5g = top5g.join(olg, on=["pid", "season"], how="left").join(q10, on="season").with_columns(gp=c("gp").fill_null(c("q")))
wl = top5g.group_by("game_id", "team", "season").agg(mn=c("gp").mean(), lo5=c("gp").min(), k5=pl.len()).filter(c("k5") == 5)
TW = tg.join(wl, on=["team", "game_id", "season"]).filter(c("season") >= 2017).with_columns(ged=c("ge") - c("ge").mean().over("team", "season"), mnd=c("mn") - c("mn").mean().over("team", "season"), lod=c("lo5") - c("lo5").mean().over("team", "season"))
X = np.column_stack([np.ones(TW.height), TW["lod"].to_numpy(), TW["mnd"].to_numpy()])
b, (lo, hi) = slope_boot(TW["ged"].to_numpy(), X, TW["team"].to_numpy())
bm, (lom, him) = slope_boot(TW["ged"].to_numpy(), X, TW["team"].to_numpy(), k=2, nb=1000)
out(f"  side bet, the weakest link: the five's lowest last-season value {b:+.3f} (90% {lo:+.3f} to {hi:+.3f}) beside their mean {bm:+.3f} ({lom:+.3f} to {him:+.3f}), team-season held -> weakest {'adds' if lo > 0 else 'does not add'}")
wls = olc.join(olg.select("pid", "season", "gp"), on=["pid", "season"], how="left").join(q10, on="season", how="left").with_columns(gp=c("gp").fill_null(c("q")))
wls_ = wls.sort("n", descending=True).group_by("team", "season").head(5).group_by("team", "season").agg(lo5=c("gp").min())
wls0 = wls.sort("n", descending=True).group_by("team", "season").head(5).select("pid", "team", "season")
Dw = D.filter(c("side") == "o").join(wls_, on=["team", "season"])
r_, (lo, hi) = partial(Dw, "uv", ["uv0", "Pv", "Pg"], "lo5")
out(f"  PAYS I821 the weakest starter's last value (s+1 starters): beyond the gate's best, partial r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f}) -> {'pays' if lo > 0 else 'does not pay'}")

# ================================================================ the week-by-week gate
out("\n== the week-by-week gate: each game's unit value from last season's rates on that game's lineup, weighted by earlier games' shares ==")
gp_ = on.group_by("pid", "game_id", "season", "week", "side", "team").agg(k=pl.len())
gt = pl.concat([plays.group_by(team="posteam", game_id="game_id", season="season", week="week").agg(K=pl.len(), uvg=c("epa").mean()).with_columns(side=pl.lit("o")),
                plays.group_by(team="defteam", game_id="game_id", season="season", week="week").agg(K=pl.len(), uvg=-c("epa").mean()).with_columns(side=pl.lit("d"))]).sort("week")
gt = gt.with_columns(cumK=c("K").cum_sum().over("team", "season", "side") - c("K"), cumE=(c("uvg") * c("K")).cum_sum().over("team", "season", "side") - c("uvg") * c("K"))
gp_ = gp_.sort("week").with_columns(cumk=c("k").cum_sum().over("pid", "team", "season", "side") - c("k"))
W = gp_.join(gt.select("team", "game_id", "side", "cumK"), on=["team", "game_id", "side"]).join(mainS, on=["pid", "season", "side"], how="left").with_columns(c("sh0").fill_null(0))
W = W.with_columns(w=pl.when(c("cumK") > 0).then(c("cumk") / c("cumK")).otherwise(c("sh0")))
prevR = [G.select("pid", "side", season=c("season") + 1, g="g"), V.select("pid", "side", season=c("season") + 1, v="v"), x820.select("pid", "side", season=c("season") + 1, r820="x")]
for pr_ in prevR:
    W = W.join(pr_, on=["pid", "season", "side"], how="left")
W = W.with_columns([c(k).fill_null(0) for k in ("g", "v", "r820")])
WG = W.group_by("team", "game_id", "side").agg(Pg=(c("g") * c("w")).sum(), Pv=(c("v") * c("w")).sum(), P820=(c("r820") * c("w")).sum())
DG = gt.join(WG, on=["team", "game_id", "side"]).join(un.select("team", "side", uv0="uv", season=c("season") + 1), on=["team", "season", "side"])
DG = DG.with_columns(std=pl.when(c("cumK") > 0).then(c("cumE") / c("cumK")).otherwise(c("uv0"))).filter(c("season") >= 2017).drop_nulls(["uv0"])
out(f"  {DG.height} unit-games")
r_, (lo, hi) = partial(DG, "uvg", ["uv0", "std", "Pv"], "Pg", 1000)
out(f"  gate WAR's projection beyond last value, season-to-date and VOE's: partial r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f}) -> {'holds' if lo > 0 else 'fails'}")
for sd in ("o", "d"):
    r_, (lo, hi) = partial(DG.filter(c("side") == sd), "uvg", ["uv0", "std", "Pv"], "Pg", 500)
    out(f"    {'offense' if sd == 'o' else 'defense'}: {r_:+.3f} ({lo:+.3f} to {hi:+.3f})")
r_, (lo, hi) = partial(DG, "uvg", ["uv0", "std"], "Pv", 500)
out(f"  (reported) VOE's projection beyond last value and season-to-date: {r_:+.3f} ({lo:+.3f} to {hi:+.3f})")
Dd = DG.filter(c("side") == "d")
r_, (lo, hi) = partial(Dd, "uvg", ["uv0", "std", "Pv", "Pg"], "P820", 1000)
out(f"  I820's rushers, defense, beyond all of that and gate WAR: partial r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f}) -> {'holds' if lo > 0 else 'fails'}")
Dp = DG.with_columns(uvg=c("uvg") + 0.1 * DG["uvg"].std() * (c("Pg") - c("Pg").mean()) / c("Pg").std())
out(f"  W37: planted +0.1 sd -> {partial(Dp, 'uvg', ['uv0', 'std', 'Pv'], 'Pg', 100)[0]:+.3f}; shuffled -> {partial(DG.with_columns(Pg=c('Pg').shuffle(seed=9)), 'uvg', ['uv0', 'std', 'Pv'], 'Pg', 100)[0]:+.3f}")
for lab, wk in (("weeks 1-4", (1, 4)), ("weeks 5-18", (5, 18))):
    d = DG.filter(c("week").is_between(*wk))
    out(f"    {lab}: gate WAR {partial(d, 'uvg', ['uv0', 'std', 'Pv'], 'Pg', 300)[0]:+.3f}; I820 (defense) {partial(d.filter(c('side') == 'd'), 'uvg', ['uv0', 'std', 'Pv', 'Pg'], 'P820', 300)[0]:+.3f}")
