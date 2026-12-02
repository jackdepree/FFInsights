# ruff: noqa: E501
"""team-strength, the limits look, part 2 (2026-12-02): the play-level mixed model, the CEO's interactions at the
play level (I433) and a small neural network. Pass rules: BRIEF.md, "The limits look" (committed 6e7a3f8 before this
ran). Discovery only, regular seasons (plays 2012-2024; scored 2016-2024); the 2025 vault untouched.

The mixed model (ridge = a mixed model's random effects at one variance ratio):
  - each play's EPA, less a situation baseline (the training rows' mean EPA by pass or run x down x distance band x
    10-yard field bin);
  - effects: offense x {pass, run}, defense x {pass, run}, passer (pass plays); one-hot, ridge-shrunk;
  - training rows: the season so far (weight 1) and the two seasons before (weights w and w/2);
  - refit before every week; the weight w and the ridge strength are tuned on 2014-2015's margins, then frozen.
  - a team's next game: 62 plays x (its pass share in the training rows x (the league's pass mean + its offense's
    pass effect + the opponent's pass-defense effect + its starter's passer effect) + the run share x the same for
    runs); the EPA margin = home less away; to points by one slope and intercept (leave-one-season-out), as Elo is.
I433: on 2021-2024 passes and runs, each play's residual from the walk-forward model on the matchup ratings (line-play
and dline-play, pre-game; z-scored) and their products; season-week resampled intervals. The pass rule said "with the
football sign"; a product of two ratings has no single football sign (it bends both mismatch corners the same way),
so a clear coefficient either way is counted and its direction is told (a deviation, stated).
The network: embeddings (4 numbers each) for offense x type, defense x type and passer, plus the situation, into a
32-unit layer, predicting EPA (torch, Adam, 4 passes over the rows, seed fixed); refit every 4 weeks, as is a 4-weekly
copy of the mixed model. No tuning of the network (stated).

Run from pcf/ (PCF_DATA_DIR set):  python projects/team-strength/explore/sixth_look.py > projects/team-strength/explore/sixth_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl
import scipy.sparse as sp
import torch
from sklearn.linear_model import Ridge

sys.path.insert(0, "projects/team-strength/explore")
from common import SEED, beside_market, c, fmt, gain, games, hist, lazy, loso, src  # noqa: E402

torch.manual_seed(SEED)
torch.set_num_threads(4)
MOVE = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
pb = lazy(src.part("play", "pbp")).filter((c("season_type") == "REG") & c("season").is_between(2012, 2024) & c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null() & c("down").is_not_null())
pb = pb.select("game_id", "play_id", "season", "week", "posteam", "defteam", "epa", "pass", "down", "ydstogo", "yardline_100", "passer_player_id")
pb = pb.with_columns(c("posteam").replace(MOVE), c("defteam").replace(MOVE), isp=(c("pass") == 1),
                     cell=pl.concat_str([c("pass").cast(pl.Utf8), c("down").cast(pl.Utf8), pl.when(c("ydstogo") <= 3).then(pl.lit("s")).when(c("ydstogo") <= 7).then(pl.lit("m")).otherwise(pl.lit("l")), (c("yardline_100") // 10).cast(pl.Utf8)], separator="_"))
pb = pb.sort("season", "week", "game_id", "play_id")
teams = sorted(set(pb["posteam"].unique().to_list()) | set(pb["defteam"].unique().to_list()))
T = {t: i for i, t in enumerate(teams)}
nT = len(teams)
qbs = pb.filter(c("isp") & c("passer_player_id").is_not_null()).group_by("passer_player_id").len().filter(c("len") >= 50)["passer_player_id"].sort().to_list()
Qi = {q: i for i, q in enumerate(qbs)}
cells = sorted(pb["cell"].unique().to_list())
Ci = {x: i for i, x in enumerate(cells)}
S, W, Y = pb["season"].to_numpy(), pb["week"].to_numpy(), pb["epa"].to_numpy()
ISP = pb["isp"].to_numpy()
OFF = np.array([T[t] for t in pb["posteam"].to_list()])
DEF = np.array([T[t] for t in pb["defteam"].to_list()])
QB = np.array([Qi.get(q, -1) if q is not None else -1 for q in pb["passer_player_id"].to_list()])
CELL = np.array([Ci[x] for x in pb["cell"].to_list()])
n = len(Y)
print(f"Plays 2012-2024: {n:,}; teams {nT}; passers with 50+ passes {len(qbs)}; situation cells {len(cells)}")
# the one-hot design: offense x type, defense x type, passer (pass plays only)
oc = OFF * 2 + (~ISP)
dc = 2 * nT + DEF * 2 + (~ISP)
rows = np.r_[np.arange(n), np.arange(n)]
cols = np.r_[oc, dc]
qm = (QB >= 0) & ISP
rows = np.r_[rows, np.where(qm)[0]]
cols = np.r_[cols, 4 * nT + QB[qm]]
X = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, 4 * nT + len(qbs)))

g = games(2012, 2024).with_columns(c("home_team").replace(MOVE), c("away_team").replace(MOVE)).sort("season", "week", "game_id")
GS, GW = g["season"].to_numpy(), g["week"].to_numpy()
GH = np.array([T[t] for t in g["home_team"].to_list()])
GA = np.array([T[t] for t in g["away_team"].to_list()])
GHQ = np.array([Qi.get(q, -1) if q is not None else -1 for q in g["home_qb_id"].to_list()])
GAQ = np.array([Qi.get(q, -1) if q is not None else -1 for q in g["away_qb_id"].to_list()])


def train_rows(s, w, w1):
    m = ((S == s) & (W < w)) | (S == s - 1) | (S == s - 2)
    wt = np.where(S == s, 1.0, np.where(S == s - 1, w1, w1 / 2))
    return m, wt


def fit_mixed(m, wt, alpha):
    cm = np.bincount(CELL[m], wt[m] * Y[m], len(cells)) / np.maximum(np.bincount(CELL[m], wt[m], len(cells)), 1e-9)
    r = Y[m] - cm[CELL[m]]
    rd = Ridge(alpha=alpha, fit_intercept=False, solver="sparse_cg", tol=1e-5).fit(X[m], r, sample_weight=wt[m])
    mu_p = np.average(Y[m][ISP[m]], weights=wt[m][ISP[m]])
    mu_r = np.average(Y[m][~ISP[m]], weights=wt[m][~ISP[m]])
    share = np.bincount(OFF[m], wt[m] * ISP[m], nT) / np.maximum(np.bincount(OFF[m], wt[m], nT), 1e-9)
    return rd.coef_, cm, mu_p, mu_r, share


def team_epa(coef, mu_p, mu_r, share, t, opp, q):
    e_p = mu_p + coef[t * 2] + coef[2 * nT + opp * 2] + (coef[4 * nT + q] if q >= 0 else 0.0)
    e_r = mu_r + coef[t * 2 + 1] + coef[2 * nT + opp * 2 + 1]
    return 62 * (share[t] * e_p + (1 - share[t]) * e_r)


def walk(seasons, alpha, w1, every=1, keep_play=False):
    pm = np.full(len(GS), np.nan)
    pp = np.full(n, np.nan) if keep_play else None
    for s in seasons:
        weeks = sorted(set(GW[GS == s]))
        fit = None
        for w in weeks:
            if fit is None or (w - weeks[0]) % every == 0:
                m, wt = train_rows(s, w, w1)
                fit = fit_mixed(m, wt, alpha)
            coef, cm, mu_p, mu_r, share = fit
            gi = np.where((GS == s) & (GW == w))[0]
            for k in gi:
                pm[k] = team_epa(coef, mu_p, mu_r, share, GH[k], GA[k], GHQ[k]) - team_epa(coef, mu_p, mu_r, share, GA[k], GH[k], GAQ[k])
            if keep_play:
                pi = np.where((S == s) & (W == w))[0]
                pp[pi] = cm[CELL[pi]] + X[pi] @ coef
    return pm, pp


def margin_score(pm, mask):
    d = g.filter(pl.Series(mask)).with_columns(pm=pl.Series(pm[mask]))
    return d.with_columns(mix=pl.Series(loso(d, ["pm"], alpha=1e-6)))


print("\n== Tuning on 2014-2015 (next game's margin)")
tmask = (GS >= 2014) & (GS <= 2015)
best = None
for alpha in [100.0, 400.0, 1600.0]:
    for w1 in [0.3, 0.6]:
        pm, _ = walk([2014, 2015], alpha, w1)
        d = margin_score(pm, tmask)
        v = np.mean((d["margin"].to_numpy() - d["mix"].to_numpy()) ** 2)
        print(f"  ridge {alpha:6.0f}, last season's weight {w1}: misses by {np.sqrt(v):.3f}")
        if best is None or v < best[0]:
            best = (v, alpha, w1)
_, ALPHA, W1 = best
print(f"  chosen: ridge {ALPHA:.0f}, weight {W1}")

print("\n== The mixed model, weekly refits, scored 2016-2024 against Elo and the market")
test = GS >= 2016
pm, pp = walk(range(2016, 2025), ALPHA, W1, keep_play=True)
d = margin_score(pm, test)
elo = hist("elo").filter(c("quantity") == "home_margin").select("game_id", elo=c("mean"))
d = d.join(elo, on="game_id").sort("game_id")
d = d.with_columns(elo_c=pl.Series(loso(d, ["elo"], alpha=1e-6)), both=pl.Series(loso(d, ["elo", "pm"], alpha=1e-6)))
y, sw = d["margin"].to_numpy(), d["sw"].to_numpy()
se = {k: (y - d[k].to_numpy()) ** 2 for k in ["mix", "elo_c", "both"]}
se["market"] = (y - d["spread_line"].to_numpy()) ** 2
print(f"  games {d.height:,}; misses: market {np.sqrt(se['market'].mean()):.3f}, Elo {np.sqrt(se['elo_c'].mean()):.3f}, mixed {np.sqrt(se['mix'].mean()):.3f}, Elo + mixed {np.sqrt(se['both'].mean()):.3f}")
print("  mixed against Elo: " + fmt(gain(se["elo_c"], se["mix"], sw)) + "; against the market: " + fmt(gain(se["market"], se["mix"], sw)))
print("  Elo + mixed against Elo: " + fmt(gain(se["elo_c"], se["both"], sw)))
real, cop = beside_market(d, "mix")
print(f"  beside the market: {fmt(real)}; copies' best {max(cop):+.2f}%, beats {sum(real[0] > x for x in cop)} of 19")
print("  by season (mixed against Elo): " + ", ".join(f"{s} {100 * (1 - se['mix'][d['season'].to_numpy() == s].sum() / se['elo_c'][d['season'].to_numpy() == s].sum()):+.1f}%" for s in range(2016, 2025)))
r_play = 1 - np.nanmean((Y - pp)[S >= 2016] ** 2) / np.var(Y[S >= 2016])
print(f"  play level: the walk-forward model explains {r_play:.2%} of a play's EPA (2016-2024)")

print("\n== I433: the CEO's interactions at the play level (2021-2024)")
ln = hist("line").pivot(on="quantity", index=["game_id", "team"], values="mean", aggregate_function="first").select("game_id", posteam=c("team"), lp=c("line_pass_next_game"), lr=c("line_run_next_game"))
dl = hist("dline").pivot(on="quantity", index=["game_id", "team", "defteam"], values="mean", aggregate_function="first").select("game_id", "defteam", fp=c("front_pass_next_game"), fru=c("front_run_next_game")).unique(["game_id", "defteam"])
qv = hist("qbv").filter(c("quantity") == "value_points_game").select("game_id", posteam=c("team"), qb=c("mean")).unique(["game_id", "posteam"])
pr = pb.with_columns(res=pl.Series(Y - pp)).filter(c("season") >= 2021).with_columns(sw=c("season") * 100 + c("week"))
pr = pr.with_columns(c("posteam").replace({v: k for k, v in MOVE.items()} if False else {}))
pr = pr.join(ln, on=["game_id", "posteam"]).join(dl, on=["game_id", "defteam"]).join(qv, on=["game_id", "posteam"]).drop_nulls(["lp", "lr", "fp", "fru", "qb", "res"])
for k in ["lp", "lr", "fp", "fru", "qb"]:
    pr = pr.with_columns(((c(k) - c(k).mean()) / c(k).std()).alias(k))
pr = pr.with_columns(lpxfp=c("lp") * c("fp"), lrxfru=c("lr") * c("fru"), qbxfp=c("qb") * c("fp")).sort("game_id", "play_id")
rng = np.random.default_rng(SEED)
for name, sub, feats, inter in [("the line's pass x the front's pass (passes)", pr.filter(c("isp")), ["lp", "fp", "qb"], "lpxfp"),
                                ("the line's run x the front's run (runs)", pr.filter(~c("isp")), ["lr", "fru"], "lrxfru"),
                                ("the QB's value x the front's pass (passes)", pr.filter(c("isp")), ["lp", "fp", "qb"], "qbxfp")]:
    Xs = np.c_[np.ones(sub.height), sub.select([*feats, inter]).to_numpy()]
    yv = sub["res"].to_numpy()
    b = np.linalg.lstsq(Xs, yv, rcond=None)[0]
    u, inv = np.unique(sub["sw"].to_numpy(), return_inverse=True)
    XtX = np.stack([np.einsum("i,ij,ik->jk", (inv == k).astype(float), Xs, Xs) for k in range(len(u))])
    Xty = np.stack([Xs[inv == k].T @ yv[inv == k] for k in range(len(u))])
    bs = []
    for _ in range(1000):
        wv = rng.multinomial(len(u), np.full(len(u), 1 / len(u)))
        bs.append(np.linalg.solve(np.tensordot(wv, XtX, 1), wv @ Xty)[-1])
    lo, hi = np.quantile(bs, [0.05, 0.95])
    mains = ", ".join(f"{f} {v:+.4f}" for f, v in zip(feats, b[1:-1]))
    print(f"  {name}: {sub.height:,} plays; interaction {b[-1]:+.4f} EPA a play per sd x sd (90% {lo:+.4f} to {hi:+.4f}); clear: {'yes' if lo > 0 or hi < 0 else 'no'}; mains {mains}")
# pays: each team-game's interaction contribution, beside the mixed model's margin
coefs = {}
for s in range(2021, 2025):
    tr = pr.filter(c("season") != s)
    for typ, flt, feats, ints in [("p", c("isp"), ["lp", "fp", "qb"], ["lpxfp", "qbxfp"]), ("r", ~c("isp"), ["lr", "fru"], ["lrxfru"])]:
        sub = tr.filter(flt)
        Xs = np.c_[np.ones(sub.height), sub.select([*feats, *ints]).to_numpy()]
        coefs[(s, typ)] = (ints, np.linalg.lstsq(Xs, sub["res"].to_numpy(), rcond=None)[0][-len(ints):])
contrib = []
for s in range(2021, 2025):
    sub = pr.filter(c("season") == s)
    for typ, flt in [("p", c("isp")), ("r", ~c("isp"))]:
        ints, gam = coefs[(s, typ)]
        x = sub.filter(flt).with_columns(ci=pl.Series(sub.filter(flt).select(ints).to_numpy() @ gam))
        contrib.append(x.group_by("game_id", "posteam").agg(ci=c("ci").sum()))
cb = pl.concat(contrib).group_by("game_id", "posteam").agg(c("ci").sum())
d2 = d.filter(c("season") >= 2021).join(cb.rename({"posteam": "home_team", "ci": "h_ci"}), on=["game_id", "home_team"]).join(cb.rename({"posteam": "away_team", "ci": "a_ci"}), on=["game_id", "away_team"]).with_columns(ci=c("h_ci") - c("a_ci")).sort("game_id")
y2, sw2 = d2["margin"].to_numpy(), d2["sw"].to_numpy()
a = (y2 - loso(d2, ["pm"], alpha=1e-6)) ** 2
b = (y2 - loso(d2, ["pm", "ci"], alpha=1e-6)) ** 2
print(f"  pays? the interactions beside the mixed model's margin ({d2.height} games): " + fmt(gain(a, b, sw2)))

print("\n== The network against the mixed model (both refit every 4 weeks, 2016-2024)")
SIT = np.c_[np.eye(4)[pb["down"].to_numpy().astype(int) - 1], np.minimum(pb["ydstogo"].to_numpy(), 20) / 10, pb["yardline_100"].to_numpy() / 50, ISP.astype(float)].astype(np.float32)
QB1 = np.where(QB >= 0, QB + 1, 0)


class Net(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.o = torch.nn.Embedding(2 * nT, 4)
        self.d = torch.nn.Embedding(2 * nT, 4)
        self.q = torch.nn.Embedding(len(qbs) + 1, 4)
        self.f = torch.nn.Sequential(torch.nn.Linear(12 + SIT.shape[1], 32), torch.nn.ReLU(), torch.nn.Linear(32, 1))

    def forward(self, o, dd, q, s):
        return self.f(torch.cat([self.o(o), self.d(dd), self.q(q), s], 1)).squeeze(1)


OCt, DCt = torch.tensor(oc), torch.tensor(dc - 2 * nT)
QBt, SITt, Yt = torch.tensor(QB1 * ISP), torch.tensor(SIT), torch.tensor(Y, dtype=torch.float32)


def fit_net(m, wt):
    net = Net()
    opt = torch.optim.Adam(net.parameters(), lr=0.005, weight_decay=1e-5)
    idx = np.where(m)[0]
    wts = torch.tensor(wt[idx], dtype=torch.float32)
    gen = torch.Generator().manual_seed(SEED)
    for _ in range(4):
        perm = torch.randperm(len(idx), generator=gen)
        for b0 in range(0, len(idx), 2048):
            bi = perm[b0:b0 + 2048]
            ii = torch.tensor(idx)[bi]
            loss = (wts[bi] * (net(OCt[ii], DCt[ii], QBt[ii], SITt[ii]) - Yt[ii]) ** 2).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
    return net


ref = np.random.default_rng(SEED).choice(np.where(S >= 2012)[0], 400, replace=False)  # league situations to average over
refP = ref[ISP[ref]][:150]
refR = ref[~ISP[ref]][:150]


def net_team(net, share, t, opp, q):
    with torch.no_grad():
        out = []
        for rr, isp in [(refP, True), (refR, False)]:
            k = len(rr)
            o = torch.full((k,), t * 2 + (0 if isp else 1))
            dd = torch.full((k,), opp * 2 + (0 if isp else 1))
            qq = torch.full((k,), (q + 1) if (isp and q >= 0) else 0)
            out.append(float(net(o, dd, qq, SITt[rr]).mean()))
    return 62 * (share[t] * out[0] + (1 - share[t]) * out[1])


pn = np.full(len(GS), np.nan)
for s in range(2016, 2025):
    weeks = sorted(set(GW[GS == s]))
    for w in weeks:
        if (w - weeks[0]) % 4 == 0:
            m, wt = train_rows(s, w, W1)
            net = fit_net(m, wt)
            share = np.bincount(OFF[m], wt[m] * ISP[m], nT) / np.maximum(np.bincount(OFF[m], wt[m], nT), 1e-9)
        for k in np.where((GS == s) & (GW == w))[0]:
            pn[k] = net_team(net, share, GH[k], GA[k], GHQ[k]) - net_team(net, share, GA[k], GH[k], GAQ[k])
    print(f"  network season {s} done")
pm4, _ = walk(range(2016, 2025), ALPHA, W1, every=4)
d4 = g.filter(pl.Series(test)).with_columns(pm4=pl.Series(pm4[test]), pn=pl.Series(pn[test])).sort("game_id")
d4 = d4.with_columns(mix4=pl.Series(loso(d4, ["pm4"], alpha=1e-6)), net=pl.Series(loso(d4, ["pn"], alpha=1e-6)))
y4, sw4 = d4["margin"].to_numpy(), d4["sw"].to_numpy()
a, b = (y4 - d4["mix4"].to_numpy()) ** 2, (y4 - d4["net"].to_numpy()) ** 2
print(f"  misses: mixed (4-weekly) {np.sqrt(a.mean()):.3f}, network {np.sqrt(b.mean()):.3f}")
print("  network against the mixed model: " + fmt(gain(a, b, sw4)))
