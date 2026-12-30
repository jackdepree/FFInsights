"""The picture gate (RULES_V1_9.md), then each of its rules off. Run: python gate.py"""

from __future__ import annotations

from math import floor, hypot
from multiprocessing import Pool
from statistics import mean, median
from time import perf_counter

import world
from back import KINDS, run_play
from world import FRONT, LINEMEN, T_HANDOFF, draws

GATE_SEED, COMPARE_SEED, N = 8210, 8401, 3000
WORKERS = 4
ON = dict(LAST_LINE=False, COME_OFF=True, LAST_MAN=True, FAR_CUT=True)
OFF = {"last": dict(LAST_MAN=False), "far": dict(FAR_CUT=False), "both": dict(LAST_MAN=False, FAR_CUT=False),
       "v18": dict(LAST_LINE=True, LAST_MAN=False, FAR_CUT=False)}
GROUP = dict(NT="linemen", DT="linemen", LE="linemen", RE="linemen", LLB="inside LB", MLB="inside LB", RLB="inside LB",
             LCB="corner", RCB="corner", NB="corner", FS="safety", S2="safety", SS="safety")
# who makes the tackle in real runs: linemen with edge, inside LB, corner, safety (REAL_RUNS.md)
GAINS = (("<=0", -99, 0, (60, 21, 8, 10)), ("1-2", 1, 2, (61, 21, 8, 10)), ("3-4", 3, 4, (56, 22, 8, 13)),
         ("5-9", 5, 9, (38, 26, 14, 23)), ("10-19", 10, 19, (15, 15, 20, 49)), ("20-29", 20, 29, (7, 8, 27, 57)))
SHARE = {6: 0.45, 7: 0.40, 8: 0.15}  # real shares of these three boxes
REAL = {6: (14.5, 4), 7: (16.7, 3), 8: (20.0, 3)}  # stuffed %, median yd (REAL_RUNS.md)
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
        self.got: set = set()  # climbers who have got hold of their linebacker
        self.climbers = 0

    def __call__(self, play, back):
        men = play.men
        self.defenders = sum(not m.offense for m in men.values())
        self.deep5 = self.deep5 or men["RB"].y >= 5.0
        self.climbers = len(play.climb)
        self.got.update(b for b, lb in play.climb.items() if lb in men[b].on)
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
    for name, value in {**ON, **OFF.get(off, {})}.items():
        setattr(world, name, value)
    w = Watch()
    run = mix(i)[0]
    play, back = run_play(*mix(i), draws(GATE_SEED, i), "smart", w)
    hit = None
    if play.first_hit:
        y, n, how = play.first_hit
        kind = how
        if how == "never blocked" and n not in play.assigned:
            kind = "extra box man" if n in FRONT or n in play.backers else "unassigned safety or corner"
        elif how in ("never blocked", "left by his blocker"):
            kind = "missed or late"
        hit = (y, how, play.men[n].role in SECOND_LEVEL, kind)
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
        who=GROUP[play.end.split(":")[1]] if play.end.startswith("tackle") else "none", got=len(w.got), climbers=w.climbers, extras=play.extras, fast=w.fast, jams=sorted(w.jammed), moved=w.moved or [], climbs=play.climb_depth,
        still=len(w.still), defenders=w.defenders, what=what, filled=bool(w.filled), deep5=w.deep5, hit=hit,
    )


def plays(off: str = "", workers: int = WORKERS, n: int = N) -> list:
    jobs = [(i, off) for i in range(n)]
    if workers == 1:
        return [one(j) for j in jobs]
    with Pool(workers) as pool:
        return pool.map(one, jobs, chunksize=20)


def whole(y: float) -> int:
    """Lab yards as a real run would be recorded."""
    return floor(y + 0.5)


def weigh(got: list) -> list:
    """A weight for each play: its box's real share, split over that box's plays."""
    n = {b: sum(p["box"] == b for p in got) for b in SHARE}
    return [SHARE[p["box"]] / n[p["box"]] for p in got]


def share(got: list, test) -> float:
    """The weighted share of ``got`` that passes ``test``."""
    w = weigh(got)
    return sum(wi for wi, p in zip(w, got, strict=True) if test(p)) / sum(w)


