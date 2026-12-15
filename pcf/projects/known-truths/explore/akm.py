# ruff: noqa: E501, E702, E731, I001, E402
"""known-truths' AKM look (2026-12-15): the two-way model (players + team-seasons), I854-I871.
Odds and pass rules committed before this ran (IDEAS.md 5c9f9a7, 7752457).
Run from pcf/:  python -u projects/known-truths/explore/akm.py > projects/known-truths/explore/akm.txt
"""

from pcf.core.seal import seal

seal()

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
import scipy.sparse as sp
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge

from common import RAW, c, fr, games, out, pbp, season_glob

T0 = time.time()
tick = lambda: f"[{time.time() - T0:.0f}s]"
TOC = (c("interception") == 1) | (c("fumble_lost") == 1)
P = pbp(["game_id", "play_id", "season", "week", "posteam", "defteam", "play_type", "down", "ydstogo", "yardline_100", "epa", "yards_gained", "interception", "fumble_lost", "pass_oe", "posteam_score_post", "defteam_score_post"], seasons=range(2012, 2025))
P = P.filter(c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null() & c("down").is_not_null() & c("yards_gained").is_not_null()).with_columns(
    c("season").cast(pl.Int64), c("play_id").cast(pl.Float64), team=fr("posteam"), opp=fr("defteam"), to=TOC)
gtr = P.filter(c("season").is_between(2012, 2015) & ~c("to"))
FEAT = ["yards_gained", "down", "ydstogo", "yardline_100"]
g = HistGradientBoostingRegressor(max_iter=200, random_state=0).fit(gtr.select(FEAT).to_numpy(), gtr["epa"].to_numpy())
part = season_glob("participation", range(2016, 2025)).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Float64), offp="offense_players", defp="defense_players")
D = P.filter(c("season") >= 2016).join(part, on=["game_id", "play_id"], how="inner")
D = D.with_columns(o=c("offp").str.split(";"), d=c("defp").str.split(";")).filter((c("o").list.len() == 11) & (c("d").list.len() == 11))
D = D.with_columns(tko=c("team") + "_" + c("season").cast(pl.Utf8), tkd=c("opp") + "_" + c("season").cast(pl.Utf8)).sample(fraction=1.0, shuffle=True, seed=1)
PL = pl.scan_parquet(RAW + "players/players.parquet").select("gsis_id", "position", "draft_round", "rookie_season").filter(c("rookie_season").is_null() | (c("rookie_season") <= 2024)).collect()
GRP = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE", "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL", "OL": "OL",
       "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL", "OLB": "LB", "ILB": "LB", "MLB": "LB", "LB": "LB", "CB": "DB", "S": "DB", "FS": "DB", "SS": "DB", "DB": "DB", "SAF": "DB"}
pos = {r[0]: GRP.get(r[1]) for r in PL.iter_rows()}
draft = {r[0]: (r[2], r[3]) for r in PL.iter_rows()}
out(f"real lineup plays 2016-2024: {D.height:,}  {tick()}")


# ---------------------------------------------------------------- the model
def build(S, team=True, deff=True, drop=frozenset(), minsnap=50, C=10.0, okey="tko", dkey="tkd"):
    """Design: offense players (+1), defense players (−1), offense team-seasons (+C), defense team-seasons (−C). Players under minsnap get no column."""
    n = S.height
    o_ids, d_ids = S["o"].to_list(), S["d"].to_list()
    fo = [p for l in o_ids for p in l]; fd = [p for l in d_ids for p in l]
    uo, co = np.unique(fo, return_counts=True); ud, cd = np.unique(fd, return_counts=True)
    ko = [p for p, k in zip(uo, co) if k >= minsnap and p not in drop]; kd = [p for p, k in zip(ud, cd) if k >= minsnap]
    io = {p: i for i, p in enumerate(ko)}; idd = {p: i for i, p in enumerate(kd)}
    r = np.repeat(np.arange(n), 11)
    jo = np.array([io.get(p, -1) for p in fo]); jd = np.array([idd.get(p, -1) for p in fd])
    Xo = sp.csr_matrix((np.ones((jo >= 0).sum()), (r[jo >= 0], jo[jo >= 0])), shape=(n, len(ko)))
    Xd = sp.csr_matrix((np.ones((jd >= 0).sum()), (r[jd >= 0], jd[jd >= 0])), shape=(n, len(kd)))
    blocks = [Xo, -Xd]; meta = {"po": ko, "pd": kd, "so": np.asarray(Xo.sum(0)).ravel(), "sd": np.asarray(Xd.sum(0)).ravel()}
    if team:
        to, ti = np.unique(S[okey].to_numpy(), return_inverse=True)
        blocks.append(sp.csr_matrix((np.full(n, C), (np.arange(n), ti)), shape=(n, len(to)))); meta["to"] = list(to)
        if deff:
            td, tj = np.unique(S[dkey].to_numpy(), return_inverse=True)
            blocks.append(sp.csr_matrix((np.full(n, -C), (np.arange(n), tj)), shape=(n, len(td)))); meta["td"] = list(td)
    meta["C"] = C
    return sp.hstack(blocks).tocsr(), meta


def fit(X, y, meta, alphas=(300, 1000, 3000, 10000), alpha=None, w=None, tol=1e-4):
    if alpha is None:
        cut = int(X.shape[0] * 0.8); best = []
        for a in alphas:
            m = Ridge(alpha=a, solver="sparse_cg", tol=1e-4).fit(X[:cut], y[:cut])
            best.append((((m.predict(X[cut:]) - y[cut:]) ** 2).mean(), a))
        alpha = min(best)[1]
    m = Ridge(alpha=alpha, solver="sparse_cg", tol=tol).fit(X, y, sample_weight=w)
    co = m.coef_; no, nd = len(meta["po"]), len(meta["pd"])
    res = {"alpha": alpha,
           "off": dict(zip(meta["po"], co[:no])),          # effect on the offense's EPA a play
           "def": dict(zip(meta["pd"], -co[no:no + nd])),  # effect on the offense's EPA (a good defender is negative)
           "so": dict(zip(meta["po"], meta["so"])), "sd": dict(zip(meta["pd"], meta["sd"]))}
    k = no + nd
    if "to" in meta:
        res["to"] = dict(zip(meta["to"], co[k:k + len(meta["to"])] * meta["C"])); k += len(meta["to"])
    if "td" in meta:
        res["td"] = dict(zip(meta["td"], -co[k:k + len(meta["td"])] * meta["C"]))  # effect on the offense's EPA (good defense negative)
    return res


