# ruff: noqa: E501
"""Retro 10 (2026-12-08): calibration since retro 9 (merged b737076, 2026-12-07), and W25's dream check.

Due by W31: five night batches since retro 9 (N16, N17, D8, D9, N18); no build finished (live-experts round 2 is
still building). Sources: HUNCHES.md (H71 and H74, closed by the CEO 2026-12-07; H193, closed 2026-12-08). Claude's
ideas: odds written first, read by hand from the batch reports' "Verdicts against the odds" tables
(retro/batches/N16.md, N17.md, D8.md, D9.md). Scored on the bet's own event (the "Matched?" column), not on whether
the row graduated: I562 and I572 graduated as checks while their bets failed, I584 graduated as a check while its
"it breaks" bet failed. I510a is open (held for I611), left out. I520 scored on its part (i), I590 by the letter of
its pass rule (5 of 9). Hunches held "in part" score 0.5 (H74, H193); held = 1 (H71, "real, doesn't pay").
W25: every closed idea's origin tag in IDEAS.md, all time and since retro 7, by the row's status (graduated = paid).
Run from pcf/:  python projects/retro/explore/retro10_calibration.py > projects/retro/explore/retro10_calibration.txt
"""

import re
from pathlib import Path

import numpy as np

# (row, CEO odds, held, kind, shape, Claude's odds on the claim as worded)
H = [
    ("H71 a latent space of the 22 players", 0.30, 1.0, "method", "additive", 0.20),
    ("H74 plays matched on the other experts' outputs", 0.40, 0.5, "method", "additive", 0.30),
    ("H193 a receiver keeps his style when he moves", 0.80, 0.5, "claim", "additive", 0.35),
]
# H193's side bets, Claude's, written first (N18_bets.md)
S = [("depth of target travels", .90, 1), ("yards-after-catch share travels", .75, 1),
     ("touchdown rate travels", .30, 0), ("contested catch rate travels", .25, 0)]
# (idea, Claude's odds written first, the bet's event happened, origin)
C = [("I561", .40, 0, "project"), ("I562", .75, 0, "project"), ("I564", .40, 0, "project"), ("I572", .25, 0, "project"),
     ("I486", .40, 0, "project"), ("I460", .35, 0, "project"), ("I484", .45, 0, "project"), ("I487", .60, 0, "project"),
     ("I470", .45, 0, "project"), ("I471", .80, 1, "project"), ("I510b", .45, 0, "project"), ("I520", .55, 1, "project"),
     ("I590", .40, 1, "retro"), ("I418", .25, 0, "dream"), ("I592", .30, 0, "retro"),
     ("I580", .25, 0, "dream"), ("I581", .45, 0, "dream"), ("I582", .35, 0, "dream"), ("I583", .40, 0, "dream"),
     ("I584", .25, 0, "dream"), ("I586", .30, 0, "dream"),
     ("I600", .30, 0, "dream"), ("I601", .20, 0, "dream"), ("I602", .30, 0, "dream"), ("I603", .45, 1, "dream"),
     ("I604", .25, 0, "dream"), ("I605", .20, 0, "dream"), ("I606", .12, 0, "dream"), ("I607", .25, 1, "dream"),
     ("I610", .35, 0, "retro")]
BATCH = {"N16": C[0:4], "N17": C[4:15], "D8": C[15:21], "D9": C[21:30]}


def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def line(label, rows, pi, yi):
    if not rows:
        return
    p = [r[pi] for r in rows]
    y = [r[yi] for r in rows]
    print(f"  {label:42} n {len(rows):3}  held {sum(y):4.1f} ({100 * np.mean(y):3.0f}%)  average odds {100 * np.mean(p):3.0f}%  Brier {brier(p, y):.3f}")


print("== The CEO's hunches since retro 9 (first number, before the test; in part = 0.5) ==")
line("all (H71, H74, H193)", H, 1, 2)
print("\n== Claude's number on the same three ==")
line("all", H, 5, 2)
print("\n== Claude's side bets on H193 ==")
line("all four", S, 1, 2)

print("\n== Claude's ideas closed since retro 9 (odds written first; the bet's own event) ==")
line("all", C, 1, 2)
for o in ["project", "retro", "dream"]:
    line(o, [r for r in C if r[3] == o], 1, 2)
for lo, hi in [(0, 0.35), (0.35, 0.56), (0.56, 1.01)]:
    line(f"odds {int(100 * lo)}-{int(100 * hi) - 1}%", [r for r in C if lo <= r[1] < hi], 1, 2)
for b, rows in BATCH.items():
    line(f"batch {b}", rows, 1, 2)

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
for label, sel in (("all time", lambda d: True), ("since retro 7 (2026-12-01 on)", lambda d: d >= "2026-12-01"),
                   ("since retro 9 (2026-12-07 on)", lambda d: d >= "2026-12-07")):
    print(f"  {label}:")
    for o in ["project", "retro", "dream"]:
        ys = [y for _, oo, y, d in ideas if oo == o and y is not None and sel(d)]
        if ys:
            print(f"    {o:8} closed {len(ys):3}  paid {sum(ys):3} ({100 * np.mean(ys):3.0f}%)")

# W33: rows in Open whose status carries a verdict
txt = Path("projects/IDEAS.md").read_text(encoding="utf-8")
open_part = txt.split("## Open", 1)[1].split("## Graduated", 1)[0]
rows = [x for x in open_part.splitlines() if re.match(r"\| I\d+", x)]
print(f"\n== Open table: {len(rows)} rows ==")
for x in rows:
    st = x.split("|")[-2].strip()
    head = st.split(":", 1)[0] if st.startswith("**") else st[:60]
    if re.search(r"graduat|killed|not planned|closed", head, re.I):
        print("  W33 flag:", x.split("|")[1].strip(), head[:80])
