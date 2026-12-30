"""Why a loose back is not caught (version 1.8 trace). Run: python trace18.py  (1.7 rules, its gate seed)."""

from __future__ import annotations

from collections import Counter
from math import acos, degrees, hypot
from multiprocessing import Pool
from statistics import mean, median

import gate
from back import run_play
from world import DT, draws, intercept

SEED = 8208
GROUP = dict(NT="linemen", DT="linemen", LE="linemen", RE="linemen", LLB="inside LB", MLB="inside LB", RLB="inside LB",
             LCB="corner", RCB="corner", NB="corner", FS="safety", S2="safety", SS="safety")


def could_reach(d, back, top: float) -> bool:
    """Running perfectly, could he get within a yard before the back, going straight on, is 30 yards downfield?"""
    speed = hypot(back.vx, back.vy)
    vx, vy = back.vx / (speed + 1e-9) * back.top, back.vy / (speed + 1e-9) * back.top
    end = (30.0 - back.y) / max(vy, 3.0)
    tau = 0.0
    while tau <= end:
        cover = d.speed * min(tau, 0.4) + top * max(tau - 0.4, 0.0)
        if hypot(back.x + vx * tau - d.x, back.y + vy * tau - d.y) - 1.0 <= cover:
            return True
        tau += 0.1
    return False


def one(i: int) -> dict:
    state: dict = {"at5": None, "men": {}, "breaks": [], "seen": 0, "lunged": 0, "tries": []}

    def watch(play, _):
        men, back = play.men, play.men["RB"]
        new = [("broke", t, n) for t, n, _h in play.broken[state["seen"] :]]
        new += [("lunge", t, n) for t, n in play.lunges[state["lunged"] :]]
        state["seen"], state["lunged"] = len(play.broken), len(play.lunges)
        for kind, t, n in new:
            free = [(hypot(m.x - back.x, m.y - back.y), name) for name, m in men.items()
                    if not m.offense and name != n and not m.on]
            state["breaks"].append(dict(t=play.t, kind=kind, who=n, y=back.y, near=min(free)[0] if free else 99.0))
            if state["at5"] is not None:
                state["tries"].append(n)
        if state["at5"] is None:
            if back.y < 5.0 or play.end:
                return
            state["at5"] = play.t
            for n, m in men.items():
                if m.offense:
                    continue
                gx, gy = intercept(m, back.x, back.y, back.vx, back.vy)
                hx, hy = gx - m.x, gy - m.y
                off = 0.0
                if m.speed > 1.0:
                    c = (m.vx * hx + m.vy * hy) / (m.speed * hypot(hx, hy) + 1e-9)
                    off = degrees(acos(max(-1.0, min(1.0, c))))
                state["men"][n] = dict(
                    dist=hypot(m.x - back.x, m.y - back.y), off=off, moving=m.speed > 1.0, held=bool(m.on),
                    ahead=m.y > back.y, reach=could_reach(m, back, m.top), low=9e9, jam=0, slow=0, blind=0, steps=0)
            return
        for n, s in state["men"].items():
            m = men[n]
            d = hypot(m.x - back.x, m.y - back.y)
            s["low"] = min(s["low"], d)
            if m.on or play.t < m.cool:
                continue
            s["steps"] += 1
            s["blind"] += n in play.blind
            gx, gy = m.goal[0] - m.x, m.goal[1] - m.y
            far = hypot(gx, gy)
            jam = m.speed < 0.75 * m.top and any(
                o is not m and o.name != "QB" and hypot(o.x - m.x, o.y - m.y) < 1.0
                and ((o.x - m.x) * gx + (o.y - m.y) * gy) / (hypot(o.x - m.x, o.y - m.y) * far + 1e-9) > 0.5
                for o in men.values())
            s["jam"] += jam
            s["slow"] += (not jam) and m.speed < 0.5 * m.top and s["steps"] > 10

    run, box = gate.mix(i)
    play, _ = run_play(run, box, draws(SEED, i), "smart", watch)
    yards = gate.whole(play.yards)
    who = play.end.split(":")[1] if play.end.startswith("tackle") else None
    # the next try after a broken tackle or a missed lunge
    end_t = play.t
    for k, b in enumerate(state["breaks"]):
        later = [x["t"] for x in state["breaks"][k + 1 :] if x["who"] != b["who"]]
        if who and who != b["who"]:
            later.append(end_t)
        b["next"] = min(later) - b["t"] if later else None
        b["gained"] = play.yards - b["y"]
    return dict(box=box, yards=yards, group=GROUP[who] if who else "none", at5=state["at5"], men=state["men"],
                tries=state["tries"], breaks=state["breaks"])