def boot(n, f, nb=1000, seed=0, groups=None):
    rng = np.random.default_rng(seed); v = []
    if groups is None:
        for _ in range(nb):
            v.append(f(rng.integers(0, n, n)))
    else:
        u, inv = np.unique(groups, return_inverse=True); members = [np.flatnonzero(inv == i) for i in range(len(u))]
        for _ in range(nb):
            v.append(f(np.concatenate([members[i] for i in rng.integers(0, len(u), len(u))])))
    v = np.array(v); return np.nanpercentile(v, 5), np.nanpercentile(v, 95)


# ---------------------------------------------------------------- the harder fake league (I854, I855, I860's W37, I868's null, I870)
def fake(seasons=(2018, 2019, 2020), SD=0.6, TSD=0.8, rho=0.0, seed=20261219):
    """Real lineups, real outcomes shuffled across lineups within season, player skill (sd SD yards) and offense and defense team-season effects (sd TSD yards) planted in yards.
    rho: planted sorting, the correlation of a player's skill with the mean team effect of the team-seasons he plays for."""
    rng = np.random.default_rng(seed)
    L = D.filter(c("season").is_in(list(seasons)))
    real = P.filter(c("season").is_in(list(seasons))).select("season", "yards_gained", "epa", "to", ndn="down", nyd="ydstogo", nyl="yardline_100")
    parts = []
    for s in seasons:
        a = L.filter(c("season") == s); rs = real.filter(c("season") == s)
        r = rs.sample(n=a.height, with_replacement=a.height > rs.height, seed=seed + s, shuffle=True)
        parts.append(pl.concat([a.select("season", "o", "d", "tko", "tkd"), r.select(ny="yards_gained", ne="epa", to="to", ndn="ndn", nyd="nyd", nyl="nyl")], how="horizontal"))
    F = pl.concat(parts)
    tks = sorted(set(F["tko"].to_list()) | set(F["tkd"].to_list()))
    T_o = dict(zip(tks, rng.normal(0, TSD, len(tks)))); T_d = dict(zip(tks, rng.normal(0, TSD, len(tks))))
    # each player's snap-weighted mean team effect (offense players: their offense team-seasons; defense: their defense team-seasons)
    eo = F.select("o", "tko").explode("o").group_by("o").agg(tm=c("tko").replace_strict(T_o).mean(), n=pl.len())
    ed = F.select("d", "tkd").explode("d").group_by("d").agg(tm=c("tkd").replace_strict(T_d).mean(), n=pl.len())
    so, sdd = {}, {}
    for E, dst in ((eo, so), (ed, sdd)):
        tm = E["tm"].to_numpy(); z = (tm - tm.mean()) / tm.std() if tm.std() > 0 else np.zeros(len(tm))
        sk = SD * (rho * z + np.sqrt(1 - rho ** 2) * rng.normal(0, 1, len(z)))
        dst.update(zip(E[E.columns[0]].to_list(), sk))
    shift = np.array([sum(so[p] for p in l) for l in F["o"].to_list()]) - np.array([sum(sdd[p] for p in l) for l in F["d"].to_list()])
    tshift = F["tko"].replace_strict(T_o).to_numpy() - F["tkd"].replace_strict(T_d).to_numpy()
    fy = F["ny"].to_numpy() + shift + tshift
    sit = F.select("ndn", "nyd", "nyl").to_numpy()
    proc = g.predict(np.c_[fy, sit]); dk = (g.predict(np.c_[fy + 1, sit]) - proc).mean()
    y = np.where(F["to"].to_numpy(), F["ne"].to_numpy(), proc)
    F = F.with_columns(y=pl.Series(y))
    truth = {"off": {p: v * dk for p, v in so.items()}, "def": {p: -v * dk for p, v in sdd.items()},
             "to": {k: v * dk for k, v in T_o.items()}, "td": {k: -v * dk for k, v in T_d.items()}}
    return F, truth, dk


def scored(res, truth, side, minsnap=300):
    sn = res["so" if side == "off" else "sd"]
    ps = [p for p, k in sn.items() if k >= minsnap]
    return ps, np.array([truth[side][p] for p in ps]), np.array([res[side][p] for p in ps])


def player_rank(res, truth, minsnap=300):
    t, e = [], []
    for side in ("off", "def"):
        _, a, b = scored(res, truth, side, minsnap); t.append(a); e.append(b)
    t, e = np.concatenate(t), np.concatenate(e)
    return spearmanr(t, e).correlation, t, e


