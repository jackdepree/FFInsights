"""Write viewer_v4.html (six plays) and positions_v4.txt. ``python page_v4.py``. Nothing is picked by
hand: each coverage takes the first three plays of one seed."""

from __future__ import annotations

import json
from pathlib import Path

import full
import numpy as np

HERE = Path(__file__).parent
BUILD, SEED = "v4", 9001
ROUTE = dict(out="quick out", deepout="deep out")
QB = (0.0, -7.0)


def one(dr: dict, k: int, man: bool, data: dict, **kw) -> tuple[dict, list[str]]:
    o = full.play({n: v[k : k + 1] for n, v in dr.items()}, man, data, record=True, **kw)
    frames = o["frames"]
    xy = np.array([np.concatenate([f["r"][0], f["d"][0]]) for f in frames])
    ball = o["spot"][0]
    target = int(o["target"][0])
    names = list(full.CONCEPTS)
    concept = names[int(o["concept"][0])]
    routes = [ROUTE.get(full.NAMES[i], full.NAMES[i]) for i in o["routes"][0]]
    route = routes[target]
    by = int(o["by"][0])
    end = (
        "THROWN AWAY"
        if o["away"][0]
        else "CAUGHT"
        if o["complete"][0]
        else "INTERCEPTED"
        if o["pick"][0]
        else "BROKEN UP"
        if o["broken_up"][0]
        else "DROPPED"
        if o["dropped"][0]
        else "OUT OF REACH"
    )
    who = f" by the {full.DEF[by]}" if by >= 0 and end in ("INTERCEPTED", "BROKEN UP") else ""
    throw, arrive, air = float(o["T"][0]), float(o["t_arr"][0]), float(o["air"][0])
    near = float(np.linalg.norm(o["end_d"][0] - o["end_r"][0], axis=-1).min())
    coverage = "Cover 1 (man, one deep safety)" if man else "Cover 3 (zone, three deep)"
    caption = [
        f"{coverage}. Called: {concept}.",
        "Routes: " + ", ".join(f"{m} {r}" for m, r in zip(full.MEN, routes, strict=True)) + ".",
        f"Thrown at {throw:.1f} s to {full.MEN[target]} on the {route}; arrives at {arrive:.1f} s, "
        f"{air:.0f} yd past the line. Room when thrown: {float(o['room'][0]):.1f} yd.",
        f"Nearest defender to him as it arrives: {near:.1f} yd.{' Hands on it' + who + '.' if who else ''}",
    ]
    if o["away"][0]:  # nobody to throw to
        caption[2] = f"Nobody open: thrown away at {throw:.1f} s."
        caption[3] = "No receiver is thrown to."
    labels = list(full.MEN) + [d.rstrip("123") for d in full.DEF]
    every = np.concatenate([xy.reshape(-1, 2), ball[None], np.array([QB])])
    y1 = float(max(every[:, 1].max() + 2, 16.0))
    play = dict(
        name=f"{'Cover 1' if man else 'Cover 3'}: {'thrown away' if o['away'][0] else route}",
        frames=np.rint(xy.reshape(len(frames), -1) * 100).astype(int).tolist(),
        labels=labels,
        target=target,
        ball=[round(float(v), 2) for v in ball],
        box=[-28.0, 28.0, -10.0, round(y1, 1)],
        throw=round(throw, 2),
        arrive=round(arrive, 2),
        caption=caption,
        outcome=f"{end.capitalize()}{who}.",
        end=end,
    )
    text = [f"{play['name']}: {end}{who}"] + ["  " + c for c in caption]
    for f in frames[::10] + [frames[-1]]:
        men = "  ".join(f"{m} ({p[0]:5.1f},{p[1]:5.1f})" for m, p in zip(full.MEN, f["r"][0], strict=True))
        dfd = "  ".join(f"{m} ({p[0]:5.1f},{p[1]:5.1f})" for m, p in zip(full.DEF, f["d"][0], strict=True))
        text += [f"  t={f['t']:.2f}  {men}", f"          {dfd}"]
    return play, text


def main() -> None:
    data = full.inputs()
    plays, text = [], []
    for c, man in enumerate((True, False)):
        dr = full.draws(3, SEED + c)
        for k in range(3):
            play, lines = one(dr, k, man, data)
            plays.append(play)
            text += [f"\nPlay {len(plays)}"] + lines
    out = dict(build=BUILD, step=full.DT, sideline=full.FIELD, qbs=[QB] * 6, plays=plays)
    html = (HERE / "viewer_template_v4.html").read_text(encoding="utf-8")
    assert html.count("/*DATA*/null") == 1
    html = html.replace("/*DATA*/null", json.dumps(out, separators=(",", ":")))
    (HERE / "viewer_v4.html").write_text(html, encoding="utf-8", newline="\n")
    (HERE / "positions_v4.txt").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    for p in plays:
        print(p["name"], "|", p["outcome"])
        for c in p["caption"]:
            print("   ", c)
    print("page kB", (HERE / "viewer_v4.html").stat().st_size // 1024)


if __name__ == "__main__":
    main()
