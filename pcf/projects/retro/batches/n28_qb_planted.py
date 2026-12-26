# ruff: noqa: E501
"""N28: I247's planted check (W37). A known amount is added to the outcomes of the real little-seen
backup starts; the two-bin shift built on the real flags must pick it up, on shuffled flags mostly not.

Run from pcf/:  PYTHONPATH=src python projects/retro/batches/n28_qb_planted.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n28_common as M  # noqa: E402

from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import data as D  # noqa: E402
from pcf.experts.qb_talent import spotcheck as S  # noqa: E402
from pcf.experts.qb_talent import value as V  # noqa: E402

c = pl.col
PLANT = -0.10  # EPA a dropback


def main() -> None:
    R = M.Rep("n28_qb_planted")
    b = S.rows("cfa68589a8f64f238f565524d81c34f5").rename({"mean": "base"}).filter(c("bstart") & c("season").is_in(list(range(D.FIRST + 1, 2025))))
    season, y, base, seen = (b[k].to_numpy() for k in ("season", "y", "base", "st_seen"))
    little = np.nan_to_num(seen) <= V.SEEN
    test = np.isin(season, list(K.TEST))

    def add(flag, yy):
        miss, out = yy - base, np.zeros(len(yy))
        for T in K.TEST:
            past = season < T
            for side in (True, False):
                e = past & (flag == side)
                if e.sum() >= 20:
                    out[(season == T) & (flag == side)] = miss[e].mean() - miss[past].mean()
        return out

    planted = y + PLANT * little
    rows = test & little
    real = (add(little, planted) - add(little, y))[rows].mean()
    fake = []
    for k in range(19):
        f = M.shuffle_rows(pl.DataFrame({"season": season, "f": little}), ["f"], 4700 + k)["f"].to_numpy()
        fake.append((add(f, planted) - add(f, y))[rows].mean())
    R(f"I247 planted {PLANT:+.2f} on the {int(rows.sum())} little-seen backup starts of 2016-2024")
    R(f"  real flags: the forecast on those rows moves {real:+.4f}")
    R(f"  19 shuffled flags: it moves {np.mean(fake):+.4f} on average (from {min(fake):+.4f} to {max(fake):+.4f})")
    R.save()


if __name__ == "__main__":
    main()
