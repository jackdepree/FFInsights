# ruff: noqa: E501, E741
"""Retro 15, step 2 and audit part 4 (2026-12-24): calibration since retro 14's counting draft, and since retro 13 by kind.

Part A: every id in retro15_closed.txt (closed since retro 14's draft, not scored there) is scored or excluded with a
reason (asserted). Part B adds retro 14's rows (imported from retro14_calibration.py), which together cover "since retro
13's counting draft".

Scoring as at retro 14: held 1, in part 0.5, failed 0; unclear, too thin and not tested left out. An idea is scored on
the bet written for it. Sizes: inside (i), above (a), below (b), outside with the side not recorded (o), None where no
range was written or nothing was measured. Hunches: Claude's number is the one for the CEO's claim as worded (W6).

KIND is tagged BY HAND, BY THIS SESSION, AFTER THE RESULTS (the tags P43 asked for were never written). Read the
kind tables as a description, not as a test.
  hunch kinds: football (a claim about how football works), conditional (A only when / within B), method (how to build
  or measure something).
  idea kinds: combine (joins things we already have: blends, columns that make parts add up, joint draws), range (spread,
  shape or calibration of a forecast), column (one new input beside what ships), cause (does X, plain, move Y: football
  mechanisms and descriptions), other (re-measures, fixes, scorecard or method checks).

Run from pcf/:  PYTHONIOENCODING=utf-8 python projects/retro/explore/retro15_calibration.py > projects/retro/explore/retro15_calibration.txt
"""

import contextlib
import io
import re
from pathlib import Path

import numpy as np

HERE = Path("projects/retro/explore")

r14: dict = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile((HERE / "retro14_calibration.py").read_text(encoding="utf-8"), "retro14", "exec"), r14)

# hunch: (CEO %, Claude %, result, way of working)
H = {
    260: (20, 20, None, "night batch"),
    288: (30, 35, 0, "exploration"), 289: (55, 45, None, "exploration"), 290: (40, 20, 0, "exploration"),
    291: (40, 90, .5, "search loop"), 292: (45, 85, .5, "search loop"), 293: (35, 45, .5, "search loop"), 294: (25, 45, None, "search loop"),
    295: (20, 50, 0, "search loop"), 296: (20, 30, None, "search loop"), 298: (50, 65, 1, "search loop"), 299: (30, 45, None, "search loop"),
    300: (25, 70, None, "search loop"), 301: (20, 30, .5, "search loop"), 302: (20, 20, 0, "search loop"), 303: (10, 30, 0, "search loop"),
    304: (40, 45, None, "search loop"), 305: (20, 30, 0, "search loop"), 306: (30, 35, None, "search loop"), 307: (25, 40, 0, "search loop"),
    308: (40, 40, None, "search loop"), 309: (35, 60, None, "search loop"),
    313: (60, 20, .5, "pass map"), 314: (55, 40, 0, "pass map"), 315: (30, 20, 0, "pass map"), 316: (40, 35, 0, "pass map"),
    317: (40, 10, None, "pass map"), 318: (20, 30, 0, "pass map"), 319: (35, 75, 1, "pass map"), 320: (20, 65, 0, "pass map"),
    321: (70, 45, None, "pass map"), 322: (25, 15, None, "pass map"), 323: (35, 60, .5, "pass map"),
    324: (40, 50, 0, "exploration"),
}

# idea: (odds %, result, size mark, way of working, kind)
I: dict = {}


def add(way, rows):
    for i, p, y, s, k in rows:
        I[i] = (p, y, s, way, k)


