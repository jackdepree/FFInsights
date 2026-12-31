"""The three properties of RULES.md. Run from pcf/: python -m pytest projects/play-lab/explore."""

import json
from pathlib import Path

import numpy as np
import pytest
import sim

# Throw times stand-in, so the tests need no data: the shape of four-man throws.
THROWS = np.sort(np.random.default_rng(0).lognormal(0.92, 0.35, 1000)).astype(np.float32)
KEPT = Path(__file__).with_name("kept.json")


def settings():
    """The defaults, and a spread of kept settings once they exist."""
    out = [dict(sim.KNOBS)]
    if KEPT.exists():
        kept = json.loads(KEPT.read_text())["settings"]
        out += kept[:: max(1, len(kept) // 4)][:4]
    return out


@pytest.mark.parametrize("knobs", settings())
@pytest.mark.parametrize("n_rush", [3, 4, 5, 6])
def test_halving_the_step_barely_matters(knobs, n_rush):
    dr = sim.draws(20000, 3)
    a = sim.run(n_rush, dr, THROWS, knobs)
    b = sim.run(n_rush, dr, THROWS, knobs, dt=0.025)
    for key in ("pressure", "sack"):
        assert abs(a[key].mean() - b[key].mean()) < 0.01, key


def test_same_dice_same_plays_and_paired_difference():
    dr = sim.draws(20000, 4)
    a = sim.run(4, dr, THROWS)
    again = sim.run(4, dr, THROWS)
    assert np.array_equal(a["time"], again["time"])
    worse = np.zeros((6, 2))
    worse[0] = -1  # the left tackle, one step worse
    b = sim.run(4, dr, THROWS, block_add=worse)
    diff = b["pressure"].astype(float) - a["pressure"]
    p, q = a["pressure"].mean(), b["pressure"].mean()
    separate = np.sqrt(p * (1 - p) + q * (1 - q))
    assert diff.mean() > 0
    assert diff.std() < 0.6 * separate


@pytest.mark.parametrize("knobs", settings())
@pytest.mark.parametrize("n_rush", [3, 4, 5, 6])
def test_nobody_runs_through_a_blocker(knobs, n_rush):
    out = sim.run(n_rush, sim.draws(1500, 5), THROWS, knobs, record=True)
    used = 6 if n_rush == 6 else 5
    rel = np.stack(
        [f["b"][:, None, :used] - f["r"][:, :n_rush, None] for f in out["frames"]]
    )  # step, play, rusher, blocker, 2
    live = np.stack([~f["done"] for f in out["frames"]])
    start, end = rel[:-1], rel[1:]
    move = end - start
    # closest approach while moving from one step to the next
    along = np.clip(-(start * move).sum(-1) / ((move * move).sum(-1) + 1e-9), 0, 1)
    near = np.linalg.norm(start + along[..., None] * move, axis=-1)
    near = np.where(live[1:, :, None, None], near, 9)
    assert near.min() > 0.3  # centres never cross: a body is 0.7 wide
    assert np.quantile(np.linalg.norm(end, axis=-1)[live[1:]], 0.0005) > 0.55
