# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's sixth look, Q (2026-12-14): the learned credit engine (I810, the CEO's method). Value decomposition:
a play's EPA = sum over the 22 of (role baseline b_r + sign x w_r x theta_i); w and b learned on the 3 seasons
before (W27), theta per season with w and b fixed; earned credit adds the play's leftover split by |w_r|.
The plan and pass rule were committed before this ran (90b107d, BRIEF.md).
Run from pcf/:  python -u projects/war/explore/sixth_look_q.py > projects/war/explore/sixth_look_q.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.linear_model import Ridge

from common import CACHE, FR, GROUPS, LAM, RAW, c, ci, load, out, voe_values

rng = np.random.default_rng(20261214)
pbp, plays, on = load()

NAMED = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id", "tackle_with_assist_1_player_id", "tackle_with_assist_2_player_id",
         "pass_defense_1_player_id", "pass_defense_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id",
         "interception_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id", "forced_fumble_player_1_player_id", "forced_fumble_player_2_player_id"]
X_ = pl.concat([pl.scan_parquet(x).select("game_id", c("play_id").cast(pl.Int64), "qb_dropback", "passer_player_id", "receiver_player_id", "rusher_player_id", "run_location", *NAMED).collect()
                for s in range(2016, 2025) for x in glob.glob(RAW + f"pbp/season={s}/*.parquet")], how="vertical_relaxed")
P = plays.select("row", "game_id", "play_id", "season", "week", "epa").join(X_, on=["game_id", "play_id"], how="left").with_columns(db=c("qb_dropback").fill_null(0) == 1)
named = P.select("row", nm=pl.concat_list(NAMED)).explode("nm").drop_nulls().unique()

# each lineman's slot: his most common depth-chart slot in the team-season
dc = pl.concat([pl.read_parquet(x).select(c("season").cast(pl.Int32), team=c("club_code").cast(pl.Utf8), pid=c("gsis_id").cast(pl.Utf8), slot=c("depth_position").cast(pl.Utf8))
                for s in range(2016, 2025) for x in glob.glob(RAW + f"depth_charts/season={s}/*.parquet")]).with_columns(c("team").replace(FR)).filter(c("slot").is_in(["LT", "LG", "C", "RG", "RT"]))
slot = dc.group_by("season", "team", "pid").agg(c("slot").mode().first())
NEAR = {"left": ["LT", "LG"], "middle": ["LG", "C", "RG"], "right": ["RG", "RT"]}

O = on.join(P.select("row", "db", "receiver_player_id", "rusher_player_id", "run_location"), on="row").join(slot, on=["season", "team", "pid"], how="left")
O = O.join(named.with_columns(isn=pl.lit(True)), left_on=["row", "pid"], right_on=["row", "nm"], how="left").with_columns(c("isn").fill_null(False))
near = pl.lit(False)
for loc, ss in NEAR.items():
    near = near | ((c("run_location") == loc) & c("slot").is_in(ss))
g = c("grp")
role = (pl.when(c("side") == "o").then(
    pl.when(g == "QB").then(pl.when(c("db")).then(pl.lit("QB_db")).when(c("pid") == c("rusher_player_id")).then(pl.lit("QB_rush")).otherwise(pl.lit("QB_run")))
    .when(g.is_in(["RB", "WR", "TE"])).then(pl.when(c("db")).then(pl.when(c("pid") == c("receiver_player_id")).then(g + "_tgt").otherwise(g + "_db"))
                                          .otherwise(pl.when(c("pid") == c("rusher_player_id")).then(g + "_rush").otherwise(g + "_run")))
    .when(g == "OL").then(pl.when(c("db")).then(pl.lit("OL_db")).when(c("slot").is_null() | c("run_location").is_null()).then(pl.lit("OL_run")).when(near).then(pl.lit("OL_near")).otherwise(pl.lit("OL_far")))
    .otherwise(pl.lit("X_o")))
    .otherwise(pl.when(g.is_in(["DL", "LB", "DB"])).then(g + pl.when(c("db")).then(pl.lit("_pass")).otherwise(pl.lit("_run")) + pl.when(c("isn")).then(pl.lit("_n")).otherwise(pl.lit("_u"))).otherwise(pl.lit("X_d"))))
