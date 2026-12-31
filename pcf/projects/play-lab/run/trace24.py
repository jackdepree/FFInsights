"""Version 2.4 trace, no change: who ends a run, by box, on the lab now and set 103. Run: python trace24.py"""

from __future__ import annotations

import json
from collections import Counter
from math import floor, hypot
from multiprocessing import Pool
from pathlib import Path
from statistics import mean

import gate
import search
from back import run_play
from world import T_HANDOFF, draws

N, SEED = 2000, 8611
HOW = ("no blocker given", "blocker never got there", "beat his block", "blocker left him", "still blocked")


def status(play, n: str) -> str:
    if play.men[n].on:
        return "still blocked"
    if any(d == n for _, d in play.sheds_log):
        return "beat his block"
    if n in play.was_blocked:
        return "blocker left him"
    return "blocker never got there" if n in play.assigned else "no blocker given"


def one(job: tuple) -> dict:
    setting, box, i = job
    search.apply(setting)
    near: dict = {}
    at_end: dict = {}
    third: dict = {}

    def watch(play, _):
        rb = play.men["RB"]
        if play.t < T_HANDOFF:
            return
        for n, m in play.men.items():
            if not m.offense and not m.on and hypot(m.x - rb.x, m.y - rb.y) < 2.0:
                near.setdefault(n, status(play, n))
        if play.end:
            at_end.update({n: status(play, n) for n, m in play.men.items() if not m.offense})

    run = gate.mix(i)[0]
    play, _ = run_play(run, box, draws(SEED, i), "smart", watch)
    y = floor(play.yards + 0.5)
    who = play.end.split(":")[1] if play.end.startswith("tackle") else None
    free_miss = [n for _, n, held in play.broken if not held] + [n for _, n in play.lunges]
    held_miss = [n for _, n, held in play.broken if held]
    how = at_end.get(who)
    free_end = bool(who) and how != "still blocked"
    return dict(box=box, y=y, five=play.end == "drawn" or y >= 5, drawn=play.end == "drawn", how=how, who=who,
                free_tries=len(free_miss) + free_end, free_ends=int(free_end), held_tries=len(held_miss) + (how == "still blocked"),
                held_ends=int(how == "still blocked"), near=len(near), near_ended=int(who in near),
                missed_by=len(set(free_miss)), status=list(at_end.values()))


if __name__ == "__main__":
    kept = json.loads(Path(__file__).with_name("search_kept.json").read_text())
    for name, s in (("lab now", search.NOW), ("set 103", kept["settings"]["103"])):
        with Pool(4) as pool:
            rows = pool.map(one, [(s, b, i) for b in (6, 7, 8) for i in range(N)], chunksize=20)
        print(f"\n== {name}, {N} plays a box, seed {SEED}. Real: mean 4.86/4.61/4.26, stuffed 14.5/16.7/20.0, 5+ 40/36/31")
        print(f"{'':44}{'box 6':>8}{'box 7':>8}{'box 8':>8}")
        by = {b: [r for r in rows if r["box"] == b] for b in (6, 7, 8)}
        short = {b: [r for r in v if not r["drawn"]] for b, v in by.items()}
        line = lambda label, f, form="{:8.2f}": print(f"{label:44}" + "".join(form.format(f(b)) for b in (6, 7, 8)))  # noqa: E731
        pc = "{:8.0%}"
        line("mean yards", lambda b: mean(r["y"] for r in by[b]))
        line("stuffed", lambda b: mean(r["y"] <= 0 for r in by[b]), pc)
        line("5+", lambda b: mean(r["five"] for r in by[b]), pc)
        print("runs that end before 5: the man who makes the play")
        for h in HOW:
            line(f"  {h}", lambda b, h=h: mean(r["how"] == h for r in short[b]), pc)
        line("  nobody (out of bounds, time)", lambda b: mean(r["who"] is None for r in short[b]), pc)
        print("a free man's try (all plays)")
        line("  tries a play", lambda b: mean(r["free_tries"] for r in by[b]))
        line("  share of tries that end the run", lambda b: sum(r["free_ends"] for r in by[b]) / sum(r["free_tries"] for r in by[b]), pc)
        line("  held man's tries a play", lambda b: mean(r["held_tries"] for r in by[b]))
        line("  share of those that end the run", lambda b: sum(r["held_ends"] for r in by[b]) / max(1, sum(r["held_tries"] for r in by[b])), pc)
        line("free men within 2 yd of him a play", lambda b: mean(r["near"] for r in by[b]))
        line("  runs with one near that he ends", lambda b: mean(r["near_ended"] for r in by[b] if r["near"]), pc)
        line("  runs with none near", lambda b: mean(not r["near"] for r in by[b]), pc)
        print("runs that get through (5+ reached)")
        thr = {b: [r for r in by[b] if r["drawn"]] for b in (6, 7, 8)}
        line("  plays", lambda b: len(thr[b]), "{:8d}")
        line("  no free man ever within 2 yd", lambda b: mean(not r["near"] for r in thr[b]), pc)
        line("  a free man tried and missed", lambda b: mean(r["missed_by"] > 0 for r in thr[b]), pc)
        print("  the 11 defenders when he gets through, a play:")
        for h in HOW:
            line(f"    {h}", lambda b, h=h: mean(r["status"].count(h) for r in thr[b]))
        print("the same when the run ends short:")
        for h in HOW:
            line(f"    {h}", lambda b, h=h: mean(r["status"].count(h) for r in short[b]))
        print("tackler on short runs, top five")
        for b in (6, 7, 8):
            c = Counter((r["who"], r["how"]) for r in short[b] if r["who"])
            print(f"  box {b}: " + "; ".join(f"{n} {h} {v / len(short[b]):.0%}" for (n, h), v in c.most_common(5)))