out(f"\n== I854: the two-way model on known truth (harder fake league: real 2018-2020 lineups, outcomes shuffled, player skill sd 0.6 yd and offense and defense team-season effects sd 0.8 yd planted)  {tick()}")
out("   deviation: skill is planted in yards only; completion and pressure can't be planted in a league of whole shuffled plays without inventing play mechanics")
F1, tr1, dk = fake()
Xp, mp = build(F1, team=False); rp = fit(Xp, F1["y"].to_numpy(), mp)
Xt, mt = build(F1); rt = fit(Xt, F1["y"].to_numpy(), mt)
rr_p, tt, ep = player_rank(rp, tr1); rr_t, _, et = player_rank(rt, tr1)
tk = [k for k in rt["to"] if k in tr1["to"]]
r_to = spearmanr([tr1["to"][k] for k in tk], [rt["to"][k] for k in tk]).correlation
r_td = spearmanr([tr1["td"][k] for k in rt["td"]], [rt["td"][k] for k in rt["td"]]).correlation
out(f"  players (300+ snaps, n {len(tt)}): rank r player-only ridge {rr_p:+.3f} (alpha {rp['alpha']}), two-way {rr_t:+.3f} (alpha {rt['alpha']})")
out(f"  team-season effects: offense rank r {r_to:+.3f}, defense {r_td:+.3f} (n {len(tk)})")
F0, tr0, _ = fake(TSD=0.0)
X0p, m0p = build(F0, team=False); r0p = fit(X0p, F0["y"].to_numpy(), m0p, alpha=rp["alpha"])
X0t, m0t = build(F0); r0t = fit(X0t, F0["y"].to_numpy(), m0t, alpha=rt["alpha"])
_, t0, e0p = player_rank(r0p, tr0); _, _, e0t = player_rank(r0t, tr0)
mv = (e0t - e0p).std() / t0.std()
out(f"  W37: with no team effect planted, two-way vs player-only credit moves {mv:.1%} of a skill sd; rank r {spearmanr(t0, e0p).correlation:+.3f} → {spearmanr(t0, e0t).correlation:+.3f}")
ok = rr_t >= rr_p - 0.02 and min(r_to, r_td) >= 0.7 and mv < 0.05
out(f"  I854 pass rule (players within 0.02 of player-only, team effects rank r 0.7+, W37 move under 5%): {'PASS' if ok else 'FAIL'}")

out(f"\n== I855: few movers, a blurry split (leak of a team's planted effect into its players' credit, by how many movers connect the team)  {tick()}")
rows = []
for side, tkey, plist in (("off", "to", "o"), ("def", "td", "d")):
    key = "tko" if side == "off" else "tkd"
    E = F1.select(plist, key).explode(plist).group_by(plist, key).agg(n=pl.len())
    teams_of = E.group_by(plist).agg(nt=c(key).n_unique())
    E = E.join(teams_of, on=plist)
    for k, grp in E.group_by(key):
        k = k[0]
        movers = grp.filter((c("nt") > 1) & (c("n") >= 100)).height
        ps = [p for p in grp[plist].to_list() if p in rt[side]]
        w = grp.filter(c(plist).is_in(ps))["n"].to_numpy(); ps = grp.filter(c(plist).is_in(ps))[plist].to_list()
        err = np.array([rt[side][p] - tr1[side][p] for p in ps])
        rows.append((side, k, movers, (w * err).sum() / w.sum(), tr1[tkey][k]))
