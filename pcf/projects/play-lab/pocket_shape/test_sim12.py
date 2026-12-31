"""1.6: an unblocked rusher is free and can sack; with ``loose`` off nothing changes.

Run from this folder with PYTHONPATH=../explore;.
"""

from __future__ import annotations

import numpy as np
import shape2
import shape8
import sim3
import sim6

Q = np.full(1, 8.0, np.float32)


def _run(on):
    dr = dict(sim3.draws(600, 7), **shape2.draws(600, 7))
    return sim6.run(4, dr, Q, {"bust": 0.3, "ps": 0.8}, on=on, record=True)


def test_unblocked_rusher_is_free_and_sacks():
    o = _run(shape8.CHANGES)
    loose = o["loose0"][:, :4]
    assert loose.any()
    assert o["frames"][0]["free"][:, :4][loose].all()
    old = _run(shape8.BEFORE)
    assert not np.stack([f["free"] for f in old["frames"]])[:, :, :4][:, loose].any()
    plays = loose.any(1)
    assert o["sack"][plays].mean() > old["sack"][plays].mean() + 0.2


def test_blocked_plays_are_unchanged():
    a, b = _run(shape8.BEFORE), _run(shape8.CHANGES)
    none = ~a["loose0"].any(1)
    for key in ("sack", "time", "t_press"):
        np.testing.assert_array_equal(a[key][none], b[key][none])

def test_a_sack_needs_a_free_man_at_the_qb():
    o = _run(shape8.CHANGES)
    t = np.array([f["t"] for f in o["frames"]])
    for i in np.flatnonzero(o["sack"]):
        f = o["frames"][int(np.searchsorted(t, o["time"][i] - 1e-6))]
        d = np.linalg.norm(f["r"][i, :4] - np.ravel(f["q"]).reshape(-1, 2)[i], axis=-1)
        assert (f["free"][i, :4] & (d < 1.0)).any()
