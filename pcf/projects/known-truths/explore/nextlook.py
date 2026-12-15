# ruff: noqa: E501, E702, E731, I001, E402
"""known-truths' next look (2026-12-15): I849-I853, the CEO's follow-ups to I845, on the fake league.
Odds and pass rules committed before this ran (IDEAS.md a2bf071).
Run from pcf/:  python -u projects/known-truths/explore/nextlook.py > projects/known-truths/explore/nextlook.txt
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
from sklearn.neural_network import MLPRegressor

from common import c, out, pbp, season_glob

T0 = time.time()
P = pbp(["game_id", "play_id", "season", "play_type", "down", "ydstogo", "yardline_100", "score_differential", "qtr", "epa", "yards_gained", "interception", "fumble_lost"], seasons=range(2015, 2025))
P = P.filter(c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null() & c("down").is_not_null()).with_columns(c("season").cast(pl.Int64), c("play_id").cast(pl.Float64))
part = season_glob("participation", range(2016, 2025)).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Float64), offp="offense_players", defp="defense_players")
D = P.filter(c("season") >= 2016).join(part, on=["game_id", "play_id"], how="inner")
D = D.with_columns(o=c("offp").str.split(";"), d=c("defp").str.split(";")).filter((c("o").list.len() == 11) & (c("d").list.len() == 11))
out("lineup plays by season:", dict(D.group_by("season").len().sort("season").iter_rows()))
TOC = (c("interception") == 1) | (c("fumble_lost") == 1)
gtr = P.filter(c("season").is_between(2015, 2017) & ~TOC)
g = HistGradientBoostingRegressor(max_iter=200, random_state=0).fit(gtr.select("yards_gained", "down", "ydstogo", "yardline_100").to_numpy(), gtr["epa"].to_numpy())


def league(seasons, SD, seed, garbage_yards=0.0):
    """The I845 fake league: real lineups, real outcomes shuffled across lineups within season, skill of sd SD yards a play planted in yards.
    garbage_yards: a planted selection effect, extra yards on the lineup's own garbage-time plays (I852)."""
    rng = np.random.default_rng(seed)
    L = D.filter(c("season").is_in(list(seasons)))
    real = P.filter(c("season").is_in(list(seasons))).select("season", "yards_gained", "epa", to=TOC, ndn="down", nyd="ydstogo", nyl="yardline_100")
    parts = []
    for s in seasons:
        a = L.filter(c("season") == s); rs = real.filter(c("season") == s)
        r = rs.sample(n=a.height, with_replacement=a.height > rs.height, seed=seed + s, shuffle=True)
        parts.append(pl.concat([a.select("season", "o", "d", "score_differential", "qtr"), r.select(ny="yards_gained", ne="epa", to="to", ndn="ndn", nyd="nyd", nyl="nyl")], how="horizontal"))
    F = pl.concat(parts)
    o_ids, d_ids = F["o"].to_list(), F["d"].to_list()
    players = sorted({p for l in o_ids for p in l} | {p for l in d_ids for p in l})
    ix = {p: i for i, p in enumerate(players)}; NP = len(players); n = F.height
    rows = np.repeat(np.arange(n), 11)
    Xo = sp.csr_matrix((np.ones(n * 11), (rows, [ix[p] for l in o_ids for p in l])), shape=(n, NP))
    Xd = sp.csr_matrix((np.ones(n * 11), (rows, [ix[p] for l in d_ids for p in l])), shape=(n, NP))
    s_o, s_d = rng.normal(0, SD, NP), rng.normal(0, SD, NP)
    sdiff = F["score_differential"].fill_null(0).to_numpy(); q = F["qtr"].fill_null(1).to_numpy()
    garb = ((q == 4) & (np.abs(sdiff) >= 17)) | ((q >= 3) & (np.abs(sdiff) >= 24))
    fy = F["ny"].to_numpy() + Xo @ s_o - Xd @ s_d + garbage_yards * garb
    sit = F.select("ndn", "nyd", "nyl").to_numpy()
    to = F["to"].to_numpy()
    proc = g.predict(np.c_[fy, sit])
    fe = np.where(to, F["ne"].to_numpy(), proc)
    dk = (g.predict(np.c_[fy + 1, sit]) - proc).mean()
    n_o, n_d = np.asarray(Xo.sum(0)).ravel(), np.asarray(Xd.sum(0)).ravel()
    return dict(Xs=sp.hstack([Xo, -Xd]).tocsr(), NP=NP, fy=fy, fe=fe, proc=proc, to=to.astype(float), succ=(fe > 0).astype(float), sit=sit, garb=garb,
                n_o=n_o, n_d=n_d, truth_o=s_o * dk, truth_d=-s_d * dk, dk=dk, n=n)