O = O.with_columns(role=role).select("row", "season", "week", "team", "pid", "side", "grp", "role")
ROLES = sorted(O["role"].unique().to_list()); RI = {r: k for k, r in enumerate(ROLES)}
O = O.with_columns(ri=c("role").replace_strict(RI, return_dtype=pl.Int64), sg=pl.when(c("side") == "o").then(1.0).otherwise(-1.0))
out(f"roles: {len(ROLES)}; OL run plays with a known slot: {O.filter(c('role').is_in(['OL_near', 'OL_far'])).height / O.filter(c('role').str.starts_with('OL_') & (c('role') != 'OL_db')).height:.0%}")
mu = plays.group_by("season").agg(mu=c("epa").mean())
Y = plays.join(mu, on="season").select("row", "season", "week", y=c("epa") - c("mu"))
R = len(ROLES)


def mats(seasons, weeks=None, plant=None):
    """Per-play arrays for the given seasons: y, the role-count matrix C, and the player-play triplets."""
    yy = Y.filter(c("season").is_in(seasons))
    if weeks is not None:
        yy = yy.filter(c("week").is_in(weeks))
    rows = yy["row"].to_numpy(); pos = np.full(int(plays["row"].max()) + 1, -1); pos[rows] = np.arange(len(rows))
    o = O.filter(c("season").is_in(seasons)).filter(c("row").is_in(rows))
    key = (o["side"] + ":" + o["pid"] + ":" + o["season"].cast(pl.Utf8)).to_numpy()
    cols, j = np.unique(key, return_inverse=True)
    i = pos[o["row"].to_numpy()]; ri = o["ri"].to_numpy(); sg = o["sg"].to_numpy()
    y = yy["y"].to_numpy().astype(float).copy()
    if plant is not None:
        y += np.bincount(i, weights=np.isin(o["pid"].to_numpy(), plant) * (o["side"].to_numpy() == "o") * 0.05, minlength=len(rows))
    C = sp.csr_matrix((np.ones(len(i)), (i, ri)), shape=(len(rows), R)).toarray()
    return dict(y=y, C=C, i=i, j=j, ri=ri, sg=sg, cols=cols, o=o, n=len(rows))


def theta_fit(M, w, b):
    X = sp.csr_matrix((w[M["ri"]] * M["sg"], (M["i"], M["j"])), shape=(M["n"], len(M["cols"])))
    return Ridge(alpha=LAM, fit_intercept=False, solver="sparse_cg", tol=1e-6, max_iter=5000).fit(X, M["y"] - M["C"] @ b).coef_


def learn(M, rounds=3, fixed_w=False):
    """Alternating fit: theta by ridge given (w, b); (w, b) by least squares given theta. w scaled to mean |w| 1 over player-plays."""
    w = np.ones(R); b = np.linalg.lstsq(M["C"], M["y"], rcond=None)[0]
    for _ in range(rounds):
        th = theta_fit(M, w, b)
        if fixed_w:
            break
        Z = sp.csr_matrix((M["sg"] * th[M["j"]], (M["i"], M["ri"])), shape=(M["n"], R)).toarray()
        sol = np.linalg.lstsq(np.hstack([Z, M["C"]]), M["y"], rcond=None)[0]
        w, b = sol[:R], sol[R:]
        w = w / np.mean(np.abs(w[M["ri"]]))
    return w, b


def credit(M, w, b):
    """Per player-season: plays, the skill part and the earned credit (skill plus the leftover by |w|), both as value (defense flipped)."""
    th = theta_fit(M, w, b)
    skill_c = b[M["ri"]] + M["sg"] * w[M["ri"]] * th[M["j"]]  # contribution to the offense's EPA
    pred = np.bincount(M["i"], weights=skill_c, minlength=M["n"]); res = M["y"] - pred
    aw = np.abs(w[M["ri"]]); tot = np.bincount(M["i"], weights=aw, minlength=M["n"])
    earn_c = skill_c + res[M["i"]] * aw / tot[M["i"]]
    val_s, val_e = M["sg"] * skill_c, M["sg"] * earn_c
    k = len(M["cols"])
    df = pl.DataFrame({"key": M["cols"], "n": np.bincount(M["j"], minlength=k), "skill": np.bincount(M["j"], weights=val_s, minlength=k), "earn": np.bincount(M["j"], weights=val_e, minlength=k)})
    sse = 1 - np.sum(res ** 2) / np.sum((M["y"] - M["y"].mean()) ** 2)
    return df.with_columns(side=c("key").str.split(":").list.get(0), pid=c("key").str.split(":").list.get(1), season=c("key").str.split(":").list.get(2).cast(pl.Int32)).drop("key"), th, sse


