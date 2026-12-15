# ruff: noqa: E501, E702, E731, I001, E402
"""known-truths, the CEO's two methods (2026-12-15): I846 (leave groups out), I845 (the outcome-aware net, read backwards, on a fake league).
Pass rules committed before this ran (IDEAS.md bd01169).
Run from pcf/:  python -u projects/known-truths/explore/methods.py > projects/known-truths/explore/methods.txt
"""

from pcf.core.seal import seal

seal()

import itertools
import sys
from math import factorial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor

from common import c, fr, group_sums, out, pbp, season_glob

rng = np.random.default_rng(20261217)
SEAS = range(2016, 2025)
P = pbp(["game_id", "play_id", "season", "posteam", "defteam", "play_type", "qb_dropback", "shotgun", "no_huddle", "down", "ydstogo", "yardline_100",
         "score_differential", "game_seconds_remaining", "qtr", "epa", "success", "passer_player_id", "yards_gained", "interception", "fumble_lost"], seasons=range(2015, 2025))
P = P.filter(c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null() & c("down").is_not_null()).with_columns(c("season").cast(pl.Int64), c("play_id").cast(pl.Float64), team=fr("posteam"), opp=fr("defteam"))
part = season_glob("participation", SEAS).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Float64), form="offense_formation", op="offense_personnel", dp="defense_personnel",
                                                   box=c("defenders_in_box").cast(pl.Float64), cov="defense_coverage_type", offp="offense_players", defp="defense_players")


def count(col, names):
    return c(col).str.extract_all(r"(\d+) (?:" + "|".join(names) + r")\b").list.eval(pl.element().str.extract(r"(\d+)").cast(pl.Float64)).list.sum()


# prior-season ratings: the QB's EPA a dropback, the offense's EPA a play, the defense's EPA a play allowed
qbp = P.filter(c("qb_dropback") == 1).group_by("passer_player_id", "season").agg(qbe=c("epa").mean(), n=pl.len()).filter(c("n") >= 100).select(qb="passer_player_id", season=c("season") + 1, qbe="qbe")
offp = P.group_by("team", "season").agg(oe=c("epa").mean()).with_columns(season=c("season") + 1)
defp = P.group_by("opp", "season").agg(de=c("epa").mean()).with_columns(season=c("season") + 1)
mainqb = P.filter(c("qb_dropback") == 1).group_by("game_id", "team").agg(qb=c("passer_player_id").drop_nulls().mode().first())
D = P.filter(c("season") >= 2016).join(part, on=["game_id", "play_id"], how="inner").join(mainqb, on=["game_id", "team"], how="left").join(qbp, on=["qb", "season"], how="left").join(
    offp, on=["team", "season"], how="left").join(defp, on=["opp", "season"], how="left")
D = D.with_columns(o_rb=count("op", ["RB", "FB"]), o_te=count("op", ["TE"]), o_wr=count("op", ["WR"]),
                   d_dl=count("dp", ["DE", "DT", "NT", "DL"]), d_lb=count("dp", ["ILB", "OLB", "MLB", "LB"]), d_db=count("dp", ["CB", "FS", "SS", "DB", "S"]),
                   form_c=c("form").fill_null("NA").cast(pl.Categorical).to_physical().cast(pl.Float64), cov_c=c("cov").fill_null("NA").cast(pl.Categorical).to_physical().cast(pl.Float64),
                   succ=c("success").cast(pl.Float64), cl=c("qb_dropback").cast(pl.Float64), sg=c("shotgun").cast(pl.Float64), nh=c("no_huddle").cast(pl.Float64))
GROUPS = {"situation": ["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining"],
          "call": ["cl", "sg", "nh"],
          "roles": ["o_rb", "o_te", "o_wr", "d_dl", "d_lb", "d_db", "form_c", "box", "cov_c"],
          "players": ["qbe", "oe"],
          "opponent": ["de"]}
names = list(GROUPS)


