# ruff: noqa: E501
"""Retro 12 (2026-12-13): calibration since retro 11 (its answers, 9be8640, 2026-12-10 14:21 local).

Due by the builds rule: roles-archetypes-v2 (merged 436ca0a, 2026-12-12; its build bets were scored at retro 11),
draft-slot (merged f87eea6) and coaching-choices (merged 522ff70) finished since retro 11; batches C3 and C4 ran.
Hunches: H215-H225 (H214 lives on pcf/scheme-ambiguity, unrun). Scoring: held = 1, held in part = 0.5, failed
(also "failed as worded, real in part") = 0. H222 is scored held (the CEO's close, on signal-free copies; by the
pass rule's letter it failed). H223 and H224 are scored on the proposed verdicts (failed; the CEO hasn't closed
them). Ideas: odds written first, scored on the bet's own event: I736 and I737 bet that the claim breaks or holds at
low odds (20%, 12%) and the event didn't happen (0); I741 held by its letter and was killed in substance (0);
I747 and I748 held in part (0.5); I750 scored on its repeat bet (50%). Builds' own bets from each BUILD_BETS.md.
P34 tag: "new" = a new source, outcome or design; "old" = a new feature, method or interaction on old columns.
Run from pcf/:  python projects/retro/explore/retro12_calibration.py > projects/retro/explore/retro12_calibration.txt
"""

import re
from pathlib import Path

import numpy as np

# (row, CEO odds, held, kind, shape, Claude's odds as worded)
H = [
    ("H215 a usage jump at a round line", .40, 0.0, "claim", "additive", .20),
    ("H216 some positions play more in rounds 1-3", .30, 1.0, "claim", "additive", .85),
    ("H217 position x round mixed effects", .20, 1.0, "claim", "conditional", .55),
    ("H218 sophomore usage tracks capital more", .40, 0.0, "claim", "additive", .35),
    ("H219 TEs low as rookies, then grow", .60, 0.0, "claim", "conditional", .70),
    ("H220 capital goes disproportionately to QBs", .90, 1.0, "claim", "additive", .95),
    ("H221 draft capital x vacancy", .40, 0.0, "claim", "conditional", .35),
    ("H222 predictable and unpredictable coaches", .40, 1.0, "claim", "additive", .20),
    ("H223 a leverage-weighted feature beats the go rate", .25, 0.0, "method", "additive", .20),
    ("H224 future swing leads to wins", .25, 0.0, "claim", "additive", .35),
    ("H225 aggressive-unreadable vs safe-readable matchups", .15, 0.0, "claim", "conditional", .10),
]
# (idea, Claude's odds, event, origin, P34 tag, where)
C = [
    ("I739", .45, 1, "project", "old", "draft-slot exploration"), ("I740", .97, 1, "project", "old", "draft-slot exploration"),
    ("I741", .45, 0, "project", "new", "draft-slot exploration"), ("I742", .75, 0, "project", "new", "draft-slot exploration"),
    ("I743", .80, 1, "project", "new", "draft-slot exploration"),
    ("I744", .30, 0, "project", "new", "draft-slot build"), ("I531", .40, 0, "project", "new", "draft-slot build"),
    ("I745", .25, 0, "project", "old", "coaching exploration"), ("I746", .30, 0, "project", "old", "coaching exploration"),
    ("I747", .40, .5, "project", "new", "coaching exploration"),
    ("I748", .70, .5, "project", "old", "coaching build"), ("I749", .55, 1, "project", "new", "coaching build"),
    ("I750", .50, 1, "project", "new", "coaching build"), ("I751", .15, 0, "project", "old", "coaching build"),
    ("I752", .65, 0, "project", "new", "coaching build"),
    ("I736", .20, 0, "dream", "new", "C3"), ("I690", .55, 0, "project", "new", "C3"), ("I732", .55, 0, "dream", "new", "C3"),
    ("I737", .12, 0, "dream", "new", "C3"),
    ("I731", .35, 1, "dream", "new", "C4"), ("I734", .45, 1, "dream", "old", "C4"),
]
B = [
    ("draft-slot B1 gate", .30, 0), ("B2 linear", .99, 1), ("B3 structured", .75, 1), ("B4 trees", .12, 0), ("B5 copies", .99, 1),
    ("B6 ranges", .60, 1), ("B7 no reversal", .95, 1), ("B8 position slopes add", .65, 0), ("B9 the board", .75, 0),
    ("coaching I752 as run", .40, 0), ("I752 readability", .60, 0), ("I752 aggressiveness", .50, 0), ("HC readability gap", .70, .5),
    ("card PROE", .95, 1), ("card go", .95, 1), ("card readability", .97, 1), ("I750 pays", .10, 0), ("rung 1", .97, 1),
    ("rung 2 pass-run", .70, 1), ("rung 2 go-kick", .20, 0), ("rung 3", .35, 0), ("rung 4", .25, 0), ("I400", .55, 1),
    ("I751 fourth downs", .75, 0), ("I751 pass rate", .97, 0), ("no reversal", .96, 1), ("coach beats team, pass-run", .40, 0),
    ("coach beats team, go-kick", .35, 0),
]
SIZES = [("draft-slot build (B1-B9, I531)", 10, 10), ("coaching build", 16, 21),
         ("explorations' ideas and hunches", 17, 21), ("C3 and C4", 4, 5)]
