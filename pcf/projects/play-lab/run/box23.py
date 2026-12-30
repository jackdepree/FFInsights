"""Version 2.3 trace: why the box count matters so much. Read-only on the play. Run: python box23.py"""

from __future__ import annotations

import json
from collections import Counter
from math import floor, hypot
from multiprocessing import Pool
from pathlib import Path
from statistics import mean, median

import gate
import search
import world
from back import run_play
from world import FRONT, T_HANDOFF, draws

N, SEED = 2000, 8610
OUTSIDE = ("NB", "LCB", "RCB", "FS", "S2")


def one(job: tuple) -> dict:
    setting, box, i = job
    search.apply(setting)
    world.WIDE_SIX = False  # traced before the 2.3 switch
    seen: dict = {}

    def watch(play, _):
        back = play.men["RB"]
        if "hand" not in seen and play.t >= T_HANDOFF - 1e-6:
            seen["hand"] = 1
        if "line" not in seen and back.y >= 0:
            seen["line"] = [n for n, m in play.men.items() if not m.offense and not m.on and m.y > back.y
                            and hypot(m.x - back.x, m.y - back.y) < 8]
        for y in (0, 3, 5):
            if f"at{y}" not in seen and back.y >= y and not play.end:
                seen[f"at{y}"] = {n: hypot(m.x - back.x, m.y - back.y) for n, m in play.men.items() if n in OUTSIDE}

    run = gate.mix(i)[0]
    play, _ = run_play(run, box, draws(SEED, i), "smart", watch)
    free = [n for n, m in play.men.items() if not m.offense and n not in play.assigned and n not in ("FS", "S2")]
    hit = play.first_hit
    return dict(run=run, y=floor(play.yards + 0.5), end=play.end, free=free, extras=play.extras,
                hit=None if not hit else (hit[1], hit[0], hit[2]), near=len(seen.get("line", [])) if "line" in seen else None,
                at3=seen.get("at3"))


def table(label: str, rows: dict) -> list:
    out = [f"\n{label}", f"{'box':34}" + "".join(f"{b:>9}" for b in rows)]

    def row(name, f, fmt="{:.0%}"):
        out.append(f"{name:34}" + "".join(f"{fmt.format(f(r)):>9}" for r in rows.values()))

    row("mean yards", lambda r: mean(p["y"] for p in r), "{:.2f}")
    row("reaches 5 yards", lambda r: mean(p["end"] == "drawn" for p in r))
    row("yards when stopped short, mean", lambda r: mean(p["y"] for p in r if p["end"] != "drawn"), "{:.2f}")
    row("stuffed", lambda r: mean(p["y"] <= 0 for p in r))
    row("second tight end / fullback", lambda r: mean(p["extras"] for p in r), "{:.2f}")
    row("plays with an unassigned man", lambda r: mean(bool(p["free"]) for p in r))
    row("free men within 8 yd at the line", lambda r: mean(p["near"] for p in r if p["near"] is not None), "{:.2f}")
    row("no free man there at all", lambda r: mean(p["near"] == 0 for p in r if p["near"] is not None))
    row("first defender meets him, median yd", lambda r: median(p["hit"][1] for p in r if p["hit"]), "{:.1f}")
    row("nobody touches him before 5", lambda r: mean(not p["hit"] for p in r))
    for who in OUTSIDE:
        row(f"{who} apart when back is 3 yd", lambda r, w=who: median([p["at3"][w] for p in r if p["at3"] and w in p["at3"]] or [float("nan")]), "{:.1f}")
    for g in ("linemen", "inside LB", "corner", "safety"):
        row(f"short tackles: {g}", lambda r, g=g: mean(gate.GROUP[p["end"].split(":")[1]] == g for p in r if p["y"] <= 4 and p["end"].startswith("tackle")))
    for b, r in rows.items():
        who = Counter(n for p in r for n in p["free"])
        first = Counter(p["hit"][0] for p in r if p["hit"])
        out.append(f"  box {b}: unassigned " + (", ".join(f"{n} {v / len(r):.0%}" for n, v in who.most_common()) or "nobody")
                   + "; first to him " + ", ".join(f"{n} {v / sum(first.values()):.0%}" for n, v in first.most_common(5)))
    return out


if __name__ == "__main__":
    kept = json.loads(Path(__file__).with_name("search_kept.json").read_text())
    sets = {"lab now": search.NOW, "set 103": kept["settings"]["103"]}
    text = []
    with Pool(4) as pool:
        for label, s in sets.items():
            rows = {b: pool.map(one, [(s, b, i) for i in range(N)], chunksize=20) for b in (6, 7, 8)}
            text += table(f"{label}: {N} plays a box, seed {SEED}, the same dice in each box", rows)
    print("\n".join(text))