def carry(F, col, gap=3, lab="", quiet=False, groups=GROUPS):
    nx = F.select("pid", "side", season=c("season") - gap, v2=col, team2="team", n2="n")
    Pp = F.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).with_columns(mover=c("team") != c("team2"))
    res = {}
    for gg in groups:
        q = Pp.filter(c("grp") == gg)
        a, bb, m = q[col].to_numpy(), q["v2"].to_numpy(), q["mover"].to_numpy()
        if len(a) < 20 or np.std(a) == 0 or np.std(bb) == 0:
            res[gg] = dict(r=np.nan, kept=np.nan, ok=False); continue
        rr = np.corrcoef(a, bb)[0, 1]
        bs = [np.corrcoef(a[kk], bb[kk])[0, 1] for kk in rng.integers(0, len(a), (500, len(a)))]
        cop = [np.corrcoef(a, q.with_columns(sh=c("v2").shuffle(seed=int(rng.integers(1e9))).over("season"))["sh"].to_numpy())[0, 1] for _ in range(19)]
        rs, rm = np.corrcoef(a[~m], bb[~m])[0, 1], np.corrcoef(a[m], bb[m])[0, 1]
        kept = rm / rs if rs > 0 else np.nan
        res[gg] = dict(r=rr, kept=kept, ok=bool(ci(bs)[0] > 0 and rr > max(cop) and kept >= 0.5))
    if not quiet:
        out(f"  {lab}: {sum(x['ok'] for x in res.values())} of {len(groups)} | " + "; ".join(f"{gg} r {x['r']:+.2f} kept {x['kept']:.0%}{'*' if x['ok'] else ''}" for gg, x in res.items()))
    return res, Pp


def pairdiff(F, c1, c2, gg, gap=3, nb=1000):
    """r(c1) minus r(c2) at s against s+3 on the same pairs, resampled by player."""
    nx = F.select("pid", "side", season=c("season") - gap, a2=c1, b2=c2, n2="n")
    q = F.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200) & (c("grp") == gg) & c(c1).is_not_null() & c(c2).is_not_null() & c("a2").is_not_null() & c("b2").is_not_null())
    a1, a2, b1, b2, pid = q[c1].to_numpy(), q["a2"].to_numpy(), q[c2].to_numpy(), q["b2"].to_numpy(), q["pid"].to_numpy()
    d0 = np.corrcoef(a1, a2)[0, 1] - np.corrcoef(b1, b2)[0, 1]
    up_, inv = np.unique(pid, return_inverse=True); ds = []
    for _ in range(nb):
        wt = np.bincount(rng.integers(0, len(up_), len(up_)), minlength=len(up_))[inv].astype(float)
        cw = lambda x, y: np.cov(x, y, aweights=wt)[0, 1] / np.sqrt(np.cov(x, x, aweights=wt)[0, 1] * np.cov(y, y, aweights=wt)[0, 1])
        ds.append(cw(a1, a2) - cw(b1, b2))
    return d0, ci(ds), len(q)


# ================================================================ fit, season by season (w and b from the 3 seasons before; 2016 on itself)
out("== Q: the learned credit engine ==")
parts, W_by, fixed_parts = [], {}, []
for s in range(2016, 2025):
    tr = [s] if s == 2016 else list(range(max(2016, s - 3), s))
    Mt = mats(tr); w, b = learn(Mt); W_by[s] = (w, b)
    Ms = mats([s]); df, th, r2 = credit(Ms, w, b); parts.append(df)
    w1, b1 = learn(Mt, fixed_w=True); df1, _, _ = credit(Ms, w1, b1); fixed_parts.append(df1)
    out(f"  {s}: trained on {tr[0]}-{tr[-1]}; skill part explains {r2:.2%} of the play's EPA")