def pick(L, minsnap=300):
    ko, kd = L["n_o"] >= minsnap, L["n_d"] >= minsnap
    return ko, kd, np.r_[L["truth_o"][ko], L["truth_d"][kd]]


def vec(L, est, ko, kd):
    NP = L["NP"]
    return np.r_[est[:NP][ko], est[NP:][kd]]


def score(truth, e):
    return np.polyfit(truth, e, 1)[0], spearmanr(truth, e).correlation


def ridge_est(L, y, alpha=None, X=None, w=None):
    X = L["Xs"] if X is None else X
    if alpha is None:
        cut = int(X.shape[0] * 0.8); best = []
        for a in (10, 30, 100, 300, 1000):
            m = Ridge(alpha=a).fit(X[:cut], y[:cut])
            best.append((((m.predict(X[cut:]) - y[cut:]) ** 2).mean(), a))
        alpha = min(best)[1]
    m = Ridge(alpha=alpha).fit(X, y, sample_weight=w)
    co = m.coef_[: 2 * L["NP"]]
    return np.r_[co[: L["NP"]], -co[L["NP"]:]], alpha


relu = lambda x: np.maximum(x, 0)


def net_est(L, Y, head, seed, X=None, ko=None, kd=None):
    """Fit an MLP on Y (columns standardized); knockout credit for the head column, in that column's units."""
    X = L["Xs"] if X is None else X
    mu, sd = Y.mean(0), Y.std(0)
    net = MLPRegressor(hidden_layer_sizes=(32,), alpha=1e-3, max_iter=30, early_stopping=True, random_state=seed).fit(X, (Y - mu) / sd)
    W1, W2 = net.coefs_; b1, b2 = net.intercepts_
    W2 = W2 if W2.ndim == 2 else W2[:, None]
    Xs = L["Xs"]
    H = np.asarray(Xs @ W1) + b1
    base = relu(H) @ W2[:, head] + b2[head]
    Xc = Xs.tocsc(); NP = L["NP"]
    cred = np.zeros(2 * NP)
    for j in np.r_[np.flatnonzero(ko), NP + np.flatnonzero(kd)]:
        r = Xc.indices[Xc.indptr[j]:Xc.indptr[j + 1]]; v = Xc.data[Xc.indptr[j]:Xc.indptr[j + 1]]
        cred[j] = (base[r] - (relu(H[r] - np.outer(v, W1[j])) @ W2[:, head] + b2[head])).mean()
    cred *= sd[head]
    return np.r_[cred[:NP], cred[NP:]]  # signed columns already give the effect on the offense's EPA


def boot_diff(truth, a, b, nb=1000, seed=0):
    rng = np.random.default_rng(seed); k = len(truth); d = []
    for _ in range(nb):
        i = rng.integers(0, k, k)
        d.append(np.polyfit(truth[i], a[i], 1)[0] - np.polyfit(truth[i], b[i], 1)[0])
    return np.percentile(d, [5, 95])


SEAS = (2018, 2019, 2020)
L = league(SEAS, 0.6, 20261217)
ko, kd, truth = pick(L)
out(f"\nfake league 2018-2020: {L['n']:,} plays, {L['NP']:,} players, {len(truth)} scored (300+ snaps); planted sd 0.6 yards = {0.6 * L['dk']:.3f} EPA a play  [{time.time() - T0:.0f}s]")
r_raw, a_raw = ridge_est(L, L["fe"]); r_pr, a_pr = ridge_est(L, L["proc"])
e_raw, e_pr = vec(L, r_raw, ko, kd), vec(L, r_pr, ko, kd)
out("  baselines (as in I845): ridge on raw EPA %.0f%% (r %+.2f), alpha %d; ridge on the teacher's read %.0f%% (r %+.2f), alpha %d" % (*[100 * x if i == 0 else x for i, x in enumerate(score(truth, e_raw))], a_raw, *[100 * x if i == 0 else x for i, x in enumerate(score(truth, e_pr))], a_pr))

# ------------------------------------------------------------ I849
out(f"\n== I849: a multi-task student (one net, five-ish outcomes: the teacher's read, yards, success, turnover), knockout credit on the teacher's-read head, 3 seeds  [{time.time() - T0:.0f}s]")
out("   note: skill is planted in yards only, so success carries it and turnover doesn't (turnovers stay luck, as in I845)")
Ym = np.c_[L["proc"], L["fy"], L["succ"], L["to"]]
mt, st = [], []
for sd_ in (0, 1, 2):
    em = vec(L, net_est(L, Ym, 0, sd_, ko=ko, kd=kd), ko, kd); es = vec(L, net_est(L, L["proc"][:, None], 0, sd_, ko=ko, kd=kd), ko, kd)
    mt.append(em); st.append(es)
    out(f"  seed {sd_}: multi-task {score(truth, em)[0]:.0%} (r {score(truth, em)[1]:+.2f}); single-task net {score(truth, es)[0]:.0%} (r {score(truth, es)[1]:+.2f})  [{time.time() - T0:.0f}s]")
