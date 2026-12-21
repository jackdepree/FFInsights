# ruff: noqa: E501
"""N24 g1, I760: weight recent classes for the chance a drafted rookie gets any snap (draft-slot). Bets: N24_g1_bets.md.
Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data python projects/retro/batches/n24_g1_i760.py"""
from __future__ import annotations

import copy

import numpy as np
import polars as pl

import n24_g1_common as K  # noqa: F401  (seal)
from pcf.experts.draft_slot import data as D
from pcf.experts.draft_slot import model as M
from pcf.experts.draft_slot import run as RUN
from pcf.experts.draft_slot import walk as W
from pcf.validation import calibration

c = pl.col
out = K.Out("n24_g1_i760")
TEST, EARLIER = RUN.TEST, RUN.EARLIER
HL = 4.0
NEIGH = W.NEIGHBOURS


def wquant(y, w, q):
    o = np.argsort(y, kind="stable")
    y, w = y[o], w[o]
    cw = np.cumsum(w) / w.sum()
    return float(y[min(np.searchsorted(cw, q - 1e-12), len(y) - 1)])


def ranges_w(pred, past, cls, weight_of, whole=False):
    """W.ranges with each neighbour weighted by its class; `whole` weights the q's as well."""
    pp, py, pk, pc = (past[x].to_numpy() for x in ("pred", "rel", "k", "cls"))
    wc = np.array([weight_of(int(x), cls) for x in pc])
    cols = {k: [] for k in ("p_nonzero", "q10", "q50", "q90", "if_nonzero_mean", "if_nonzero_q10", "if_nonzero_q50", "if_nonzero_q90")}
    for p, k in zip(pred["pred"].to_numpy(), pred["k"].to_numpy(), strict=True):
        pool = np.flatnonzero(pk == k)
        if len(pool) < NEIGH:
            pool = np.arange(len(pp))
        near = pool[np.argsort(np.abs(pp[pool] - p), kind="stable")[:NEIGH]]
        y, w = py[near], wc[near]
        some = y > 0
        share = float(max((w * (y > 0)).sum() / w.sum(), 1 / NEIGH))
        cols["p_nonzero"].append(share)
        for q, name in ((0.1, "q10"), (0.5, "q50"), (0.9, "q90")):
            if whole:
                cols[name].append(wquant(y, w, q))
                cols[f"if_nonzero_{name}"].append(wquant(y[some], w[some], q) if some.any() else 0.0)
            else:
                cols[name].append(float(np.quantile(y, q)))
                cols[f"if_nonzero_{name}"].append(float(np.quantile(y[some], q)) if some.any() else 0.0)
        cols["if_nonzero_mean"].append(float(p / share))
    return pred.with_columns(pl.Series(k, v, dtype=pl.Float64) for k, v in cols.items())


def build(steps, weight_of=None, whole=False, rung=M.structured_rung):
    parts = []
    for s in steps:
        test = s.test.with_columns(pred=pl.Series(rung(s.train, s.test), dtype=pl.Float64))
        past = W.inner_oos(s.train, rung)
        if weight_of is None:
            parts.append(W.ranges(test, past))
        else:
            parts.append(ranges_w(test, past, s.cls, weight_of, whole))
    return pl.concat(parts)


def score(hist, classes):
    d = RUN.scored(hist, classes).with_columns(y="rel", mean="pred")
    rep = calibration.spike_report(d, groups=["group", "cls"])
    ch, sh = rep["chance"], rep["share"]
    return ch["error"], ch["slope"], 100 * sh["inside"], float(d["p_nonzero"].mean()), float((d["rel"] > 0).mean())


def line(label, hist):
    t = score(hist, TEST); e = score(hist, EARLIER)
    out(f"  {label}: test 2021-24 chance error {t[0]:.2f} pts (slope {t[1]:.2f}; forecast {t[3]:.3f} vs actual {t[4]:.3f}), range covers {t[2]:.1f}%; "
        f"earlier 2017-20 error {e[0]:.2f} pts, covers {e[2]:.1f}%")
    return t, e


frames = D.Frames()
steps = [W.Step(frames, s, vacancy=False) for s in RUN.CLASSES]
out("== N24 g1, I760: recency-weighted chance of any usage (draft-slot's shipped rung 2-structured, classes 2014-2024)")
hl = lambda h: (lambda past, cls: 0.5 ** ((cls - past) / h))  # noqa: E731
base = build(steps)
t0, e0 = line("unweighted (the build's own)", base)
res = {}
for h in (2.0, 4.0, 8.0):
    res[h] = line(f"half-life {h:g} classes, chance only", build(steps, hl(h)))
main = res[4.0]
whole = build(steps, hl(4.0), whole=True)
tw, ew = line("half-life 4, ranges weighted too", whole)
out("\n-- 19 copies: the same weights dealt to randomly chosen past classes")
cop = []
for k in range(K.COPIES):
    rng = np.random.default_rng(K.SEED + k)
    maps = {}

    def wf(past, cls, rng=rng, maps=maps):
        if cls not in maps:
            ys = list(range(2000, 2026))
            maps[cls] = dict(zip(ys, rng.permutation(ys), strict=True))
        return 0.5 ** (abs(cls - maps[cls][past]) / 4.0)

    cop.append(score(build(steps, wf), TEST)[0])
out(f"  chance error under copies: best (lowest) {min(cop):.2f}, mean {np.mean(cop):.2f}, worst {max(cop):.2f}; real {main[0][0]:.2f}")

out("\n== W37 planted check: a drift is planted (in classes 2021-24, 43% of the rookies with no usage get a small usage)")
def planted(steps, seed, frac):
    rng = np.random.default_rng(seed)
    ns = []
    for s in steps:
        n = copy.copy(s)
        for nm in ("train", "test"):
            f = getattr(s, nm)
            flag = (f["cls"].to_numpy() >= 2021) & (f["rel"].fill_null(1.0).to_numpy() == 0) & (rng.random(f.height) < frac)
            setattr(n, nm, f.with_columns(rel=pl.when(pl.Series(flag)).then(0.05).otherwise(c("rel"))))
        ns.append(n)
    return ns
for frac, tag in ((0.43, "planted"), (0.0, "nothing planted")):
    ps = planted(steps, K.SEED + 7, frac)
    a = score(build(ps), TEST)[0]; b = score(build(ps, hl(4.0)), TEST)[0]
    out(f"  {tag}: unweighted error {a:.2f} -> weighted {b:.2f} (change {a - b:+.2f} points)")

out("\n== Verdict against the pass rule (error <= 3.0 points on 2021-24, ranges still cover 75-85%)")
ok = main[0][0] <= 3.0 and 75 <= main[0][2] <= 85
out(f"  main: error {main[0][0]:.2f} (build's {t0[0]:.2f}), ranges cover {main[0][2]:.1f}% -> {'PASS' if ok else 'does not pass'}")
out(f"  the copies' best is {min(cop):.2f}: real beats the best copy: {main[0][0] < min(cop)}")
out.save()
