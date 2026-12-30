"""The picture gate (RULES.md) and the back comparison (bet I1831). Run: python gate.py"""

from __future__ import annotations

from math import hypot
from statistics import mean, median

from back import KINDS, run_play
from world import LINEMEN, draws

GATE_SEED, COMPARE_SEED, N = 8201, 8401, 1000


def mix(i: int) -> tuple[str, int]:
    """Both runs and boxes of 6, 7 and 8 in equal shares."""
    return ("zone", "gap")[i % 2], 6 + i % 3


class Watch:
    """What the gate measures, read off one play as it runs."""

    def __init__(self):
        self.depth: dict = {}
        self.fill: dict = {}
        self.fast = 0
        self.stuck: dict = {}
        self.jammed: set = set()

    def __call__(self, play, _back):
        men = play.men
        if play.t in (1.0, 2.0) and not play.end:
            self.depth[play.t] = mean(men[n].y for n in LINEMEN)
        for n in play.backers:
            if n not in self.fill and men[n].vy < -2.0:
                self.fill[n] = play.t
        for n, m in men.items():
            self.fast += m.speed > m.top + 0.01
            if m.offense:
                continue
            jam = False
            gx, gy = m.goal[0] - m.x, m.goal[1] - m.y
            far = hypot(gx, gy)
            if not m.on and play.t >= 0.6 and play.t >= m.cool and far > 2.0 and m.speed < 1.5:
                for o in men.values():
                    dx, dy = o.x - m.x, o.y - m.y
                    d = hypot(dx, dy)
                    if o is not m and o.name != "QB" and d < 1.0 and (dx * gx + dy * gy) / (d * far + 1e-9) > 0.5:
                        jam = True
                        break
            self.stuck[n] = self.stuck.get(n, 0) + 1 if jam else 0
            if self.stuck[n] * 0.05 > 1.0:
                self.jammed.add(n)


def gate() -> None:
    d1, d2, fill, line, fast, jams = [], [], [], [], 0, 0
    who: dict = {}
    yards = []
    for i in range(N):
        w = Watch()
        play, _ = run_play(*mix(i), draws(GATE_SEED, i), "smart", w)
        d1 += [w.depth[1.0]] if 1.0 in w.depth else []
        d2 += [w.depth[2.0]] if 2.0 in w.depth else []
        fill += [w.fill.get(n, 99.0) for n in play.backers]
        line += [play.line_time] if play.line_time else []
        fast += w.fast
        jams += bool(w.jammed)
        for n in w.jammed:
            who[n] = who.get(n, 0) + 1
        yards.append(play.yards)
    rows = [
        ("G1 linemen depth at 1.0 s (yd)", mean(d1), -0.2, 1.5, len(d1)),
        ("G2 linemen depth at 2.0 s (yd)", mean(d2), 0.5, 3.5, len(d2)),
        ("G3 linebacker starts to fill, median (s)", median(fill), 0.35, 0.9, len(fill)),
        ("G4 back reaches the line, median (s)", median(line), 1.4, 2.4, len(line)),
        ("G5 man-steps over top speed", fast, 0, 0, N),
        ("G6 plays with a jammed free defender", jams / N, 0.0, 0.05, N),
    ]
    print(f"gate: seed {GATE_SEED}, {N} plays")
    for name, value, lo, hi, n in rows:
        print(f"{name:44} {value:7.3f}  range {lo} to {hi}  n {n:5}  {'PASS' if lo <= value <= hi else 'FAIL'}")
    print("jammed by man:", who)
    print(f"reached the line in {len(line) / N:.0%} of plays; 30+ yards {mean(y >= 30 for y in yards):.0%}")


def compare() -> None:
    got: dict = {k: [] for k in KINDS}
    for i in range(N):
        dice = draws(COMPARE_SEED, i)
        for k in KINDS:
            play, _ = run_play(*mix(i), dice, k)
            got[k].append(play.yards)
    print(f"\nbacks: seed {COMPARE_SEED}, {N} plays, same blocking and dice (lab yards, not NFL yards)")
    for k in KINDS:
        y = got[k]
        print(f"{k:7} mean {mean(y):5.2f}  median {median(y):5.2f}  stuffed {mean(v <= 0 for v in y):4.0%}"
              f"  4+ {mean(v >= 4 for v in y):4.0%}  10+ {mean(v >= 10 for v in y):4.0%}")
    m = {k: mean(v) for k, v in got.items()}
    share = (m["smart"] - m["random"]) / (m["all"] - m["random"])
    print(f"I1831: (smart - random) / (sees everything - random) = {share:.2f}")


if __name__ == "__main__":
    gate()
    compare()
