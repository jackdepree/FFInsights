"""Version 2.0 trace of G9 and the stuffed share against a box of 8. Diagnostics only. Run: python trace20.py"""

from __future__ import annotations

from multiprocessing import Pool
from statistics import mean, median

import gate
import world
from back import run_play
from world import draws


def one(job: tuple) -> dict:
    i, early = job
    for name, value in {**gate.ON, "EARLY": early}.items():
        setattr(world, name, value)
    seen: dict = {"meet": [], "count": 0, "first": {}}

    def watch(play, _):
        if len(play.climb_depth) > seen["count"]:
            seen["meet"] += [(play.t, y) for y in play.climb_depth[seen["count"] :]]
            seen["count"] = len(play.climb_depth)
        if play.first_hit and not seen["first"]:
            seen["first"] = dict(y=play.first_hit[0], n=play.first_hit[1])

    run, box = gate.mix(i)
    play, _ = run_play(run, box, draws(gate.GATE_SEED, i), "smart", watch)
    at = play.men["RB"].y
    return dict(box=box, meet=seen["meet"], yards=play.yards, at=at, end=play.end, first=seen["first"],
                tries=len(play.broken) + len(play.lunges))


def main() -> None:
    with Pool(4) as pool:
        got = {early: pool.map(one, [(i, early) for i in range(gate.N)], chunksize=20) for early in (True, False)}
    print("G9: climber first gets hold of his linebacker (lined up 4.5 yd deep)")
    for early, rows in got.items():
        meet = [m for p in rows for m in p["meet"]]
        print(f"  early downhill {'on ' if early else 'off'}: depth median {median(y for _, y in meet):.2f} yd, at {median(t for t, _ in meet):.2f} s,"
              f" 3 to 5 yd on {mean(3 <= y <= 5 for _, y in meet):.0%}, under 3 on {mean(y < 3 for _, y in meet):.0%}  (n {len(meet)})")
    rows = got[True]
    print("\nstuffed (0 or less as recorded), early downhill on")
    for box in (6, 7, 8):
        r = [p for p in rows if p["box"] == box]
        tackled = [p for p in r if p["end"].startswith("tackle")]
        down = [p for p in tackled if p["at"] <= 0]
        hit = [p for p in r if p["first"] and p["first"]["y"] <= 0]
        print(f"  box {box}: stuffed {mean(gate.whole(p['yards']) <= 0 for p in r):.1%};"
              f" tackled with his body at or behind the line {len(down) / len(r):.1%},"
              f" of those recorded as a gain (fall forward) {mean(gate.whole(p['yards']) >= 1 for p in down):.0%};"
              f" first hit at or behind {len(hit) / len(r):.1%}, of those stuffed {mean(gate.whole(p['yards']) <= 0 for p in hit):.0%}")
        forward = [p["yards"] - p["at"] for p in tackled]
        print(f"          fall forward on a tackle: median {median(forward):.2f} yd")


if __name__ == "__main__":
    main()
