# ruff: noqa: E501
"""Can we see it? For each hunch, the chance that a true effect of the size first seen clears zero
once 2025 Weeks 1-16 are added (and on 2025 alone). Old seasons' noise is taken from the first
range: se = (high - low) / 3.29; adding data shrinks it by sqrt(old / (old + new)).

Run from pcf/: python projects/retro/close_calls/power.py > projects/retro/close_calls/power.txt
"""

from math import erf, sqrt

import numpy as np

# name: (size, low, high, old seasons behind the first result, new seasons added = 16 of 18 weeks)
NEW = 16 / 18
ROWS = {
    "H407": (2.3, -0.1, 4.7, 3),
    "H336": (1.76, -0.04, 3.65, 3),
    "H357": (0.59, -0.08, 1.26, 9),
    "H335": (2.8, -0.2, 5.9, 9),
    "H299": (0.29, -0.05, 0.58, 3),
    "H416": (0.0022, -0.0006, 0.0052, 9),
    "H202": (0.24, -0.06, 0.55, 9),
    "H306": (0.9, -0.1, 2.0, 3),
    "H309": (0.55, -0.12, 1.50, 3),
}


def phi(z):
    return 0.5 * (1 + erf(z / sqrt(2)))


def planted(size, se, n=100_000, seed=1):
    """Share of planted draws whose 90% range clears zero."""
    est = np.random.default_rng(seed).normal(size, se, n)
    return float((est - 1.645 * se > 0).mean())


for name, (size, lo, hi, old) in ROWS.items():
    se = (hi - lo) / 3.29
    alone = se * sqrt(old / NEW)
    pooled = se * sqrt(old / (old + NEW))
    # the best case for the pool: every old season but one dropped (old = 1)
    best = se * sqrt(old / (old + NEW)) if old <= 1 else (hi - lo) / 3.29 * sqrt(1 / (1 + NEW))
    print(f"{name}: size/se {size / se:4.2f}; 2025 alone finds it {planted(size, alone):.0%}; pooled {planted(size, pooled):.0%} (formula {phi(size / pooled - 1.645):.0%}); even if the old data were one season {planted(size, best):.0%}")

need = (1.645 + 0.8416) ** 2
print(f"\nFor 80% on the pool, size/se(old) of 1.55 needs {need / 1.55**2 - 1:.1f} times the old data again. None of these gets there with one part-season.")