add("night batch", [(631, 70, 1, "i", "other"), (1045, 70, 0, "a", "range"), (1060, 65, 1, "i", "combine")])
add("funnel pilot", [(1079, 85, 1, "i", "combine")])
add("exploration", [(1080, 65, 0, "o", "column"), (1081, 55, 1, "i", "cause"), (1082, 55, 1, "i", "cause"), (1083, 50, 0, "i", "combine"),
                    (1084, 35, 0, "o", "column"), (1085, 45, 0, "o", "cause"), (1086, 30, 0, "o", "cause"), (1087, 35, 0, "i", "column"),
                    (1088, 40, 0, "o", "cause"), (1089, 45, 0, "i", "column"), (1140, 35, 1, "o", "column"), (1141, 75, 1, "o", "other"),
                    (1142, 45, 1, "o", "cause"),
                    (1124, 35, 1, "a", "cause"), (1129, 75, 0, "o", "cause"), (1131, 80, 1, None, "cause"), (1132, 40, 0, "i", "other"),
                    (1134, 40, 1, "i", "other")])
add("build", [(1090, 80, 1, "i", "combine"), (1091, 50, 1, "i", "column")])
add("search loop", [(1092, 15, 0, "i", "cause"), (1093, 6, 0, "i", "column"), (1094, 85, 1, "i", "cause"), (1095, 5, 0, "i", "column"),
                    (1096, 12, 0, "i", "column"), (1097, 10, 0, "i", "column"), (1100, 35, 0, "i", "column"), (1101, 35, 0, "i", "column"),
                    (1102, 20, 0, "i", "column"), (1103, 20, 0, "i", "column"), (1105, 15, 0, "i", "column"), (1106, 20, 0, "i", "column"),
                    (1107, 40, 1, "i", "cause"), (1108, 30, 0, "i", "combine"), (1109, 20, 0, "i", "other"), (1110, 15, 0, "i", "column"),
                    (1111, 15, 0, "o", "column"), (1112, 25, 0, "i", "other"), (1113, 35, 0, "i", "cause"), (1114, 20, 1, "i", "column"),
                    (1115, 10, 1, "i", "combine")])
add("pass map", [(1117, 85, 1, "b", "cause"), (1118, 70, 0, "o", "cause"), (1119, 22, 1, "i", "combine"), (1121, 60, .5, "i", "cause"),
                 (1123, 70, 1, "i", "cause")])
EXCLUDED = {
    "closed untested (not planned, or closed by the blind read)": [630, 727, 728, 1070, 1072],
    "not scored: too thin, unclear or not measured": [1104, 1120, 1122, 1135],
}
NOTES = {
    "I1045": "failed its written rule, shipped on the CEO's word: counted as a failed bet and as a shipped gain",
    "I1114, I1115": "the bet was 'passes the search', which happened; both died on the final moves",
    "I1094, I1107": "the football half of a two-part bet; the 'pays' half failed (12%, 10%), listed under side bets",
    "H313": "Claude's number is the revised one in REVIEW.md, written before the test",
}
# side bets of the runs (label, %, result)
SIDE = {
    "funnel pilot": [("a finding passes the 98% gate", 35, 1), ("finalist 1 holds", 93, 1), ("finalist 2 beats it", 20, 0), ("single 1 holds", 88, 1),
                     ("single 2 holds", 90, 1), ("funnel 1 beats single 2", 75, 0), ("the funnel beats the single session", 30, 0)],
    "night batch N27": [("blend passes", 90, 1), ("2015 coverage", 70, 1), ("three-season efficiency", 90, 1), ("I340 reproduces", 85, 1),
                        ("I342 reproduces", 80, 1), ("both together hold", 85, 1), ("no reversal 2017-18", 80, 1), ("row in the package", 95, 1),
                        ("I1060 interval above 0", 75, 1), ("I1060 no reversal", 70, 1)],
    "build (player-opportunity round 3)": [("the rung ships", 90, 1), ("better on 2026", 80, 1), ("ranges meet the bands", 75, 1)],
    "search loop": [("lap 1: something passes 2025", 40, 0), ("lap 2: a gate pass", 60, 1), ("lap 2: one of the CEO's six passes", 20, 0),
                    ("lap 2: something adds to the line", 7, 0), ("lap 3: a design beats points a target, made up", 60, 1),
                    ("lap 3: beats VOE on movers", 30, 0), ("lap 3: finished stack passes", 25, 0), ("lap 3: a recheck passes", 30, 0),
                    ("I1094 pays", 12, 0), ("I1107 pays", 10, 0)],
}


