"""Coverage of the ranges rebuilt around the new middle (R3-5; I340's method, rookie lift off),
2019-2024, beside the same method around the shipped forecast. Run after ship.py.

    PYTHONPATH=src uv run python projects/player-opportunity/build3/ranges3.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

from pcf.composites.player_opportunity import build as B  # noqa: E402
from pcf.composites.player_opportunity import frame as F  # noqa: E402
from pcf.composites.player_opportunity import model as M  # noqa: E402
from pcf.composites.player_opportunity import pies as P  # noqa: E402
from pcf.composites.player_opportunity import ranges as N  # noqa: E402

c = pl.col


def cover(rows: pl.DataFrame, target: str, given: bool) -> tuple[float, float, float]:
    """(randomized, inclusive) coverage of the 80% range, and its mean width."""
    m = rows["mean_if" if given else "centre"].to_numpy().astype(float)
    phi = rows["phi"].to_numpy()
    p = None if given else rows["p_use"].to_numpy().astype(float)
    cdf = np.zeros((rows.height, len(M.GRID)))
    for v in np.unique(phi):
        at = phi == v
        cdf[at] = M.cdf(m[at], float(v), None if p is None else p[at])
    inc, rnd = M.coverage(cdf, rows[target].to_numpy().astype(float), C.SEED)
    end = "_if" if given else ""
    return rnd, inc, float((rows[f"q90{end}"] - rows[f"q10{end}"]).mean())


def main() -> None:
    R = C.Report("ranges")
    R("player-opportunity round 3: coverage of q10-q90, 2019-2024: randomized (inclusive), width.")
    d, _, base, picks = C.load()
    who = N.draft_numbers(range(F.FIRST, F.LAST + 1))
    final = P.walk(d, picks, P.FINAL, list(B.WALK))
    final.write_parquet(F.cache_dir() / "round3_final.parquet")
    for label, preds in (("new forecast", final), ("shipped forecast", base)):
        out = P.next_rows(d, preds, who, C.TEST)
        for given in (True, False):
            R(f"\n== {label}, {'given he plays (games played)' if given else 'every rostered row'}")
            for t in C.TARGETS:
                x = out[t].filter(c("played")) if given else out[t]
                parts = []
                for pos in ("all", "RB", "WR", "TE"):
                    y = x if pos == "all" else x.filter(c("pos") == pos)
                    rnd, inc, width = cover(y, t, given)
                    parts.append(f"{pos} {100 * rnd:.1f}% ({100 * inc:.1f}%) w{width:.1f}")
                R(f"  {t:8s} " + "; ".join(parts))
    R.save()


if __name__ == "__main__":
    main()
