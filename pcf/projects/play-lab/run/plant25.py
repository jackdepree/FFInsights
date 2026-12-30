"""Version 2.5, after the planted check failed (not a verdict): why, and what the screen alone shows. Run: python plant25.py"""

from __future__ import annotations

import json
from pathlib import Path

from multiprocessing import Pool

from search24 import REAL, evaluate, misses, score
from search25 import BEST, PLANT, TRUTH

HERE = Path(__file__).parent

if __name__ == "__main__":
    screen = json.loads((HERE / "search25_screen.json").read_text())
    with Pool(1) as pool:
        truth = pool.apply(evaluate, ((screen[PLANT]["setting"], TRUTH, 3000),))["fit"]
    order = sorted(range(len(screen)), key=lambda k: score(screen[k]["fit"], truth))
    print(f"planted setting {PLANT}: place {order.index(PLANT) + 1} of {len(screen)} in the screen (needed {BEST} to be re-run), "
          f"screen score {score(screen[PLANT]['fit'], truth):.2f}; 20th best {score(screen[order[BEST - 1]]['fit'], truth):.2f}")
    print("its eight targets, truth (3,000 a box) / screen (400 a box):",
          ", ".join(f"{k} {truth[k]:.1f}/{screen[PLANT]['fit'][k]:.1f}" for k in truth))
    for name in screen[PLANT]["setting"]:
        v = [screen[k]["setting"][name] for k in order[:BEST]]
        print(f"  {name:10} planted {screen[PLANT]['setting'][name]:.2f}, the 20 closest span {min(v):.2f} to {max(v):.2f}")
    print("\nscreen only, 400 plays a box, against the real bars (noisy; not the confirmed test):")
    n = [len(misses(r["fit"])) for r in screen]
    print(f"  settings meeting all eight bars: {n.count(0)}; missing one: {n.count(1)}; missing two: {n.count(2)}")
    for k in [i for i in range(len(screen)) if n[i] <= 1]:
        s = screen[k]["setting"]
        print(f"  set {k}: " + ", ".join(f"{a} {b:.2f}" for a, b in s.items()) + f" | misses {misses(screen[k]['fit'])} | "
              + ", ".join(f"{a} {b:.1f}" for a, b in screen[k]["fit"].items()))
    print(f"  fewest bars missed by any setting: {min(n)} (by {n.count(min(n))} settings)")
    best = min((k for k in range(len(screen)) if n[k] == min(n)), key=lambda k: score(screen[k]["fit"], REAL))
    print(f"  the closest of those, set {best}: " + ", ".join(f"{a} {b:.2f}" for a, b in screen[best]["setting"].items()))
    print("    " + ", ".join(f"{a} {b:.1f}" for a, b in screen[best]["fit"].items()) + f" | misses {misses(screen[best]['fit'])}")
    names = [f"{m} box {b}" for m in ("5+", "stuffed") for b in (6, 7, 8)] + ["cost 6-7", "cost 7-8"]
    print("  settings missing each bar: " + ", ".join(f"{a} {sum(a in misses(r['fit']) for r in screen)}" for a in names))
    six = [r for r in screen if not {"5+ box 6", "stuffed box 6", "cost 6-7"} & set(misses(r["fit"]))]
    print(f"  settings meeting the box-6 bars and the 6-to-7 cost together: {len(six)}"
          + (f"; their highest box-7 5+ {max(r['fit']['five7'] for r in six):.0f}% (needs 28)" if six else ""))