def why(p: dict) -> str:
    """One cause for a run of 30+, from the man who had the best chance."""
    if p["tries"]:
        return "got there and missed"
    able = [s for s in p["men"].values() if s["reach"]]
    if not able:
        return "nobody close enough"
    free = [s for s in able if not s["held"]]
    if not free:
        return "only blocked men were close enough"
    s = min(free, key=lambda s: s["low"])
    if s["low"] < 1.0:
        return "within a yard, no try"
    if s["jam"] * DT >= 0.25:
        return "stuck on a body"
    if s["slow"] * DT >= 0.5:
        return "stopped chasing"
    return "bad angle"


def main() -> None:
    with Pool(4) as pool:
        got = pool.map(one, range(gate.N), chunksize=20)
    w = gate.weigh(got)

    def share(rows, test):
        return sum(wi for wi, p in rows if test(p)) / sum(wi for wi, p in rows)

    rows = list(zip(w, got, strict=True))
    print("who makes the tackle, by gain (weighted by real box shares)")
    print(f"{'gain':>6} {'runs':>5} {'linemen':>8} {'in LB':>6} {'corner':>7} {'safety':>7} {'none':>5}")
    for label, lo, hi in (("<=0", -99, 0), ("1-2", 1, 2), ("3-4", 3, 4), ("5-9", 5, 9), ("10-19", 10, 19),
                          ("20-29", 20, 29), ("30+", 30, 99)):
        r = [(a, p) for a, p in rows if lo <= p["yards"] <= hi]
        if r:
            print(f"{label:>6} {len(r):5} " + " ".join(
                f"{share(r, lambda p, g=g: p['group'] == g):{n}.0%}"
                for g, n in (("linemen", 8), ("inside LB", 6), ("corner", 7), ("safety", 7), ("none", 5))))
    print("\nends within the next 5 yards (real: 69, 55, 48, 36%)")
    for at in (5, 10, 15, 20):
        r = [(a, p) for a, p in rows if p["yards"] >= at]
        print(f"  from {at:2}: {share(r, lambda p, at=at: p['yards'] < at + 5):.0%}  ({len(r)} runs)")

    gone = [(a, p) for a, p in rows if p["yards"] >= 30]
    loose = [(a, p) for a, p in gone if p["at5"] is not None]
    print(f"\nruns of 30+: {len(gone)}. Why nobody caught him:")
    for k, v in Counter(why(p) for _, p in loose).most_common():
        print(f"  {k:36} {share(loose, lambda p, k=k: why(p) == k):5.0%}")
    print(f"  a free man ever within a yard after 5: {share(loose, lambda p: any(s['low'] < 1 and not s['held'] for s in p['men'].values())):.0%}")
    print("\neach defender when the back crosses 5, on those runs")
    print(f"{'group':>10} {'held':>5} {'yd away':>8} {'ahead':>6} {'deg off the cut-off line':>25} {'could reach':>12} {'closest':>8} {'blind':>6}")
    for g in ("linemen", "inside LB", "corner", "safety"):
        s = [s for _, p in loose for n, s in p["men"].items() if GROUP[n] == g]
        free = [x for x in s if not x["held"]]
        print(f"{g:>10} {mean(x['held'] for x in s):5.0%} {median(x['dist'] for x in free):8.1f} {mean(x['ahead'] for x in free):6.0%}"
              f" {median(x['off'] for x in free if x['moving']):25.0f} {mean(x['reach'] for x in free):12.0%}"
              f" {median(x['low'] for x in free):8.1f} {sum(x['blind'] for x in free) / max(1, sum(x['steps'] for x in free)):6.0%}")
    breaks = [b for p in got for b in p["breaks"]]
    print(f"\nafter a broken tackle or a missed lunge ({len(breaks)} of them)")
    for kind in ("broke", "lunge"):
        b = [x for x in breaks if x["kind"] == kind]
        nxt = [x["next"] for x in b if x["next"] is not None]
        print(f"  {kind:6} n {len(b):4}: nearest other free man {median(x['near'] for x in b):.1f} yd; another man gets a try {len(nxt) / len(b):.0%},"
              f" after median {median(nxt):.2f} s; gains {median(x['gained'] for x in b):.1f} yd more (median)")


if __name__ == "__main__":
    main()
