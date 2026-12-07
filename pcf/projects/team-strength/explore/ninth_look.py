# ruff: noqa: E501
"""team-strength, the ninth look (2026-12-07, the reopened round): I594, VOE's interactions, three ways (the CEO:
"Use all three methods please"). Pass rules: BRIEF.md (committed a01bbf9 before this ran). Discovery only, regular
seasons; the 2025 vault untouched. Next game's home margin, walk-forward, ridge, 90% intervals from resampled
season-weeks. The base everywhere: bottom-up plus VOE's sums over every job (qb, back, receiver, line; rush, cover,
run_d), so each interaction's two main effects are already in. A tie goes to the sums.

Way 1, named matchups (written in the brief before the run). A difference of two sums is already inside the sums'
  linear fit, so each matchup enters as a product of the centred unit and the opponent's centred counter-unit, for
  each direction (home offense against away defense, and the reverse):
    pass:  (qb + receiver) x the opponent's coverage
    prot:  line x the opponent's pass rush
    run:   (back + line) x the opponent's run defense
  Each also crossed with rest (home less away days), a dome (roof dome or closed) and divisional games; home is the
  direction itself (the home and away products enter apart). Holds if one clearly adds AND beats its 19 copies
  (the product shuffled within season-week).
Way 2, a factorization machine: every offense job x every opposing defense job through k shared factors
  (rank 2 and 3; 3 is full rank for 4 x 3 jobs), fit by alternating ridge inside each training fold; the unconstrained
  12-pair version reported. Holds if it clearly beats the sums.
Way 3, found then confirmed: boosted trees (xgboost) on every VOE job of both sides and the situations, fit on
  2017-2020; SHAP interaction values name the 3 strongest pairs; only those enter as plain products on 2021-2024 (fit
  from 2018, tests 2021-2024), which the search never saw. Holds if they clearly add.

Run from pcf/ (PYTHONPATH=src, PCF_DATA_DIR set):  python projects/team-strength/explore/ninth_look.py > projects/team-strength/explore/ninth_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, "projects/team-strength/explore")
from common import ALPHAS, SEED, TESTS, bottom_up_features, c, fmt, gain, games, lazy, src, wf  # noqa: E402
from voe_game import job_sums, to_game  # noqa: E402

OJ, DJ = ["qb", "back", "receiver", "line"], ["rush", "cover", "run_d"]
ALLJ = OJ + DJ
g = games(2016, 2024)
sch = lazy(src.part("game", "schedule")).select("game_id", "roof", "div_game")
g = g.join(sch, on="game_id", how="left").with_columns(
    dome=c("roof").is_in(["dome", "closed"]).cast(pl.Float64), div=c("div_game").cast(pl.Float64).fill_null(0.0),
    rest=(c("home_rest") - c("away_rest")).cast(pl.Float64).fill_null(0.0))
vs = job_sums(prefix="v_").select("game_id", "team", *[f"v_{j}" for j in ALLJ])
bu, buf = bottom_up_features(g)
bu = bu.filter(c("season") >= 2018).with_columns([c(f).fill_null(c(f).mean()) for f in buf])
d, vf = to_game(bu, vs, [f"v_{j}" for j in ALLJ])
d = d.sort("game_id")
# centre each job's sum (a product of centred terms is the interaction alone)
mu = {k: pl.concat([d[f"h_v_{k}"], d[f"a_v_{k}"]]).mean() for k in ALLJ}
for k in ALLJ:
    d = d.with_columns((c(f"h_v_{k}") - mu[k]).alias(f"hz_{k}"), (c(f"a_v_{k}") - mu[k]).alias(f"az_{k}"))
BASE = buf + vf
te = d["season"].is_in(TESTS).to_numpy()
y, sw = d["margin"].to_numpy(), d["sw"].to_numpy()[te]
se_base = (y - wf(d, BASE, first_train=2018))[te] ** 2
print(f"Games 2019-2024: {te.sum():,}; the base (bottom-up plus every job's VOE sum) misses by {np.sqrt(se_base.mean()):.3f} points")

# ---------------------------------------------------------------- way 1
print("\n== Way 1: named matchups (products, home and away directions apart); holds if one clearly adds and beats 19 copies")
UNIT = {"pass": (["qb", "receiver"], ["cover"]), "prot": (["line"], ["rush"]), "run": (["back", "line"], ["run_d"])}
for name, (o, dd) in UNIT.items():
    ho = sum(c(f"hz_{k}") for k in o)
    ao = sum(c(f"az_{k}") for k in o)
    hd = sum(c(f"hz_{k}") for k in dd)
    ad = sum(c(f"az_{k}") for k in dd)
    d = d.with_columns((ho * ad).alias(f"m_{name}_h"), (ao * hd).alias(f"m_{name}_a"))
    for s in ("rest", "dome", "div"):
        d = d.with_columns((c(f"m_{name}_h") * c(s)).alias(f"m_{name}_h_{s}"), (c(f"m_{name}_a") * c(s)).alias(f"m_{name}_a_{s}"))
rng = np.random.default_rng(SEED)
swa = d["sw"].to_numpy()
groups = [np.where(swa == k)[0] for k in np.unique(swa)]


def shuffled(cols: list[str]) -> pl.DataFrame:
    out = d
    for col in cols:
        v = d[col].to_numpy().copy()
        sh = v.copy()
        for i in groups:
            sh[i] = v[rng.permutation(i)]
        out = out.with_columns(pl.Series(col, sh))
    return out


way1 = []
for name in UNIT:
    for cross in ("", "_rest", "_dome", "_div"):
        cols = [f"m_{name}_h{cross}", f"m_{name}_a{cross}"] + ([f"m_{name}_h", f"m_{name}_a"] if cross else [])
        se = (y - wf(d, BASE + cols, first_train=2018))[te] ** 2
        gn = gain(se_base, se, sw)
        line = f"  {name}{cross or ' (plain)':8}: {fmt(gn)}"
        if gn[1] > 0:  # only a clear gain needs its copies
            cop = [100 * (1 - ((y - wf(shuffled(cols[:2]), BASE + cols, first_train=2018))[te] ** 2).sum() / se_base.sum()) for _ in range(19)]
            line += f"; copies' best {max(cop):+.2f}%, beats {sum(gn[0] > x for x in cop)} of 19"
        way1.append((name + cross, gn))
        print(line)
print(f"  clear gains: {sum(gn[1] > 0 for _, gn in way1)} of {len(way1)}; clear losses: {sum(gn[2] < 0 for _, gn in way1)}")

# ---------------------------------------------------------------- way 2
print("\n== Way 2: a factorization machine, offense jobs x the opposing defense's jobs; holds if it clearly beats the sums")
Oh, Oa = d.select([f"hz_{k}" for k in OJ]).to_numpy(), d.select([f"az_{k}" for k in OJ]).to_numpy()
Dh, Da = d.select([f"hz_{k}" for k in DJ]).to_numpy(), d.select([f"az_{k}" for k in DJ]).to_numpy()
Xb = d.select(BASE).to_numpy().astype(float)
S = d["season"].to_numpy()


def fm_fit_predict(rank: int | None, iters: int = 15) -> np.ndarray:
    """Walk-forward. rank None: all 12 pair products by ridge. Else W = A B' (4 x r, 3 x r), alternating ridge."""
    p = np.full(len(y), np.nan)
    for season in TESTS:
        tr, ts = (season > S) & (S >= 2018), season == S
        if rank is None:
            Z = np.einsum("ni,nj->nij", Oh, Da).reshape(len(y), -1) - np.einsum("ni,nj->nij", Oa, Dh).reshape(len(y), -1)
            X = np.hstack([Xb, Z])
            m = make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)).fit(X[tr], y[tr])
            p[ts] = m.predict(X[ts])
            continue
        r = np.random.default_rng(SEED)
        A = r.normal(0, 0.5, (len(OJ), rank))
        for _ in range(iters):
            # fix A: the term is linear in B, features (A'o)_j * d_m
            ZB = (np.einsum("nj,nm->njm", Oh @ A, Da) - np.einsum("nj,nm->njm", Oa @ A, Dh)).reshape(len(y), -1)
            mB = make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)).fit(np.hstack([Xb, ZB])[tr], y[tr])
            sc, rg = mB[0], mB[1]
            B = (rg.coef_[Xb.shape[1]:] / sc.scale_[Xb.shape[1]:]).reshape(rank, len(DJ)).T  # 3 x r
            # fix B: linear in A, features o_l * (B'd)_j
            ZA = (np.einsum("nl,nj->nlj", Oh, Da @ B) - np.einsum("nl,nj->nlj", Oa, Dh @ B)).reshape(len(y), -1)
            mA = make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)).fit(np.hstack([Xb, ZA])[tr], y[tr])
            sc, rg = mA[0], mA[1]
            A = (rg.coef_[Xb.shape[1]:] / sc.scale_[Xb.shape[1]:]).reshape(len(OJ), rank)
            scale = np.abs(A).max() or 1.0
            A = A / scale  # the size lives in B; keep A's scale fixed between rounds
        p[ts] = mA.predict(np.hstack([Xb, ZA])[ts])
    return p


