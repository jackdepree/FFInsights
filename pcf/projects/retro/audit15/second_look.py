"""Retro 15 audit, part 6: findings that got a second look, and whether they changed.

The list is hand-picked from rows whose text shows a later test of the same claim
(spot-check, rehearsal, earlier seasons, a later batch). It is not a census.
"""
import csv
from collections import Counter
from pathlib import Path

HELD = "9 37 45 47 58 121 122 181 188 306 317 341 190 443 441 492 495 497 502 633 725 885 862 895"
CHANGED = "20 62 75 81 115 124 186 440 442 455 493 501 510 514 561 660 671 720 721 726 854 382 864"

kind = {r["finding"]: r["kind"] for r in csv.DictReader(open(Path(__file__).with_name("finding_kinds.csv")))}
tally = Counter()
for result, ids in (("held", HELD), ("changed", CHANGED)):
    for i in ids.split():
        tally[kind[f"F{i}"], result] += 1
for k in "CMHTFX":
    h, c = tally[k, "held"], tally[k, "changed"]
    print(k, "held", h, "changed", c, "of", h + c)
for name, ks in (("change+mover+matched", "CM"), ("everything else", "HTFX")):
    h, c = sum(tally[k, "held"] for k in ks), sum(tally[k, "changed"] for k in ks)
    print(f"{name}: changed {c} of {h + c} ({c / (h + c):.0%})")
