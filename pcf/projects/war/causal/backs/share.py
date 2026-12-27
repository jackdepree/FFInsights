"""The share of the lasting differences between backs' runs that follows the back (TESTS_RULES.md):
back = covariance of one back's seasons on different teams; team = of two backs on the same
team-season. Share = back / (back + team). Made-up draws first; the real number only if the
estimator recovers a planted share within 0.25 in 80% of them."""

from __future__ import annotations

import sys

import common as C
import numpy as np
import polars as pl

c = pl.col


def shape(st: pl.DataFrame):
    """Index pairs and weights: (mover pairs, teammate pairs), each (i, j, w, team index)."""
    pid = st["pid"].to_numpy()
    team = st["team"].to_numpy()
    season = st["season"].to_numpy()
    n = st["n"].to_numpy().astype(float)
    teams = sorted(set(team))
    ti = np.array([teams.index(t) for t in team])
    by_back, by_ts = {}, {}
    for i in range(len(pid)):
        by_back.setdefault(pid[i], []).append(i)
        by_ts.setdefault((season[i], team[i]), []).append(i)
    cross = [(i, j) for v in by_back.values() for i in v for j in v if season[i] < season[j] and team[i] != team[j]]
    mates = [(i, j) for v in by_ts.values() for i in v for j in v if i < j]
    out = []
    for pairs in (cross, mates):
        i, j = np.array(pairs).T
        # weight: how much two noisy season means are worth, capped by talent spread (about 150 runs)
        w = (n[i] / (n[i] + 150)) * (n[j] / (n[j] + 150))
        out.append((i, j, w, ti[i], ti[j]))
    return out, len(teams)


def estimate(d, sh, counts):
    """(back, team, share) at the point and across the resampled teams."""
    (cross, mates), nteams = sh
    res = []
    for i, j, w, a, b in (cross, mates):
        num = np.bincount(a, weights=w * d[i] * d[j], minlength=nteams) / 2 + np.bincount(b, weights=w * d[i] * d[j], minlength=nteams) / 2
        den = np.bincount(a, weights=w, minlength=nteams) / 2 + np.bincount(b, weights=w, minlength=nteams) / 2
        res.append((num.sum() / den.sum(), (counts @ num) / (counts @ den)))
    (bp, bb), (tp, tb) = res
    share = lambda b, t: np.clip(b, 0, None) / np.where(np.clip(b, 0, None) + np.clip(t, 0, None) > 0, np.clip(b, 0, None) + np.clip(t, 0, None), np.nan)
    return (bp, tp, float(share(bp, tp))), (bb, tb, share(bb, tb))


def demeaned(st: pl.DataFrame, value: np.ndarray) -> np.ndarray:
    n = st["n"].to_numpy().astype(float)
    season = st["season"].to_numpy()
    d = value.copy()
    for s in np.unique(season):
        m = season == s
        d[m] -= np.average(value[m], weights=n[m])
    return d


def main() -> None:
    x = C.runs()
    st = C.stints(x)
    sd_play = float(x["res"].std())
    n = st["n"].to_numpy().astype(float)
    sh = shape(st)
    print(f"mover pairs {len(sh[0][0][0])}, teammate pairs {len(sh[0][1][0])}")
    pid_i = np.unique(st["pid"].to_numpy(), return_inverse=True)[1]
    teams = sorted(set(st["team"]))
    ti = np.array([teams.index(t) for t in st["team"]])
    si = st["season"].to_numpy() - C.SEASONS[0]
    rng = np.random.default_rng(0)
    counts = np.stack([np.bincount(r, minlength=sh[1]) for r in rng.integers(0, sh[1], (4000, sh[1]))])
    total = float(sys.argv[1]) if len(sys.argv) > 1 else 0.06  # back and team spread together, EPA a run
    ok = True
    for true in (0.25, 0.5, 0.75):
        got = []
        for k in range(400):
            r = np.random.default_rng(100 + k)
            back = r.normal(0, total * np.sqrt(true), pid_i.max() + 1)
            u = r.normal(0, total * np.sqrt(1 - true), (len(C.SEASONS), len(teams)))
            v = back[pid_i] + u[si, ti] + r.normal(0, sd_play, len(n)) / np.sqrt(n)
            got.append(estimate(demeaned(st, v), sh, counts[:1])[0][2])
        got = np.array(got)
        within = np.mean(np.abs(got - true) <= 0.25)
        ok &= within >= 0.8
        print(f"planted share {true:.2f}: within 0.25 in {within:.0%}; middle {np.nanmedian(got):.2f}, "
              f"80% of draws {np.nanquantile(got, 0.1):.2f} to {np.nanquantile(got, 0.9):.2f}")
    if not ok:
        print("\nThe data can't say: the real number stays closed.")
        return
    d = demeaned(st, st["res"].to_numpy() / n)
    (b, t, s), (bb, tb, sb) = estimate(d, sh, counts)
    print(f"\nback variance {b:.5f}, team {t:.5f}; share {s:.2f} ({np.nanquantile(sb, 0.05):.2f} to {np.nanquantile(sb, 0.95):.2f})")


if __name__ == "__main__":
    main()
