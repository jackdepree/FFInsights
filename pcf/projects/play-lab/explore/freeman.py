"""Version 1.2 after scoring: one named rusher left unblocked, and what the sight rule changes.

Nothing is tuned here. The strategy chat found the blitz fault; this repeats its check.
"""

from __future__ import annotations

import json

import numpy as np
import sim
import sim3
from search3 import target
from viewer3 import nearest

q = np.array(target()["throw_q"], np.float32)
final = json.loads(open("kept3.json").read())
dice = sim3._unblocked


def forced(man):
    def f(n_rush, dr, bust):
        out = np.zeros((len(dr["u_bust"]), sim3.NR), bool)
        out[:, man] = True
        return out

    return f


for label, knobs in (("setting 0", final[0]), ("setting 60", final[60]), ("setting 150", final[150])):
    print(label, {k: round(v, 3) for k, v in knobs.items()})
    for n in (4, 5, 6):
        dr = sim3.draws(1500, 3)
        sim3._unblocked = dice
        base = sim3.run(n, dr, q, knobs)
        free = dice(n, dr, np.full((1500, 1), knobs["bust"], np.float32))[:, :n].any(1)
        print(f"  {n} rushers: pressure {100 * base['pressure'].mean():.1f}%, plays with a free man "
              f"{100 * free.mean():.0f}%, pressure in them {100 * base['pressure'][free].mean():.0f}%, "
              f"in the rest {100 * base['pressure'][~free].mean():.0f}%")
        for man in range(n):
            sim3._unblocked = forced(man)
            o = sim3.run(n, dr, q, knobs)
            his = (o["first"] == man) & np.isfinite(o["t_press"])
            t = o["t_press"][his]
            print(f"    {sim.FRONTS[n][man][3]:4} free: he pressures {100 * his.mean():3.0f}%, under 2.0 s "
                  f"{100 * (o['t_press'][his] < 2).sum() / 1500:3.0f}%, median "
                  f"{np.median(t) if len(t) else float('nan'):.2f}s")
sim3._unblocked = dice

best = nearest()
before = dict(sim3.FIX2)
for n in (4, 5):
    dr = sim3.draws(10000, 21)
    seen = sim3.run(n, dr, q, best)["pressure"].mean()
    sim3.FIX2.update(react=0.0, hide=0.0, field=-1.01, late=0.0)
    blind = sim3.run(n, dr, q, best)["pressure"].mean()
    sim3.FIX2.update(before)
    print(f"sight rule, {n} rushers: pressure {100 * (seen - blind):+.2f} points")
