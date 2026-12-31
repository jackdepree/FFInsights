"""What is missing: run after ``search.py`` finds nothing. ``python diagnose.py``. Uses tuned numbers only."""

from __future__ import annotations

import numpy as np
import sim
from real import OUT, TUNED
from search import KEEP_BAR, NAMES, misses, target


def saved() -> tuple[np.ndarray, np.ndarray]:
    """The 6,500 screened and refined settings and their eight numbers."""
    return tuple(
        np.concatenate([np.load(OUT / f"{a}{b}.npy") for a in ("screen", "refine")])
        for b in ("_sets", "")
    )


def which_number() -> None:
    sets, rows = saved()
    miss = misses(rows)
    print("settings within two bars on every number but the one left out:")
    for i, name in enumerate(NAMES):
        print(f"  without {name:15} {int((np.delete(miss, i, 1).max(1) <= KEEP_BAR).sum())}")
    print("  the four catch rates alone", int((miss[:, ::2].max(1) <= KEEP_BAR).sum()))
    print("  the four interception rates alone", int((miss[:, 1::2].max(1) <= KEEP_BAR).sum()))


def planted(n: int = 200) -> None:
    """Can the search find a fit that is there? Make a random setting's numbers the target."""
    _, rows = saved()
    tol = np.array([target()["tol"][k] for k in NAMES])
    close = np.argsort(misses(rows).max(1))[:2000]
    found = []
    for i in np.random.default_rng(1).choice(close, n, replace=False):
        others = np.delete(rows, i, 0)
        found.append(int(((np.abs(others - rows[i]) / tol).max(1) <= KEEP_BAR).sum()))
    print(f"planted: {np.mean(np.array(found) > 0):.0%} of {n} planted targets have a fit, median {np.median(found):.0f}")


def anatomy(n: int = 40000) -> None:
    """Where the balls go on each route, at the closest setting and at the defaults."""
    sets, rows = saved()
    t = target()
    dr = sim.draws(n, 77)
    for label, k in (("closest", dict(zip(sim.RANGES, sets[misses(rows).max(1).argmin()], strict=True))),
                     ("defaults", sim.KNOBS)):
        print(label, {a: round(float(b), 2) for a, b in k.items()})
        for r in TUNED:
            o = sim.run(r, True, dr, t, t["cushion"], k)
            out = ~o["catchable"]
            print(f"  {r:6} caught {100 * o['complete'].mean():4.1f} | out of reach {100 * out.mean():4.1f}"
                  f" | broken up {100 * o['broken_up'].mean():4.1f} | picked {100 * o['pick'].mean():3.1f}"
                  f" | gap {o['sep'].mean():.1f} yd | under 1.5 yd {100 * (o['sep'] < 1.5).mean():4.1f}%")


if __name__ == "__main__":
    which_number()
    planted()
    anatomy()
