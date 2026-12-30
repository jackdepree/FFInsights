"""The picture gate (RULES_V1_5.md), then rules 3 and 4 off one at a time. Run: python gate.py"""

from __future__ import annotations

from math import hypot
from multiprocessing import Pool
from statistics import mean, median
from time import perf_counter

import world
from back import KINDS, run_play
from world import FRONT, LINEMEN, T_HANDOFF, draws

GATE_SEED, COMPARE_SEED, N = 8206, 8401, 1000
WORKERS = 4
OFF = {"early": ("EARLY", False), "lb beat": ("LB_BEAT", world.BEAT_RATE)}  # rules 3 and 4
ON = {name: getattr(world, name) for name, _ in OFF.values()}
SECOND_LEVEL = ("lb", "corner", "safety")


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
        self.moved = None
        self.filled = None
        self.doubled = None
        self.pull = None  # the puller's x when the back crosses
        self.slow: dict = {}
        self.still: set = set()
        self.defenders = 0
        self.deep5 = False  # the back has got 5 yards downfield

    def __call__(self, play, back):
        men = play.men
        self.defenders = sum(not m.offense for m in men.values())
        self.deep5 = self.deep5 or men["RB"].y >= 5.0
        if self.pull is None and (play.line_time is not None or play.end):
            self.pull = men["LG"].x if play.pulled else FRONT["RE"][0] - 1.0
        for n, m in men.items():
            if not m.offense:
                self.slow[n] = self.slow.get(n, 0) + 1 if not m.on and m.speed < 0.5 else 0
                if self.slow[n] * 0.05 > 1.0:
                    self.still.add(n)
        if self.moved is None and play.line_time is not None:
            front = ("DT", "RE") if play.run_call == "zone" else ("DT",)
            self.moved = [men[n].y - FRONT[n][1] for n in front]
            self.doubled = men["DT"].y - FRONT["DT"][1]
        if self.filled is None and back.plant_time is not None:
            self.filled = any(abs(men[n].x - play.aim) < 1.5 and men[n].y < 3.5 for n in play.backers)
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


def one(job: tuple) -> dict:
    """Everything the gate needs from one play: plain values, so it can run in another process."""
    i, off = job
    for name, value in ON.items():
        setattr(world, name, value)
    if off:
        setattr(world, *OFF[off])
    w = Watch()
    run = mix(i)[0]
    play, back = run_play(*mix(i), draws(GATE_SEED, i), "smart", w)
    hit = None
    if play.first_hit:
        y, n, how = play.first_hit
        hit = (y, how, play.men[n].role in SECOND_LEVEL)
    what = None
    x = play.line_x if play.line_x is not None else back.target
    if x is not None:
        what = (
            "shoulder" if back.shoulder else "bounce" if abs(x) > 5.2
            else "cut back" if x < (w.pull - 2.5 if run == "gap" else play.aim - 1.5) else "front side"
        )
    return dict(
        run=run, box=play.box, yards=play.yards, line=play.line_time, plant=back.plant_time,
        d1=w.depth.get(1.0), d2=w.depth.get(2.0), fill=[w.fill.get(n, 99.0) for n in play.backers],
        fast=w.fast, jams=sorted(w.jammed), moved=w.moved or [], climbs=play.climb_depth,
        still=len(w.still), defenders=w.defenders, what=what, filled=bool(w.filled), deep5=w.deep5, hit=hit,
    )


def plays(off: str = "", workers: int = WORKERS, n: int = N) -> list:
    jobs = [(i, off) for i in range(n)]
    if workers == 1:
        return [one(j) for j in jobs]
    with Pool(workers) as pool:
        return pool.map(one, jobs, chunksize=20)


