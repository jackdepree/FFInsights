"""After the gate failed twice: do blocked edge rushers ever meet their man, and how fast are they?"""

from __future__ import annotations

import numpy as np
import shape
import sim3
import sim5
from gate import PLAYS, settings

q = np.array([8.0], np.float32)
dr = dict(sim3.draws(PLAYS, 3), **shape.draws5(PLAYS, 3))
o = sim5.run(4, dr, q, {**settings()[0], "lr": 1e-6, "ps": 0.0}, on=shape.CHANGES, record=True)
f = o["frames"]
t = np.array([x["t"] for x in f])
held = np.stack([x["latched"] | x["h_latched"] for x in f])[t <= 2.5].any(0)
speed = np.sqrt((np.stack([x["v"] for x in f])[:, :, :6] ** 2).sum(-1))
path = shape.pick_path(dr["u_path"], o["kind"], None)
edge = (o["kind"] == 0) & (np.arange(6) < 4) & ~o["loose0"]
i = int(np.searchsorted(t, 1.5))
for code, name in ((1, "outside"), (0, "through"), (2, "inside")):
    m = edge & (path == code)
    print(
        f"{name:8} {m.sum():5} edge men | a blocker gets hold of him by 2.5 s: {100 * held[m].mean():3.0f}%"
        f" | speed at 1.5 s: {np.median(speed[i][m]):.1f} yd/s"
    )