def brier(p, y):
    return float(np.mean((np.asarray(p, float) - np.asarray(y, float)) ** 2))


def line(label, pairs):
    if pairs:
        p, y = [a / 100 for a, _ in pairs], [b for _, b in pairs]
        print(f"  {label:40} n {len(pairs):3}  held {sum(y):5.1f} ({100 * np.mean(y):3.0f}%)  average odds {100 * np.mean(p):3.0f}%  Brier {brier(p, y):.3f}")


def bands(pairs):
    for lo, hi in ((0, 35), (35, 56), (56, 101)):
        line(f"  odds {lo}-{hi - 1}%", [x for x in pairs if lo <= x[0] < hi])


def cover(label, marks):
    marks = [m for m in marks if m]
    if marks:
        print(f"  {label:40} {marks.count('i'):3} of {len(marks):3} inside ({100 * marks.count('i') / len(marks):3.0f}%)  above {marks.count('a')}  below {marks.count('b')}  outside, side not recorded {marks.count('o')}")


closed = (HERE / "retro15_closed.txt").read_text(encoding="utf-8").split("== Still open ==")[0]
ids = {m.group(1) for m in re.finditer(r"^([IH]\d+\w?) \[", closed, re.M)}
ex = {f"I{i}" for v in EXCLUDED.values() for i in v}
have = {f"I{i}" for i in I} | {f"H{h}" for h in H} | ex
assert ids == have, f"not accounted: {sorted(ids - have)}; scored but not closed: {sorted(have - ids)}"
assert not {f"I{i}" for i in I} & ex
print(f"closed since retro 14's draft: {len(ids)} ids, all accounted for")
for k, v in EXCLUDED.items():
    print(f"  excluded, {k}: {', '.join(f'I{i}' for i in v)}")
for k, v in NOTES.items():
    print(f"  note {k}: {v}")

print("\n=========== A. SINCE RETRO 14's DRAFT ===========")
for who, col in (("CEO", 0), ("Claude", 1)):
    pairs = [(v[col], v[2]) for v in H.values() if v[2] is not None]
    print(f"\n== Hunches, {who} (unclear left out: {sum(v[2] is None for v in H.values())}) ==")
    line("all", pairs)
    bands(pairs)
    for w in dict.fromkeys(v[3] for v in H.values()):
        line(w, [(v[col], v[2]) for v in H.values() if v[2] is not None and v[3] == w])
print("\n== Claude's ideas ==")
pairs = [(v[0], v[1]) for v in I.values()]
line("all", pairs)
bands(pairs)
for w in dict.fromkeys(v[3] for v in I.values()):
    line(w, [(v[0], v[1]) for v in I.values() if v[3] == w])
print("\n== Claude's 80% ranges ==")
cover("ideas", [v[2] for v in I.values()])
for w in dict.fromkeys(v[3] for v in I.values()):
    cover(w, [v[2] for v in I.values() if v[3] == w])
print("\n== The runs' side bets (not ideas) ==")
for k, v in SIDE.items():
    line(k, [(p, y) for _, p, y in v])
line("all", [(p, y) for v in SIDE.values() for _, p, y in v])

