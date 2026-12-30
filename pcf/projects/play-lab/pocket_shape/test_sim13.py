"""1.7: a held edge rusher turns in at the QB's depth; nothing differs before one gets there.

Run from this folder with PYTHONPATH=../explore;.
"""

from __future__ import annotations

import numpy as np
import shape2
import shape9
import sim3
import sim6

Q = np.full(1, 8.0, np.float32)
PLAYS = 600


def _run(on):
    dr = dict(sim3.draws(PLAYS, 7), **shape2.draws(PLAYS, 7))
    o = sim6.run(4, dr, Q, {"bust": 0.3, "ps": 0.0, "lr": 1e-6}, on=on, record=True)
    r = np.stack([f["r"] for f in o["frames"]])[:, :, :4]
    q = np.stack([f["q"] for f in o["frames"]]).reshape(len(r), PLAYS, 2)
    held = np.stack([(f["latched"] | f["h_latched"]) & ~f["free"] for f in o["frames"]])[:, :, :4]
    edge = np.broadcast_to(o["kind"], (PLAYS, 6))[:, :4] == 0
    return r, q, held, edge


def test_a_play_with_no_outside_path_is_unchanged():
    a, b = _run(shape9.BEFORE), _run(shape9.CHANGES)
    path1 = shape2.draws(PLAYS, 7)["u_path"][:, :4] < shape2.MIX[0]  # the outside path
    none = ~(path1 & a[3]).any(1)
    assert none.sum() > 20
    np.testing.assert_array_equal(a[0][:, none], b[0][:, none])


def test_fewer_held_edge_men_run_past_the_qb():
    shares = []
    for on in (shape9.BEFORE, shape9.CHANGES):
        r, q, held, edge = _run(on)
        past = (held & (r[..., 1] <= q[:, :, None, 1] - 1.0)).any(0)  # 1 yd or more behind him
        shares.append(past[edge].mean())
    assert shares[1] < shares[0] / 2