em, es = np.mean(mt, 0), np.mean(st, 0)
sm, ss, sr = score(truth, em)[0], score(truth, es)[0], score(truth, e_pr)[0]
lo, hi = boot_diff(truth, em, e_pr)
out(f"  seeds averaged: multi-task {sm:.0%}, single-task net {ss:.0%}, teacher-read ridge {sr:.0%}; multi-task minus ridge {100 * (sm - sr):+.1f} points (90% {100 * lo:+.1f} to {100 * hi:+.1f})")
out(f"  I849 pass rule (5+ points above the teacher-read ridge, interval above zero): {'PASS' if sm - sr >= 0.05 and lo > 0 else 'FAIL'}")

# ------------------------------------------------------------ I850
out(f"\n== I850: augmentation with known changes (each play copied with another play's down, distance and yard line; target re-read by the EP model)  [{time.time() - T0:.0f}s]")
out("   left-right mirroring can't be done: free participation data has no alignment side for the 22 players")
rng = np.random.default_rng(5)
sit2 = L["sit"][rng.permutation(L["n"])]
Xa = sp.vstack([L["Xs"], L["Xs"]]).tocsr(); ya = np.r_[L["proc"], g.predict(np.c_[L["fy"], sit2])]
ra, _ = ridge_est(L, ya, alpha=a_pr, X=Xa)
s_ra = score(truth, vec(L, ra, ko, kd))[0]
na = []
for sd_ in (0, 1):
    Lx = dict(L); na.append(score(truth, vec(L, net_est(Lx, ya[:, None], 0, sd_, X=Xa, ko=ko, kd=kd), ko, kd))[0])
s_na = float(np.mean(na)); s_n0 = float(np.mean([score(truth, x)[0] for x in st[:2]]))
lo, hi = boot_diff(truth, vec(L, ra, ko, kd), e_pr)
out(f"  ridge on the teacher's read: {sr:.0%} without copies, {s_ra:.0%} with ({100 * (s_ra - sr):+.1f} points, 90% {100 * lo:+.1f} to {100 * hi:+.1f})")
out(f"  single-task net (2 seeds): {s_n0:.0%} without copies, {s_na:.0%} with ({100 * (s_na - s_n0):+.1f} points)")
out(f"  I850 pass rule (recovery up 3+ points): {'PASS' if max(s_ra - sr, s_na - s_n0) >= 0.03 else 'FAIL'}")

# ------------------------------------------------------------ I851
out(f"\n== I851: a bagged ensemble (50 bootstrap ridge fits; 10 bootstrap nets), averaged  [{time.time() - T0:.0f}s]")
rng = np.random.default_rng(7); bag_pr, bag_raw = [], []
for b in range(50):
    w = rng.multinomial(L["n"], np.full(L["n"], 1 / L["n"])).astype(float)
    bag_pr.append(ridge_est(L, L["proc"], alpha=a_pr, w=w)[0]); bag_raw.append(ridge_est(L, L["fe"], alpha=a_raw, w=w)[0])
s_bpr = score(truth, vec(L, np.mean(bag_pr, 0), ko, kd))[0]; s_braw = score(truth, vec(L, np.mean(bag_raw, 0), ko, kd))[0]
out(f"  ridge on the teacher's read: single {sr:.0%}, bagged {s_bpr:.0%} ({100 * (s_bpr - sr):+.1f} points); ridge on raw EPA: single {score(truth, e_raw)[0]:.0%}, bagged {s_braw:.0%}")
bn = []
for b in range(10):
    i = rng.integers(0, L["n"], L["n"])
    Lb = dict(L)
    Xb = L["Xs"][i]
    bn.append(vec(L, net_est(Lb, L["proc"][i][:, None], 0, 100 + b, X=Xb, ko=ko, kd=kd), ko, kd))
s_bn = score(truth, np.mean(bn, 0))[0]
best_single = max(sr, max(score(truth, x)[0] for x in st))
out(f"  nets: single (best seed) {max(score(truth, x)[0] for x in st):.0%}, 10 bagged {s_bn:.0%}  [{time.time() - T0:.0f}s]")
out(f"  I851 pass rule (bagged 3+ points above the single best fit's {best_single:.0%}): {'PASS' if max(s_bpr, s_bn) - best_single >= 0.03 else 'FAIL'}")

