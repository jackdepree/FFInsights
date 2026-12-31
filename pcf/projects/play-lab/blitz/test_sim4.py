"""sim4 with no added argument is sim3. Run from this folder with PYTHONPATH=../explore;. ."""

from __future__ import annotations

import numpy as np
import pytest
import sim3
import sim4


@pytest.mark.parametrize("n_rush", [3, 4, 5, 6])
def test_same_as_sim3(n_rush):
    q = np.linspace(1.5, 4.5, 100, dtype=np.float32)
    dr = sim3.draws(300, 5)
    a, b = sim3.run(n_rush, dr, q), sim4.run(n_rush, dr, q)
    for key in ("pressure", "sack", "time", "t_press"):
        np.testing.assert_array_equal(a[key], b[key])
