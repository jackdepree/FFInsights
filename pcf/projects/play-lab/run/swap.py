"""Replay a play with one thing changed, on the same dice (RULES_SWAP_A.md)."""

from __future__ import annotations

from math import floor

import gate
import search
from back import run_play
from world import draws


def dice_for(seed: int, i: int, add: dict | None = None) -> dict:
    """The play's dice, with strength added to the named men. Nothing else moves."""
    dice = draws(seed, i)
    for man, extra in (add or {}).items():
        dice["strength"][man] += extra
    return dice


def replay(setting: dict, seed: int, i: int, add: dict | None = None, kind: str = "smart", box: int | None = None):
    """(run, box, whole yards) of play ``i`` under ``setting`` with the change made."""
    search.apply(setting)
    run, own = gate.mix(i)
    play, _ = run_play(run, box or own, dice_for(seed, i, add), kind)
    return run, box or own, floor(play.yards + 0.5)


def condition(job: tuple) -> list:
    """Every play of one condition: (setting number, setting, seed, plays, add, kind, box)."""
    _, setting, seed, n, add, kind, box = job
    return [replay(setting, seed, i, add, kind, box) for i in range(n)]
