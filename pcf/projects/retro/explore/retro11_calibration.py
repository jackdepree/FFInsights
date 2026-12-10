# ruff: noqa: E501
"""Retro 11 (2026-12-10): calibration since retro 10 (merged 40db36a, 2026-12-08 13:04 local), W25's dream check,
and P34's prediction (new source, outcome or design against new features or methods on old columns).

Due by the builds rule: player-style's build (merged 7d14a67) and qb-talent's second build (merged 0ae6537) finished
since retro 10; roles-archetypes-v2's build finished on its branch (validating). Hunches: H194-H213 (H197-H202 live on
the unmerged pcf/market and pcf/scorekeeper branches). Scoring: held = 1, held in part or weakly = 0.5, failed (also
"failed as worded, real in part") = 0. H209 has no CEO odds (scored for Claude only). H213 is scored on the clarified
claim (the CEO's 25% was given for it; Claude's 10%). Ideas: odds written first, read by hand from D10.md, market's
EXPLORATION.md, qb-talent's RESULTS2.md, player-style's REOPEN.md and roles-archetypes-v2's IDEAS rows, scored on the
bet's own event: I704 and I705 graduated as findings while their "promising" bets failed (0); I565's bet was a tie
and it tied (1); I708 held its rule (1). Builds' own bets are scored apart (player-style B1-B15, roles-archetypes-v2
T1-T5 and its other bets). Rows closed "not planned" without a run are left out of the bets, as at retro 10.
P34 tag: "new" = a new source (combine, QBR, books), a new outcome (the line, a mover's next-season usage) or a new
design (movers, matching, AKM, departures); "old" = a new feature, method or interaction on columns already used.
Run from pcf/:  python projects/retro/explore/retro11_calibration.py > projects/retro/explore/retro11_calibration.txt
"""

import re
from pathlib import Path

import numpy as np

