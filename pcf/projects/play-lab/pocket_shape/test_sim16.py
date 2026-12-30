"""1.9's switch: off is 1.0, nothing changes before first pressure, and the trait moves the choice.

Run from this folder with PYTHONPATH=../explore;.
"""

from __future__ import annotations

import numpy as np
import shape11
import shape12
import sim6

Q = np.full(1, 3.0, np.float32)
PLAYS = 2000
KNOBS = {"bust": 0.1, "ps": 0.6, "lr": 0.6, "late": 0.05, "psf": 0.6, "hot": 0.3, "bail": 2.0}


def _run(on, **over):
    return sim6.run(4, shape12.draws(PLAYS, 7), Q, {**KNOBS, **over}, on=on)


def test_no_change_without_pressure_and_off_is_1_0():
    a = sim6.run(4, shape11.draws(PLAYS, 7), Q, KNOBS, on=shape11.CHANGES)
    off, on = _run(shape12.BEFORE), _run(shape12.CHANGES)
    for key in ("sack", "time", "pressure"):
        np.testing.assert_array_equal(a[key], off[key])
    calm = ~on["pressure"]
    np.testing.assert_array_equal(off["time"][calm], on["time"][calm])
    assert (on["choice"][calm] == -1).all()
    assert (on["choice"] >= 0).sum() > 100


def test_trait_sets_the_choices():
    bad, good = _run(shape12.CHANGES, q=0.0), _run(shape12.CHANGES, q=1.0)
    share = lambda o, c: (o["choice"] == c).sum() / (o["choice"] >= 0).sum()
    assert share(good, 0) > share(bad, 0) + 0.2
    assert share(bad, 2) > share(good, 2) + 0.2
    assert share(good, 3) == 0
    assert good["sack"].mean() < bad["sack"].mean()
