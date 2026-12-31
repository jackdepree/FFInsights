"""Write viewer_v21.html (six plays, seed 8312) and positions_v21.txt: man coverage, the 2.1 search's
closest knobs on thrown plays.

Run: ``python page_v21.py``. Nothing is picked by hand: play 1 is a drag and play 2 faces press (the review
asked for both), the other routes are drawn by their real shares, and each play shown is the more open of two
looks, as the thrown rule says.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import sim
from real import OUT as V1_OUT
from real_v2 import OUT
from search_v21 import DIR, SW

HERE = Path(__file__).parent
BUILD, SEED, N_PLAYS = "routes-v2.1", 8312, 6
NAMES = dict(hitch="hitch", out="quick out", slant="slant", drag="drag", go="go")


def looks(route: str, seed: int, knobs: dict, t: dict, press: bool) -> dict:
    """Two looks at the route (both against press if asked); the dice of the one that is thrown."""
    for k in range(200):
        dr = sim.draws(2, seed + 1000 * k)
        if not press or (dr["u_press"] < sim.ATTACH["press"]).all():
            break
    o = sim.run(route, True, dr, t, t["cushion"], knobs, sw=SW)
    keep = sim.thrown(o["gap_release"])
    return {name: v[keep] for name, v in dr.items()}


def one_play(route: str, seed: int, knobs: dict, t: dict, press: bool) -> tuple[dict, list[str]]:
    dr = looks(route, seed, knobs, t, press)
    out = sim.run(route, True, dr, t, t["cushion"], knobs, sw=SW, record=True)
    frames = out["frames"]
    hole = bool(out["hole"][0])
    men = ("r", "d", "h") if hole else ("r", "d")
    xy = np.array([np.concatenate([f[m][0] for m in men]) for f in frames])
    ball = out["spot"][0]
    pts = np.concatenate([xy.reshape(-1, 2), ball[None]])
    x0, y0 = pts.min(0) - 2.5
    x1, y1 = pts.max(0) + 2.5
    x0, y0, y1 = min(x0, sim.FIXED["sideline"] - 1), min(y0, -2.0), max(y1, 10.0)
    x1 = max(x1, x0 + 18)
    lost = "out of reach" if not out["catchable"][0] else "not caught"
    end = (
        "CAUGHT"
        if out["complete"][0]
        else "INTERCEPTED"
        if out["pick"][0]
        else "BROKEN UP"
        if out["broken_up"][0]
        else "DROPPED"
        if out["dropped"][0]
        else lost.upper()
    )
    press = bool(out["press"][0])
    jam = (
        "won by the defender"
        if out["jam_good"][0]
        else "lost by the defender"
        if out["jam_poor"][0]
        else "even"
    )
    gap = float(out["sep"][0])
    arrive, throw = float(out["t_arr"][0]), float(out["T"][0])
    look = max(arrive - sim.FIXED["late_look"], throw + sim.FIXED["see_ball"])
    hip = bool(out["hip"][0])
    caption = [
        f"Route: {NAMES[route]}. Coverage: man, {'press' if press else 'off'}"
        f"{', with a free linebacker underneath' if hole else ', nobody underneath'}.",
        f"Cushion at the snap: {out['cushion'][0]:.1f} yd, shaded {'inside' if dr['inside'][0] else 'outside'}."
        + (f" Jam: {jam}." if press else ""),
        f"Ball thrown at {throw:.1f} s, arrives at {arrive:.1f} s, {out['air'][0]:.0f} yd downfield.",
        (
            f"At {look:.1f} s the defender can see the ball and turns to play it."
            if hip
            else f"At {look:.1f} s the defender cannot see the ball: runs at the receiver, can only play the hands."
        ),
        f"Gap to the nearest defender as the ball arrives: {gap:.1f} yd. Ball {out['miss'][0]:.1f} yd from the receiver.",
    ]
    if hole and out["hole_play"][0]:
        caption.append("The linebacker made the play on the ball.")
    text = [f"{NAMES[route]}: {end}"] + ["  " + c for c in caption]
    for f in frames[::8]:
        row = "  ".join(f"{m.upper()} ({f[m][0][0]:5.1f},{f[m][0][1]:5.1f})" for m in men)
        text.append(f"  t={f['t']:.2f}  {row}  gap {np.hypot(*(f['r'][0] - f['d'][0])):.1f}")
    play = dict(
        name=f"{NAMES[route]} vs {'press' if press else 'off'} man",
        frames=np.rint(xy * 100).astype(int).tolist(),
        ball=[round(float(v), 2) for v in ball],
        box=[round(float(v), 1) for v in (x0, x1, y0, y1)],
        throw=round(throw, 2),
        arrive=round(arrive, 2),
        caption=caption,
        outcome=f"{end.capitalize()}. Gap {gap:.1f} yd.",
        end=end,
    )
    return play, text


def main() -> None:
    t = json.loads((OUT / "tune.json").read_text())
    knobs = json.loads((DIR / "thrown_closest.json").read_text())
    share = json.loads((V1_OUT / "tune.json").read_text())["mix"]
    mix = np.array([share[r] for r in sim.ROUTES])
    g = np.random.default_rng(SEED)
    plays, text = [], []
    for i in range(N_PLAYS):
        route = sim.ROUTES[g.choice(len(sim.ROUTES), p=mix / mix.sum())]
        route = "drag" if i == 0 else route
        play, lines = one_play(route, SEED + 1 + i, knobs, t, press=i == 1)
        plays.append(play)
        text += [f"\nPlay {i + 1}"] + lines
    data = dict(
        build=BUILD,
        step=sim.FIXED["dt"],
        qb=sim.FIXED["qb"],
        sideline=sim.FIXED["sideline"] - 0.5,
        plays=plays,
    )
    html = (HERE / "viewer_template_v2.html").read_text(encoding="utf-8")
    assert html.count("/*DATA*/null") == 1
    said = "Six plays, none picked by hand."
    assert html.count(said) == 1
    html = html.replace(
        said, "Six plays: a drag and a press play were asked for, the rest drawn at real shares."
    )
    html = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    (HERE / "viewer_v21.html").write_text(html, encoding="utf-8", newline="\n")
    (HERE / "positions_v21.txt").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(text))
    print("page kB", (HERE / "viewer_v21.html").stat().st_size // 1024)


if __name__ == "__main__":
    main()