# (row, CEO odds or None, held, kind, shape, Claude's odds on the claim as worded)
H = [
    ("H194 assisted tackle rate follows the defender", .55, 1.0, "claim", "additive", .40),
    ("H195 follows + effective = talent", .65, 0.0, "claim", "additive", .55),
    ("H196 separation follows a WR and is talent", .60, 0.0, "claim", "additive", .50),
    ("H197 three or fewer charted columns lean on the stadium", .75, 0.0, "claim", "additive", .35),
    ("H198 two+ charted columns shift with the recorders", .60, 1.0, "claim", "additive", .75),
    ("H199 popular teams' lines shaded", .30, 0.0, "claim", "additive", .25),
    ("H200 after a blowout the line leans on recency", .25, 0.0, "claim", "conditional", .25),
    ("H201 the line overweights recent turnovers", .60, 0.0, "claim", "additive", .35),
    ("H202 VOE sees lineup news the market misprices", .20, 0.0, "claim", "additive", .25),
    ("H203 three QB archetypes", .40, 0.0, "claim", "additive", .40),
    ("H204 two RB archetypes", .60, 0.0, "claim", "additive", .60),
    ("H205 two safety roles", .90, 0.5, "claim", "additive", .85),
    ("H206 two TE roles", .90, 1.0, "claim", "additive", .92),
    ("H207 run-stopping interior DL", .55, 1.0, "claim", "additive", .65),
    ("H208 boom-or-bust corners, flags follow", .25, 0.5, "claim", "conditional", .20),
    ("H209 coach's roles and player's roles", None, 1.0, "claim", "additive", .70),
    ("H210 offense x defense roles interact", .10, 0.0, "claim", "conditional", .08),
    ("H211 roles interact within a unit", .25, 0.0, "claim", "conditional", .15),
    ("H212 the chance of a pass makes roles clearer", .30, 0.0, "method", "additive", .35),
    ("H213 TE x linebackers, almost all interactions", .25, 0.0, "claim", "conditional", .10),
]
# (idea, Claude's odds written first, the bet's event happened, origin, P34 tag, where)
C = [
    ("I670", .50, 0, "dream", "new", "D10"), ("I671", .45, 0, "dream", "new", "D10"), ("I672", .60, 0, "dream", "new", "D10"),
    ("I673", .40, 0, "dream", "new", "D10"), ("I674", .20, 0, "dream", "new", "D10"), ("I675", .15, 0, "dream", "old", "D10"),
    ("I676", .60, 1, "dream", "new", "D10"), ("I677", .40, 1, "dream", "new", "D10"), ("I678", .55, 0, "dream", "new", "D10"),
    ("I679", .25, 0, "project", "new", "market"), ("I680", .30, 0, "project", "new", "market"), ("I681", .20, 0, "project", "new", "market"),
    ("I682", .20, 0, "project", "new", "market"), ("I683", .25, 0, "project", "new", "market"), ("I684", .30, 1, "project", "new", "market"),
    ("I685", .20, 0, "project", "new", "market"), ("I686", .30, 0, "project", "new", "market"), ("I687", .25, 0, "project", "new", "market"),
    ("I688", .20, 0, "project", "new", "market"),
    ("I650", .30, 0, "project", "new", "qb-talent 2"), ("I560", .45, 1, "project", "old", "qb-talent 2"),
    ("I571", .45, 0, "project", "old", "qb-talent 2"), ("I565", .70, 1, "project", "old", "qb-talent 2"),
    ("I704", .20, 0, "project", "old", "player-style reopening"), ("I705", .30, 0, "project", "new", "player-style reopening"),
    ("I707", .25, 0, "project", "old", "player-style reopening"), ("I708", .60, 1, "project", "new", "player-style reopening"),
    ("I714", .50, 0, "project", "old", "roles-v2 exploration"), ("I715", .20, 0, "project", "old", "roles-v2 exploration"),
    ("I716", .45, 1, "project", "new", "roles-v2 exploration"), ("I717", .55, 1, "project", "new", "roles-v2 exploration"),
    ("I718", .50, 0, "project", "new", "roles-v2 exploration"), ("I719", .35, 0, "project", "new", "roles-v2 exploration"),
    ("I720", .55, 0, "project", "new", "roles-v2 exploration"), ("I721", .12, 0, "project", "old", "roles-v2 exploration"),
    ("I722", .20, 0, "project", "old", "roles-v2 exploration"), ("I723", .55, 0, "project", "old", "roles-v2 exploration"),
    ("I724", .50, 1, "project", "old", "roles-v2 exploration"), ("I725", .60, 0, "project", "new", "roles-v2 exploration"),
    ("I726", .08, 0, "project", "old", "roles-v2 exploration"),
]
# builds' own bets (odds written first; a tie bet that tied = 1; "weakly yes, a tie" = 0)
B = [
    ("player-style B1 beats its null", .70, 0), ("B3 structured beats ridge", .40, 0), ("B4 shrunk beats raw", .85, 1),
    ("B5 shrunk beats the role mean", .75, 1), ("B6 shrunk beats raw on the target", .55, 0), ("B7 8+ cells stay portable", .65, 1),
    ("B8 a new portable cell survives", .40, 1), ("B9 every cell follows held out", .20, 0), ("B10 three quarters follow", .70, 0),
    ("B11 gain larger on movers", .55, 0), ("B12 one position carries it", .60, 1), ("B13 no reversal earlier", .85, 1),
    ("B14 adds to the receiving board", .30, 0), ("B15 intervals cover 70-90%", .50, 0),
    ("roles-v2 T1 codes repeat", .55, 1), ("T2 codes follow movers", .85, 1), ("T3 beats copies", .95, 1),
    ("T4 the player's part travels", .60, 1), ("T5 beats v1 downstream", .12, 0), ("the autoencoder wins the rung", .20, 1),
    ("the gate: 6 of 8 codes active", .70, 0),
]
# sizes: (bet, inside the 80% range?, side if outside)
SIZES = ([("D10 x9", 8, 9)] + [("qb-talent 2 x4", 4, 4)]
         + [("roles-v2 exploration (I716-I726) x12", 10, 12), ("roles-v2 build x7", 5, 7), ("player-style build x2", 1, 2)])
