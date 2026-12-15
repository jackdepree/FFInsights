# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's second look, the CEO's H232 (2026-12-14): a small neural net on VOE's values predicting a play.

Inputs per play: the situation (down, distance, field position, score, clock, win chance) and, for each
of 8 position groups, the summed VOE credited value a play of the players on the field, from the season
before (W27). Fit 2017-2020, tested 2021-2024, on EPA (squared error) and success (log loss).
Copies: VOE values shuffled among players within position-season, 19 per outcome, same net.
H232 holds if the real net's held-out error is more than 2.5% below the best copy's (the CEO's bar).
I795: the real net beats its copies (gain over the copies' mean, 90% interval above zero, beats all 19).
I796: the net beats a linear model on the same inputs (interval above zero).
Run from pcf/:  python projects/war/explore/net_look.py > projects/war/explore/net_look.txt
"""

from pcf.core.seal import seal

seal()

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.preprocessing import StandardScaler

from common import GROUPS, SIT, c, ci, load, out, war_v0

rng = np.random.default_rng(20261216)
pbp, plays, on = load()
W, _ = war_v0(plays, on)
pv = W.select("pid", "side", "grp", season=c("season") + 1, pv="rate_own")
P = plays.filter(c("season") >= 2017).select("row", "season", "game_id", "epa", "success", *SIT).sort("row")
P = P.with_columns([c(x).cast(pl.Float64).fill_null(c(x).cast(pl.Float64).mean()) for x in SIT])
o = on.filter(c("season") >= 2017).select("row", "pid", "side", "season", "grp")


def features(vals):
    z = o.join(vals.select("pid", "side", "season", "pv"), on=["pid", "side", "season"], how="left").with_columns(c("pv").fill_null(0))
    a = z.group_by("row").agg(**{g: c("pv").filter(c("grp") == g).sum() for g in GROUPS})
    return P.select("row").join(a, on="row", how="left").fill_null(0).sort("row").select(GROUPS).to_numpy()


S = P.select(SIT).to_numpy()
tr, te = P["season"].to_numpy() <= 2020, P["season"].to_numpy() >= 2021
gid = P["game_id"].to_numpy(); ug, inv = np.unique(gid[te], return_inverse=True); order = np.argsort(inv); bnd = np.searchsorted(inv[order], np.arange(len(ug) + 1))
BOOT = [np.concatenate([order[bnd[p]:bnd[p + 1]] for p in rng.integers(0, len(ug), len(ug))]) for _ in range(500)]
Y = {"EPA": P["epa"].to_numpy(), "success": P["success"].to_numpy().astype(int)}
out(f"plays: fit {tr.sum():,} (2017-2020), test {te.sum():,} (2021-2024)")


def err(kind, X, seed=0, linear=False):
    sc = StandardScaler().fit(X[tr]); Xs = sc.transform(X)
    y = Y[kind]
    if kind == "EPA":
        m = LinearRegression() if linear else MLPRegressor(hidden_layer_sizes=(32, 16), alpha=1e-3, batch_size=512, learning_rate_init=1e-3, max_iter=40, early_stopping=True, n_iter_no_change=4, random_state=seed)
        m.fit(Xs[tr], y[tr]); return (y[te] - m.predict(Xs[te])) ** 2, m, sc
    m = LogisticRegression(max_iter=500) if linear else MLPClassifier(hidden_layer_sizes=(32, 16), alpha=1e-3, batch_size=512, learning_rate_init=1e-3, max_iter=40, early_stopping=True, n_iter_no_change=4, random_state=seed)
    m.fit(Xs[tr], y[tr]); q = np.clip(m.predict_proba(Xs[te])[:, 1], 1e-6, 1 - 1e-6)
    return -(y[te] * np.log(q) + (1 - y[te]) * np.log(1 - q)), m, sc


F = features(pv)
X = np.column_stack([S, F])
for kind in ("EPA", "success"):
    out(f"\n== {kind} ({'squared error' if kind == 'EPA' else 'log loss'}, held out 2021-2024) ==")
    e_sit, _, _ = err(kind, S)
    e_net, m, sc = err(kind, X)
    e_lin, _, _ = err(kind, X, linear=True)
    cop = []
    for k in range(19):
        sh = pv.with_columns(pv=c("pv").shuffle(seed=int(rng.integers(1e9))).over("season", "grp"))
        cop.append(err(kind, np.column_stack([S, features(sh)]), seed=0)[0])
    cm = np.array([x.mean() for x in cop]); best = int(np.argmin(cm)); ecm = np.mean(cop, axis=0)
    out(f"  the situation alone: {e_sit.mean():.5f}; the net with VOE values: {e_net.mean():.5f}; the linear model with them: {e_lin.mean():.5f}")
    out(f"  copies (values shuffled): mean {cm.mean():.5f}, best {cm.min():.5f}")
    g_sit = 1 - e_net.sum() / e_sit.sum()
    out(f"  the values' gain over the situation alone: {g_sit:+.3%} (90% {ci([1 - e_net[b].sum() / e_sit[b].sum() for b in BOOT])[0]:+.3%} to {ci([1 - e_net[b].sum() / e_sit[b].sum() for b in BOOT])[1]:+.3%})")
    gb = 1 - e_net.sum() / cop[best].sum(); bb = [1 - e_net[b].sum() / cop[best][b].sum() for b in BOOT]
    out(f"  H232: the net against the best copy: {gb:+.3%} (90% {ci(bb)[0]:+.3%} to {ci(bb)[1]:+.3%}); the CEO's bar 2.5% -> {'holds' if gb > 0.025 else 'fails'}")
    gm = 1 - e_net.sum() / ecm.sum(); bm = [1 - e_net[b].sum() / ecm[b].sum() for b in BOOT]
    out(f"  I795: the net against the copies' mean: {gm:+.3%} (90% {ci(bm)[0]:+.3%} to {ci(bm)[1]:+.3%}); beats all 19: {e_net.mean() < cm.min()} -> {'holds' if ci(bm)[0] > 0 and e_net.mean() < cm.min() else 'fails'}")
    gl = 1 - e_net.sum() / e_lin.sum(); bl = [1 - e_net[b].sum() / e_lin[b].sum() for b in BOOT]
    out(f"  I796: the net against the linear model, same inputs: {gl:+.3%} (90% {ci(bl)[0]:+.3%} to {ci(bl)[1]:+.3%}) -> {'holds' if ci(bl)[0] > 0 else 'fails'}")
    Xs = sc.transform(X)
    base = e_net.mean(); imp = []
    for j, g in enumerate(GROUPS):
        Xp = Xs[te].copy(); Xp[:, len(SIT) + j] = rng.permutation(Xp[:, len(SIT) + j])
        if kind == "EPA":
            e = ((Y[kind][te] - m.predict(Xp)) ** 2).mean()
        else:
            q = np.clip(m.predict_proba(Xp)[:, 1], 1e-6, 1 - 1e-6); y = Y[kind][te]; e = (-(y * np.log(q) + (1 - y) * np.log(1 - q))).mean()
        imp.append((g, e / base - 1))
    out("  importance (error added when a group's values are shuffled): " + "; ".join(f"{g} {v:+.3%}" for g, v in sorted(imp, key=lambda t: -t[1])))
out("\nDone.")