print("\n=========== B. SINCE RETRO 13's DRAFT, BY KIND (audit part 4) ===========")
CONDITIONAL = {273, 281, 282, 294, 296, 303, 305, 306, 313, 317, 318, 322, 323}
METHOD = {260, 265, 267, 268, 269, 274, 283, 289, 302}
allh = {k: (v[0], v[1], v[2]) for k, v in r14["H"].items()} | {k: v[:3] for k, v in H.items()}
assert (CONDITIONAL | METHOD) <= set(allh), sorted((CONDITIONAL | METHOD) - set(allh))
kind_h = {k: "method" if k in METHOD else "conditional" if k in CONDITIONAL else "football" for k in allh}
print(f"\nhunches since retro 13: {len(allh)} closed, {sum(v[2] is not None for v in allh.values())} scored")
for who, col in (("CEO", 0), ("Claude", 1)):
    print(f"\n== {who} ==")
    for k in ("football", "conditional", "method"):
        line(k, [(v[col], v[2]) for h, v in allh.items() if v[2] is not None and kind_h[h] == k])
    line("football and conditional together", [(v[col], v[2]) for h, v in allh.items() if v[2] is not None and kind_h[h] != "method"])
for k in ("football", "conditional", "method"):
    hs = [h for h in allh if kind_h[h] == k]
    print(f"  {k}: held " + ", ".join(f"H{h}" for h in hs if allh[h][2] == 1) + " | in part " + ", ".join(f"H{h}" for h in hs if allh[h][2] == .5)
          + " | failed " + ", ".join(f"H{h}" for h in hs if allh[h][2] == 0) + " | unclear " + ", ".join(f"H{h}" for h in hs if allh[h][2] is None))
both = [(v[0], v[1], v[2]) for v in allh.values() if v[2] is not None]
print(f"\nsame claim, CEO against Claude ({len(both)}): Claude closer {sum(abs(c / 100 - y) < abs(a / 100 - y) for a, c, y in both)}, CEO closer {sum(abs(a / 100 - y) < abs(c / 100 - y) for a, c, y in both)}, level {sum(abs(a / 100 - y) == abs(c / 100 - y) for a, c, y in both)}")

# idea kinds for retro 14's rows
KIND14 = {
    "combine": [380, 420, 550, 553, 590, 710, 965, 990, 992, 1000, 1005, 1014, 1015, 1016, 1019, 1025, 1026, 1055, 1057],
    "range": [551, 968, 983, 993, 996, 1018, 1020, 1023, 1024, 1028, 945],
    "column": [384, 510, 540, 541, 611, 962, 848, 879, 880, 908, 922, 927, 928, 940, 941, 942, 943, 944, 980, 1001, 1006, 1022],
    "cause": [381, 382, 411, 419, 923, 924, 946, 947, 948, 905, 969, 994, 1021, 1027],
    "other": [591, 612, 613, 760, 881, 907, 960, 552, 997, 1030],
}
tag14 = {i: k for k, v in KIND14.items() for i in v}
missing = sorted(set(r14["I"]) - set(tag14))
assert not missing, f"retro 14 ideas without a kind: {missing}"
alli = {i: (v[0], v[1], v[2], tag14[i], v[4]) for i, v in r14["I"].items()} | {i: (v[0], v[1], v[2], v[4], "project") for i, v in I.items()}
print(f"\n== Claude's ideas since retro 13, by kind ({len(alli)} scored) ==")
for k in ("combine", "range", "column", "cause", "other"):
    line(k, [(v[0], v[1]) for v in alli.values() if v[3] == k])
    cover(f"  {k} sizes", [v[2] for v in alli.values() if v[3] == k])
line("all", [(v[0], v[1]) for v in alli.values()])

print("\n== P42: of the next 20 ideas given 35-55% after retro 14, 35% or fewer pay ==")
p42 = [(v[0], v[1]) for v in I.values() if 35 <= v[0] <= 55]
line("given 35-55%, closed since retro 14", p42)
line("  of those, team-capital", [(v[0], v[1]) for i, v in I.items() if 35 <= v[0] <= 55 and (1080 <= i <= 1089 or 1140 <= i <= 1142)])
print("\n== P43: combine and range ideas pay at least twice as often as new-column ideas (tags by hand, after the results) ==")
line("combine + range, since retro 14", [(v[0], v[1]) for v in I.values() if v[4] in ("combine", "range")])
line("column, since retro 14", [(v[0], v[1]) for v in I.values() if v[4] == "column"])
