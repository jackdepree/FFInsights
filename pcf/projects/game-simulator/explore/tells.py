"""Tells seen by reading GAMES2.md, counted on real games and the kept simulator, 2019-2024.
These are looks after the fact, not checks. Usage: python tells.py"""

# ruff: noqa: E501
from __future__ import annotations

import json

import numpy as np
import polars as pl
from data import PEN, PUNT, SPIKE
from engine import simulate
from games2 import SPEC
from run import WINDOWS, load
from run2 import OUT, calibrate, make_pool, options, parse, season_games, tilts

c = pl.col
fourth = c("down") == 4
went = ~c("kind").is_in([PUNT, 2, PEN])  # 2 is a field goal
half_end = c("half") <= 2
# name: (rows looked at, event)
TELLS = {
    "punt from the opponent's 30 or closer (of 4th downs there)": (fourth & (c("yl") <= 30), c("kind") == PUNT),
    "go on 4th and 8+ from own side, Q1-Q3": (fourth & (c("togo") >= 8) & (c("yl") > 50) & ~((c("half") == 2) & (c("clock") <= 900)), went),
    "spikes that use up the half with over 10 s left": (half_end & (c("kind") == SPIKE) & (c("clock") > 10), c("dt") == c("clock")),
    "no-yard penalties that run 20+ s": ((c("kind") == PEN) & (c("yards") == 0), c("dt") >= 20),
}


def count(ev: pl.DataFrame) -> np.ndarray:
    return np.array([[ev.filter(a & e).height, ev.filter(a).height] for a, e in TELLS.values()], float)


def main() -> None:
    rec, _, _ = load()
    cfg = parse(SPEC)
    real = fake = 0
    for s in WINDOWS["final"]:
        real = real + count(rec.filter(c("season") == s))
        cal, gap = calibrate((SPEC, s)), season_games(s)["gap"].to_numpy()
        g = np.tile(gap, 25)
        fake = fake + count(simulate(make_pool(cfg, s), tilts(cfg, s, cal, gap, 25, cal["lambda"]), seed=40_000 + s, opts=options(cfg), gap=g))
    out = {}
    for i, name in enumerate(TELLS):
        out[name] = {"real": real[i, 0] / real[i, 1], "real_n": int(real[i, 1]), "fake": fake[i, 0] / fake[i, 1]}
        print(f"{name:62s} real {out[name]['real']:.3f} ({int(real[i, 0])} of {int(real[i, 1])})  fake {out[name]['fake']:.3f}")
    (OUT / "tells.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
