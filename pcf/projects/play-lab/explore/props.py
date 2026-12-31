"""How well the two physical properties hold on every kept setting (reported in RESULTS.md)."""

from __future__ import annotations

from multiprocessing import Pool

import numpy as np
import sim
from forecast import kept_settings, throws
from real import OUT


def one(knobs):
    q = throws()
    res = []
    for n in (3, 4, 5, 6):
        dr = sim.draws(10000, 3)
        a = sim.run(n, dr, q, knobs)
        b = sim.run(n, dr, q, knobs, dt=0.025)
        step = [100 * (a[k].mean() - b[k].mean()) for k in ("pressure", "sack")]
        out = sim.run(n, sim.draws(1000, 5), q, knobs, record=True)
        used = 6 if n == 6 else 5
        rel = np.stack([f["b"][:, None, :used] - f["r"][:, :n, None] for f in out["frames"]])
        live = np.stack([~f["done"] for f in out["frames"]])[1:]
        start, move = rel[:-1], rel[1:] - rel[:-1]
        along = np.clip(-(start * move).sum(-1) / ((move * move).sum(-1) + 1e-9), 0, 1)
        near = np.linalg.norm(start + along[..., None] * move, axis=-1)
        near = np.where(live[:, :, None, None], near, 9.0).min((0, 3))  # play, rusher
        end = np.linalg.norm(rel[1:], axis=-1)[live]
        res.append(step + [(near < 0.3).any(1).mean() * 100, (end < 0.55).mean() * 100])
    return res


def main() -> None:
    with Pool(4) as pool:
        res = np.array(pool.map(one, kept_settings(), chunksize=1))  # setting, size, measure
    np.save(OUT / "props.npy", res)
    for i, n in enumerate((3, 4, 5, 6)):
        r = res[:, i]
        print(
            f"{n} rushers: step halved, pressure moves median {np.median(np.abs(r[:, 0])):.2f} "
            f"worst {np.abs(r[:, 0]).max():.2f}; sack median {np.median(np.abs(r[:, 1])):.2f} "
            f"worst {np.abs(r[:, 1]).max():.2f}; settings over 1 point "
            f"{int((np.abs(r[:, :2]).max(1) > 1).sum())}/{len(r)} | plays where a rusher crosses "
            f"within 0.3 yd of a blocker, % median {np.median(r[:, 2]):.2f} worst "
            f"{r[:, 2].max():.2f}; blocker-rusher instants under 0.55 yd, % {np.median(r[:, 3]):.3f}"
        )


if __name__ == "__main__":
    main()
