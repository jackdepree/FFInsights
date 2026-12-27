"""AFTER the answers (not in the rules): the back's share by how far apart his two seasons are."""

from __future__ import annotations

import common as C
import era
import numpy as np
import share as S


def main() -> None:
    for name, x in era.all_runs().items():
        st = C.stints(x)
        (cross, mates), teams = S.shape(st)
        season = st["season"].to_numpy()
        d = S.demeaned(st, st["res"].to_numpy() / st["n"].to_numpy())
        counts = np.stack([np.bincount(r, minlength=teams) for r in np.random.default_rng(0).integers(0, teams, (4000, teams))])
        apart = season[cross[1]] - season[cross[0]]
        for label, lo, hi in (("next season", 1, 1), ("2-3 seasons", 2, 3), ("4 or more", 4, 99)):
            m = (apart >= lo) & (apart <= hi)
            (b, t, s), (_, _, sb) = S.estimate(d, ((tuple(a[m] for a in cross), mates), teams), counts)
            print(f"{name:10s} {label:12s} pairs {m.sum():5d}: back {b:+.5f}, team {t:.5f}, share {s:.2f} ({np.nanquantile(sb, 0.05):.2f} to {np.nanquantile(sb, 0.95):.2f}, 90%)")


if __name__ == "__main__":
    main()
