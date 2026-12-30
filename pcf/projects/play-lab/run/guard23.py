"""Version 2.3 trace: why a great right guard hurts gap runs. Diagnostic only. Run: python guard23.py"""

from __future__ import annotations

import inspect
import textwrap
from math import floor
from multiprocessing import Pool
from statistics import mean

import search
import swap
import world
from back import run_play
from world import LINEMEN

N, T = 3000, 1.4


_MOVE, _ENGAGED = world.Play.move, world.Play._engaged
_src = inspect.getsource(world.Play.move).replace("and b.name not in a.on:", "and b.name not in a.on and not ghost(a, b):")
_ns = dict(vars(world), ghost=lambda a, b: {a.name, b.name} in ({"RT", "DT"}, {"RT", "RG"}))
exec(textwrap.dedent(_src), _ns)


def _ghost_move(play, want):
    _ns["JOLT"], _ns["APPROACH"] = world.JOLT, world.APPROACH
    (_ns["move"] if "RT" in play.climbed else _MOVE)(play, want)


def _level_push(play, d, want):
    """The double team on DT moves as if it were evenly matched; who beats whom is unchanged."""
    if d != "DT" or not play.men[d].on:
        return _ENGAGED(play, d, want)
    blockers = [play.men[b] for b in play.men[d].on]
    keep = [b.strength for b in blockers]
    for b in blockers:
        b.strength = play.men[d].strength
    _ENGAGED(play, d, want)
    for b, k in zip(blockers, keep, strict=True):
        b.strength = k


def one(job: tuple) -> tuple:
    var, i, add = job
    search.apply(search.NOW)
    world.WIDE_SIX = False  # traced before the 2.3 switch
    world.LATEST = 0.6 if var == "leaves the double team at 0.6 s" else 1.0
    held, on_dt = [], [False]
    world.Play.move = _ghost_move if var == "tackle passes through his old pile" else _MOVE
    world.Play._engaged = _level_push if var == "strength does not move the pile" else _ENGAGED

    def watch(play, _):
        rt = play.men["RT"]
        lb = "MLB" if "MLB" in play.men else "LLB"
        if on_dt[0] and "DT" not in rt.on and var == "no upfield speed when he leaves":
            rt.vy = min(rt.vy, 0.0)
        on_dt[0] = "DT" in rt.on
        if lb in rt.on:
            held.append(1)

    play, _ = run_play("gap", 6 + i % 3, swap.dice_for(8601, i, add), "smart", watch)
    return floor(play.yards + 0.5), bool(held)


if __name__ == "__main__":
    print(f"gap runs, {N} plays, great right guard (+{T}) against the same total spread over five, lab now")
    with Pool(4) as pool:
        for var in ("as it is", "no upfield speed when he leaves", "leaves the double team at 0.6 s",
                    "tackle passes through his old pile", "strength does not move the pile"):
            a = pool.map(one, [(var, i, {m: T / 5 for m in LINEMEN}) for i in range(N)], chunksize=20)
            b = pool.map(one, [(var, i, {"RG": T}) for i in range(N)], chunksize=20)
            print(f"  {var:34} yards: great {mean(p[0] for p in b):.2f}, spread {mean(p[0] for p in a):.2f}, "
                  f"difference {mean(p[0] for p in b) - mean(p[0] for p in a):+.2f}; right tackle gets the linebacker "
                  f"{mean(p[1] for p in b):.0%} / {mean(p[1] for p in a):.0%}")