def shapley(tr, te, y, label, nb=500):
    yt = te[y].to_numpy(); gid = te["game_id"].to_numpy()
    sse = {}
    for k in range(len(names) + 1):
        for sub in itertools.combinations(names, k):
            if not sub:
                pred = np.full(len(yt), tr[y].mean())
            else:
                f = [x for g in sub for x in GROUPS[g]]
                m = HistGradientBoostingRegressor(max_iter=250, learning_rate=0.08, random_state=0).fit(tr.select(f).to_numpy(), tr[y].to_numpy())
                pred = m.predict(te.select(f).to_numpy())
            sse[frozenset(sub)] = (yt - pred) ** 2
    sst = (yt - yt.mean()) ** 2
    keys = list(sse)
    G = group_sums(gid, sst, *[sse[k] for k in keys])
    n = len(names)

    def phi(gs):
        r2 = {k: 1 - gs[i + 1] / gs[0] for i, k in enumerate(keys)}
        res = {}
        for g in names:
            v = 0.0
            for k in keys:
                if g in k: continue
                w = factorial(len(k)) * factorial(n - len(k) - 1) / factorial(n)
                v += w * (r2[k | {g}] - r2[k])
            res[g] = v
        return res, r2[frozenset(names)]
    est, tot = phi([g.sum() for g in G])
    W = rng.multinomial(len(G[0]), np.full(len(G[0]), 1 / len(G[0])), size=nb)
    boots = [phi([(w * g).sum() for g in G])[0] for w in W]
    out(f"  {label}: all five groups R² {tot:.4f}")
    for g in names:
        b = [x[g] for x in boots]
        out(f"    {g:9s} own share {est[g] * 100:+.3f} points of R² (90% {np.percentile(b, 5) * 100:+.3f} to {np.percentile(b, 95) * 100:+.3f})")
    return est, boots


out("== I846: leave groups out (group Shapley over 5 groups, 32 fits a target), fit 2016-2021, scored 2022-2024 ==")
tr, te = D.filter(c("season") <= 2021), D.filter(c("season") >= 2022)
out(f"plays: train {tr.height:,}, test {te.height:,}; coverage known on {te['cov'].is_not_null().mean():.0%} of test plays")
res = {}
for y in ("epa", "succ"):
    res[y] = shapley(tr, te, y, y)
# planted role effect: +0.25 EPA when the offense has 3+ receivers and the box has 6 or fewer
plant = ((c("o_wr") >= 3) & (c("box") <= 6)).fill_null(False).cast(pl.Float64) * 0.25
trp, tep = tr.with_columns(epa_p=c("epa") + plant), te.with_columns(epa_p=c("epa") + plant)
v = tep.select(plant.alias("p"))["p"].var() / tep["epa_p"].var()
estp, _ = shapley(trp, tep, "epa_p", "W37: EPA with a planted role effect")
rec = (estp["roles"] - res["epa"][0]["roles"]) / v
b = [x["roles"] for x in res["epa"][1]]
held = np.percentile(b, 5) > 0 and rec >= 0.5
out(f"  planted effect's share of variance {v * 100:.3f} points; roles' share rose {(estp['roles'] - res['epa'][0]['roles']) * 100:+.3f}: recovered {rec:.0%}")
out(f"  I846 pass rule (roles' own share interval above zero on EPA, planted effect recovered 50%+): {'PASS' if held else 'FAIL'}")

# ---------------------------------------------------------------- I845
out("\n== I845: the outcome-aware net, read backwards, on a fake league (real 2018-2020 lineups, real outcomes shuffled, skill planted in yards) ==")
L = D.filter(c("season").is_between(2018, 2020) & c("offp").is_not_null() & c("defp").is_not_null()).select("season", "down", "ydstogo", "yardline_100", "offp", "defp")
L = L.with_columns(o=c("offp").str.split(";"), d=c("defp").str.split(";")).filter((c("o").list.len() == 11) & (c("d").list.len() == 11))
real = P.filter(c("season").is_between(2018, 2020)).select("season", "yards_gained", "epa", to=((c("interception") == 1) | (c("fumble_lost") == 1)), down="down", ydstogo="ydstogo", yl="yardline_100")
# the outcome model g: EPA from yards and situation on plays with no turnover, fit on 2015-2017 (earlier seasons)
gtr = P.filter(c("season").is_between(2015, 2017) & ~((c("interception") == 1) | (c("fumble_lost") == 1)))
g = HistGradientBoostingRegressor(max_iter=200, random_state=0).fit(gtr.select("yards_gained", "down", "ydstogo", "yardline_100").to_numpy(), gtr["epa"].to_numpy())
# shuffle the real outcomes across lineups within season (the lineup's real signal is erased)
parts = []
for s in (2018, 2019, 2020):
    a = L.filter(c("season") == s); r = real.filter(c("season") == s).sample(n=a.height, with_replacement=a.height > real.filter(c("season") == s).height, seed=s, shuffle=True)
    parts.append(pl.concat([a, r.select(ny="yards_gained", ne="epa", to="to", ndn="down", nyd="ydstogo", nyl="yl")], how="horizontal"))
