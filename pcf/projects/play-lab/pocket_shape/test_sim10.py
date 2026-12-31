"""sim6 with 1.3f's switches, and every change off is sim3; with them on, the movement rules still hold.

Run from this folder with PYTHONPATH=../explore;.
"""

from __future__ import annotations

import numpy as np
import pytest
import shape2
import shape3
import shape4
import shape6
import sim3
import sim6

Q = np.linspace(1.5, 4.5, 100, dtype=np.float32)


@pytest.mark.parametrize("n_rush", [3, 4, 5, 6])
def test_off_is_sim3(n_rush):
    dr = sim3.draws(300, 5)
    a, b = sim3.run(n_rush, dr, Q), sim6.run(n_rush, dr, Q)
    for key in ("pressure", "sack", "time", "t_press"):
        np.testing.assert_array_equal(a[key], b[key])


@pytest.mark.parametrize("n_rush", [3, 4, 5, 6])
def test_movement_rules_hold(n_rush):
    dr = dict(sim3.draws(300, 6), **shape2.draws(300, 6))
    f = sim6.run(n_rush, dr, Q, on=shape6.CHANGES, record=True)["frames"]
    pos = np.stack([np.concatenate([x["r"], x["b"]], 1) for x in f])
    vel = np.stack([x["v"] for x in f])
    assert np.sqrt((vel**2).sum(-1)).max() < 11.5
    jolt = np.sqrt((np.diff(vel, axis=0) ** 2).sum(-1)) / sim3.FIXED["dt"]
    live = ~np.stack([x["done"] for x in f])[1:]
    assert jolt[live].max() <= sim3.FIX2["jolt"] + 0.01
    gap = np.sqrt(((pos[:, :, :, None] - pos[:, :, None]) ** 2).sum(-1))
    np.einsum("tnii->tni", gap)[:] = 9
    assert np.quantile(gap.min((0, 2, 3)), 0.01) > 0.4


@pytest.mark.parametrize("n_rush", [3, 4, 5, 6])
@pytest.mark.parametrize("on", [shape4.CHANGES, shape6.CHANGES], ids=["1.3d", "1.3f"])
def test_record_changes_nothing(n_rush, on):
    """Finished plays are dropped only without a record; the results must be the same."""
    dr = dict(sim3.draws(600, 7), **shape2.draws(600, 7))
    a = sim6.run(n_rush, dr, Q, on=on, record=True)
    b = sim6.run(n_rush, dr, Q, on=on)
    for key, value in b.items():
        np.testing.assert_array_equal(a[key], value, err_msg=key)
