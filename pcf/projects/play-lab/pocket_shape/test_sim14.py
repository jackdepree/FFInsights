"""1.8: a man who missed tries again after he recovers; nothing differs before the first miss.

Run from this folder with PYTHONPATH=../explore;.
"""

from __future__ import annotations

import numpy as np
import shape2
import shape10
import sim3
import sim6

Q = np.full(1, 8.0, np.float32)
PLAYS = 2000


def _run(on):
    dr = dict(sim3.draws(PLAYS, 7), **shape2.draws(PLAYS, 7))
    return sim6.run(4, dr, Q, {"bust": 0.3, "ps": 0.6, "lr": 1e-6}, on=on, record=True)


def test_more_sacks_and_no_play_without_a_miss_changes():
    a, b = _run(shape10.BEFORE), _run(shape10.CHANGES)
    assert b["sack"].sum() > a["sack"].sum()
    missed = np.isfinite(a["t_miss"]).any(1) if a["t_miss"].ndim == 2 else np.isfinite(a["t_miss"])
    for key in ("sack", "time"):
        np.testing.assert_array_equal(a[key][~missed], b[key][~missed])


def test_a_recovered_man_in_reach_tries_at_once():
    """A free man at the QB who is not recovering has just ended the play: no standing there."""
    o = _run(shape10.CHANGES)
    for f in o["frames"]:
        r = np.linalg.norm(f["r"][:, :4] - np.ravel(f["q"]).reshape(-1, 1, 2), axis=-1)
        standing = f["free"][:, :4] & ~f["cool"][:, :4] & ~f["missed"][:, :4] & (r < 0.89)
        plays = standing.any(1) & (o["time"] >= f["t"] - 1e-4)
        assert (o["sack"][plays] & (o["time"][plays] <= f["t"] + 1e-4)).all()
