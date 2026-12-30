"""Write viewer_run_v14.html (six plays at both speeds, seed 8305) and positions_v14.txt. Run: python page.py"""

from __future__ import annotations

import json
from math import hypot
from pathlib import Path

import numpy as np
from back import SPEEDS, run_play
from gate import mix
from world import SAFETIES, assignments, draws

HERE = Path(__file__).parent
BUILD, SEED, N_PLAYS = "run-v1.4", 8305, 6
AT = (0.5, 1.0, 1.5, 2.5, 3.0)
SWAP = dict(LT="RT", RT="LT", LG="RG", RG="LG", LE="RE", RE="LE", LLB="RLB", RLB="LLB", WL="WR", WR="WL", LCB="RCB", RCB="LCB")
WORDS = dict(
    LT="left tackle", LG="left guard", C="center", RG="right guard", RT="right tackle", TE="tight end",
    LE="left end", NT="nose tackle", DT="defensive tackle", RE="right end", LLB="left linebacker",
    MLB="middle linebacker", RLB="right linebacker", SS="down safety", FS="deep safety", RB="back",
    WL="left receiver", WR="right receiver", SL="slot receiver", LCB="left corner", RCB="right corner",
    NB="slot defender", S2="second safety",
)
RUNS = dict(zone="Inside zone", gap="Gap run, guard pulls")


def one_play(i: int, press: float) -> tuple[dict, list]:
    run, box = mix(i)
    dice = draws(SEED, i)
    flip = -1 if dice["mirror"] else 1
    frames, shots = [], []

    def seen_as(n: str) -> str:
        return SWAP.get(n, n) if dice["mirror"] else n

    def keep(play, back):
        xy = [v for m in play.men.values() for v in (round(flip * m.x * 100), round(m.y * 100))]
        names = list(play.men)
        links = [[names.index(d), names.index(b)] for d, m in play.men.items() if not m.offense for b in m.on]
        aim = None if back.target is None else round(flip * back.target * 100)
        frames.append([xy, links, aim])
        ends = bool(play.end) and (not shots or shots[-1][0] != play.t)
        if any(abs(play.t - a) < 1e-6 for a in AT) or ends:
            rows = [(seen_as(n), flip * m.x, m.y, m.speed, [seen_as(o) for o in m.on]) for n, m in play.men.items()]
            shots.append((play.t, rows))

    play, back = run_play(run, box, dice, "smart", keep, press)
    taken = assignments(run, box)[0].values()
    free = [WORDS[seen_as(n)] for n in (*play.unblocked, *SAFETIES) if n in play.men and n not in taken]
    side = "left" if dice["mirror"] else "right"
    notes = [
        f"Called: {RUNS[run].lower()}, to the {side}.",
        f"Box of {box}. Nobody is assigned to: {', '.join(free) or 'nobody'}.",
    ]
    if back.plant_time is not None:
        notes.append(f"{back.plant_time:.1f} s: the back plants and goes.")
    if back.shoulder:
        notes.append("The back lowered his shoulder.")
    for t, d, held in play.broken:
        notes.append(f"{t:.1f} s: the back stays up through {'an arm from' if held else 'a hit by'} the {WORDS[seen_as(d)]}.")
    for t, d in play.lunges:
        notes.append(f"{t:.1f} s: the {WORDS[seen_as(d)]} lunges at the back and misses.")
    for t, d in play.sheds_log:
        notes.append(f"{t:.1f} s: the {WORDS[seen_as(d)]} beats the block.")
    yards = play.yards
    if play.end.startswith("tackle"):
        how = f"Tackled by the {WORDS[seen_as(play.end.split(':')[1])]}"
    else:
        how = dict(gone="Into the open, past 30 yards", time="Still up at 8 seconds").get(play.end, "Out of bounds")
    notes.sort(key=lambda s: float(s.split(" s:")[0]) if " s:" in s[:8] else -1)
    out = dict(
        run=RUNS[run], box=box, names=[seen_as(n) for n in play.men],
        offense=[m.offense for m in play.men.values()], frames=frames, caption=notes,
        outcome=f"{how}, {yards:.1f} yards.",
    )
    return out, shots


def main() -> None:
    plays, text = [], []
    flips = np.random.default_rng([SEED, 99]).random(N_PLAYS) < 0.5  # which speed is A
    for i in range(N_PLAYS):
        order = SPEEDS[::-1] if flips[i] else SPEEDS
        versions, key = {}, {}
        for label, press in zip("AB", order, strict=True):
            play, shots = one_play(i, press)
            versions[label] = {k: play[k] for k in ("frames", "caption", "outcome")}
            key[label] = press
            text.append(f"\nPlay {i + 1} {label} (press {press}): {play['run']}, box {play['box']}. {play['outcome']}")
            text += ["  " + c for c in play["caption"]]
            for t, rows in shots:
                text.append(f"  t = {t:.2f} s  (name x, depth; speed; * = locked with)")
                back = next(r for r in rows if r[0] == "RB")
                for name, x, y, speed, on in rows:
                    near = f"  {hypot(x - back[1], y - back[2]):4.1f} from back" if name != "RB" else ""
                    text.append(f"    {name:4} {x:6.1f} {y:6.1f}  {speed:4.1f} yd/s {'* ' + ','.join(on) if on else '':14}{near}")
        plays.append(dict({k: play[k] for k in ("run", "box", "names", "offense")}, v=versions, key=key))
    data = dict(build=BUILD, step=0.05, plays=plays)
    html = (HERE / "viewer_template.html").read_text(encoding="utf-8")
    assert html.count("/*DATA*/null") == 1
    html = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    (HERE / "viewer_run_v14.html").write_text(html, encoding="utf-8", newline="\n")
    (HERE / "positions_v14.txt").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    print("page kB", (HERE / "viewer_run_v14.html").stat().st_size // 1024)
    for p in plays:
        print(p["run"], p["box"], {k: f"{p['key'][k]}: {v['outcome']}" for k, v in p["v"].items()})


if __name__ == "__main__":
    main()