MISSES = ["I752 readability below", "rung 1 below", "H225 below", "I751 fourth downs below", "I751 pass rate below",
          "I740 above", "I742 below", "I746 below", "H222 pass-or-run above", "I732 below"]


def brier(p, y):
    return float(np.mean((np.asarray(p, float) - np.asarray(y, float)) ** 2))


def line(label, rows, pi, yi):
    rows = [r for r in rows if r[pi] is not None]
    if rows:
        p, y = [r[pi] for r in rows], [r[yi] for r in rows]
        print(f"  {label:46} n {len(rows):3}  held {sum(y):4.1f} ({100 * np.mean(y):3.0f}%)  average odds {100 * np.mean(p):3.0f}%  Brier {brier(p, y):.3f}")


print("== The CEO's hunches since retro 11 ==")
line("all", H, 1, 2)
for k, v in (("claims", lambda h: h[3] == "claim"), ("conditional", lambda h: h[4] == "conditional"), ("additive", lambda h: h[4] == "additive")):
    line(k, [h for h in H if v(h)], 1, 2)
line("draft-slot (H215-H221)", H[:7], 1, 2)
line("coaching-choices (H222-H225)", H[7:], 1, 2)
print("\n== Claude's number on the same hunches ==")
line("all", H, 5, 2)
line("conditional", [h for h in H if h[4] == "conditional"], 5, 2)
print("\n== Claude's ideas closed since retro 11 ==")
line("all", C, 1, 2)
for o in ("project", "dream"):
    line(o, [r for r in C if r[3] == o], 1, 2)
for lo, hi in ((0, .35), (.35, .56), (.56, 1.01)):
    line(f"odds {int(100 * lo)}-{int(100 * hi) - 1}%", [r for r in C if lo <= r[1] < hi], 1, 2)
for w in dict.fromkeys(r[5] for r in C):
    line(w, [r for r in C if r[5] == w], 1, 2)
print("\n== P34: new source, outcome or design against old columns ==")
for t in ("new", "old"):
    line(t, [r for r in C if r[4] == t], 1, 2)
print("\n== The builds' own bets ==")
line("draft-slot", B[:9], 1, 2)
line("coaching-choices", B[9:], 1, 2)
line("both", B, 1, 2)
line("bets at 90%+", [b for b in B if b[1] >= .9], 1, 2)
print("\n== Sizes inside their 80% ranges ==")
for s in SIZES:
    print(f"  {s[0]:40} {s[1]} of {s[2]}")
n_in, n = sum(s[1] for s in SIZES), sum(s[2] for s in SIZES)
print(f"  all: {n_in} of {n} ({100 * n_in / n:.0f}%); misses: {', '.join(MISSES)}")

ideas = []
for x in Path("projects/IDEAS.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r"\| (I\d+)\w? \|", x)
    if not m:
        continue
    f = [c.strip() for c in x.split("|")]
    org, st = f[2], f[-2]
    o = "dream" if "`dream" in org else ("retro" if re.search(r"`retro", org) else "project")
    head = st.split(":", 1)[0] if st.startswith("**") else st[:60]
    vm = re.search(r"graduat|held|confirmed|killed|failed|not planned|answered", head, re.I)
    if vm:
        y = None if vm.group(0).lower() == "answered" else (0 if vm.group(0).lower() in ("killed", "failed", "not planned") else 1)
        dm = re.search(r"2026-(\d\d)-(\d\d)", st)
        ideas.append((m.group(1), o, y, dm.group(0) if dm else ""))
print("\n== W25's check: how often each origin pays (graduated or held = paid) ==")
for label, sel in (("all time", lambda d: True), ("since retro 10 (2026-12-08 on)", lambda d: d >= "2026-12-08"), ("since retro 11 (2026-12-11 on)", lambda d: d >= "2026-12-11")):
    print(f"  {label}:")
    for o in ("project", "retro", "dream"):
        ys = [y for _, oo, y, d in ideas if oo == o and y is not None and sel(d)]
        if ys:
            print(f"    {o:8} closed {len(ys):3}  paid {sum(ys):3} ({100 * np.mean(ys):3.0f}%)")
txt = Path("projects/IDEAS.md").read_text(encoding="utf-8")
rows = [x for x in txt.split("## Open", 1)[1].split("## Graduated", 1)[0].splitlines() if re.match(r"\| I\d+", x)]
print(f"\n== Open table: {len(rows)} rows ==")
for x in rows:
    st = x.split("|")[-2].strip()
    head = st.split(":", 1)[0] if st.startswith("**") else st[:60]
    flag = "  W33 flag" if re.search(r"graduat|killed|not planned|closed|failed", head, re.I) else ""
    print(f"  {x.split('|')[1].strip():6} {st[:110]}{flag}")
