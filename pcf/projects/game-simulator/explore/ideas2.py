"""The pasted ideas aimed at checks that still miss (MEASURES2.md): each one's effect on real
2012-2018 games beside the same number in the kept simulator. Usage: python ideas2.py SPEC

A pass with no yards stands in for an incompletion (the records don't flag completions)."""

# ruff: noqa: E501
from __future__ import annotations

import json
import sys

import numpy as np
import polars as pl
from data import PASS, RUN
from engine import simulate
from run import WINDOWS, load
from run2 import OUT, calibrate, make_pool, options, parse, season_games, tilts

c = pl.col
REPS = 50
q4 = (c("half") == 2) & (c("clock") <= 900) & (c("down") >= 1)
far, near = q4 & (c("sd") <= -9), q4 & (c("sd") >= -8) & (c("sd") < 0)
pas, snap = c("kind") == PASS, c("kind").is_in([RUN, PASS])
deep5, own = c("yl") >= 95, c("yl").is_between(70, 84)
# name: (rows of interest, rows compared with, event), a rate in each and their difference
IDEAS = {
    "I1124 passes for no gain, down 9+ vs 1-8 (Q4)": (far & pas, near & pas, c("yards") == 0),
    "I1124 passes of 20+, down 9+ vs 1-8 (Q4)": (far & pas, near & pas, c("yards") >= 20),
    "I1129 turnovers a pass, down 9+ vs 1-8 (Q4)": (far & pas, near & pas, c("tov") == 1),
    "I1131 pass share, own 1-5 vs own 16-30": (deep5 & snap, own & snap, pas),
    "I1131 passes of 20+, own 1-5 vs own 16-30": (deep5 & pas, own & pas, c("yards") >= 20),
    "I1131 turnovers a snap, own 1-5 vs own 16-30": (deep5 & snap, own & snap, c("tov") == 1),
}


def counts(ev: pl.DataFrame) -> np.ndarray:
    """(games, ideas, [hits there, rows there, hits compared, rows compared])."""
    aggs = []
    for i, (a, b, e) in enumerate(IDEAS.values()):
        aggs += [(a & e).sum().alias(f"{i}h"), a.sum().alias(f"{i}n"), (b & e).sum().alias(f"{i}H"), b.sum().alias(f"{i}N")]
    g = ev.group_by("sim", maintain_order=True).agg(aggs).drop("sim")
    return g.to_numpy().astype(float).reshape(g.height, len(IDEAS), 4)


def effect(x: np.ndarray) -> np.ndarray:
    s = x.sum(0)
    return s[:, 0] / s[:, 1] - s[:, 2] / s[:, 3]


def main() -> None:
    spec = sys.argv[1]
    cfg = parse(spec)
    rec, _, _ = load()
    seasons = WINDOWS["build"]
    real = np.concatenate([counts(rec.filter(c("season") == s).with_columns(sim=c("game_id"))) for s in seasons])
    fake = []
    for s in seasons:
        pool, cal, gap = make_pool(cfg, s), calibrate((spec, s)), season_games(s)["gap"].to_numpy()
        g = np.tile(gap, REPS)
        t = tilts(cfg, s, cal, gap, REPS, cal["lambda"])
        fake.append(counts(simulate(pool, t, seed=30_000 + s, opts=options(cfg), gap=g)))
    fake = np.concatenate(fake)
    rng = np.random.default_rng(0)
    unit = np.std([effect(real[rng.integers(0, len(real), len(real))]) for _ in range(2000)], axis=0)
    r, f = effect(real), effect(fake)
    out = {}
    for i, name in enumerate(IDEAS):
        out[name] = {"real": float(r[i]), "fake": float(f[i]), "unit": float(unit[i]), "z": float((f[i] - r[i]) / unit[i])}
        print(f"{name:48s} real {r[i]:+.4f}  fake {f[i]:+.4f}  unit {unit[i]:.4f}  miss {out[name]['z']:+.1f}")
    (OUT / "ideas.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