# ------------------------------------------------------------ I852
out(f"\n== I852: a planted selection bias (garbage time: 4th quarter down 17+, or 2nd half down 24+; the offense gets +1.5 yards a play there)  [{time.time() - T0:.0f}s]")
Lb = league(SEAS, 0.6, 20261217, garbage_yards=1.5)
gs = np.r_[(np.asarray(L["Xs"][:, :L["NP"]].T @ L["garb"]).ravel() / np.maximum(L["n_o"], 1))[ko], (np.asarray(-L["Xs"][:, L["NP"]:].T @ L["garb"]).ravel() / np.maximum(L["n_d"], 1))[kd]]
out(f"  garbage-time plays {L['garb'].mean():.1%}; scored players' garbage share from {np.percentile(gs, 5):.1%} to {np.percentile(gs, 95):.1%} (5th to 95th)")
sdt = truth.std()
Xg = sp.hstack([L["Xs"], sp.csr_matrix(L["garb"].astype(float)[:, None])]).tocsr()
res = {}
for lab, LL in (("no bias planted", L), ("bias planted", Lb)):
    naive = vec(L, ridge_est(L, LL["proc"], alpha=a_pr)[0], ko, kd)
    ctrl = vec(L, ridge_est(L, LL["proc"], alpha=a_pr, X=Xg)[0], ko, kd)
    drop = vec(L, ridge_est(L, LL["proc"], alpha=a_pr, w=(~L["garb"]).astype(float))[0], ko, kd)
    res[lab] = (naive, ctrl, drop)
    out(f"  {lab}: recovered naive {score(truth, naive)[0]:.0%}, with a garbage-time control {score(truth, ctrl)[0]:.0%}, garbage plays dropped {score(truth, drop)[0]:.0%}")
n0, c0, d0 = res["no bias planted"]; n1, c1, d1 = res["bias planted"]
B = lambda x: (x - n0).std() / sdt
out(f"  bias (sd of the change in credit from the planted effect, share of the true skill sd): naive {B(n1):.0%}; with the control {B(c1):.0%}; dropped {B(d1):.0%}")
out(f"  bias tied to garbage share: r(naive change, garbage share) {np.corrcoef(n1 - n0, gs)[0, 1]:+.2f}; with the control {np.corrcoef(c1 - n0, gs)[0, 1]:+.2f}")
out(f"  W37 null: with nothing planted, the control moves credit by {B(c0):.0%} of a skill sd")
rem = 1 - B(c1) / B(n1)
out(f"  I852 pass rule (naive bias 20%+ of a skill sd, the control removes 80%+): naive {B(n1):.0%}, removed {rem:.0%}: {'PASS' if B(n1) >= 0.2 and rem >= 0.8 else 'FAIL'}")

# ------------------------------------------------------------ I853
out(f"\n== I853: the learning curve (all lineup seasons 2016-2024, ridge, recovery by players' snap counts, planted sizes 0.3, 0.6, 1.2 yards)  [{time.time() - T0:.0f}s]")
ALL = tuple(sorted(D["season"].unique().to_list()))
for SDp in (0.3, 0.6, 1.2):
    LA = league(ALL, SDp, 20261217 + int(SDp * 10))
    ko2, kd2, tr2 = pick(LA, 50)
    nn = np.r_[LA["n_o"][ko2], LA["n_d"][kd2]]
    for lab, y in (("raw EPA", LA["fe"]), ("teacher's read", LA["proc"])):
        est, a = ridge_est(LA, y)
        e = vec(LA, est, ko2, kd2)
        qs = np.quantile(nn, np.linspace(0, 1, 9))
        xs, ys = [], []
        for lo_, hi_ in zip(qs[:-1], qs[1:]):
            m = (nn >= lo_) & (nn <= hi_)
            xs.append(np.median(nn[m])); ys.append(np.polyfit(tr2[m], e[m], 1)[0])
        xs, ys = np.array(xs), np.array(ys)
        ks = np.geomspace(10, 1e5, 2000)
        errs = [((xs / (xs + k) - ys) ** 2).sum() for k in ks]
        k = ks[int(np.argmin(errs))]
        worst = np.abs(xs / (xs + k) - ys).max()
        out(f"  size {SDp} yd ({SDp * LA['dk']:.3f} EPA), {lab}, alpha {a}: plays for 50% recovered {k:,.0f}; fit's worst miss {100 * worst:.0f} points ({'within' if worst <= 0.10 else 'outside'} 10)")
        out("     by snaps: " + ", ".join(f"{x:,.0f}: {y:.0%}" for x, y in zip(xs, ys)))
out(f"done [{time.time() - T0:.0f}s]")