MISSES = ["I672 below", "I724 raw rates' share above", "I725 team share below", "v2 T4 above", "v2 autoencoder player share below", "player-style B4 above"]


def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def line(label, rows, pi, yi):
    rows = [r for r in rows if r[pi] is not None]
    if not rows:
        return
    p = [r[pi] for r in rows]
    y = [r[yi] for r in rows]
    print(f"  {label:44} n {len(rows):3}  held {sum(y):4.1f} ({100 * np.mean(y):3.0f}%)  average odds {100 * np.mean(p):3.0f}%  Brier {brier(p, y):.3f}")


print("== The CEO's hunches since retro 10 (first number, before the test; in part = 0.5) ==")
line("all", H, 1, 2)
line("claims", [h for h in H if h[3] == "claim"], 1, 2)
line("methods", [h for h in H if h[3] == "method"], 1, 2)
line("conditional", [h for h in H if h[4] == "conditional"], 1, 2)
line("additive", [h for h in H if h[4] == "additive"], 1, 2)
line("player-style kickoff (H194-H196)", H[0:3], 1, 2)
line("scorekeeper and market (H197-H202)", H[3:9], 1, 2)
line("roles-archetypes-v2 (H203-H213)", H[9:], 1, 2)
print("\n== Claude's number on the same hunches ==")
line("all (with H209)", H, 5, 2)
line("the 19 with CEO odds", [h for h in H if h[1] is not None], 5, 2)
print("\n== Claude's ideas closed since retro 10 (odds written first; the bet's own event) ==")
line("all", C, 1, 2)
for o in ["project", "dream"]:
    line(o, [r for r in C if r[3] == o], 1, 2)
for lo, hi in [(0, 0.35), (0.35, 0.56), (0.56, 1.01)]:
    line(f"odds {int(100 * lo)}-{int(100 * hi) - 1}%", [r for r in C if lo <= r[1] < hi], 1, 2)
for w in dict.fromkeys(r[5] for r in C):
    line(w, [r for r in C if r[5] == w], 1, 2)
print("\n== P34's prediction: new source, outcome or design against new features or methods on old columns ==")
for t in ["new", "old"]:
    line(t, [r for r in C if r[4] == t], 1, 2)
line("new, without market's (all new by its outcome)", [r for r in C if r[4] == "new" and r[5] != "market"], 1, 2)
print("\n== The builds' own bets ==")
line("player-style (B1-B15)", B[:14], 1, 2)
line("roles-archetypes-v2 (T1-T5 and others)", B[14:], 1, 2)
line("both", B, 1, 2)
print("\n== Sizes inside their 80% ranges ==")
n_in, n = sum(s[1] for s in SIZES), sum(s[2] for s in SIZES)
for s in SIZES:
    print(f"  {s[0]:40} {s[1]} of {s[2]}")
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

print("\n== W25's check: how often each origin pays (main's IDEAS.md; graduated or held = paid; answered left out) ==")
for label, sel in (("all time", lambda d: True), ("since retro 7 (2026-12-01 on)", lambda d: d >= "2026-12-01"),
                   ("since retro 10 (2026-12-08 on)", lambda d: d >= "2026-12-08")):
    print(f"  {label}:")
    for o in ["project", "retro", "dream"]:
        ys = [y for _, oo, y, d in ideas if oo == o and y is not None and sel(d)]
        if ys:
            print(f"    {o:8} closed {len(ys):3}  paid {sum(ys):3} ({100 * np.mean(ys):3.0f}%)")

txt = Path("projects/IDEAS.md").read_text(encoding="utf-8")
open_part = txt.split("## Open", 1)[1].split("## Graduated", 1)[0]
rows = [x for x in open_part.splitlines() if re.match(r"\| I\d+", x)]
print(f"\n== Open table: {len(rows)} rows ==")
for x in rows:
    st = x.split("|")[-2].strip()
    head = st.split(":", 1)[0] if st.startswith("**") else st[:60]
    if re.search(r"graduat|killed|not planned|closed|failed", head, re.I):
        print("  W33 flag:", x.split("|")[1].strip(), head[:80])
