"""Test 2, opened (RULES.md). Only what plant_runs.py found at 60% or more is read."""

import numpy as np
import pandas as pd
from games import drives, interval, plays, slopes, team_games, unit


def show(label, stat, game):
    point, b = interval(stat, game, np.ones(len(game)))
    for i, name in enumerate(["forward", "backward", "forward - backward"][: b.shape[1]]):
        lo, hi = np.quantile(b[:, i], [0.05, 0.95])
        print(f"{label:34s} {name:20s} {point[i]:+.4f}  ({lo:+.4f}, {hi:+.4f})")


def main():
    found = pd.read_csv("plant_runs.csv").set_index("test").found
    passed = {k for k, v in found.items() if "planted" in k and v >= 0.6}
    print("passed:", sorted(passed))
    d = plays()
    t = team_games(d)
    fe = [t.off.to_numpy(), t.def_.to_numpy()]
    g = t.g.to_numpy()
    sd1, sd2 = unit(t.run1.to_numpy(), fe), unit(t.run2.to_numpy(), fe)
    print(f"{len(t)} team-games; one SD of first-half run result = {sd1:.3f} EPA a carry")

    def both(y, extra=(), own=True):
        """Forward (run1 on half 2) beside the mirror (run2 on half 1)."""
        cols = []
        for x, sd, out, other in (("run1", sd1, f"{y}2", f"{y}1"), ("run2", sd2, f"{y}1", f"{y}2")):
            parts = [t[x] / sd, t.home, *([t[other]] if own else []), *[t[c] for c in extra]]
            cols.append((t[out].to_numpy(), np.column_stack(parts)))

        def stat(w):
            f, b = (slopes(yy, xx, fe, w)[0] for yy, xx in cols)
            return np.array([f, b, f - b])

        return stat

    for y, plant in (("fd", "total fd2 planted 0.01"), ("epa", "total epa2 planted 0.02")):
        if plant not in passed:
            print(y, "closed")
            continue
        show(f"{y}: main", both(y), g)
        show(f"{y}: without own passing", both(y, own=False), g)

        parts = np.column_stack([t.run1 / sd1, t.home, t[f"{y}1"], t.margin])
        show(
            f"{y}: with halftime margin",
            lambda w, parts=parts, y=y: slopes(t[f"{y}2"].to_numpy(), parts, fe, w)[:1],
            g,
        )

    if "breakaway planted 0.01" in passed:
        sb = unit(t.big_part1.to_numpy(), fe)
        big2, rest2 = t.big2, t.run2 - t.big2
        sb2 = unit(big2.to_numpy(), fe)
        x1 = np.column_stack([t.big_part1 / sb, t.rest1, t.fd1, t.home])
        x2 = np.column_stack([big2 / sb2, rest2, t.fd2, t.home])

        def stat(w):
            f = slopes(t.fd2.to_numpy(), x1, fe, w)[0]
            b = slopes(t.fd1.to_numpy(), x2, fe, w)[0]
            return np.array([f, b, f - b])

        show("breakaway-run part (I1720)", stat, g)

    if "drive planted 0.01" in passed:
        dr = drives(d)
        dfe = [dr.tg.to_numpy()]
        dw = dr.n_drop.to_numpy(float)
        sd = unit(dr.earlier.to_numpy(), dfe)
        early, late = (dr[[c]].to_numpy() / sd for c in ("earlier", "later"))

        def stat(w):
            f = slopes(dr.fd.to_numpy(), early, dfe, w * dw)[0]
            b = slopes(dr.fd.to_numpy(), late, dfe, w * dw)[0]
            return np.array([f, b, f - b])

        show(f"drive as the unit ({len(dr)} drives)", stat, dr.g.to_numpy())


if __name__ == "__main__":
    main()