F = pl.concat(parts)
o_ids = F["o"].to_list(); d_ids = F["d"].to_list()
players = sorted({p for l in o_ids for p in l} | {p for l in d_ids for p in l})
ix = {p: i for i, p in enumerate(players)}; NP = len(players)
rows = np.repeat(np.arange(F.height), 11)
Xo = sp.csr_matrix((np.ones(F.height * 11), (rows, [ix[p] for l in o_ids for p in l])), shape=(F.height, NP))
Xd = sp.csr_matrix((np.ones(F.height * 11), (rows, [ix[p] for l in d_ids for p in l])), shape=(F.height, NP))
X = sp.hstack([Xo, Xd]).tocsr()
SD = 0.6  # yards a play per player (a true difference visible over a season's snaps)
s_o, s_d = rng.normal(0, SD, NP), rng.normal(0, SD, NP)
shift = Xo @ s_o - Xd @ s_d
to = F["to"].to_numpy()
fy = F["ny"].to_numpy() + shift
sit = F.select("ndn", "nyd", "nyl").to_numpy()
fe = np.where(to, F["ne"].to_numpy(), g.predict(np.c_[fy, sit]))
dk = (g.predict(np.c_[fy + 1, sit]) - g.predict(np.c_[fy, sit])).mean()  # EPA a yard, on average
process = g.predict(np.c_[fy, sit])  # the teacher's read: what the yards say, the turnover luck removed
n_o, n_d = np.asarray(Xo.sum(0)).ravel(), np.asarray(Xd.sum(0)).ravel()
keep_o, keep_d = n_o >= 300, n_d >= 300
truth = np.r_[s_o[keep_o], -s_d[keep_d]] * dk
out(f"plays {F.height:,}, players {NP:,} ({keep_o.sum()} offense and {keep_d.sum()} defense with 300+ snaps scored); planted sd {SD} yards a play = {SD * dk:.3f} EPA; play EPA sd {fe.std():.2f}")


def score(est, label):
    e = np.r_[est[:NP][keep_o], est[NP:][keep_d]]  # both as the effect on the offense's EPA
    slope = np.polyfit(truth, e, 1)[0]
    from scipy.stats import spearmanr
    rr = spearmanr(truth, e).correlation
    out(f"  {label}: recovered {slope:.0%} of a true difference, rank r {rr:+.2f}")
    return slope, rr


Xs = sp.hstack([Xo, -Xd]).tocsr()  # signed, so one coefficient per player and side
best = {}
for lab, y in (("ridge on the raw outcome (EPA)", fe), ("ridge on the teacher's process read (turnover luck removed)", process)):
    rs = []
    for a in (30, 100, 300, 1000):
        m = Ridge(alpha=a).fit(Xs[: int(F.height * 0.8)], y[: int(F.height * 0.8)])
        rs.append((((m.predict(Xs[int(F.height * 0.8):]) - y[int(F.height * 0.8):]) ** 2).mean(), a))
    a = min(rs)[1]
    m = Ridge(alpha=a).fit(Xs, y)
    best[lab] = score(np.r_[m.coef_[:NP], -m.coef_[NP:]], f"{lab}, alpha {a}")
# the student net on the teacher's read, credit by knockout (each player's column removed on his own plays)
net = MLPRegressor(hidden_layer_sizes=(32,), alpha=1e-3, max_iter=30, early_stopping=True, random_state=0).fit(Xs, process)
base_pred = net.predict(Xs)
cred = np.zeros(2 * NP)
Xc = Xs.tocsc()
for j in np.r_[np.flatnonzero(keep_o), NP + np.flatnonzero(keep_d)]:
    r_ = Xc[:, j].nonzero()[0]
    Xk = Xs[r_].tolil(); Xk[:, j] = 0
    cred[j] = (base_pred[r_] - net.predict(Xk.tocsr())).mean()
best["net"] = score(cred, "the student net on the teacher's read, knockout credit")
raw = best["ridge on the raw outcome (EPA)"]
for k, (sl, rr) in best.items():
    if k.startswith("ridge on the raw"): continue
    held = sl >= 0.5 and rr >= 0.5 and sl > raw[0] and rr > raw[1]
    out(f"  I845 pass rule for '{k}' (50%+ recovered, rank r .5+, more than raw ridge): {'PASS' if held else 'FAIL'}")
out("  caution: here the luck the teacher removes (turnovers) is truly unrelated to skill; on real plays some turnovers are skill, so this is the method's best case")
