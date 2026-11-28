# ruff: noqa: E501
"""qb-talent's third look (2026-11-27): method 3, latent abilities (item response theory).

Pre-registered in EXPLORATION.md (commit 7ea85e4) before this ran. Discovery only, 2016-2024.

Run from pcf/:  python projects/qb-talent/explore/third_look.py > projects/qb-talent/explore/third_look.txt
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import polars as pl
import torch
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).parent))
import common as cm  # noqa: E402
import data  # noqa: E402

warnings.filterwarnings("ignore")
torch.set_num_threads(8)
c = pl.col
d, g = data.load()
S = cm.seasons(g)
ITEMS = ["sacked", "scrambled", "out_quickly", "past_sticks", "deep", "completed", "intercepted", "pressured"]
CHOICE = {"sacked", "scrambled", "out_quickly", "past_sticks", "deep"}
THROW = {"completed", "intercepted"}


def header(t: str) -> None:
    print("\n" + "=" * 100 + "\n" + t + "\n" + "=" * 100)


# ------------------------------------------------------------------ answers and difficulties
d = d.with_columns(
    dn=c("down").cast(pl.Int8),
    dist=pl.when(c("ydstogo") <= 2).then(0).when(c("ydstogo") <= 6).then(1).when(c("ydstogo") <= 10).then(2).otherwise(3),
    fld=pl.when(c("yardline_100") >= 81).then(0).when(c("yardline_100") >= 51).then(1).when(c("yardline_100") >= 21).then(2).otherwise(3),
    scr=pl.when(c("score_differential") <= -9).then(0).when(c("score_differential") >= 9).then(2).otherwise(1),
    cov=pl.when(c("has_cov") == 0).then(0).when(c("man") == 1).then(1).otherwise(2),
    prs=pl.when(c("has_pressure") == 0).then(0).when(c("pressure") == 1).then(1).otherwise(2),
)  # fmt: skip
ans = {
    "sacked": (pl.lit(True), c("sack")),
    "scrambled": (pl.lit(True), c("qb_scramble")),
    "out_quickly": ((c("att") == 1) & (c("has_ttt") == 1), (c("ttt") < 2.5).cast(pl.Float64)),
    "past_sticks": (c("att_air") == 1, c("past_sticks")),
    "deep": (c("att_air") == 1, c("deep")),
    "completed": (c("att") == 1, c("complete_pass")),
    "intercepted": (c("att") == 1, c("interception")),
    "pressured": (c("has_pressure") == 1, c("pressure")),
}


def onehots(f: pl.DataFrame, with_pressure: bool) -> np.ndarray:
    cols = []
    spec = [("dn", 4, 1), ("dist", 4, 0), ("fld", 4, 0), ("scr", 3, 0), ("cov", 3, 0)] + ([("prs", 3, 0)] if with_pressure else [])
    for name, k, lo in spec:
        v = f[name].to_numpy().astype(int) - lo
        cols.append(np.eye(k)[np.clip(v, 0, k - 1)][:, 1:])
    cols.append(f["shotgun"].fill_null(0).to_numpy()[:, None])
    return np.hstack(cols)


rows = []
for it in ITEMS:
    m, yv = ans[it]
    f = d.filter(m).with_columns(y=yv.cast(pl.Float64))
    for s_ in range(2016, 2025):
        fs = f.filter(c("season") == s_)
        X = onehots(fs, it != "pressured")
        lr = LogisticRegression(C=100.0, max_iter=2000).fit(X, fs["y"].to_numpy())
        off = lr.decision_function(X)
        rows.append(fs.select("season", "week", "id", "y").with_columns(item=pl.lit(it), off=pl.Series(off)))
R = pl.concat(rows)
QS = R.select("season", "id").unique().sort("season", "id").with_row_index("j")
R = R.join(QS, on=["season", "id"]).with_columns(k=c("item").replace_strict({it: i for i, it in enumerate(ITEMS)}, return_dtype=pl.Int64))
print(f"answers {R.height:,}, QB seasons {QS.height}")


def fit(Rf: pl.DataFrame, D: int, seed: int, n_j: int, iters: int = 150):
    torch.manual_seed(seed)
    k = torch.tensor(Rf["k"].to_numpy())
    j = torch.tensor(Rf["j"].to_numpy().astype(np.int64))
    off = torch.tensor(Rf["off"].to_numpy(), dtype=torch.float32)
    y = torch.tensor(Rf["y"].to_numpy(), dtype=torch.float32)
    A = (0.1 * torch.randn(len(ITEMS), D)).requires_grad_()
    T = (0.1 * torch.randn(n_j, D)).requires_grad_()
    opt = torch.optim.LBFGS([A, T], lr=1, max_iter=iters, line_search_fn="strong_wolfe", tolerance_grad=1e-6)
    bce = torch.nn.BCEWithLogitsLoss(reduction="sum")

    def closure():
        opt.zero_grad()
        z = off + (A[k] * T[j]).sum(-1)
        loss = bce(z, y) + 0.5 * (T**2).sum() + 0.5 * (A**2).sum() / 4.0
        loss.backward()
        return loss

    opt.step(closure)
    return A.detach().numpy(), T.detach().numpy()


def loglik(Rf: pl.DataFrame, A: np.ndarray, T: np.ndarray) -> float:
    z = Rf["off"].to_numpy() + np.sum(A[Rf["k"].to_numpy()] * T[Rf["j"].to_numpy()], axis=1)
    yv = Rf["y"].to_numpy()
    return float(np.sum(yv * z - np.logaddexp(0, z)))


def varimax(L: np.ndarray, iters: int = 100) -> np.ndarray:
    p, k = L.shape
    Rm = np.eye(k)
    for _ in range(iters):
        Lr = L @ Rm
        u, s, vt = np.linalg.svd(L.T @ (Lr**3 - Lr @ np.diag(np.sum(Lr**2, axis=0)) / p))
        Rm = u @ vt
    return L @ Rm, Rm


# ------------------------------------------------------------------ how many abilities
header("HOW MANY ABILITIES: fit on odd weeks, scored on even weeks (all of 2016-2024), 5 seeds")
odd, even = R.filter(c("week") % 2 == 1), R.filter(c("week") % 2 == 0)
base_ll = loglik(even, np.zeros((len(ITEMS), 1)), np.zeros((QS.height, 1)))
res, res200 = {}, {}
J200 = QS.join(S.select("season", "id"), on=["season", "id"])["j"]
even200 = even.filter(c("j").is_in(J200.implode()))
base200 = loglik(even200, np.zeros((len(ITEMS), 1)), np.zeros((QS.height, 1)))
for D in (1, 2, 3):
    lls, l2 = [], []
    for seed in range(5):
        A, T = fit(odd, D, seed, QS.height)
        lls.append(loglik(even, A, T) - base_ll)
        l2.append(loglik(even200, A, T) - base200)
    res[D], res200[D] = lls, l2
    print(f"  D={D}: held-out log-likelihood over the difficulties alone {np.mean(lls):+.1f} (seeds {min(lls):+.1f} to {max(lls):+.1f})")
best_D = max(res, key=lambda k: np.mean(res[k]))
gap = np.mean(res[best_D]) - np.mean(res[1])
spread = max(np.ptp(res[1]), np.ptp(res[best_D]))
print(f"  best D = {best_D}; its gain over D=1 {gap:+.1f}, against a seed spread of {spread:.1f}")
split_rule_D = best_D >= 2 and gap > spread
print("  a reading after the run: the same fits scored on the 200+ QB seasons only (the backups' few answers overfit a joint MAP fit)")
for D in (1, 2, 3):
    print(f"    D={D}: {np.mean(res200[D]):+.1f} (seeds {min(res200[D]):+.1f} to {max(res200[D]):+.1f})")

# ------------------------------------------------------------------ the loadings
header("THE LOADINGS (all seasons, rotated by varimax for D 2 and 3)")
fits = {}
for D in (1, 2, 3):
    A, T = fit(R, D, 0, QS.height)
    if D > 1:
        A, Rm = varimax(A)
        T = T @ Rm
    fits[D] = (A, T)
    print(f"  D={D}:")
    for i, it in enumerate(ITEMS):
        print(f"    {it:12s} " + "  ".join(f"{v:+.3f}" for v in A[i]))
A2 = fits[2][0]
tops = [set(np.array(ITEMS)[np.argsort(-np.abs(A2[:, q]))[:2]]) for q in range(2)]
split_shape = (tops[0] <= CHOICE and tops[1] <= THROW) or (tops[1] <= CHOICE and tops[0] <= THROW)
print(f"  D=2's two largest loadings per dimension: {tops[0]} and {tops[1]} -> the choice and throw shape: {split_shape}")
print(f"  THE SPLIT RULE (D 2+ wins beyond seeds, and the shape): {split_rule_D and split_shape}")

# ------------------------------------------------------------------ do they repeat
header("DO THE ABILITIES REPEAT (200+ QB seasons, the abilities from the all-seasons fit)")
for D in (1, 2, best_D) if best_D not in (1, 2) else (1, 2):
    A, T = fits[D]
    ab = QS.with_columns(**{f"t{q}": pl.Series(T[:, q]) for q in range(D)})
    P = cm.pairs(S.join(ab, on=["season", "id"])).filter(~c("mover"))
    Pm = cm.pairs(S.join(ab, on=["season", "id"])).filter(c("mover"))
    ep = P.with_columns(ea=c("epa_x_a") / c("db_a"), eb=c("epa_x_b") / c("db_b"))
    epa_r = cm.r(ep["ea"], ep["eb"])
    for q in range(D):
        rr = cm.r(P[f"t{q}_a"], P[f"t{q}_b"])
        corr_epa = cm.r(ep[f"t{q}_a"], ep["ea"])
        diffs = []
        idsP = P["id"].to_numpy()
        u = np.unique(idsP)
        idx = {k: np.where(idsP == k)[0] for k in u}
        ta, tb, ea, eb = (ep[x].to_numpy() for x in (f"t{q}_a", f"t{q}_b", "ea", "eb"))
        for _ in range(1000):
            pk = np.concatenate([idx[k] for k in cm.rng.choice(u, len(u))])
            diffs.append(cm.r(ta[pk], tb[pk]) - cm.r(ea[pk], eb[pk]))
        lo, hi = np.percentile(diffs, [5, 95])
        print(f"  D={D}, ability {q}: stayers r {rr:+.3f} (EPA's {epa_r:+.3f}; difference {rr - epa_r:+.3f}, {lo:+.3f} to {hi:+.3f}); movers r {cm.r(Pm[f't{q}_a'], Pm[f't{q}_b']):+.3f}; with his season EPA r {corr_epa:+.3f}")

# ------------------------------------------------------------------ the forecast, walk-forward
header("THE FORECAST: next season's EPA per dropback from the t-1 abilities (loadings fit on seasons before t)")
m1 = np.load(data.CACHE / "m1_forecasts.npy")
m1rows = pl.read_parquet(data.CACHE / "m1_rows.parquet")
yy, ww, tt, base, obv, screened, alls = m1
tt = tt.astype(int)
ids = m1rows["id"].to_numpy()
mv = m1rows["mover"].to_numpy()
test = tt >= 2018
abil = {}
# by key, not by position: two runs of design() needn't return rows in the same order
epa_m1 = m1rows.join(cm.design(g, S, ["epa"]).select("season", "id", "epa"), on=["season", "id"], how="left", maintain_order="left")["epa"].to_numpy()
for D in (1, 2, 3):
    f2 = np.full(len(yy), np.nan)
    feat = np.full((len(yy), D), np.nan)
    for t in range(2017, 2025):
        Rt = R.filter(c("season") <= t - 1)
        A, T = fit(Rt, D, 0, QS.height)
        ab = QS.with_columns(**{f"t{q}": pl.Series(T[:, q]) for q in range(D)})
        # every pair whose feature season is before t gets abilities from this fit; the pairs
        # targeting t are forecast, the earlier ones are its training rows
        sel = m1rows.with_row_index("r").join(ab, on=["season", "id"], how="left", maintain_order="left")
        if t == 2017:
            continue
        Xall = sel.select([f"t{q}" for q in range(D)]).to_numpy()
        tr = (tt < t) & np.isfinite(Xall).all(1)
        te = tt == t
        Xi = np.column_stack([np.ones(len(yy)), Xall])
        b = cm.st.wls(Xi[tr], yy[tr], ww[tr])
        feat[te, 0] = Xi[te] @ b  # the forecast itself, kept in the first column
        # the reading after the run: his pulled EPA beside the abilities, from the same fit
        X2 = np.column_stack([np.ones(len(yy)), epa_m1, Xall])
        b2 = cm.st.wls(X2[tr], yy[tr], ww[tr])
        f2[te] = X2[te] @ b2
    fc = feat[:, 0]
    print(f"  D={D}: against the baseline {cm.fmt(cm.gain(yy[test], ww[test], base[test], fc[test], ids[test]))}; "
          f"against method 1's score {cm.fmt(cm.gain(yy[test], ww[test], screened[test], fc[test], ids[test]))}")  # fmt: skip
    m = test & mv
    print(f"        movers against the baseline {cm.fmt(cm.gain(yy[m], ww[m], base[m], fc[m], ids[m]))}")
    if D == best_D:
        np.save(data.CACHE / "m3_forecast.npy", fc)
    abil[D] = f2

header("A READING AFTER THE RUN: the abilities beside his own pulled EPA per dropback (does the style add?)")
for D in (1, 2, 3):
    f = abil[D]
    m = test & np.isfinite(f)
    print(f"  D={D}: pulled EPA plus the abilities, against the baseline {cm.fmt(cm.gain(yy[m], ww[m], base[m], f[m], ids[m]))}")
