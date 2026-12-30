"""Write viewer_pocket10.html: six plays of pocket 1.0's middle version with a mix of ends, and
print what happens in each. ``python page11.py``, after ``search13.py freeze``."""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import page
import page10
import polars as pl
import real
import shape12
import sim
import sim6
import viewer

SEED, N_DRAWN, N_RUSH = 2030, 4000, 4
THROWS = (2.0, 5.0)  # s, the planned time, from the real four-man throw times
DEPTHS = (1.5, 2.5, 3.5)
ENDS = {0: "throws early", 1: "steps up", 2: "bails: thrown away or run", 3: "holds it, eyes on the rush"}


TRIES = {0: "throw early", 1: "step up", 2: "bail", 3: "hold it"}  # for plays that end in a sack


def main() -> None:
    frozen = json.loads(open("pocket_1.0.json").read())
    knobs = dict(zip(frozen["names"], frozen["knobs"][frozen["ids"].index(frozen["middle"])], strict=True))
    dice = shape12.draws(N_DRAWN, SEED)
    drawn = [{k: v[i : i + 1] for k, v in dice.items()} for i in range(N_DRAWN)]
    four = pl.concat([real.dropbacks(y).filter(pl.col("rushers") == 4) for y in real.MAIN])
    clock = np.asarray(real.clock(four), np.float32)
    throws = np.clip(np.random.default_rng(SEED).choice(clock, N_DRAWN), *THROWS).astype(np.float32)

    def looked(i):
        o = sim6.run(N_RUSH, drawn[i], throws[i : i + 1], knobs, on=shape12.CHANGES)
        if o["sack"][0]:
            return "sack"
        if not o["pressure"][0]:
            return "clean"
        return int(o["choice"][0])

    wanted, chosen = ["sack", "clean", 0, 1, 2, "sack"], {}
    for i in range(N_DRAWN):
        kind = looked(i)
        for n, w in enumerate(wanted):
            if w == kind and n not in chosen:
                chosen[n] = i
                break
        if len(chosen) == len(wanted):
            break
    order = sorted(chosen.values())
    print("drawn numbers", [i + 1 for i in order], "| planned throws", [round(float(throws[i]), 2) for i in order])

    outs: list = []

    def run(n_rush, dr, q, kn, record=False):
        outs.append(sim6.run(n_rush, dr, q, kn, record=record, on=shape12.CHANGES))
        return outs[-1]

    viewer.sim = SimpleNamespace(run=run, FIXED=sim.FIXED, FRONTS=sim.FRONTS, LINE=sim.LINE)
    plays = []
    for i in order:
        play = viewer.one_play(N_RUSH, drawn[i], throws[i : i + 1], knobs)
        o = outs[-1]
        for r in np.flatnonzero(o["loose0"][0, :N_RUSH]):
            play["caption"][r] = f"Nobody blocked {play['rushers'][r]}."
        time, tp, c = float(o["time"][0]), float(o["t_press"][0]), int(o["choice"][0])
        for r in range(N_RUSH):
            first, last = float(o["miss_at"][0, r]), float(o["t_miss"][0, r])
            if first <= time:
                again = f", and again up to {last:.1f} s" if last - first > 0.1 and last <= time + 0.05 else ""
                play["caption"].append(f"{play['rushers'][r]} reached him at {first:.1f} s and missed{again}.")
        if o["pressure"][0]:
            play["caption"].append(f"Pressure at {tp:.1f} s; the quarterback {('tries to ' + TRIES[c] if o["sack"][0] and c in TRIES else ENDS.get(c, 'throws'))}.")
        if not o["sack"][0] and o["pressure"][0]:
            play["outcome"] = f"No sack; the ball goes at {time:.1f} s ({ENDS.get(c, 'thrown')})."
            play["end"] = "BALL GONE"
        plays.append(play)

    data = dict(build="pocket 1.0b", step=sim.FIXED["dt"], R=round(knobs["R"], 2), plays=plays)
    html = page._template().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    html = page._swap(
        html,
        "The throw is held back (up to 8 seconds), and all six plays",
        "Each play ends when the ball leaves or the quarterback is sacked, and all six plays",
    )
    html = page._swap(
        html,
        "and all six plays were picked because an edge rusher goes outside.",
        "and the six plays were picked for their ends: two sacks, a clean throw, an early throw, a step up and a bail.",
    )
    html = page10._more_buttons(html)
    path = viewer.HERE.parent / "pocket_shape" / "viewer_pocket10.html"
    path.write_text(html, encoding="utf-8", newline="\n")
    print("kB", path.stat().st_size // 1024)

    step = sim.FIXED["dt"]
    for n, p in enumerate(plays, 1):
        print(f"\nPlay {n}: {p['outcome']} {' '.join(p['caption'])}")
        names = ["QB", *p["rushers"], *p["blockers"]]
        for at in (*DEPTHS, (len(p["frames"]) - 1) * step):
            f = min(round(at / step), len(p["frames"]) - 1)
            xy = np.array(p["frames"][f][0]).reshape(-1, 2) / 100
            cells = " ".join(f"{m} {x:4.1f},{-y:4.1f}" for m, (x, y) in zip(names, xy, strict=True))
            gap = np.linalg.norm(xy[1 : 1 + len(p["rushers"])] - xy[0], axis=1)
            print(f"  {f * step:.1f}s: {cells} | nearest {p['rushers'][int(gap.argmin())]} {gap.min():.1f}")
        all_ = np.array([np.array(f[0]).reshape(-1, 2) for f in p["frames"]]) / 100
        jump = np.linalg.norm(np.diff(all_, axis=0), axis=-1) / step
        print(f"  fastest frame-to-frame {jump.max():.1f} yd/s | QB travels {np.linalg.norm(np.diff(all_[:, 0], axis=0), axis=-1).sum():.1f} yd")


if __name__ == "__main__":
    main()
