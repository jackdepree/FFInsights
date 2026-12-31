"""Write viewer_run_v22.html (six plays, seed 8313) and positions_v22.txt. Run: python page.py"""

from __future__ import annotations

import json
from math import hypot
from pathlib import Path

from back import run_play
from gate import mix
from world import T_HANDOFF, draws

HERE = Path(__file__).parent
BUILD, SEED, N_PLAYS = "run-v2.2", 8313, 6
AT = (0.5, 1.0, 1.5, 2.5, 3.0)
SWAP = dict(LT="RT", RT="LT", LG="RG", RG="LG", LE="RE", RE="LE", LLB="RLB", RLB="LLB", WL="WR", WR="WL", LCB="RCB", RCB="LCB")
WORDS = dict(
    LT="left tackle", LG="left guard", C="center", RG="right guard", RT="right tackle", TE="tight end",
    LE="left end", NT="nose tackle", DT="defensive tackle", RE="right end", LLB="left linebacker",
    MLB="middle linebacker", RLB="right linebacker", SS="down safety", FS="deep safety", RB="back",
    WL="left receiver", WR="right receiver", SL="slot receiver", LCB="left corner", RCB="right corner",
    NB="slot defender", S2="second safety", TE2="second tight end", FB="fullback",
)
RUNS = dict(zone="Inside zone", gap="Gap run, guard pulls")


def one_play(i: int) -> tuple[dict, list]:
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

    play, back = run_play(run, box, dice, "smart", keep)
    free = [WORDS[seen_as(n)] for n, m in play.men.items() if not m.offense and n not in play.assigned]
    side = "left" if dice["mirror"] else "right"
    notes = [
        f"Called: {RUNS[run].lower()}, to the {side}.",
        f"Blockers: {6 + play.extras}" + ["", " (a second tight end for a receiver)",
                                          " (a second tight end and a fullback for two receivers)"][play.extras] + ".",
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
    elif play.end != "drawn":
        how = dict(gone="Into the open, past 30 yards", time="Still up at 8 seconds").get(play.end, "Out of bounds")
    if play.end == "drawn":
        notes.append(f"{play.t:.1f} s: he reaches 5 yards and the play stops here. The {yards:.0f}-yard gain was drawn "
                     "from real runs of 5+ yards, not played.")
    notes.sort(key=lambda s: float(s.split(" s:")[0]) if " s:" in s[:8] else -1)
    out = dict(
        run=RUNS[run], box=box, names=[seen_as(n) for n in play.men],
        offense=[m.offense for m in play.men.values()], frames=frames, caption=notes,
        outcome=f"Past 5 yards: {yards:.0f} yards, drawn from real runs." if play.end == "drawn" else f"{how}, {yards:.1f} yards.",
    )
    return out, shots


def main() -> None:
    plays, text = [], []
    for i in range(N_PLAYS):
        play, shots = one_play(i)
        text.append(f"\nPlay {i + 1}: {play['run']}, box {play['box']}. {play['outcome']}")
        text += ["  " + c for c in play["caption"]]
        for t, rows in shots:
            text.append(f"  t = {t:.2f} s  (name x, depth; speed; * = locked with)")
            back = next(r for r in rows if r[0] == "RB")
            for name, x, y, speed, on in rows:
                near = f"  {hypot(x - back[1], y - back[2]):4.1f} from back" if name != "RB" else ""
                text.append(f"    {name:4} {x:6.1f} {y:6.1f}  {speed:4.1f} yd/s {'* ' + ','.join(on) if on else '':14}{near}")
        plays.append(play)
    data = dict(build=BUILD, step=0.05, handoff=T_HANDOFF, plays=plays)
    html = (HERE / "viewer_template.html").read_text(encoding="utf-8")
    assert html.count("/*DATA*/null") == 1
    old = "Invented players, our own rules, not tuned to any real numbers."
    assert html.count(old) == 1
    html = html.replace(old, "Invented players, our own rules. <b>Judge each play only up to 5 yards past the line:</b> "
                             "a run that gets there stops, and its final gain is drawn from real runs, not played.")
    html = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    (HERE / "viewer_run_v22.html").write_text(html, encoding="utf-8", newline="\n")
    (HERE / "positions_v22.txt").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    print("page kB", (HERE / "viewer_run_v22.html").stat().st_size // 1024)
    for p in plays:
        print(p["run"], p["box"], p["outcome"])


if __name__ == "__main__":
    main()