def wmedian(got: list, value) -> float:
    pairs = sorted((value(p), w) for p, w in zip(got, weigh(got), strict=True))
    half, run = sum(w for _, w in pairs) / 2, 0.0
    for v, w in pairs:
        run += w
        if run >= half - 1e-12:
            return v
    return pairs[-1][0]


def summary(got: list) -> dict:
    """Overall (weighted) and per-box run results."""
    out = dict(
        stuffed=share(got, lambda p: whole(p["yards"]) <= 0), five=share(got, lambda p: whole(p["yards"]) >= 5),
        ten=share(got, lambda p: whole(p["yards"]) >= 10), thirty=share(got, lambda p: whole(p["yards"]) >= 30),
        median=wmedian(got, lambda p: whole(p["yards"])),
    )
    for b in SHARE:
        y = [whole(p["yards"]) for p in got if p["box"] == b]
        out[f"stuffed{b}"] = mean(v <= 0 for v in y)
        out[f"median{b}"] = median(y)
        out[f"thirty{b}"] = mean(v >= 30 for v in y)
    for at in (5, 10):
        past = [p for p in got if whole(p["yards"]) >= at]
        out[f"after{at}"] = share(past, lambda p, at=at: whole(p["yards"]) < at + 5)
    out["climb"] = sum(p["got"] for p in got) / sum(p["climbers"] for p in got)
    zone = [p for p in got if p["run"] == "zone" and p["what"]]
    out["cut"] = share(zone, lambda p: p["what"] == "cut back")
    hits = [p for p in got if p["hit"]]
    out["behind"] = share(hits, lambda p: p["hit"][0] <= 0)
    out["free"] = share(hits, lambda p: p["hit"][2] and p["hit"][1] == "never blocked")
    return out


def gate() -> None:
    start = perf_counter()
    got = plays()
    took = perf_counter() - start
    d1 = [p["d1"] for p in got if p["d1"] is not None]
    d2 = [p["d2"] for p in got if p["d2"] is not None]
    fill = [v for p in got for v in p["fill"]]
    moved = [v for p in got for v in p["moved"]]
    climbs = [v for p in got for v in p["climbs"]]
    s = summary(got)
    rows = [
        ("G1 linemen depth at 1.0 s (yd)", mean(d1), -0.2, 1.5),
        ("G2 linemen depth at 2.0 s (yd)", mean(d2), 0.5, 3.5),
        ("G3 linebacker starts to fill (s), not a test", median(fill), 0.35, 0.9),
        ("G5 man-steps over top speed", sum(p["fast"] for p in got), 0, 0),
        ("G6 plays with a jammed free defender", mean(bool(p["jams"]) for p in got), 0.0, 0.05),
        ("G8 front-side lineman moved back, median (yd)", median(moved), 1.0, 3.0),
        ("G9 climber meets linebacker, median depth (yd)", median(climbs), 3.0, 5.0),
    ]
    rows += [(f"stuffed, box of {b} (real {REAL[b][0]}%)", 100 * s[f"stuffed{b}"], REAL[b][0] - 5, REAL[b][0] + 5) for b in SHARE]
    rows += [(f"median yd, box of {b} (real {REAL[b][1]})", s[f"median{b}"], REAL[b][1] - 1, REAL[b][1] + 1) for b in SHARE]
    rows += [
        ("5+ yards, overall % (real 37)", 100 * s["five"], 31.0, 43.0),
        ("10+ yards, overall % (real 11.5)", 100 * s["ten"], 7.5, 15.5),
        ("30+ yards, overall % (real 1.2)", 100 * s["thirty"], 0.0, 3.0),
        ("after 5 yd, down within 5 more % (real 69)", 100 * s["after5"], 59.0, 79.0),
        ("after 10 yd, down within 5 more % (real 55)", 100 * s["after10"], 43.0, 67.0),
    ]
    print(f"\ngate: seed {GATE_SEED}, {N} plays ({N // 3} a box), press 5.5 yd/s")
    passed = 0
    for name, value, lo, hi in rows:
        ok = lo - 1e-9 <= value <= hi + 1e-9
        test = "not a test" not in name
        passed += ok and test
        print(f"{name:48} {value:7.3f}  range {lo:g} to {hi:g}  {('PASS' if ok else 'FAIL') if test else '----'}")
    print(f"passed {passed} of 17")
    line = [p["line"] for p in got if p["line"]]
    print(f"overall (weighted): stuffed {s['stuffed']:.1%}  median {s['median']}  5+ {s['five']:.1%}  10+ {s['ten']:.1%}  30+ {s['thirty']:.1%}")
    print(f"by box 30+: " + "  ".join(f"{b}: {s[f'thirty{b}']:.1%}" for b in SHARE))
    print(f"climbers who get hold {s['climb']:.0%}; blockers a box " + "  ".join(
        f"{b}: {6 + mean(p['extras'] for p in got if p['box'] == b):.2f}" for b in SHARE))
    print(f"reached the line {len(line) / N:.1%}; {N / took:.0f} plays a second on {WORKERS} processes")
    beside(got)
    tacklers(got)
    print(f"unblocked and under 0.5 yd/s for over 1 s: {sum(p['still'] for p in got) / sum(p['defenders'] for p in got):.1%}")
    for run in ("gap", "zone"):
        w = [p for p in got if p["run"] == run and p["what"]]
        print(f"choice, {run:4}: " + "  ".join(
            f"{k} {share(w, lambda p, k=k: p['what'] == k):4.0%}" for k in ("front side", "cut back", "shoulder", "bounce")))