out("\n== the learned role weights (trained on 2021-2023, for 2024), scaled to mean |w| 1 over player-plays; b in EPA a play ==")
w, b = W_by[2024]
cnt = O.filter(c("season") == 2024).group_by("role").len()
for r in sorted(ROLES, key=lambda r: -abs(w[RI[r]])):
    nn = cnt.filter(c("role") == r)["len"]
    out(f"  {r:10s} w {w[RI[r]]:+.2f}  b {b[RI[r]]:+.3f}  player-plays {nn[0] if len(nn) else 0:,}")
out("  stability of w between seasons (r of the weight vectors): " + "; ".join(f"{s} vs {s + 3} {np.corrcoef(W_by[s][0], W_by[s + 3][0])[0, 1]:+.2f}" for s in (2018, 2019, 2020, 2021)))

meta = on.group_by("pid", "season", "side").agg(team=c("team").mode().first(), grp=c("grp").first())
def frame(pp):
    F = pl.concat(pp).join(meta, on=["pid", "season", "side"], how="left")
    return F.with_columns(q_pp=(c("earn") / c("n")) - (c("earn") / c("n")).mean().over("season", "grp"), k_pp=(c("skill") / c("n")) - (c("skill") / c("n")).mean().over("season", "grp"))
F = frame(parts); F1 = frame(fixed_parts)
V = voe_values(on).with_columns(vc=(c("own") / c("plays")) - (c("own") / c("plays")).mean().over("season", "grp")).select("pid", "season", "side", "vc")
F = F.join(V, on=["pid", "season", "side"], how="left")

out("\n== carry at s against s+3 (the first look's rule: 200+ plays both seasons; * = passes) ==")
CQ, _ = carry(F, "q_pp", lab="Q, earned credit (the CEO's design)")
carry(F, "k_pp", lab="Q, skill part only (unscored)")
CV, _ = carry(F.filter(c("vc").is_not_null()), "vc", lab="VOE credited (the base)")
carry(F1, "q_pp", lab="w fixed at 1, earned (the no-learning twin)")
carry(F1, "k_pp", lab="w fixed at 1, skill part")
out("\n== Q against VOE, same pairs: r(Q earned) minus r(VOE), 90% resampled by player ==")
D = {}
for gg in GROUPS:
    d0, (lo, hi), n = pairdiff(F, "q_pp", "vc", gg); D[gg] = (d0, lo, hi)
    out(f"  {gg} ({n} pairs): {d0:+.3f} ({lo:+.3f} to {hi:+.3f})")
nQ = sum(x["ok"] for x in CQ.values())
i810 = nQ >= 7 and D["QB"][1] > 0 and D["WR"][1] > 0
out(f"  I810 (carries in 7+ of 8, and beats VOE in QB and WR) -> carries in {nQ}; QB {D['QB'][0]:+.3f}, WR {D['WR'][0]:+.3f} -> {'holds' if i810 else 'fails'}")
out("  skill part against VOE (unscored): " + "; ".join(f"{gg} {pairdiff(F, 'k_pp', 'vc', gg, nb=300)[0]:+.3f}" for gg in GROUPS))

# ================================================================ W37: a planted effect, and the noise ceiling
out("\n== W37: +0.05 EPA a play planted on 30 random receivers' plays (2018) ==")
w18, b18 = W_by[2018]
base, _, _ = credit(mats([2018]), w18, b18)
wr18 = F.filter((c("season") == 2018) & (c("grp") == "WR") & (c("n") >= 300))["pid"].to_numpy()
pick = rng.choice(wr18, 30, replace=False); others = np.setdiff1d(wr18, pick)
pl_, _, _ = credit(mats([2018], plant=pick), w18, b18)
cmp_ = base.join(pl_, on=["pid", "season", "side"], suffix="_p").filter(c("side") == "o").with_columns(ds=(c("skill_p") - c("skill")) / c("n"), de=(c("earn_p") - c("earn")) / c("n"))
a_ = cmp_.filter(c("pid").is_in(pick)); o_ = cmp_.filter(c("pid").is_in(others))
out(f"  planted receivers: skill part +{a_['ds'].mean():.3f} a play ({a_['ds'].mean() / 0.05:.0%} of the plant), earned +{a_['de'].mean():.3f} ({a_['de'].mean() / 0.05:.0%}); unplanted receivers skill {o_['ds'].mean():+.3f}, earned {o_['de'].mean():+.3f}")

