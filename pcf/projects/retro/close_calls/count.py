# ruff: noqa: E501
"""I1542: the share of measured rows keeping their direction on 2025 Weeks 1-16.

    python projects/retro/close_calls/count.py     # reads new_2025.txt and new_2025_2.txt, no data

The plain coin chance comes first; the pass rule (rows resampled by topic, 90% range above 50%) second.
"""

import re
from math import comb
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
TOPIC = {"H407": "absences", "H336": "absences", "H335": "injury", "H357": "defense", "H155": "defense", "H416": "run-pass",
         "H161": "coaches", "I1077": "coaches", "H184": "officials", "I87": "market", "I681": "market", "I193": "rosters",
         "H299": "movers", "H306": "coverage", "H309": "movers", "H202": "market", "H215": "draft", "H112": "rosters",
         "H165": "coaches", "H296": "receivers", "H382": "scheme", "H321": "coaches", "I1127": "pass-rush", "I432": "team",
         "I441": "defense", "I30": "fatigue", "I1242": "quarterbacks", "I1247": "run", "I942": "absences", "I686": "market",
         "I1720": "run-pass", "I1522": "pass-rush", "I604": "absences", "I745": "coaches", "I260": "defense"}  # fmt: skip
LINE = r"^(\w+): 2025 alone .*keeps its lean: (yes|no)"


def read(name):
    return {m[1]: m[2] == "yes" for m in re.finditer(LINE, (HERE / name).read_text(encoding="utf-8"), re.M)}


first, later = read("new_2025.txt"), read("new_2025_2.txt")
kept = first | later
assert len(first) == 12 and len(later) == 23 and set(kept) == set(TOPIC)


def line(label, ids):
    ids = list(ids)
    got, n = sum(kept[i] for i in ids), len(ids)
    coin = sum(comb(n, j) for j in range(got, n + 1)) / 2**n
    topics = sorted({TOPIC[i] for i in ids})
    k = np.array([sum(kept[i] for i in ids if TOPIC[i] == t) for t in topics], float)
    m = np.array([sum(TOPIC[i] == t for i in ids) for t in topics], float)
    w = np.random.default_rng(20261229).multinomial(len(topics), np.full(len(topics), 1 / len(topics)), 20000)
    lo, hi = np.quantile((w @ k) / (w @ m), [0.05, 0.95])
    print(f"{label}: kept {got} of {n} = {got / n:.1%}; coin chance of that many or more {coin:.1%}; by topic 90% {lo:.1%} to {hi:.1%} ({len(topics)} topics); range above 50%: {'yes' if lo > 0.5 else 'no'}")


line("ALL (decides)", kept)
line("first 12", first)
line("the 23 added", later)
line("all without the H321 stand-in", [i for i in kept if i != "H321"])
line("hunches", [i for i in kept if i.startswith("H")])
line("ideas", [i for i in kept if i.startswith("I")])
line("without the three near-zero rows of the first 12", [i for i in kept if i not in ("H155", "H416", "I1077")])
