# ruff: noqa: E501
"""game-replay, the CEO's spot-check of B8 (2026-12-02). After the result.

Is the recentred replay's 9th-of-20 rank against its shuffled copies real, or an artefact of how the copies are made?
- set A: the build's 19 copies (each team's pools given to another team playing the same week; seeds copy 0-18);
- set B: the same week scheme, new seeds (copy 100-118);
- set C: a season scheme: every team-game's pools given to a random team-game of the same season, any week (copy 200-218).
Each copy is calibrated walk-forward like the real one, test seasons 2016-2024. The rank's spread: the three sets, and season-weeks
resampled (2,000 draws) within each set.

Run from pcf/ (PYTHONPATH=src):  python projects/game-replay/build/spot_b8.py sim week|season   then   ... report
Only each copy's per-game summaries are kept (data dir, draws/spot_*.npz), not its draws.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.game_replay import data as D
from pcf.experts.game_replay import ladder as L
from pcf.experts.game_replay import report as RP

OUT = Path(__file__).parent
SETS = {"A": ("copy", range(19)), "B": ("spot_week", range(100, 119)), "C": ("spot_season", range(200, 219))}


def season_keys(keys: pl.DataFrame, gm: pl.DataFrame, rng: np.random.Generator) -> pl.DataFrame:
    """Set C: every team-game's pools (offense, defense, drives at its own game) given to a random team-game of the season."""
    wk = dict(zip(gm["game_id"].to_list(), gm["week"].to_list(), strict=True))
    own = {(wk[g], t): (i, q) for g, t, i, q in keys.select("game_id", "o", "oi", "oq").iter_rows()}
    ks = sorted(own)
    to = {k: own[ks[j]] for k, j in zip(ks, rng.permutation(len(ks)), strict=True)}
    o = [to[(wk[g], t)] for g, t in keys.select("game_id", "o").iter_rows()]
    d = [to[(wk[g], t)] for g, t in keys.select("game_id", "d").iter_rows()]
    return keys.with_columns(oi=pl.Series([x[0] for x in o]), oq=pl.Series([x[1] for x in o]),
                             di=pl.Series([x[0] for x in d]), dq=pl.Series([x[1] for x in d]))  # fmt: skip


def sim(scheme: str, base: str) -> None:
    name, ids = SETS["B" if scheme == "week" else "C"]
    if scheme == "season":
        L.permuted_keys = season_keys
    for i in ids:
        p = D.cache_dir() / "draws" / f"{name}{i}.npz"
        if p.exists():
            continue
        t = time.time()
        k, d = L.simulate(base, copy=i)
        sm = L.summaries(d)
        np.savez(p, game_id=np.array(k["game_id"].to_list()), **{f"{q}_mu": sm[q][0] for q in sm}, **{f"{q}_dev": sm[q][1] for q in sm})
        print(f"{name}{i} of {base}: {time.time() - t:.0f} s", flush=True)


def copy_summaries(name: str, i: int, gid: list[str]):
    p = D.cache_dir() / "draws"
    if name == "copy":
        k, d = L.load_draws(f"copy{i}")
        ix = dict(zip(k["game_id"].to_list(), range(k.height), strict=True))
        return L.summaries(d[np.array([ix[g] for g in gid])])
    z = np.load(p / f"{name}{i}.npz")
    ix = dict(zip(z["game_id"].tolist(), range(len(z["game_id"])), strict=True))
    o = np.array([ix[g] for g in gid])
    return {q: (z[f"{q}_mu"][o], z[f"{q}_dev"][o]) for q in ("margin", "total")}


def report() -> None:
    f, cn = RP.cones()
    best = RP.best_replay(f, cn)
    season = f["season"].to_numpy()
    T = np.isin(season, L.TEST)
    gid = f["game_id"].to_list()
    blk = (f["season"] * 100 + f["week"]).to_numpy()[T]
    u, inv = np.unique(blk, return_inverse=True)
    w = np.random.default_rng(L.SEED).multinomial(len(u), np.full(len(u), 1 / len(u)), size=2000)
    lines = [f"B8 spot-check (the CEO's pick, 2026-12-02; after the result): the best replay ({best}) against three sets of 19 shuffled copies, each calibrated walk-forward; test seasons 2016-2024; range score (points). Rank 1 = beats every copy. The rank's 90% spread resamples season-weeks (2,000 draws)."]
    lines.append("   A: the build's copies (pools swapped within a week); B: the same scheme, new seeds; C: pools swapped within a season, any week")
    for q in ("margin", "total"):
        y = f[q].to_numpy()
        real = {"own": L.pinball(y[T], cn[(best, q)]["q"][T]), "recentred": L.pinball(y[T], cn[(f"{best}@centre", q)]["q"][T])}
        pooled = {"own": [], "recentred": []}
        for sname, (name, ids) in SETS.items():
            cp = {"own": [], "recentred": []}
            for i in ids:
                mu, dev = copy_summaries(name, i, gid)[q]
                cp["own"].append(L.pinball(y[T], L.calibrate(season, y, mu, dev)[0][T]))
                cp["recentred"].append(L.pinball(y[T], L.calibrate(season, y, f[f"c0_{q}"].to_numpy(), dev)[0][T]))
            for kind in ("own", "recentred"):
                pooled[kind] += cp[kind]
                lines.append("   " + _rank(q, kind, sname, real[kind], np.array(cp[kind]), inv, w))
        for kind in ("own", "recentred"):
            lines.append("   " + _rank(q, kind, "A+B+C", real[kind], np.array(pooled[kind]), inv, w))
    (OUT / "spot_b8.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def _rank(q, kind, sname, real, cps, inv, w) -> str:
    """real: per-row range score (n,); cps: (copies, n). Rank among the copies, and its spread with season-weeks resampled."""
    rs = np.bincount(inv, real)
    cs = np.stack([np.bincount(inv, x) for x in cps])
    rank = int((cs.sum(1) <= rs.sum()).sum()) + 1
    br = (cs @ w.T <= (w @ rs)[None, :]).sum(0) + 1
    lo, mid, hi = np.quantile(br, [0.05, 0.5, 0.95])
    m = cps.mean(1)
    return (f"{q} ({kind} centre), set {sname}: real {real.mean():.3f}; copies {m.min():.3f} to {m.max():.3f} (mean {m.mean():.3f}); rank {rank} of {len(cps) + 1}; "
            f"resampled rank median {mid:.0f} (90% {lo:.0f} to {hi:.0f}); share of draws ranked 1: {np.mean(br == 1):.0%}")


if __name__ == "__main__":
    if sys.argv[1] == "sim":
        f_, cn_ = RP.cones()
        sim(sys.argv[2], RP.best_replay(f_, cn_))
    else:
        report()