out("\n== noise ceiling: split halves (odd against even weeks), earned credit a play, players with 150+ plays in each half ==")
for s in (2018, 2022):
    w_, b_ = W_by[s]; hh = []
    for wk, lab in ((list(range(1, 19, 2)), "odd"), (list(range(2, 19, 2)), "even")):
        d_, _, _ = credit(mats([s], weeks=wk), w_, b_); hh.append(d_.with_columns(e=c("earn") / c("n"), k=c("skill") / c("n")).select("pid", "side", "n", "e", "k").rename({"n": f"n_{lab}", "e": f"e_{lab}", "k": f"k_{lab}"}))
    H = hh[0].join(hh[1], on=["pid", "side"]).join(meta.filter(c("season") == s).select("pid", "side", "grp"), on=["pid", "side"]).filter((c("n_odd") >= 150) & (c("n_even") >= 150))
    out(f"  {s}: " + "; ".join(f"{gg} earned {np.corrcoef(q['e_odd'], q['e_even'])[0, 1]:+.2f} skill {np.corrcoef(q['k_odd'], q['k_even'])[0, 1]:+.2f}" for gg in GROUPS if (q := H.filter(c("grp") == gg)).height >= 20))

out("\n== the 2023 board: earned credit over the group's average, in points (top 12) ==")
nm = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024)).select("gsis_id", "full_name").collect().unique("gsis_id")
bd = F.filter((c("season") == 2023) & (c("n") >= 300)).with_columns(pts=c("q_pp") * c("n")).join(nm, left_on="pid", right_on="gsis_id", how="left").sort("pts", descending=True)
for q in bd.head(12).iter_rows(named=True):
    out(f"  {q['full_name']} ({q['grp']}, {q['team']}): {q['pts']:+.0f}")
out("  bottom 5: " + "; ".join(f"{q['full_name']} ({q['grp']}) {q['pts']:+.0f}" for q in bd.tail(5).iter_rows(named=True)))
F.write_parquet(CACHE / "q_credit.parquet")

# ---------------------------------------------------------------- appended after reading the first run (no earlier number changes)
out("\n== appended: W37 for the no-learning twin (w fixed at 1), the same 30 receivers and plant ==")
w1, b1 = learn(mats([2017]), fixed_w=True)
b0_, _, _ = credit(mats([2018]), np.ones(R), b1); p0_, _, _ = credit(mats([2018], plant=pick), np.ones(R), b1)
cm = b0_.join(p0_, on=["pid", "season", "side"], suffix="_p").filter(c("side") == "o").with_columns(ds=(c("skill_p") - c("skill")) / c("n"), de=(c("earn_p") - c("earn")) / c("n"))
out(f"  planted receivers: skill part +{cm.filter(c('pid').is_in(pick))['ds'].mean():.3f} a play ({cm.filter(c('pid').is_in(pick))['ds'].mean() / 0.05:.0%}), earned +{cm.filter(c('pid').is_in(pick))['de'].mean():.3f} ({cm.filter(c('pid').is_in(pick))['de'].mean() / 0.05:.0%}); unplanted skill {cm.filter(c('pid').is_in(others))['ds'].mean():+.3f}")
out("  how much of a receiver's credit is his role baselines (volume): r of skill part a play with targets a play, WR 2018: " +
    f"{np.corrcoef(*[F.filter((c('season') == 2018) & (c('grp') == 'WR') & (c('n') >= 300)).join(O.filter((c('season') == 2018) & (c('role') == 'WR_tgt')).group_by('pid').len(), on='pid').select(k).to_series().to_numpy() for k in ('k_pp', 'len')])[0, 1]:+.2f}")
