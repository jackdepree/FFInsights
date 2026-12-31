"""Version 1.3e's numbers and switches (RULES_SHAPE5.md)."""

from __future__ import annotations

import numpy as np
import shape4

CHANGES = (*shape4.CHANGES, "early", "anchor", "choose", "shallow", "chase")
LOOK = 0.7  # s ahead he judges a man by his closing speed
DANGER = 2.5  # yd predicted gap that makes a man a threat
EDGE_DANGER = 3.5  # yd, the same for an edge man level with him
LEVEL = 1.0  # yd in front of him or less counts as level
DRIVEN = 0.5  # yd/s a lineman moves toward him to count as driven
ON_HIM = 1.5  # yd from a lineman and a rusher is on him
REACT = 0.3  # s of threat before he moves
SLIDE = 1.5  # yd sideways, at most
ANCHOR = 2.0  # yd from the middle unless he has left
AHEAD = 0.5  # s places are judged ahead
SPACE = 1.5  # yd, no man this near a spot
FREE_SPACE = 3.0  # yd, no unheld rusher this near a spot
SHALLOW = 1.5  # yd behind him a held outside man turns


def threats(qb, qb_v, pos, vel, here, kind, present, missed, blocked):
    """Who is coming at him: (n, N-1) rushers then blockers, and which are level edge men."""
    nr = kind.shape[-1]
    rel = pos[:, :-1] - qb[:, None]
    far = np.sqrt((rel * rel).sum(-1)) + 1e-9
    closing = -(((vel[:, :-1] - qb_v[:, None]) * rel).sum(-1)) / far
    soon = far - LOOK * np.maximum(closing, 0)
    rush = present & ~missed
    level = rush & (kind == 0) & (rel[:, :nr, 1] <= LEVEL)
    out = np.zeros_like(here[None, :-1] & (far > 0))
    out[:, :nr] = rush & ((~blocked & (soon[:, :nr] < DANGER)) | (level & (soon[:, :nr] < EDGE_DANGER)))
    gap = pos[:, nr:-1][:, :, None] - pos[:, :nr][:, None]
    under = (((gap * gap).sum(-1) < ON_HIM**2) & rush[:, None]).any(-1)
    out[:, nr:] = here[nr:-1] & under & (closing[:, nr:] > DRIVEN) & (soon[:, nr:] < DANGER)
    edge = np.zeros_like(out)
    edge[:, :nr] = out[:, :nr] & level
    return out, edge


def roomy(spots, pos, vel, here, unheld):
    """For each spot (n, S, 2): has it space, and how near is the nearest rusher."""
    nr = unheld.shape[-1]
    ahead = pos[:, :-1] + vel[:, :-1] * AHEAD
    d = np.sqrt(((ahead[:, None] - spots[:, :, None]) ** 2).sum(-1))  # n, S, N-1
    crowded = (d < SPACE) & here[None, None, :-1]
    crowded[:, :, :nr] |= (d[:, :, :nr] < FREE_SPACE) & unheld[:, None]
    near = np.where(here[None, None, :nr], d[:, :, :nr], np.inf).min(-1)
    return ~crowded.any(-1), near
