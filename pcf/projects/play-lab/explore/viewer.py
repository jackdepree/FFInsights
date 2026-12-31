"""Write viewer.html: 20 random plays under the middle kept setting. Nothing is picked by hand."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import sim
from forecast import middle_setting, throws

HERE = Path(__file__).parent
N_PLAYS, SEED = 20, 2026
SHARES = {3: 0.04, 4: 0.70, 5: 0.20, 6: 0.06}  # roughly how often each rush size happens


def one_play(n_rush: int, dr: dict, q: np.ndarray, knobs: dict) -> dict:
    out = sim.run(n_rush, dr, q, knobs, record=True)
    frames = out["frames"]
    front = sim.FRONTS[n_rush]
    rushers = [f[3] for f in front]
    used = 6 if n_rush == 6 else 5
    blockers = sim.LINE[:used]
    end = next(i for i, f in enumerate(frames) if f["done"][0]) if frames[-1]["done"][0] else -1
    frames = frames[: end + 1] if end >= 0 else frames
    prim, helper = out["prim"][0], out["helper"][0]
    packed, stood = [], [0] * n_rush
    for i, f in enumerate(frames):
        pos = np.concatenate([f["q"][0][None], f["r"][0, :n_rush], f["b"][0, :used]])
        links = [[r, int(prim[r])] for r in range(n_rush) if f["latched"][0, r]]
        links += [[r, int(helper[r])] for r in range(n_rush) if f["h_latched"][0, r]]
        for r in range(n_rush):
            if f["stun"][0, r] and not (i and frames[i - 1]["stun"][0, r]):
                stood[r] += 1
        free = sum(1 << r for r in range(n_rush) if f["free"][0, r])
        packed.append([np.rint(pos * 100).astype(int).ravel().tolist(), free, links])

    # light smoothing for the eye only (0.15 s): bodies pushed apart can tremble a few inches
    xy = np.array([p[0] for p in packed], float)
    xy[1:-1] = (xy[:-2] + 2 * xy[1:-1] + xy[2:]) / 4
    for p, row in zip(packed, np.rint(xy).astype(int), strict=True):
        p[0] = row.tolist()

    time = float(out["time"][0])
    caption = []
    for r in range(n_rush):
        man = blockers[prim[r]]
        help_ = f" with help from {blockers[helper[r]]}" if helper[r] >= 0 else ""
        tw = float(out["t_win"][0, r])
        stops = f", after being stood up {stood[r]}x" if stood[r] else ""
        if tw <= time:
            caption.append(f"{rushers[r]} beat {man}{help_} at {tw:.1f} s{stops}.")
        else:
            stops = f", standing {rushers[r]} up {stood[r]}x" if stood[r] else ""
            caption.append(f"{man}{help_} held {rushers[r]}{stops}.")
    tp = float(out["t_press"][0])
    who = rushers[int(out["first"][0])] if out["pressure"][0] else None
    if out["sack"][0]:
        outcome, tag = f"Sack at {time:.1f} s. First pressure: {who} at {tp:.1f} s.", "SACK"
    elif who:
        rushed = float(out["T"][0]) - time > 0.05
        how = "hurried out" if rushed else "thrown on time"
        outcome = f"Pressure by {who} at {tp:.1f} s; ball {how} at {time:.1f} s."
        tag = "PRESSURE, BALL GONE"
    else:
        outcome, tag = f"Clean pocket; ball thrown at {time:.1f} s.", "THROWN CLEAN"
    return dict(
        rushers=rushers, blockers=blockers, frames=packed, caption=caption, outcome=outcome, end=tag
    )


def main(knobs=None, seed: int = SEED, build: str = "v1b", out: str = "viewer.html") -> None:
    knobs = knobs or middle_setting()
    q = throws()
    g = np.random.default_rng(seed)
    sizes = g.choice(list(SHARES), N_PLAYS, p=list(SHARES.values()))
    plays = [one_play(int(n), sim.draws(1, seed + 1 + i), q, knobs) for i, n in enumerate(sizes)]
    data = dict(build=build, step=sim.FIXED["dt"], R=round(knobs["R"], 2), plays=plays)
    html = (HERE / "viewer_template.html").read_text(encoding="utf-8")
    html = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    (HERE / out).write_text(html, encoding="utf-8", newline="\n")
    print("plays", len(plays), "kB", (HERE / out).stat().st_size // 1024)
    for i, pl in enumerate(plays):
        print(i + 1, len(pl["rushers"]), pl["outcome"])


if __name__ == "__main__":
    main()
