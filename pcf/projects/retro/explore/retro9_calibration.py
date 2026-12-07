# ruff: noqa: E501
"""Retro 9 (2026-12-07): calibration since retro 8 (b0c0af4, 2026-12-06), and W25's dream check.

The CEO called retro 9 early (2026-12-07: "We can run retro 9 now anyway because I ran some batches of ideas last
night"): no build finished since retro 8; what's new is four night batches (N3b, N6, N10b, N15) and two explorations
(referee-crews, team-strength's reopened round).
Sources: HUNCHES.md (H183-H192, all closed by the CEO on 2026-12-07; H6, from 2026-11-15, closed in N10b and scored
apart: its number was words, "almost certainly", read as 90%). Claude's ideas: odds written first, read by hand from
the batch reports' "Verdicts against the odds" tables (retro/batches/N3b.md, N6.md, N10b.md, N15.md) and the
explorations' rows; graduated or held in any part = 1, killed = 0; I488 and I530 were questions, left out. Tags
(claim or method; additive or conditional) by the claim's wording, after the results (case against). W25: every
closed idea's origin tag in IDEAS.md, all time and since retro 7.
Run from pcf/:  python projects/retro/explore/retro9_calibration.py > projects/retro/explore/retro9_calibration.txt
"""

import re
from pathlib import Path

import numpy as np

# (row, CEO odds, held, kind, shape, Claude's odds on the claim as worded)
H = [
    ("H183 two DPIs move a defense toward zone", 0.20, 0, "claim", "conditional", 0.15),
    ("H184 a QB throws faster after roughing", 0.10, 0, "claim", "conditional", 0.10),
    ("H185 crew-adjusted team flags repeat better", 0.30, 0, "method", "additive", 0.25),
    ("H186 crew flags over expected beat raw", 0.30, 0, "method", "additive", 0.40),
    ("H187 flag categories show mixed effects", 0.25, 0, "method", "conditional", 0.15),
    ("H188 fewer personal fouls, stronger defenses", 0.30, 0, "claim", "additive", 0.20),
    ("H189 with VOE, bottom-up beats top-down", 0.40, 0, "claim", "additive", 0.15),
    ("H190 VOE helps defenders the most", 0.50, 0, "claim", "additive", 0.40),
    ("H191 with VOE, known changes matter more", 0.60, 0, "claim", "conditional", 0.35),
    ("H192 VOE binned by charters beats the sum", 0.70, 0, "method", "conditional", 0.30),
]
# (idea, Claude's odds written first, paid, origin). I72's 85% was for "no score moves" (the idea failing), so its
# odds of paying are 15%. I244 graduated in part = 1.
C = [("I66", .55, 1, "project"), ("I103", .75, 1, "project"), ("I120", .55, 0, "project"), ("I139", .80, 1, "project"),
     ("I1", .60, 0, "project"), ("I45", .35, 1, "project"), ("I52", .75, 0, "retro"), ("I62", .80, 1, "project"),
     ("I64", .35, 1, "project"), ("I72", .15, 0, "project"), ("I226", .50, 0, "dream"), ("I417", .35, 0, "dream"),
     ("I244", .70, 1, "project"), ("I141", .55, 1, "retro"), ("I410", .55, 1, "dream"), ("I145", .30, 0, "retro"),
     ("I532", .40, 0, "project"), ("I459", .35, 1, "project"), ("I414", .75, 0, "dream"), ("I585", .10, 0, "dream"),
     ("I593", .20, 0, "project"), ("I594", .20, 0, "project")]


def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def line(label, rows, pi, yi):
    if not rows:
        return
    p = [r[pi] for r in rows]
    y = [r[yi] for r in rows]
    print(f"  {label:42} n {len(rows):3}  held {sum(y):3} ({100 * np.mean(y):3.0f}%)  average odds {100 * np.mean(p):3.0f}%  Brier {brier(p, y):.3f}")


print("== The CEO's hunches since retro 8 (first number, before the test) ==")
line("all (H183-H192)", H, 1, 2)
for k in ["claim", "method"]:
    line(k, [r for r in H if r[3] == k], 1, 2)
for k in ["additive", "conditional"]:
    line(k, [r for r in H if r[4] == k], 1, 2)
line("H6 alone (2026-11-15, 'almost certainly')", [("H6", 0.90, 0)], 1, 2)
print("\n== Claude's number on the same ten ==")
line("all", H, 5, 2)

print("\n== Claude's ideas closed since retro 8 (odds written first) ==")
line("all", C, 1, 2)
for o in ["project", "retro", "dream"]:
    line(o, [r for r in C if r[3] == o], 1, 2)
for lo, hi in [(0, 0.35), (0.35, 0.56), (0.56, 1.01)]:
    line(f"odds {int(100 * lo)}-{int(100 * hi) - 1}%", [r for r in C if lo <= r[1] < hi], 1, 2)

ideas = []
for x in Path("projects/IDEAS.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r"\| (I\d+)\w? \|", x)
    if not m:
        continue
    f = [c.strip() for c in x.split("|")]
    org, st = f[2], f[-2]
    o = "dream" if "`dream" in org else ("retro" if re.search(r"`retro", org) else "project")
    head = st.split(":", 1)[0] if st.startswith("**") else st
    vm = re.search(r"graduat|held|confirmed|killed|not planned|answered", head, re.I)
    if vm:
        y = None if vm.group(0).lower() == "answered" else (0 if vm.group(0).lower() in ("killed", "not planned") else 1)
        dm = re.search(r"2026-(\d\d)-(\d\d)", st)
        ideas.append((m.group(1), o, y, dm.group(0) if dm else ""))

print("\n== W25's check: how often each origin pays (graduated or held in any part, of closed; answered left out) ==")
for label, sel in (("all time", lambda d: True), ("since retro 7 (2026-12-01 on)", lambda d: d >= "2026-12-01")):
    print(f"  {label}:")
    for o in ["project", "retro", "dream"]:
        ys = [y for _, oo, y, d in ideas if oo == o and y is not None and sel(d)]
        if ys:
            print(f"    {o:8} closed {len(ys):3}  paid {sum(ys):3} ({100 * np.mean(ys):3.0f}%)")
dreams = [(i, y, d) for i, o, y, d in ideas if o == "dream" and y is not None]
print("  every closed dream: " + ", ".join(f"{i} {'paid' if y else 'killed'}" for i, y, _ in dreams))