def gate() -> None:
    start = perf_counter()
    got = plays()
    took = perf_counter() - start
    d1 = [p["d1"] for p in got if p["d1"] is not None]
    d2 = [p["d2"] for p in got if p["d2"] is not None]
    fill = [v for p in got for v in p["fill"]]
    moved = [v for p in got for v in p["moved"]]
    climbs = [v for p in got for v in p["climbs"]]
    yards = [p["yards"] for p in got]
    line = [p["line"] for p in got if p["line"]]
    plants = [p["plant"] for p in got if p["run"] == "zone" and p["plant"] is not None]
    rows = [
        ("G1 linemen depth at 1.0 s (yd)", mean(d1), -0.2, 1.5, len(d1)),
        ("G2 linemen depth at 2.0 s (yd)", mean(d2), 0.5, 3.5, len(d2)),
        ("G3 linebacker starts to fill, median (s)", median(fill), 0.35, 0.9, len(fill)),
        ("G5 man-steps over top speed", sum(p["fast"] for p in got), 0, 0, N),
        ("G6 plays with a jammed free defender", mean(bool(p["jams"]) for p in got), 0.0, 0.05, N),
        ("G8 front-side lineman moved back, median (yd)", median(moved), 1.0, 3.0, len(moved)),
        ("G9 climber meets linebacker, median depth (yd)", median(climbs), 3.0, 5.0, len(climbs)),
        ("G10 runs of 30 yards or more", mean(y >= 30 for y in yards), 0.0, 0.05, N),
    ]
    print(f"\ngate: seed {GATE_SEED}, {N} plays, press 5.5 yd/s")
    for name, value, lo, hi, n in rows:
        print(f"{name:44} {value:7.3f}  range {lo} to {hi}  n {n:5}  {'PASS' if lo <= value <= hi else 'FAIL'}")
    print(f"reached the line {len(line) / N:.1%} (median {median(line):.2f} s), zone plant median {median(plants):.2f} s")
    print(f"mean {mean(yards):.2f}  median {median(yards):.2f}  stuffed {mean(y <= 0 for y in yards):.1%}"
          f"  10+ {mean(y >= 10 for y in yards):.1%}  30+ {mean(y >= 30 for y in yards):.1%}")
    five = [p["yards"] for p in got if p["deep5"]]
    print(f"got 5 yards deep {len(five) / N:.1%}; of those, 30+ {mean(y >= 30 for y in five):.1%}")
    print(f"{N / took:.0f} plays a second on {WORKERS} processes")
    for box in (6, 7, 8):
        y = [p["yards"] for p in got if p["box"] == box]
        print(f"box of {box}: median {median(y):.2f} yd, mean {mean(y):.2f}, 30+ {mean(v >= 30 for v in y):.1%}  n {len(y)}")
    beside(got)
    print(f"unblocked and under 0.5 yd/s for over 1 s: {sum(p['still'] for p in got) / sum(p['defenders'] for p in got):.1%}")
    for run in ("gap", "zone"):
        for label, only in (("all", False), ("LB fills", True)):
            w = [p["what"] for p in got if p["run"] == run and p["what"] and (p["filled"] or not only)]
            shares = "  ".join(f"{k} {w.count(k) / len(w):4.0%}" for k in ("front side", "cut back", "shoulder", "bounce"))
            print(f"choice, {run:4} {label:8} n {len(w):4}: {shares}")


def beside(got: list) -> None:
    """Next to the CEO's 18 timed runs: reported, not gated."""
    line = [p["line"] for p in got if p["line"]]
    hits = [p["hit"] for p in got if p["hit"]]
    y = [h[0] for h in hits]
    second = [h for h in hits if h[2]]
    print(f"\nbeside the CEO's runs           lab        CEO")
    print(f"handoff (s)                  {T_HANDOFF:7.2f}       0.87 (median 0.81)")
    print(f"snap to line, median (s)     {median(line):7.2f}       2.05 (mean 2.00; lab mean {mean(line):.2f})")
    print(f"first hit, median (yd)       {median(y):7.2f}       1.0")
    print(f"first hit, mean (yd)         {mean(y):7.2f}       1.9")
    print(f"first hit at or behind line  {mean(v <= 0 for v in y):7.0%}       29% (5 of 17)")
    print(f"first hit, second level, beat a block   {sum(h[1] == 'beat a block' for h in second) / len(hits):5.0%}   24% (4 of 17)")
    print(f"first hit, second level, never blocked  {sum(h[1] == 'never blocked' for h in second) / len(hits):5.0%}   18% (3 of 17)")
    for how in ("still blocked", "left by his blocker"):
        print(f"first hit, second level, {how:20} {sum(h[1] == how for h in second) / len(hits):5.0%}")
    print(f"never hit at all {1 - len(hits) / len(got):.0%}; first hit by a lineman {1 - len(second) / len(hits):.0%} of hits")


def switches() -> None:
    print(f"\nrules 3 and 4 off one at a time, seed {GATE_SEED}, same luck")
    print(f"{'':12} {'stuffed':>8} {'30+':>7} {'median':>7} {'mean':>6} {'30+ gap/zone':>14}")
    for label, off in (("all on", ""), ("3 off", "early"), ("4 off", "lb beat")):
        got = plays(off)
        y = [p["yards"] for p in got]
        g, z = ([p["yards"] >= 30 for p in got if p["run"] == r] for r in ("gap", "zone"))
        print(f"{label:12} {mean(v <= 0 for v in y):8.1%} {mean(v >= 30 for v in y):7.1%} {median(y):7.2f} {mean(y):6.2f}"
              f" {mean(g):6.1%}/{mean(z):.1%}")
    base = [p["yards"] for p in plays()]
    for label, off in (("3 off", "early"), ("4 off", "lb beat")):
        other = [p["yards"] for p in plays(off)]
        for name, test in (("30+", lambda v: v >= 30), ("stuffed", lambda v: v <= 0)):
            d = [test(o) - test(b) for o, b in zip(other, base, strict=True)]
            se = (sum((v - mean(d)) ** 2 for v in d) / (len(d) - 1) / len(d)) ** 0.5
            print(f"{label} minus all on, {name}: {mean(d):+.1%} (95% {mean(d) - 1.96 * se:+.1%} to {mean(d) + 1.96 * se:+.1%})")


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
    switches()
