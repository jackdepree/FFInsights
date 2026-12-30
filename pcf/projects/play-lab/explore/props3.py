"""Version 1.2 on every fitting setting: properties, 3 to 6 rushers, the unblocked split.

One saved part per setting, so a stopped run carries on.
"""

from __future__ import annotations

import time
from multiprocessing import Pool

import check2
import numpy as np
import sim
import sim3
from real import OUT
from search3 import target

sim.TOP[:] = sim3.TOP  # check2 reads the rushers' top speeds from sim
check2.sim2 = sim3
STORE = OUT / "props3"
SIZES = (3, 4, 5, 6)
PLAYS = 10000


def fitting() -> list[dict]:
    import json

    return json.loads((OUT / "kept3.json").read_text())


def one(job) -> int:
    i, knobs = job
    t = target()
    q = np.array(t["throw_q"], np.float32)
    res = []
    for n in SIZES:
        dr = sim3.draws(PLAYS, 3)
        a = sim3.run(n, dr, q, knobs)
        b = sim3.run(n, dr, q, knobs, dt=sim3.FIXED["dt"] / 2)
        step = [100 * float(a[k].mean() - b[k].mean()) for k in ("pressure", "sack")]
        m = check2.motion(n, knobs, q, 1500)
        early = a["t_press"] < 2
        res.append(
            step
            + [m["over_speed"], m["jolt"], m["cross"], m["closest"]]
            + [float(early.mean()), float((early & a["unblocked"]).mean())]
            + sim3.summary(a, (1, PLAYS), t["scramble"])[0][:7].tolist()
        )
    np.save(STORE / f"{i}.npy", np.array(res))
    return i


def main() -> None:
    STORE.mkdir(exist_ok=True)
    jobs = [(i, k) for i, k in enumerate(fitting()) if not (STORE / f"{i}.npy").exists()]
    print("settings to check", len(jobs), flush=True)
    t0 = time.time()
    with Pool(4) as pool:
        for done, _ in enumerate(pool.imap_unordered(one, jobs), 1):
            if done % 8 == 0 or done == len(jobs):
                print("done", done, "of", len(jobs), f"{time.time() - t0:.0f}s", flush=True)

    r = np.stack([np.load(STORE / f"{i}.npy") for i in range(len(fitting()))])
    step = np.abs(r[:, :, :2]).max(2)  # setting, size
    bad = (
        (step >= 1.0) | (r[:, :, 2] >= 0.01) | (r[:, :, 3] > 30.01) | (r[:, :, 4] > 0)
    ).any(1)
    for j, n in enumerate(SIZES):
        x = r[:, j]
        print(
            f"{n} rushers: step over 1 point {int((step[:, j] >= 1).sum())}, worst step "
            f"{step[:, j].max():.2f} (median {np.median(step[:, j]):.2f}), over speed "
            f"{x[:, 2].max():.4f}, jolt {x[:, 3].max():.1f}, crossing {100 * x[:, 4].max():.3f}%, "
            f"closest {x[:, 5].min():.2f} yd"
        )
    print("settings failing a property", int(bad.sum()), "of", len(r))
    share = np.array([target()["share"][str(n)] for n in SIZES])
    split = (r[:, :, 7] * share).sum(1) / (r[:, :, 6] * share).sum(1)
    print("unblocked share of early pressure, 10/50/90:", np.round(np.quantile(split, [0.1, 0.5, 0.9]), 2))
    np.save(OUT / "split3.npy", split)
    np.save(OUT / "bad3.npy", bad)


if __name__ == "__main__":
    main()
