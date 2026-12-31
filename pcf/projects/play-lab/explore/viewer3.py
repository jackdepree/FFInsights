"""Write viewer3.html: 20 new random plays of version 1.2 under the final setting nearest the targets."""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import sim
import sim3
import viewer
from real import OUT
from search3 import RANGES, misses, target

SEED = 5026


def nearest() -> dict:
    """The final setting (properties passed) with the smallest worst miss."""
    final = json.loads((viewer.HERE / "kept3.json").read_text())
    rows, sets = np.load(OUT / "keep3_rows.npy"), np.load(OUT / "keep3_sets.npy")
    worst = misses(rows).max(1)
    for i in worst.argsort():
        knobs = dict(zip(RANGES, sets[i].tolist(), strict=True))
        if knobs in final:
            return knobs
    raise LookupError("no final setting among the re-runs")


def one_play(n_rush: int, dr: dict, q: np.ndarray, knobs: dict) -> dict:
    """As the viewer's, but a man nobody blocked is not described as held."""
    play = plain_play(n_rush, dr, q, knobs)
    bust = np.full((1, 1), knobs["bust"], np.float32)
    for r in np.flatnonzero(sim3._unblocked(n_rush, dr, bust)[0, :n_rush]):
        play["caption"][r] = f"Nobody blocked {play['rushers'][r]}."
    return play


if __name__ == "__main__":
    plain_play = viewer.one_play
    viewer.one_play = one_play
    viewer.sim = SimpleNamespace(
        run=sim3.run, draws=sim3.draws, FIXED=sim.FIXED, FRONTS=sim.FRONTS, LINE=sim.LINE
    )
    viewer.throws = lambda: np.array(target()["throw_q"], np.float32)
    viewer.main(nearest(), seed=SEED, build="v1.2", out="viewer3.html")
