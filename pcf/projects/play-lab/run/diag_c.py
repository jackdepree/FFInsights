"""After the failed checks (EXPERIMENT_C.md): is the planted man too small, or is the ridge broken? No scoring."""

from __future__ import annotations

from math import sqrt

import numpy as np

import experiment_c as e
import world

if __name__ == "__main__":
    e.start("now")
    sd = world.SPREAD * sqrt(0.5)
    boxes = np.random.default_rng(8950).choice(e.BOXES[0], size=10000, p=e.BOXES[1])
    league = e.League(200, sd, plant=5.0)
    with e.pool_for("now") as pool:
        # what the planted center is worth per play he is on (the same plays as true worth's first batch)
        ys = {z: np.array([r[0] for r in pool.map(e.one, [(int(boxes[i]), ("zone", "gap")[i % 2], 8951, i, {"C": z * sd}, 0.0)
                                                          for i in range(10000)], chunksize=100)], float) for z in (0.0, 5.0)}
        d = ys[5.0] - ys[0.0]
        print(f"center at +5 sd: {d.mean():+.2f} yd a play (se {d.std() / sqrt(len(d)):.2f})")
        seasons = [e.play_season(pool, league, s) for s in range(e.SEASONS)]
    joined = {k: np.concatenate([s[k] for s in seasons]) for k in seasons[0]}
    men = len(league.z)
    n = e.snaps(joined, men)
    use = np.flatnonzero(e.groups(league)["linemen"][0] & (n >= 100))
    on_him = (joined["on"] == league.planted).any(axis=1)
    print(f"yards a play: sd {joined['y'].std():.2f}; planted man on {int(on_him.sum())} of {len(on_him)} plays in 4 seasons")
    base = joined["resid"].copy()
    for add in (0.0, 0.25, 0.5, 1.0, 2.0):
        joined["resid"] = base + add * on_him
        v = e.ridge(joined, men)
        print(f"ridge, {add:.2f} yd added to his plays by hand: rank {int((v[use] > v[league.planted]).sum()) + 1} of {len(use)}")
