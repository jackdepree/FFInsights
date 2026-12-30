"""Why the receiver jogs on a slant and a quick out (RULES_V2.md 2.1). Nothing is changed. ``python trace_v21.py``."""

from __future__ import annotations

import json

import numpy as np
import polars as pl
import sim
from real_v2 import OUT, frame
from search_v21 import DIR, SW

DT, STEPS, F = 0.025, 320, np.float32


def path_of(shape: str, pace: float = 1.0) -> np.ndarray:
    return sim.ideal(shape, np.zeros(1, F), DT, STEPS, pace)[0][:, 0]


def arrival(path: np.ndarray, T: float) -> tuple[float, np.ndarray]:
    """When a ball thrown at T reaches a receiver on this path, and where they are."""
    t = T + 1.0
    for _ in range(6):
        spot = path[min(round(t / DT), STEPS)]
        t = T + float(np.hypot(*(spot - np.array(sim.FIXED["qb"])))) / sim.FIXED["ball"]
    return t, spot


def jog_and_breakups(inp: dict) -> None:
    """Does the jog level out slant and quick-out breakups? Their pace changed here only, nothing saved."""
    knobs = json.loads((DIR / "thrown_closest.json").read_text())
    solved, dr = sim.route_pace, sim.draws(20000, 77)
    print("\njog check, 2.1 closest knobs, thrown plays: breakups, %")
    for pace in (None, 0.5, 0.75, 1.0):
        sim.route_pace = solved if pace is None else (lambda shape, inputs, p=pace: p)
        got = {}
        for r in ("slant", "out"):
            o = sim.run(r, True, dr, inp, inp["cushion"], knobs, sw=SW)
            keep = sim.thrown(o["gap_release"])
            got[r] = 100 * o["broken_up"][keep].mean()
        name = "as solved (jog)" if pace is None else f"pace {pace:.2f} of top speed"
        print(f"  {name:22} slant {got['slant']:5.1f}  quick out {got['out']:5.1f}  gap {got['slant'] - got['out']:+.1f}")
    sim.route_pace = solved


def main() -> None:
    inp = json.loads((OUT / "tune.json").read_text())
    df = frame()
    for r in ("slant", "out"):
        T, air = (float(np.median(inp[k][r])) for k in ("times", "air"))
        full = path_of(r)
        t, spot = arrival(full, T)
        print(f"\n{r}: real median throw {T:.2f} s, catch depth {air:.0f} yd")
        print(
            f"  full speed: ball arrives at {t:.2f} s with them {spot[1]:.1f} yd deep,"
            f" {-spot[0]:+.1f} yd toward the sideline (sideline is {-sim.FIXED['sideline']} out)"
        )
        deep = np.argmax(full[:, 1] >= air) if (full[:, 1] >= air).any() else None
        if deep is not None and r == "slant":
            need = (
                deep * DT - np.hypot(*(full[deep] - np.array(sim.FIXED["qb"]))) / sim.FIXED["ball"]
            )
            print(f"  to catch at {air:.0f} yd at full speed the ball must leave at {need:.2f} s")
        # other drawings, at full speed
        keep = sim.SHAPES[r]
        for depth in (1.0, 2.0, 3.5 if r == "slant" else 3.0, 5.0):
            sim.SHAPES[r] = ((0.0, depth), keep[1], keep[2])
            _, s = arrival(path_of(r), T)
            print(f"  break at {depth:.1f} yd: caught {s[1]:5.1f} yd deep, {-s[0]:5.1f} yd outside")
        sim.SHAPES[r] = keep
        pace = sim.route_pace(r, inp)
        t, s = arrival(path_of(r, pace), T)
        run = np.hypot(*np.diff(path_of(r, pace)[: round(t / DT)], axis=0).T).sum()
        print(f"  lab pace {pace:.2f}: {s[1]:.1f} yd deep at {t:.2f} s, {run:.0f} yd run")
        d = df.filter(
            (pl.col("route") == r) & pl.col("time").is_not_null() & pl.col("air").is_not_null()
        )
        cuts = [d["time"].quantile(q) for q in (1 / 3, 2 / 3)]
        groups = (
            ("quickest third", pl.col("time") <= cuts[0]),
            ("middle third", (pl.col("time") > cuts[0]) & (pl.col("time") <= cuts[1])),
            ("slowest third", pl.col("time") > cuts[1]),
        )
        for name, cond in groups:
            g = d.filter(cond)
            print(
                f"  real, {name:14}: throw {g['time'].median():.1f} s, depth {g['air'].median():.0f} yd,"
                f" caught {100 * g['complete'].mean():.0f}%, n {len(g)}"
            )
    jog_and_breakups(inp)


if __name__ == "__main__":
    main()
