# ruff: noqa: E501, E402
"""Check on nextlook.py (2026-12-15): are I850's and I851's net gains the net being under-trained (early stopping fooled by duplicated rows),
and is I850's ridge gain just the target moving closer to the yards? Run after nextlook.py's definitions (imports them)."""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
src = Path(__file__).with_name("nextlook.py").read_text(encoding="utf-8").split("# ------------------------------------------------------------ I849")[0]
mod = types.ModuleType("nl"); mod.__file__ = str(Path(__file__).with_name("nextlook.py")); exec(compile(src, "nextlook.py", "exec"), mod.__dict__)
from sklearn.neural_network import MLPRegressor
import numpy as np
L, ko, kd, truth, out, vec, score, ridge_est = mod.L, mod.ko, mod.kd, mod.truth, mod.out, mod.vec, mod.score, mod.ridge_est
dk = L["dk"]
for lab, y in (("yards x EPA a yard (the planted channel, read straight)", L["fy"] * dk), ("the teacher's read", L["proc"])):
    e, a = ridge_est(L, y); out(f"  ridge on {lab}: {score(truth, vec(L, e, ko, kd))[0]:.0%} (r {score(truth, vec(L, e, ko, kd))[1]:+.2f}), alpha {a}")
import scipy.sparse as sp
rng = np.random.default_rng(5); sit2 = L["sit"][rng.permutation(L["n"])]
Xa = sp.vstack([L["Xs"], L["Xs"]]).tocsr(); ya = np.r_[L["proc"], mod.g.predict(np.c_[L["fy"], sit2])]
Xdup = Xa; ydup = np.r_[L["proc"], L["proc"]]
for lab, X, y, a in (("single, alpha 100", L["Xs"], L["proc"], 100), ("single, alpha 50 (the shrinkage copies imply)", L["Xs"], L["proc"], 50),
                     ("with I850's copies, alpha 100", Xa, ya, 100), ("plain duplicates (no change), alpha 100", Xdup, ydup, 100)):
    e = vec(L, ridge_est(L, y, alpha=a, X=X)[0], ko, kd); out(f"  ridge on the teacher's read, {lab}: {score(truth, e)[0]:.0%}, rank r {score(truth, e)[1]:+.3f}")
Orig = MLPRegressor
for it in (30, 100):
    mod.MLPRegressor = lambda _it=it, **k: Orig(**{**k, "max_iter": _it, "early_stopping": False})
    es = vec(L, mod.net_est(L, L["proc"][:, None], 0, 0, ko=ko, kd=kd), ko, kd)
    em = vec(L, mod.net_est(L, np.c_[L["proc"], L["fy"], L["succ"], L["to"]], 0, 0, ko=ko, kd=kd), ko, kd)
    out(f"  no early stopping, {it} epochs: single-task net {score(truth, es)[0]:.0%} (r {score(truth, es)[1]:+.2f}); multi-task {score(truth, em)[0]:.0%} (r {score(truth, em)[1]:+.2f})")
# I851's bagged nets again, as in nextlook.py, now with their rank r (information, not shrinkage)
mod.MLPRegressor = Orig
rng = np.random.default_rng(7)
for b in range(50):
    rng.multinomial(L["n"], np.full(L["n"], 1 / L["n"]))  # replay nextlook.py's draws so the bags match
bn = []
for b in range(10):
    i = rng.integers(0, L["n"], L["n"])
    bn.append(vec(L, mod.net_est(L, L["proc"][i][:, None], 0, 100 + b, X=L["Xs"][i], ko=ko, kd=kd), ko, kd))
    out(f"  bag net {b}: {score(truth, bn[-1])[0]:.0%} (r {score(truth, bn[-1])[1]:+.3f})")
out(f"  10 bagged nets averaged: {score(truth, np.mean(bn, 0))[0]:.0%}, rank r {score(truth, np.mean(bn, 0))[1]:+.3f} (single ridge on the teacher's read r +0.782)")