def beside(got: list) -> None:
    """Next to the CEO's timed runs: reported, not gated. Lab shares are weighted by real box shares."""
    with_line = [p for p in got if p["line"]]
    hits = [p for p in got if p["hit"]]
    print(f"\nbeside the CEO's runs           lab        CEO")
    print(f"handoff (s)                  {T_HANDOFF:7.2f}       0.86")
    print(f"snap to line, median (s)     {wmedian(with_line, lambda p: p['line']):7.2f}       2.04")
    print(f"first hit, median (yd)       {wmedian(hits, lambda p: p['hit'][0]):7.2f}       1.0")
    print(f"first hit at or behind line  {share(hits, lambda p: p['hit'][0] <= 0):7.0%}       33%")
    print(f"second level, never got hold {share(hits, lambda p: p['hit'][2] and p['hit'][1] == 'never blocked'):7.0%}       16%")
    print("who made the first hit, overall and by box:")
    for kind in ("extra box man", "unassigned safety or corner", "missed or late", "beat a block", "still blocked"):
        by = "  ".join(f"{b}: {mean(p['hit'][3] == kind for p in hits if p['box'] == b):4.0%}" for b in SHARE)
        print(f"  {kind:28} {share(hits, lambda p, k=kind: p['hit'][3] == k):5.0%}    {by}")


def tacklers(got: list) -> None:
    print("\nwho tackles, by gain: lab / real (linemen with edge, inside LB, corner, safety)")
    for label, lo, hi, real in GAINS:
        r = [p for p in got if lo <= whole(p["yards"]) <= hi]
        if r:
            print(f"  {label:6} n {len(r):4}  " + "  ".join(
                f"{share(r, lambda p, g=g: p['who'] == g):4.0%} / {v}%"
                for g, v in zip(("linemen", "inside LB", "corner", "safety"), real, strict=True)))


def switches() -> None:
    print(f"\nswitches off one at a time, seed {GATE_SEED}, same luck (v1.8 is as it was)")
    keys = ["stuffed6", "stuffed7", "stuffed8", "median6", "median7", "median8", "five", "ten", "thirty", "after5", "after10"]
    print(f"{'':12}" + "".join(f"{k:>9}" for k in keys))
    base = None
    for label, off in (("all on", ""), ("last off", "last"), ("far off", "far"), ("both off", "both"), ("as 1.8", "v18")):
        got = plays(off)
        s = summary(got)
        print(f"{label:12}" + "".join(f"{s[k]:9.0f}" if k.startswith("median") else f"{s[k]:9.1%}" for k in keys))
        if base is None:
            base = got
            continue
        for name, test in (("stuffed", lambda p: whole(p["yards"]) <= 0), ("30+", lambda p: whole(p["yards"]) >= 30)):
            d = [test(o) - test(b) for o, b in zip(got, base, strict=True)]
            se = (sum((v - mean(d)) ** 2 for v in d) / (len(d) - 1) / len(d)) ** 0.5
            print(f"    minus all on, {name}: {mean(d):+.1%} (95% {mean(d) - 1.96 * se:+.1%} to {mean(d) + 1.96 * se:+.1%})")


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
