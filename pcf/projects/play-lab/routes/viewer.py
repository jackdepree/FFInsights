"""Write viewer.html: 20 random plays under the middle kept setting. Nothing is picked by hand."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import sim
from search import misses, ranges, target

HERE = Path(__file__).parent
N_PLAYS, SEED = 20, 7319
NAMES = dict(hitch="hitch", out="quick out", slant="slant", drag="drag", go="go")


def middle_setting() -> tuple[dict, bool]:
    """The kept setting nearest the middle of them all; the closest one if none fits."""
    from real import OUT

    kept = json.loads((OUT / "kept.json").read_text())
    lo, hi = ranges()
    if not kept:
        sets, rows = np.load(OUT / "keep_sets.npy"), np.load(OUT / "keep_rows.npy")
        return dict(zip(sim.RANGES, sets[misses(rows).max(1).argmin()].tolist(), strict=True)), False
    z = (np.array([[k[n] for n in sim.RANGES] for k in kept]) - lo) / (hi - lo)
    return kept[int(((z - np.median(z, 0)) ** 2).sum(1).argmin())], True


def one_play(route: str, man: bool, seed: int, knobs: dict, t: dict) -> dict:
    dr = sim.draws(1, seed)
    out = sim.run(route, man, dr, t, t["cushion"], knobs, record=True)
    frames = [f for f in out["frames"]]
    xy = np.array([np.concatenate([f["r"][0], f["d"][0]]) for f in frames])
    ball = out["spot"][0]
    pts = np.concatenate([xy[:, :2], xy[:, 2:], ball[None]])
    x0, y0 = pts.min(0) - 2.5
    x1, y1 = pts.max(0) + 2.5
    x0, y0, y1 = min(x0, sim.FIXED["sideline"] - 1), min(y0, -2.0), max(y1, 10.0)
    x1 = max(x1, x0 + 18)
    lost = "Out of reach" if not out["catchable"][0] else "Not caught"
    end = ("CAUGHT" if out["complete"][0] else "INTERCEPTED" if out["pick"][0] else
           "BROKEN UP" if out["broken_up"][0] else "DROPPED" if out["dropped"][0] else lost.upper())
    caption = [
        f"Cushion {out['cushion'][0]:.1f} yd, defender shaded {'inside' if dr['inside'][0] else 'outside'}.",
        f"Ball thrown at {out['T'][0]:.1f} s, arrives at {out['t_arr'][0]:.1f} s, {out['air'][0]:.0f} yd downfield.",
        f"Gap between them as it arrives: {out['sep'][0]:.1f} yd. Ball {out['miss'][0]:.1f} yd from the receiver.",
    ]
    if man and route != "go":
        read = "a good read" if out["good"][0] else "a poor read" if out["poor"][0] else "an ordinary read"
        caption.append(f"On the break the defender made {read}.")
    return dict(
        name=f"{NAMES[route]} vs {'man' if man else 'zone'}",
        frames=np.rint(xy * 100).astype(int).tolist(),
        ball=[round(float(v), 2) for v in ball],
        box=[round(float(v), 1) for v in (x0, x1, y0, y1)],
        throw=round(float(out["T"][0]), 2),
        arrive=round(float(out["t_arr"][0]), 2),
        caption=caption,
        outcome=f"{end.capitalize()}.",
        end=end,
    )


def main() -> None:
    t = target()
    knobs, fits = middle_setting()
    g = np.random.default_rng(SEED)
    mix = np.array([t["mix"][r] for r in sim.ROUTES])
    plays = []
    for i in range(N_PLAYS):
        route = sim.ROUTES[g.choice(len(sim.ROUTES), p=mix / mix.sum())]
        man = bool(g.random() < t["man_share"][route])
        plays.append(one_play(route, man, SEED + 1 + i, knobs, t))
    data = dict(build="r1", step=sim.FIXED["dt"], qb=sim.FIXED["qb"], sideline=sim.FIXED["sideline"] - 0.5,
                plays=plays)
    html = (HERE / "viewer_template.html").read_text(encoding="utf-8")
    html = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    (HERE / "viewer.html").write_text(html, encoding="utf-8", newline="\n")
    print("fits" if fits else "CLOSEST, none fits", "kB", (HERE / "viewer.html").stat().st_size // 1024)
    for i, pl in enumerate(plays):
        print(i + 1, pl["name"], pl["end"])


if __name__ == "__main__":
    main()
