"""I1088: across positions, the less a player's value repeats, the less a dollar of veteran pay buys next season.
Slopes as in H290 part 2; repeat from H290 part 1 (raw repeat among players with half the snaps). QB left out, then shown.
Planted check first; the null shuffles position labels over players (19 copies) and, apart, permutes the 13 pairs."""
import numpy as np, pandas as pd, common as C, s20_lib as L
from scipy.stats import spearmanr
B = 500
T = L.season_table()
P = L.vet_panel()
RES = [("value a snap vs pay's slope on next value", "rate", "val", 2018), ("snap share vs pay's slope on snaps kept", "pct", "share", 2013)]


def prep(col):
    q = T[T.qual].dropna(subset=[col])[["gsis_id", "season", "pos", col]].rename(columns={col: "x"})
    n = q.copy(); n["season"] -= 1
    return q.merge(n[["gsis_id", "season", "x"]], on=["gsis_id", "season"], suffixes=("", "1"))


def repeats(p, w, pos):
    out = []
    for k in pos:
        i = p.pos.values == k
        u, inv = np.unique(p.season.values[i], return_inverse=True); ww = w[i]
        W = np.bincount(inv, ww); W = np.where(W > 0, W, 1)
        a, b = p.x.values[i], p.x1.values[i]
        a = a - (np.bincount(inv, ww * a) / W)[inv]; b = b - (np.bincount(inv, ww * b) / W)[inv]
        out.append((ww * a * b).sum() / np.sqrt((ww * a * a).sum() * (ww * b * b).sum()))
    return np.array(out)


def slopes(q, y, w, pos):
    out = []
    for k in pos:
        i = q.pos.values == k
        u, inv = np.unique(q.season.values[i], return_inverse=True); ww = w[i]
        W = np.bincount(inv, ww); W = np.where(W > 0, W, 1)
        a, b = q.cap_pct.values[i], q[y].values[i]
        a = a - (np.bincount(inv, ww * a) / W)[inv]; b = b - (np.bincount(inv, ww * b) / W)[inv]
        out.append((ww * a * b).sum() / (ww * a * a).sum())
    return np.array(out)


def relabel(p, q, seed):
    r = np.random.default_rng(seed)
    pl = pd.concat([p[["gsis_id", "pos"]], q[["gsis_id", "pos"]]]).drop_duplicates("gsis_id")
    m = dict(zip(pl.gsis_id, r.permutation(pl.pos.values)))
    return p.assign(pos=p.gsis_id.map(m)), q.assign(pos=q.gsis_id.map(m))


def rc(r, s):
    return spearmanr(r, s).statistic


for lab, pc, y, first in RES:
    p = prep(pc).reset_index(drop=True); q = P[P.season >= first].reset_index(drop=True)
    pos = L.NONQB
    r = repeats(p, np.ones(len(p)), pos); s = slopes(q, y, np.ones(len(q)), pos)
    print(f"\n=== {lab} (13 positions, no QB) ===")
    # planted: give each position a slope that rises with its repeat
    z = (r - r.mean()) / r.std()
    print("  planted checks: add (strength x the average slope x the position's repeat in sd) to each position's outcome per cap point:")
    cm = (q.cap_pct - q.groupby(["pos", "season"]).cap_pct.transform("mean")).values
    for strength in [0.0, 0.1, 0.25, 0.5]:
        add = strength * s.mean() * z
        qp = q.assign(**{y: q[y] + np.array([add[pos.index(k)] if k in pos else 0 for k in q.pos]) * cm})
        print(f"    strength {strength}: rank r {rc(r, slopes(qp, y, np.ones(len(qp)), pos)):+.2f}")
    null = []
    for sd in range(19):
        ps_, qs = relabel(p, q, sd)
        null.append(rc(repeats(ps_, np.ones(len(ps_)), pos), slopes(qs, y, np.ones(len(qs)), pos)))
    print(f"    nothing planted (position labels shuffled over players, 19): mean {np.mean(null):+.2f}, range {min(null):+.2f} to {max(null):+.2f}")
    # the real one, with players resampled (one draw of players drives both sides)
    ids = np.unique(np.concatenate([p.gsis_id.values, q.gsis_id.values])); ip = np.searchsorted(ids, p.gsis_id.values); iq = np.searchsorted(ids, q.gsis_id.values)
    g = np.random.default_rng(0); d = []
    for _ in range(B):
        w = np.bincount(g.integers(0, len(ids), len(ids)), minlength=len(ids)).astype(float)
        d.append(rc(repeats(p, w[ip], pos), slopes(q, y, w[iq], pos)))
    real = rc(r, s)
    perm = np.array([rc(g.permutation(r), s) for _ in range(20000)])
    print(f"  real rank r {real:+.2f} (90% {np.quantile(d, .05):+.2f} to {np.quantile(d, .95):+.2f}; 80% {np.quantile(d, .1):+.2f} to {np.quantile(d, .9):+.2f}); beats {sum(real > x for x in null)} of 19 shuffled; "
          f"share of 20000 pairings of the 13 with a higher r: {np.mean(perm >= real):.2f}; r needed to clear 95% of pairings: {np.quantile(perm, .95):+.2f}")
    print("  " + "; ".join(f"{k} repeat {a:+.2f} slope {b:+.3f}" for k, a, b in sorted(zip(pos, r, s), key=lambda z_: z_[1])))
    loo = [(k, rc(np.delete(r, i), np.delete(s, i))) for i, k in enumerate(pos)]
    print("  leaving one position out: " + ", ".join(f"{k} {v:+.2f}" for k, v in loo))
    r14 = repeats(p, np.ones(len(p)), L.POS); s14 = slopes(q, y, np.ones(len(q)), L.POS)
    print(f"  with quarterbacks: rank r {rc(r14, s14):+.2f} (QB repeat {r14[0]:+.2f}, slope {s14[0]:+.3f})")
    # pay ranked within position, so positions with more expensive deals aren't marked down for their scale
    qr = q.assign(cap_pct=q.groupby(["pos", "season"]).cap_pct.rank(pct=True))
    print(f"  pay ranked within position instead of cap points: rank r {rc(r, slopes(qr, y, np.ones(len(qr)), pos)):+.2f}")