M = pl.DataFrame(rows, schema=["side", "k", "movers", "perr", "T"], orient="row")
M = M.with_columns(terc=c("movers").rank("ordinal").over("side") * 3 // (pl.len().over("side") + 1))
slope = lambda d: np.polyfit(d["T"], d["perr"], 1)[0] * 11  # 11 players on the field: the share of the team effect that moved into its players
for t in (0, 1, 2):
    d = M.filter(c("terc") == t); out(f"  tercile {t} (movers {d['movers'].min()}-{d['movers'].max()}): {slope(d):.0%} of a team effect leaks into its players")
lo_, hi_ = M.filter(c("terc") == 0), M.filter(c("terc") == 2)
diff = slope(lo_) - slope(hi_)
bs855 = [slope(lo_.sample(fraction=1, with_replacement=True, seed=b)) - slope(hi_.sample(fraction=1, with_replacement=True, seed=b + 10000)) for b in range(500)]
ci = np.percentile(bs855, [5, 95])
out(f"  bottom minus top tercile: {100 * diff:+.0f} points (90% {100 * ci[0]:+.0f} to {100 * ci[1]:+.0f})")
out(f"  I855 pass rule (bottom tercile leaks more, interval above zero): {'PASS' if ci[0] > 0 else 'FAIL'}")

out(f"\n== I860's W37 (a planted sorting, rho 0.3) and I870 (do RB and OL teammates' errors trade off?)  {tick()}")


def sorting(res, F, side):
    key, plist = ("tko", "o") if side == "off" else ("tkd", "d")
    tdict = res["to"] if side == "off" else res["td"]
    E = F.select(plist, key).explode(plist).filter(c(plist).is_in(list(res[side]))).group_by(plist).agg(tm=c(key).replace_strict(tdict, default=None).mean(), n=pl.len()).filter(c("n") >= 300)
    return E[plist].to_list(), np.array([res[side][p] for p in E[plist].to_list()]), E["tm"].to_numpy()


for rho in (0.3, 0.0):
    Fs, trs, _ = fake(rho=rho, seed=20261220)
    Xs_, ms_ = build(Fs); rs_ = fit(Xs_, Fs["y"].to_numpy(), ms_, alpha=rt["alpha"])
    vals = []
    for side in ("off", "def"):
        ps, pe, te = sorting(rs_, Fs, side)
        tr_t = sorting({side: trs[side], "to": trs["to"], "td": trs["td"]} | {"so": rs_["so"], "sd": rs_["sd"]}, Fs, side)
        true_r = np.corrcoef(np.array([trs[side][p] for p in tr_t[0]]), tr_t[2])[0, 1]
        out(f"  planted rho {rho}, {side}: true sorting r {true_r:+.3f}, recovered from the two-way model {np.corrcoef(pe, te)[0, 1]:+.3f}")
# I870 on the team league F1/rt: snap-weighted mean error of a team-season's RBs against its OLs
E = F1.select("o", "tko").explode("o").group_by("o", "tko").agg(n=pl.len()).filter(c("o").is_in(list(rt["off"])))
E = E.with_columns(grp=c("o").replace_strict(pos, default=None), err=c("o").replace_strict({p: rt["off"][p] - tr1["off"][p] for p in rt["off"]}, default=None))
G = E.filter(c("grp").is_in(["RB", "OL"])).group_by("tko", "grp").agg(e=(c("err") * c("n")).sum() / c("n").sum()).pivot(on="grp", index="tko", values="e").drop_nulls()
r870 = np.corrcoef(G["RB"], G["OL"])[0, 1]
ci870 = boot(G.height, lambda i: np.corrcoef(G["RB"].to_numpy()[i], G["OL"].to_numpy()[i])[0, 1])
out(f"  I870 (fake league, where truth is known): team-seasons' RB error against OL error r {r870:+.3f} (90% {ci870[0]:+.3f} to {ci870[1]:+.3f}), n {G.height}")

# ---------------------------------------------------------------- real plays, pooled 2016-2024
out(f"\n== The two-way model on real plays, 2016-2024 pooled (players constant across seasons, team-seasons apart)  {tick()}")
y = D["epa"].to_numpy()
XF, mF = build(D); RF = fit(XF, y, mF)
out(f"  alpha {RF['alpha']}; players with columns: offense {len(mF['po']):,}, defense {len(mF['pd']):,}; team-seasons {len(mF['to'])}  {tick()}")

out(f"\n== I867: offense team effects with and without the defense's team-seasons  {tick()}")
XnD, mnD = build(D, deff=False); RnD = fit(XnD, y, mnD, alpha=RF["alpha"])
k = list(RF["to"]); a, b = np.array([RF["to"][x] for x in k]), np.array([RnD["to"][x] for x in k])
r867 = np.corrcoef(a, b)[0, 1]
out(f"  r {r867:+.3f}; the defense's share of the offense effects' variance {1 - r867 ** 2:.1%}")
out(f"  I867 pass rule (r 0.90 or less): {'PASS' if r867 <= 0.90 else 'FAIL'}")

out(f"\n== I863: the QB as his own player effect, or left in the team  {tick()}")
qbs = frozenset(p for p in mF["po"] if pos.get(p) == "QB")
XnQ, mnQ = build(D, drop=qbs); RnQ = fit(XnQ, y, mnQ, alpha=RF["alpha"])
for grp in ("WR", "OL", "TE", "RB"):
    ps = [p for p in mF["po"] if pos.get(p) == grp and RF["so"][p] >= 300]
    a, b = np.array([RF["off"][p] for p in ps]), np.array([RnQ["off"][p] for p in ps])
    ch = a.var() / b.var() - 1
    ci = boot(len(ps), lambda i: a[i].var() / b[i].var() - 1)
    out(f"  {grp} (n {len(ps)}): variance with the QB separated vs left in the team {100 * ch:+.1f}% (90% {100 * ci[0]:+.1f} to {100 * ci[1]:+.1f}); r between the two {np.corrcoef(a, b)[0, 1]:+.3f}")
    if grp == "WR":
        ok863 = ch <= -0.15 and ci[1] < 0
out(f"  I863 pass rule (WR variance falls 15%+ with the QB separated, interval below zero): {'PASS' if ok863 else 'FAIL'}")

out(f"\n== I864: does limited mobility inflate variance? raw variance against the split-half covariance (odd and even games fit apart)  {tick()}")
gid = D["game_id"].to_numpy(); half = np.array([hash(x) % 2 for x in gid])
for lab, al in (("near-unpenalized (alpha 1)", 1.0), (f"the ridge (alpha {RF['alpha']})", RF["alpha"])):
    Rfull = fit(XF, y, mF, alpha=al, tol=1e-6)
    Rh = [fit(XF[half == h], y[half == h], mF, alpha=al / 2, tol=1e-6) for h in (0, 1)]  # half the data, half the penalty: the same shrinkage
    for side, sk in (("off", "so"), ("def", "sd")):
        ps = [p for p in Rfull[side] if Rfull[sk][p] >= 300]
        raw = np.array([Rfull[side][p] for p in ps]); h0 = np.array([Rh[0][side][p] for p in ps]); h1 = np.array([Rh[1][side][p] for p in ps])
        cov = np.cov(h0, h1)[0, 1]; rv = raw.var()
        ci = boot(len(ps), lambda i: raw[i].var() / np.cov(h0[i], h1[i])[0, 1] - 1)
        out(f"  {lab}, {side} players (n {len(ps)}): raw variance {rv:.2e}, split-half covariance {cov:.2e}: raw overstates by {100 * (rv / cov - 1):+.0f}% (90% {100 * ci[0]:+.0f} to {100 * ci[1]:+.0f})")
        if al == 1.0 and side == "off":
            ok864 = rv / cov - 1 >= 0.10 and ci[0] > 0
out(f"  I864 pass rule (unpenalized raw variance overstates by 10%+, offense, interval above zero): {'PASS' if ok864 else 'FAIL'}")

out(f"\n== I860: good players on good teams? (sorting on real plays)  {tick()}")
rs860 = []
for side in ("off", "def"):
    ps, pe, te = sorting(RF, D, side)
    r = np.corrcoef(pe, te)[0, 1]; ci = boot(len(ps), lambda i: np.corrcoef(pe[i], te[i])[0, 1])
    out(f"  {side} (n {len(ps)}): r(player effect, his team-seasons' mean effect) {r:+.3f} (90% {ci[0]:+.3f} to {ci[1]:+.3f})")
    rs860.append((r, ci))
out("  note: on the fake league above, the two-way model's bias on sorting with nothing planted is the yardstick for these numbers")

out(f"\n== I869: sorting on rookie contracts (years 1-3 of drafted players) against veteran movers (year 5+, new team)  {tick()}")
ps_rows = []
for side, plist, key in (("off", "o", "tko"), ("def", "d", "tkd")):
    E = D.select(plist, key, "season").explode(plist).filter(c(plist).is_in(list(RF[side]))).group_by(plist, "season").agg(k=c(key).mode().first(), n=pl.len()).filter(c("n") >= 300)
    for p, s, k, n in E.iter_rows():
        ps_rows.append((side, p, s, k, RF[side][p], (RF["to"] if side == "off" else RF["td"]).get(k)))
S9 = pl.DataFrame(ps_rows, schema=["side", "p", "season", "k", "pe", "te"], orient="row").sort("p", "side", "season")
S9 = S9.with_columns(prevk=c("k").shift(1).over("p", "side"), prevs=c("season").shift(1).over("p", "side"))
S9 = S9.with_columns(team=c("k").str.slice(0, 3).str.strip_chars("_"), prevteam=c("prevk").str.slice(0, 3).str.strip_chars("_"))
S9 = S9.with_columns(dr=c("p").replace_strict({p: v[0] for p, v in draft.items()}, default=None), rk=c("p").replace_strict({p: v[1] for p, v in draft.items()}, default=None))
rook = S9.filter(c("dr").is_not_null() & ((c("season") - c("rk")) <= 2))
vet = S9.filter(((c("season") - c("rk")) >= 4) & c("prevteam").is_not_null() & (c("team") != c("prevteam")) & (c("prevs") == c("season") - 1))
for lab, T in (("rookie contracts", rook), ("veteran movers", vet)):
    out(f"  {lab}: n {T.height}, sorting r {np.corrcoef(T['pe'], T['te'])[0, 1]:+.3f} (offense {np.corrcoef(T.filter(c('side') == 'off')['pe'], T.filter(c('side') == 'off')['te'])[0, 1]:+.3f}, defense {np.corrcoef(T.filter(c('side') == 'def')['pe'], T.filter(c('side') == 'def')['te'])[0, 1]:+.3f})")
a1, b1, a2, b2 = rook["pe"].to_numpy(), rook["te"].to_numpy(), vet["pe"].to_numpy(), vet["te"].to_numpy()
d869 = np.corrcoef(a1, b1)[0, 1] - np.corrcoef(a2, b2)[0, 1]
rng = np.random.default_rng(3); bs = []
for _ in range(1000):
    i, j = rng.integers(0, len(a1), len(a1)), rng.integers(0, len(a2), len(a2)); bs.append(np.corrcoef(a1[i], b1[i])[0, 1] - np.corrcoef(a2[j], b2[j])[0, 1])
out(f"  rookie minus veteran: {d869:+.3f} (90% {np.percentile(bs, 5):+.3f} to {np.percentile(bs, 95):+.3f})")
out(f"  I869 pass rule (rookie sorting 0.05+ below veterans', interval below zero): {'PASS' if d869 <= -0.05 and np.percentile(bs, 95) < 0 else 'FAIL'}")

out(f"\n== I859: the coach as the firm (net team-season effect, offense minus defense allowed; coaches who changed teams)  {tick()}")
gm = games().filter(c("season").is_between(2016, 2024) & (c("game_type") == "REG"))
hc = pl.concat([gm.select("season", team=fr("home_team"), coach="home_coach"), gm.select("season", team=fr("away_team"), coach="away_coach")]).group_by("season", "team").agg(coach=c("coach").mode().first())
hc = hc.with_columns(k=c("team") + "_" + c("season").cast(pl.Utf8), net=(c("team") + "_" + c("season").cast(pl.Utf8)).replace_strict({k: RF["to"].get(k, np.nan) - RF["td"].get(k, np.nan) for k in RF["to"]}, default=None)).sort("coach", "season")
pairs = []
for coach, gdf in hc.group_by("coach"):
    rows_ = gdf.sort("season").rows(named=True)
    for x, z in zip(rows_[:-1], rows_[1:]):
        if z["team"] != x["team"]:
            pairs.append((coach[0], x["net"], z["net"]))
pa = np.array([(p[1], p[2]) for p in pairs], float)
r859 = np.corrcoef(pa[:, 0], pa[:, 1])[0, 1]
rng = np.random.default_rng(4); nulls = [np.corrcoef(pa[:, 0], rng.permutation(pa[:, 1]))[0, 1] for _ in range(19)]
out(f"  coach moves: {len(pa)}; carry r of the net effect (last season at the old team → first at the new) {r859:+.3f}; 19 shuffled copies top {max(nulls):+.3f}")
# the same for players' teams: a team-season's net effect carries to the team's next season (for scale)
out(f"  I859 pass rule (carry r 0.2+, above all 19 shuffles): {'PASS' if r859 >= 0.2 and r859 > max(nulls) else 'FAIL'}")

out(f"\n== I871: what the team effect is made of (offense team-season effects against pass rate over expected; play action and motion from FTN 2022-2024)  {tick()}")
beh = D.group_by("tko", "season").agg(proe=c("pass_oe").mean())
ftn = season_glob("ftn_charting", [2022, 2023, 2024]).select(game_id="nflverse_game_id", play_id=c("nflverse_play_id").cast(pl.Float64), pa_=c("is_play_action").cast(pl.Float64), mo=c("is_motion").cast(pl.Float64))
fb = D.join(ftn, on=["game_id", "play_id"], how="inner").group_by("tko").agg(pa_=c("pa_").mean(), mo=c("mo").mean())
beh = beh.join(fb, on="tko", how="left").with_columns(te=c("tko").replace_strict(RF["to"], default=None))


def loso_r2(B, cols, nshuf=19):
    B = B.drop_nulls(cols + ["te"])
    def r2(yv):
        pred = np.zeros(B.height)
        for s in B["season"].unique().to_list():
            m = (B["season"] == s).to_numpy(); Xm = np.c_[np.ones(B.height), B.select(cols).to_numpy()]
            co_ = np.linalg.lstsq(Xm[~m], yv[~m], rcond=None)[0]; pred[m] = Xm[m] @ co_
        return 1 - ((yv - pred) ** 2).sum() / ((yv - yv.mean()) ** 2).sum()
    yv = B["te"].to_numpy(); rng = np.random.default_rng(5)
    return r2(yv), max(r2(rng.permutation(yv)) for _ in range(nshuf)), B.height


for lab, cols in (("PROE, 2016-2024", ["proe"]), ("PROE + play action + motion, 2022-2024", ["proe", "pa_", "mo"])):
    r2, nmax, n = loso_r2(beh if "pa_" not in cols else beh.filter(c("season") >= 2022), cols)
    out(f"  {lab} (n {n}): held-out R² {r2:.1%}; 19 shuffles top {nmax:.1%}")
    if "pa_" in cols:
        ok871 = r2 >= 0.20 and r2 > nmax
out(f"  I871 pass rule (behaviours explain 20%+ held out, above shuffles; read on the FTN seasons): {'PASS' if ok871 else 'FAIL'}")

# ---------------------------------------------------------------- per-season models: I856, I857, I858, I865, I866, I868
out(f"\n== Per-season models: player-only (as I847) and two-way (each player against his own team); one alpha for every season (carry depends on it: a check showed 0.20, 0.41 and 0.50 at 1000, 3000, 10000)  {tick()}")


def per_season(alpha):
    rows = []
    for s in range(2016, 2025):
        S = D.filter(c("season") == s); ys = S["epa"].to_numpy()
        X1, m1 = build(S, team=False, minsnap=1); R1 = fit(X1, ys, m1, alpha=alpha)
        X2, m2 = build(S, minsnap=1); R2 = fit(X2, ys, m2, alpha=alpha)
        tmo = dict(S.select("o", "team").explode("o").group_by("o").agg(t=c("team").mode().first()).iter_rows())
        tmd = dict(S.select("d", "opp").explode("d").group_by("d").agg(t=c("opp").mode().first()).iter_rows())
        for side, tm, sk in (("off", tmo, "so"), ("def", tmd, "sd")):
            for p, v in R1[side].items():
                sign = 1 if side == "off" else -1  # goodness: higher is better on both sides
                rows.append((p, side, s, R1[sk][p], tm[p], sign * v, sign * R2[side][p], pos.get(p)))
    R = pl.DataFrame(rows, schema=["p", "side", "season", "snaps", "team", "solo", "two", "grp"], orient="row")
    A = R.join(R.with_columns(season=c("season") - 1), on=["p", "side", "season"], suffix="_n").filter((c("snaps") >= 500) & (c("snaps_n") >= 500)).with_columns(mover=c("team") != c("team_n"))
    return R, A


def carry_tab(A, show=True):
    car = {}
    for lab, T in (("movers", A.filter(c("mover"))), ("stayers", A.filter(~c("mover")))):
        a, b, a2, b2 = (T[x].to_numpy() for x in ("solo", "solo_n", "two", "two_n"))
        r1, r2_ = np.corrcoef(a, b)[0, 1], np.corrcoef(a2, b2)[0, 1]
        ci = boot(T.height, lambda i: np.corrcoef(a2[i], b2[i])[0, 1] - np.corrcoef(a[i], b[i])[0, 1], groups=T["p"].to_numpy())
        car[lab] = (r1, r2_, ci)
        if show:
            out(f"  {lab} (n {T.height}): player-only {r1:+.3f}, two-way {r2_:+.3f}; difference {r2_ - r1:+.3f} (90% {ci[0]:+.3f} to {ci[1]:+.3f})")
    return car


for al in (1000, 10000):
    _, Ax = per_season(al); cx = carry_tab(Ax, show=False)
    out(f"  check at alpha {al}: movers {cx['movers'][0]:+.3f} → {cx['movers'][1]:+.3f}; stayers {cx['stayers'][0]:+.3f} → {cx['stayers'][1]:+.3f}  {tick()}")
R, A = per_season(3000)
out(f"\n== I856 and I857: carry, season s against s+1, 500+ snaps both (player-only against two-way), alpha 3000  {tick()}")
car = carry_tab(A)
r1m, r2m, cim = car["movers"]; r1s, r2s, _ = car["stayers"]
out(f"  I856 pass rule (movers carry more from the two-way model, interval above zero): {'PASS' if r2m > r1m and cim[0] > 0 else 'FAIL'}")
closed = (r1s - r2s) / (r1s - r1m)
out(f"  I857: stayers {r1s:+.3f} → {r2s:+.3f}; {closed:.0%} of the gap to the movers' {r1m:+.3f} closed. Pass rule (half or more): {'PASS' if closed >= 0.5 else 'FAIL'}")

out(f"\n== I858 (and I870's second half): team share of credit by position group (player-only credit at alpha 3000, 300+ snaps, intraclass correlation over team-seasons)  {tick()}")
Rg = R.filter((c("snaps") >= 300) & c("grp").is_not_null()).with_columns(k=c("team") + "_" + c("season").cast(pl.Utf8))


def tshare(T):
    """Intraclass correlation (one-way ANOVA estimator, unequal groups): the share of credit variance between team-seasons, corrected for group size."""
    v = T["solo"].to_numpy(); k = T["k"].to_numpy()
    u, inv = np.unique(k, return_inverse=True); nk = np.bincount(inv); g_ = len(u); N = len(v)
    if g_ < 3 or N - g_ < 3: return np.nan
    mu = np.bincount(inv, v) / nk
    msb = (nk * (mu - v.mean()) ** 2).sum() / (g_ - 1); msw = ((v - mu[inv]) ** 2).sum() / (N - g_)
    n0 = (N - (nk ** 2).sum() / N) / (g_ - 1)
    return (msb - msw) / (msb + (n0 - 1) * msw)


shares = {}
for grp in ("QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"):
    T = Rg.filter(c("grp") == grp)
    sh = tshare(T); rng = np.random.default_rng(6)
    null = np.mean([tshare(T.with_columns(k=pl.Series(rng.permutation(T["k"].to_numpy())))) for _ in range(19)])
    ks = T["k"].to_numpy(); uk = np.unique(ks); idx = {k_: np.flatnonzero(ks == k_) for k_ in uk}
    bs_ = []
    for b_ in range(300):  # resample team-seasons, relabelled so a drawn twice stays two groups
        pick = rng.integers(0, len(uk), len(uk))
        rr_ = np.concatenate([idx[uk[q]] for q in pick]); lab_ = np.concatenate([[f"{z}_{q}"] * len(idx[uk[q]]) for z, q in enumerate(pick)])
        bs_.append(tshare(T[rr_].with_columns(k=pl.Series(lab_))))
    ci = np.nanpercentile(bs_, [5, 95])
    shares[grp] = (sh, ci)
    out(f"  {grp} (n {T.height}, team-seasons {len(uk)}): intraclass r {sh:.0%} (90% {100 * ci[0]:.0f}% to {100 * ci[1]:.0f}%); shuffled teams {null:.0%}")
order = sorted(shares, key=lambda k: -shares[k][0])
out(f"  order: {', '.join(order)}")
ok858 = order[0] == "OL" and shares["OL"][1][0] > shares[order[1]][1][1]
out(f"  I858 pass rule (OL largest, its interval clear of the next group's): {'PASS' if ok858 else 'FAIL'}")
out(f"  I870 second half (RB the lowest team share): {'yes' if order[-1] == 'RB' else 'no, RB ranks ' + str(order.index('RB') + 1) + ' of 8'}")

out(f"\n== I866: rookies start shrunk? Day 1-2 picks' two-way credit in year 1 against year 3 (300+ snaps both)  {tick()}")
Rk = R.with_columns(dr=c("p").replace_strict({p: v[0] for p, v in draft.items()}, default=None), rk=c("p").replace_strict({p: v[1] for p, v in draft.items()}, default=None)).filter(c("snaps") >= 300)
y1 = Rk.filter(c("season") == c("rk")); y3 = Rk.filter(c("season") == c("rk") + 2)
J = y1.join(y3, on=["p", "side"], suffix="_3")
for lab, T in (("Day 1-2 picks (rounds 1-2)", J.filter(c("dr") <= 2)), ("later picks (rounds 3-7)", J.filter(c("dr") >= 3))):
    d = (T["two_3"] - T["two"]).to_numpy(); m3 = T["two_3"].mean(); m1 = T["two"].mean()
    ci = boot(len(d), lambda i: d[i].mean())
    out(f"  {lab}: n {T.height}; year 1 mean {m1:+.4f}, year 3 {m3:+.4f}; year 3 minus year 1 {d.mean():+.4f} (90% {ci[0]:+.4f} to {ci[1]:+.4f}); sd year 1 {T['two'].std():.4f}, year 3 {T['two_3'].std():.4f}")
    if "Day 1-2" in lab:
        ok866 = ci[0] > 0 and m3 > 0 and d.mean() >= 0.15 * abs(m3)
out(f"  I866 pass rule (year 1 below year 3 by 15%+ of year 3, interval above zero): {'PASS' if ok866 else 'FAIL'}")

out(f"\n== I868: snaps against the size of a player's effect, within groups, against the fake league's same-snaps null  {tick()}")
Ff, trf, _ = fake(TSD=0.0, seed=20261221)
Xf_, mf_ = build(Ff); Rff = fit(Xf_, Ff["y"].to_numpy(), mf_, alpha=rt["alpha"])
D3 = D.filter(c("season").is_between(2018, 2020)); X3, m3_ = build(D3); R3 = fit(X3, D3["epa"].to_numpy(), m3_, alpha=rt["alpha"])


def snapr(res):
    out_ = {}
    for side, sk in (("off", "so"), ("def", "sd")):
        for p, v in res[side].items():
            gp = pos.get(p)
            if gp: out_.setdefault(gp, []).append((res[sk][p], abs(v)))
    return {gp: spearmanr(*zip(*v)).correlation for gp, v in out_.items() if len(v) > 50}


sr_real, sr_fake = snapr(R3), snapr(Rff)
gs_ = [gp for gp in sr_real if gp in sr_fake]
dd = np.array([sr_real[gp] - sr_fake[gp] for gp in gs_])
for gp in gs_:
    out(f"  {gp}: real r(snaps, |effect|) {sr_real[gp]:+.3f}, fake league with no link {sr_fake[gp]:+.3f}")
out(f"  mean over groups: real {np.mean([sr_real[g_] for g_ in gs_]):+.3f}, null {np.mean([sr_fake[g_] for g_ in gs_]):+.3f}; difference {dd.mean():+.3f} (groups above the null {int((dd > 0).sum())} of {len(dd)})")
ci = boot(len(dd), lambda i: dd[i].mean())
out(f"  I868 pass rule (real beats the null, interval above zero): {'PASS' if ci[0] > 0 else 'FAIL'} (90% {ci[0]:+.3f} to {ci[1]:+.3f})")

out(f"\n== I865: team effects in weeks with 2+ of the 11 most-used offensive starters missing, against full weeks (per-season two-way, offense team columns split)  {tick()}")
pairs865, nullr = [], []
for s in range(2016, 2025):
    S = D.filter(c("season") == s)
    top = S.select("o", "team").explode("o").group_by("team", "o").agg(n=pl.len()).sort("n", descending=True).group_by("team").head(11).group_by("team").agg(st=c("o"))
    st = {t: set(v) for t, v in top.iter_rows()}
    wk = S.select("team", "week", "o").explode("o").group_by("team", "week").agg(pp=c("o").unique())
    shuf = {(t, w): len(st[t] - set(pp)) >= 2 for t, w, pp in wk.iter_rows()}
    S = S.with_columns(inj=pl.Series([shuf[(t, w)] for t, w in zip(S["team"], S["week"])]))
    def split_fit(flag):
        S2 = S.with_columns(ksplit=c("team") + pl.when(pl.Series(flag)).then(pl.lit("_x")).otherwise(pl.lit("_h")))
        X_, m_ = build(S2, okey="ksplit", dkey="opp", minsnap=1); r_ = fit(X_, S2["epa"].to_numpy(), m_, alpha=3000)
        ts = [t for t in S["team"].unique().to_list() if f"{t}_x" in r_["to"] and f"{t}_h" in r_["to"]]
        return [(r_["to"][f"{t}_h"], r_["to"][f"{t}_x"]) for t in ts]
    flag = S["inj"].to_numpy(); pairs865 += split_fit(flag)
    # null: the same number of weeks per team, chosen at random
    rng = np.random.default_rng(s)
    wkflag = {}
    for t in S["team"].unique().to_list():
        ws = sorted(S.filter(c("team") == t)["week"].unique().to_list()); kx = sum(shuf[(t, w)] for w in ws)
        pick = set(rng.choice(ws, size=kx, replace=False)) if 0 < kx < len(ws) else set()
        wkflag.update({(t, w): w in pick for w in ws})
    nullr += split_fit(np.array([wkflag[(t, w)] for t, w in zip(S["team"], S["week"])]))
    out(f"  {s}: {flag.mean():.0%} of plays in weeks with 2+ starters missing  {tick()}")
pa_, pn_ = np.array(pairs865), np.array(nullr)
r865, rn = np.corrcoef(pa_[:, 0], pa_[:, 1])[0, 1], np.corrcoef(pn_[:, 0], pn_[:, 1])[0, 1]
ci = boot(len(pa_), lambda i: np.corrcoef(pa_[i, 0], pa_[i, 1])[0, 1])
out(f"  team-seasons {len(pa_)}: full weeks against starter-missing weeks r {r865:+.3f} (90% {ci[0]:+.3f} to {ci[1]:+.3f}); random weeks of the same count r {rn:+.3f}")
out(f"  I865 pass rule (r 0.60+, interval clear of the random-weeks r): {'PASS' if r865 >= 0.6 and (ci[0] > rn or ci[1] < rn) else 'FAIL'}")

# ---------------------------------------------------------------- I861, walk-forward
out(f"\n== I861: arrivals minus departures forecast next season's offense (walk-forward: the two-way model fit on 2016..s only)  {tick()}")
team_plays = D.group_by("team", "season").agg(n=pl.len(), epa=c("epa").mean())
tpd = {(t, s): (n, e) for t, s, n, e in team_plays.iter_rows()}
gm2 = games().filter(c("season").is_between(2016, 2024) & (c("game_type") == "REG"))
marg = pl.concat([gm2.select("season", team=fr("home_team"), m=c("home_score") - c("away_score")), gm2.select("season", team=fr("away_team"), m=c("away_score") - c("home_score"))]).group_by("team", "season").agg(m=c("m").mean())
md = {(t, s): m for t, s, m in marg.iter_rows()}
share = D.select("o", "team", "season").explode("o").group_by("o", "team", "season").agg(n=pl.len())
shd = D.select("d", "opp", "season").explode("d").group_by("d", "opp", "season").agg(n=pl.len())
rows861 = []
for s in range(2017, 2024):
    W = D.filter(c("season") <= s); Xw, mw = build(W); Rw = fit(Xw, W["epa"].to_numpy(), mw, alpha=RF["alpha"])
    for side, SH, pl_, tm_ in (("off", share, "o", "team"), ("def", shd, "d", "opp")):
        cur = SH.filter(c("season") == s); nxt = SH.filter(c("season") == s + 1)
        on_s = {(r[0], r[1]): r[3] for r in cur.iter_rows()}; on_n = {(r[0], r[1]) for r in nxt.iter_rows()}
        prev_any = cur.group_by(pl_).agg(n=c("n").sum(), t=c(tm_).first())
        prevn = {p: (n, t) for p, n, t in prev_any.iter_rows()}
        for t in nxt[tm_].unique().to_list():
            if (t, s) not in tpd: continue
            arr = [p for (p, tt) in on_n if tt == t and p in prevn and (p, t) not in on_s]
            dep = [p for (p, tt) in on_s if tt == t and (p, t) not in on_n]
            eff = lambda p: Rw[side].get(p, 0.0) * (1 if side == "off" else -1)
            netv = sum(eff(p) * prevn[p][0] / tpd[(prevn[p][1], s)][0] for p in arr if (prevn[p][1], s) in tpd) - sum(eff(p) * on_s[(p, t)] / tpd[(t, s)][0] for p in dep)
            rows861.append((side, t, s, netv))
    out(f"  fit through {s}  {tick()}")
N = pl.DataFrame(rows861, schema=["side", "team", "season", "net"], orient="row").pivot(on="side", index=["team", "season"], values="net").fill_null(0)
N = N.with_columns(e0=pl.struct("team", "season").map_elements(lambda r: tpd.get((r["team"], r["season"]), (0, None))[1], return_dtype=pl.Float64),
                   e1=pl.struct("team", "season").map_elements(lambda r: tpd.get((r["team"], r["season"] + 1), (0, None))[1], return_dtype=pl.Float64),
                   m0=pl.struct("team", "season").map_elements(lambda r: md.get((r["team"], r["season"])), return_dtype=pl.Float64),
                   m1=pl.struct("team", "season").map_elements(lambda r: md.get((r["team"], r["season"] + 1)), return_dtype=pl.Float64)).drop_nulls()


def partial(yv, xv, zv):
    Z = np.c_[np.ones(len(zv)), zv]
    ry = yv - Z @ np.linalg.lstsq(Z, yv, rcond=None)[0]; rx = xv - Z @ np.linalg.lstsq(Z, xv, rcond=None)[0]
    return np.corrcoef(ry, rx)[0, 1]


yv, xv, zv = N["e1"].to_numpy(), N["off"].to_numpy(), N["e0"].to_numpy()
pr = partial(yv, xv, zv); ci = boot(len(yv), lambda i: partial(yv[i], xv[i], zv[i]), groups=N["team"].to_numpy())
out(f"  team-seasons {N.height}: offense arrivals minus departures, partial r with next season's offense EPA a play beside this season's {pr:+.3f} (90% {ci[0]:+.3f} to {ci[1]:+.3f})")
ym, xm, zm = N["m1"].to_numpy(), (N["off"] + N["def"]).to_numpy(), N["m0"].to_numpy()
prm = partial(ym, xm, zm); cim = boot(len(ym), lambda i: partial(ym[i], xm[i], zm[i]), groups=N["team"].to_numpy())
out(f"  W32 second outcome: both sides' net, partial r with next season's margin a game beside this season's {prm:+.3f} (90% {cim[0]:+.3f} to {cim[1]:+.3f})")
out(f"  I861 pass rule (partial r 0.05+, interval above zero): {'PASS' if pr >= 0.05 and ci[0] > 0 else 'FAIL'}")
out("  point-in-time note: who arrived and left is read from next season's participation, a stand-in for the preseason roster")
out(f"done {tick()}")
