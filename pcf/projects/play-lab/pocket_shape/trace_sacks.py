"""Where 1.4's sacks come from and where they are missing (a trace, no change): four rushers,
real throw times, the gate's ten settings, 2,000 plays each, counter off (as it is left)."""

from __future__ import annotations

import json

import numpy as np
import polars as pl
import real
import shape2
import shape7
import sim3
import sim6

PLAYS = 2_000
ON = tuple(c for c in shape7.CHANGES if c != "counter")


def one(knobs: dict, dr: dict, q: np.ndarray) -> dict:
    o = sim6.run(4, dr, q, knobs, on=ON, record=True)
    n = len(o["sack"])
    t = np.array([f["t"] for f in o["frames"]])
    r = np.stack([f["r"] for f in o["frames"]])[:, :, :4]
    qb = np.stack([f["q"] for f in o["frames"]]).reshape(len(t), n, 2)
    free = np.stack([f["free"] for f in o["frames"]])[:, :, :4]
    dist = np.linalg.norm(r - qb[:, :, None], axis=-1)
    sack, end = o["sack"], o["time"]
    at = np.minimum(np.searchsorted(t, end - 1e-6), len(t) - 1)
    rows = np.arange(n)
    who = np.where(free[at, rows], dist[at, rows], np.inf).argmin(1)
    kind = np.broadcast_to(o["kind"], (n, 6))[:, :4]
    quick = o["quick"][:, :4]
    by_quick = quick[rows, who]
    edge = kind[rows, who] == 0
    out = {
        "sack": sack.mean(),
        "by snap winner": (sack & by_quick).mean(),
        "by other edge": (sack & ~by_quick & edge).mean(),
        "by other inside": (sack & ~by_quick & ~edge).mean(),
    }
    for lo, hi in ((0, 2.4), (2.4, 3.2), (3.2, 4.7), (4.7, 99)):
        out[f"sack at {lo}-{hi}"] = (sack & (end >= lo) & (end < hi)).mean()
    for at_ in (2.4, 3.2, 4.7):
        out[f"ball still held at {at_}"] = (end >= at_).mean()
    live = t[:, None, None] <= end[None, :, None] + 1e-6
    near = np.where(live & free, dist, np.inf).min(0)  # closest while free and the play is on
    i, j = np.nonzero(quick)
    mine = sack[i] & (who[i] == j)
    reach = near[i, j] < 0.9
    out |= {
        "snap winners per play": quick.sum(1).mean(),
        "sw gets the sack": mine.mean(),
        "sw: another man got it": (~mine & sack[i]).mean(),
        "sw: reached him, no sack": (~sack[i] & reach).mean(),
        "sw: ball gone before 2.4": (~sack[i] & ~reach & (end[i] < 2.4)).mean(),
        "sw: ball gone later, never reached": (~sack[i] & ~reach & (end[i] >= 2.4)).mean(),
        "sw: held past 2.4, never reached, closest (yd)": np.median(near[i, j][~sack[i] & ~reach & (end[i] >= 2.4)]),
    }
    return out


def main() -> None:
    main_ = pl.concat([real.dropbacks(s).filter(pl.col("rushers") == 4) for s in real.MAIN])
    q = np.asarray(real.clock(main_), np.float32)
    kept = json.loads((real.OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())[::20][:10]
    dr = dict(sim3.draws(PLAYS, 11), **shape2.draws(PLAYS, 11))
    res = [one({k: s[k] for k in ("bust", "R", "d", "ps")}, dr, q) for s in kept]
    for key in res[0]:
        v = float(np.median([r[key] for r in res]))
        print(f"{key:48} {v:.2f}" if "yd" in key or "per play" in key else f"{key:48} {100 * v:.1f}%", flush=True)


if __name__ == "__main__":
    main()