for rank in (2, 3, None):
    se = (y - fm_fit_predict(rank))[te] ** 2
    print(f"  {'rank ' + str(rank) if rank else 'all 12 pairs (reported)':24}: " + fmt(gain(se_base, se, sw)))

# ---------------------------------------------------------------- way 3
print("\n== Way 3: trees find the pairs on 2017-2020, plain products confirm on 2021-2024 (never searched)")
import xgboost as xgb  # noqa: E402

SIT = ["rest", "dome", "div", "week"]
TF = [f"h_v_{k}" for k in ALLJ] + [f"a_v_{k}" for k in ALLJ] + SIT
g2, _ = to_game(g.filter(c("season").is_between(2017, 2024)), vs, [f"v_{j}" for j in ALLJ])
g2 = g2.with_columns(c("week").cast(pl.Float64)).sort("game_id")
fit = g2.filter(c("season") <= 2020)
dm = xgb.DMatrix(fit.select(TF).to_numpy(), label=fit["margin"].to_numpy(), feature_names=TF)
params = {"max_depth": 3, "eta": 0.03, "subsample": 0.8, "colsample_bytree": 0.8, "min_child_weight": 20, "seed": SEED, "objective": "reg:squarederror"}
cv = xgb.cv(params, dm, num_boost_round=1000, nfold=5, early_stopping_rounds=50, seed=SEED)
nr = len(cv)
bst = xgb.train(params, dm, num_boost_round=nr)
inter = bst.predict(dm, pred_interactions=True)[:, :-1, :-1]
mabs = np.abs(inter).mean(0)
np.fill_diagonal(mabs, 0)
pairs = sorted(((mabs[i, j] + mabs[j, i], TF[i], TF[j]) for i in range(len(TF)) for j in range(i + 1, len(TF))), reverse=True)
print(f"  trees: {nr} rounds (5-fold CV on 2017-2020); the strongest pairs by mean |SHAP interaction| (points):")
for v, a, b in pairs[:6]:
    print(f"    {a} x {b}: {v:.3f}")
