"""The part A measures (../RULES_V2.md) for one setting: speed, jolt, crossing, step size."""

from __future__ import annotations

import numpy as np
import sim
import sim2


def motion(n_rush: int, knobs: dict, q: np.ndarray, plays: int = 1500, seed: int = 5) -> dict:
    """Worst speed over the man's top, worst speed change (yd/s²), and crossing plays."""
    f, g = sim2.FIXED, sim2.FIX2
    out = sim2.run(n_rush, sim2.draws(plays, seed), q, knobs, record=True)
    fr = out["frames"]
    used = 6 if n_rush == 6 else 5
    live = np.stack([~x["done"] for x in fr])  # step, play
    pos = np.stack([np.concatenate([x["r"], x["b"], x["q"][:, None]], 1) for x in fr])
    vel = np.stack([x["v"] for x in fr])
    moved = live[:-1]
    step = np.linalg.norm(pos[1:] - pos[:-1], axis=-1) / f["dt"]
    step = np.where(moved[..., None], step, 0)
    top = np.zeros((plays, sim2.N))
    top[:, :6] = sim.TOP.max() * (1 + f["speed_bonus"] * 4)
    kinds = [spot[2] for spot in sim.FRONTS[n_rush]]
    top[:, :n_rush] = sim.TOP[kinds] * (1 + f["speed_bonus"] * out["traits_r"][:, :n_rush, 0])
    hand = [f["block_speed"]] * 5 + [f["back_speed"]]
    top[:, 6:12] = getattr(sim2, "BLOCK_TOP", hand)  # sim3 takes them from the combine
    top[:, 12] = f["qb_speed"]
    jolt = np.linalg.norm(vel[1:] - vel[:-1], axis=-1) / f["dt"]
    jolt = np.where((moved & live[1:])[..., None], jolt, 0)
    rel = pos[:, :, None, 6 : 6 + used] - pos[:, :, :n_rush, None]
    start, move = rel[:-1], rel[1:] - rel[:-1]
    along = np.clip(-(start * move).sum(-1) / ((move * move).sum(-1) + 1e-9), 0, 1)
    near = np.linalg.norm(start + along[..., None] * move, axis=-1)
    near = np.where(moved[:, :, None, None], near, 9.0)
    return dict(
        over_speed=float((step - top[None]).max()),
        jolt=float(jolt.max()) / 1.0,
        jolt_limit=g["jolt"],
        cross=float((near.min((0, 3)) < 0.3).any(1).mean()),
        closest=float(near.min()),
    )


def step_shift(n_rush: int, knobs: dict, q: np.ndarray, plays: int = 10000, seed: int = 3):
    """Change in pressure and sack rate, in points, when the step is halved."""
    dr = sim2.draws(plays, seed)
    a = sim2.run(n_rush, dr, q, knobs)
    b = sim2.run(n_rush, dr, q, knobs, dt=sim2.FIXED["dt"] / 2)
    return [100 * float(a[k].mean() - b[k].mean()) for k in ("pressure", "sack")]