top = pairs[:3]
d3 = d.with_columns(week=c("week").cast(pl.Float64))
cent = {k: d3.filter(c("season") <= 2020)[k].mean() for _, a, b in top for k in (a, b)}  # centred on the search's seasons only
cols = []
for i, (_, a, b) in enumerate(top):
    d3 = d3.with_columns(((c(a) - cent[a]) * (c(b) - cent[b])).alias(f"t{i}"))
    cols.append(f"t{i}")
T2 = [2021, 2022, 2023, 2024]
t4 = d3["season"].is_in(T2).to_numpy()
y4, sw4 = d3["margin"].to_numpy(), d3["sw"].to_numpy()[t4]
b4 = (y4 - wf(d3, BASE, first_train=2018, tests=T2))[t4] ** 2
print("  the 3 pairs together, 2021-2024: " + fmt(gain(b4, (y4 - wf(d3, BASE + cols, first_train=2018, tests=T2))[t4] ** 2, sw4)))
for col, (_, a, b) in zip(cols, top, strict=True):
    print(f"    {a} x {b} alone: " + fmt(gain(b4, (y4 - wf(d3, BASE + [col], first_train=2018, tests=T2))[t4] ** 2, sw4)))
# reported: do the trees themselves beat the base on 2021-2024 (walk-forward, refit each season)?
pt = np.full(len(y4), np.nan)
S3 = d3["season"].to_numpy()
for season in T2:
    tr, ts = (season > S3) & (S3 >= 2018), season == S3
    dtr = xgb.DMatrix(d3.select(BASE + SIT).to_numpy()[tr], label=y4[tr])
    pt[ts] = xgb.train(params, dtr, num_boost_round=nr).predict(xgb.DMatrix(d3.select(BASE + SIT).to_numpy()[ts]))
print("  reported: trees on the base's inputs and the situations, against the base: " + fmt(gain(b4, (y4 - pt)[t4] ** 2, sw4)))
