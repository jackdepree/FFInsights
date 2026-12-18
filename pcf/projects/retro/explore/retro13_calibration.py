# ruff: noqa: E501
"""Retro 13 (2026-12-17): calibration since retro 12 (its answers, 0f191d2, 2026-12-13 18:36 local).

Window: builds `war` and `expectation-audit`; batches D12 (2026-12-15) and D11 (2026-12-17); explorations known-truths
(parked) and play-caller (branch pcf/play-caller, unmerged; its rows read with `git show`). Scoring: held = 1, held in
part = 0.5, failed = 0; "held by letter, killed in substance" is scored 0 for ideas (the retro 12 convention) and 1 for
hunches the CEO closed held (H230, H237). Hunches whose verdict is unclear (H262, H264) are left out. Odds are the
first-written ones (from each row's first commit). Ideas the builds list in BUILD_BETS.md are counted once, under
"builds' own bets". Not counted: I813, I842, I860, I862 (never run or no odds), retro 12's list (scored there), I150 and I241
(not planned). `list` = known-truths' "literature-style predictor" odds, scored apart.
Run from pcf/:  python projects/retro/explore/retro13_calibration.py > projects/retro/explore/retro13_calibration.txt
"""

import re
from pathlib import Path

import numpy as np

# (hunch, CEO odds, held, Claude's odds)
H = [(226, 40, 0, 20), (227, 20, 0, 30), (228, 20, 0, 70), (229, 30, 0, 25), (230, 10, 1, 12), (231, 50, 0, 10), (232, 10, 0, 2),
     (233, 20, 0, 25), (234, 60, 0, 40), (235, 40, 0, 20), (236, 70, 1, 70), (237, 45, 1, 20), (238, 30, 0, 22), (239, 60, .5, 45),
     (240, 10, 0, 25), (241, 50, 0, 30), (242, 60, 0, 55), (243, 50, 0, 35), (244, 20, 0, 30), (245, 45, 0, 40), (246, 50, 0, 40),
     (247, 25, 0, 25), (248, 40, 0, 20), (249, 20, 0, 20), (250, 30, .5, 45), (251, 40, 0, 35), (252, 70, 0, 25), (253, 25, 0, 10),
     (254, 40, 0, 55), (255, 35, 1, 80), (256, 10, 0, 55), (257, 15, 1, 60), (258, 20, 0, 35), (259, 30, 0, 20), (260, 25, 0, 30),
     (261, 35, 0, 55), (263, 70, 1, 70)]
H = [(f"H{n}", c / 100, y, k / 100) for n, c, y, k in H]
# (idea, Claude's odds, event, origin, where)
I = []
def add(where, origin, rows):
    I.extend((i, p / 100, y, origin, where) for i, p, y in rows)
add("D11 and D12 dreams", "dream", [("I784", 50, 1), ("I785", 65, 1), ("I786", 30, 0), ("I787", 35, 0), ("I788", 30, 0), ("I789", 8, 0),
    ("I790", 25, 0), ("I791", 50, 0), ("I733", 60, 1), ("I735", 35, 0), ("I738", 40, 1)])
add("known-truths", "project", [("I834", 97, 1), ("I835", 50, 1), ("I836", 55, 0), ("I837", 55, 0), ("I838", 75, 1), ("I839", 55, 0), ("I840", 80, 0),
    ("I841", 55, 1), ("I843", 75, 0), ("I844", 30, 0), ("I845", 25, 0), ("I846", 60, 0), ("I847", 45, 0), ("I849", 30, 0), ("I850", 10, 0),
    ("I851", 25, 0), ("I852", 50, 0), ("I853", 70, 1), ("I854", 60, 0), ("I855", 70, 0), ("I856", 40, 0), ("I857", 50, 1), ("I858", 55, 1),
    ("I859", 30, 0), ("I861", 25, 1), ("I863", 55, 0), ("I864", 65, 0), ("I865", 40, 0), ("I866", 55, 1), ("I867", 20, 0), ("I868", 35, 0),
    ("I869", 30, 0), ("I870", 45, 0), ("I871", 60, 0), ("I872", 15, 0), ("I874", 25, 1), ("I875", 60, 1), ("I876", 90, 1)])
add("D12 (project ideas)", "project", [("I792", 35, 0), ("I793", 50, 0), ("I794", 30, 0), ("I795", 75, .5), ("I796", 15, 0), ("I797", 30, 0),
    ("I798", 35, 0), ("I799", 55, 0), ("I800", 20, 0), ("I801", 25, 0), ("I802", 35, 1), ("I803", 30, 0), ("I804", 45, .5), ("I805", 40, 0),
    ("I806", 35, 0), ("I807", 45, 0), ("I808", 30, 0), ("I810", 20, 0), ("I811", 30, 0), ("I812", 25, 0), ("I814", 20, 0), ("I815", 50, 1),
    ("I816", 25, 1), ("I817", 45, 0), ("I818", 45, 0), ("I819", 55, 1), ("I820", 50, 1), ("I821", 35, 1), ("I822", 30, 1), ("I824", 55, 0)])
add("play-caller", "project", [("I891", 55, 0)])
# the builds' own bets (BUILD_BETS.md of war and expectation-audit)
B = [("war rung 1", 75, 1), ("war rung 2", 60, 1), ("war rung 3 (I826)", 45, 1), ("war rung 4 (I827)", 40, 0), ("war rung 5 pays (I825)", 15, 0),
     ("I828", 35, 0), ("I823", 15, 1), ("I829", 15, 0), ("I809", 12, 0), ("I830", 80, 1), ("rung 1 reverses", 5, 0), ("next-season ranges 75-85%", 65, 1),
     ("unit-game ranges", 85, 1), ("I831", 40, 1), ("spot-check extra 1", 70, 1), ("spot-check extra 2", 55, 1), ("spot-check extra 3", 95, 1),
     ("contract prior beats plain prior", 70, 0), ("contract prior beats intercept", 55, 0), ("QB falls", 98, 1), ("QBs top", 90, 1), ("QB sd > 1.0", 80, 1),
     ("4+ QBs in top 10", 65, 1), ("share differs from 0.5", 55, 1), ("repeat share beats 50/50", 25, 0), ("rank r > 0.95", 80, 1),
     ("EA S1a", 90, 1), ("EA S1b", 80, 0), ("EA S1c", 75, 1), ("EA S1d", 90, 0), ("EA S2a", 80, 1), ("EA S2b", 90, 1), ("EA S2c", 85, 0),
     ("EA S3a", 10, 0), ("EA S3b", 10, 0), ("EA S3c", 65, 0), ("EA S4a", 25, 0), ("EA S4b", 20, 0), ("I873", 35, 1), ("I877", 35, 0), ("I878", 55, 0)]
B = [(n, p / 100, y) for n, p, y in B]
# sizes inside the 80% range: [id or label] (my reading of each row's middle and range against its result)
IN = ("I834 I835 I836 I838 I844 I845 I847 I851 I852 I858 I859 I863 I865 I869 I872 I792 I793 I794 I795 I798 I799 I800 I803 I805 I810 I812 I814 I817 "
      "I784 I786 I787 I788 I790 I791 I733 I873 I877 I878 war4 war5 I828 I829 I809 I830 I831 QBfalls QBsd S1a S2a").split()
OUT = ("I837 I839 I840 I843 I846 I849 I854 I855 I856 I857 I861 I866 I867 I870 I871 I797 I804 I806 I807 I808 I811 I818 I824 I785 I735 I738 I823 war3 "
       "war1 war2 S1b").split()


def brier(p, y):
    return float(np.mean((np.asarray(p, float) - np.asarray(y, float)) ** 2))


def line(label, rows, pi, yi):
    if rows:
        p, y = [r[pi] for r in rows], [r[yi] for r in rows]
        print(f"  {label:44} n {len(rows):3}  held {sum(y):5.1f} ({100 * np.mean(y):3.0f}%)  average odds {100 * np.mean(p):3.0f}%  Brier {brier(p, y):.3f}")


def bands(label, rows, pi, yi):
    print(f" {label}")
    for lo, hi in ((0, .35), (.35, .56), (.56, 1.01)):
        line(f"odds {int(100 * lo)}-{int(100 * hi) - 1}%", [r for r in rows if lo <= r[pi] < hi], pi, yi)


print("== The CEO's hunches since retro 12 (H226-H261, H263; H262 and H264 unclear, left out) ==")
line("all", H, 1, 2)
bands("by band (CEO)", H, 1, 2)
print("== Claude's number on the same hunches ==")
line("all", H, 3, 2)
bands("by band (Claude)", H, 3, 2)
print("\n== Claude's ideas closed since retro 12 (not the builds' own bets) ==")
line("all", I, 1, 2)
bands("by band", I, 1, 2)
for o in ("project", "dream"):
    line(o, [r for r in I if r[3] == o], 1, 2)
for w in dict.fromkeys(r[4] for r in I):
    line(w, [r for r in I if r[4] == w], 1, 2)
print("\n== The builds' own bets (war and expectation-audit) ==")
line("war", B[:26], 1, 2)
line("expectation-audit", B[26:], 1, 2)
line("both", B, 1, 2)
line("bets at 90%+", [b for b in B if b[1] >= .9], 1, 2)
bands("by band", B, 1, 2)
n_in, n_out = len(IN), len(OUT)
print(f"\n== Sizes inside their 80% ranges (my reading) ==\n  {n_in} of {n_in + n_out} ({100 * n_in / (n_in + n_out):.0f}%)")
print("  outside: " + ", ".join(OUT))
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
print("\n== W25's check: how often each origin pays (graduated or held = paid), from the tables on main ==")
for label, sel in (("all time", lambda d: True), ("since retro 12 (2026-12-13 on)", lambda d: d >= "2026-12-13")):
    print(f"  {label}:")
    for o in ("project", "retro", "dream"):
        ys = [y for _, oo, y, d in ideas if oo == o and y is not None and sel(d)]
        if ys:
            print(f"    {o:8} closed {len(ys):3}  paid {sum(ys):3} ({100 * np.mean(ys):3.0f}%)")
txt = Path("projects/IDEAS.md").read_text(encoding="utf-8")
rows = [x for x in txt.split("## Open", 1)[1].split("## Graduated", 1)[0].splitlines() if re.match(r"\| I\d+", x)]
print(f"\n== Open table on main: {len(rows)} rows ==")
for x in rows:
    st = x.split("|")[-2].strip()
    head = st.split(":", 1)[0] if st.startswith("**") else st[:60]
    flag = "  W33 flag" if re.search(r"graduat|killed|not planned|closed|failed|held", head, re.I) else ""
    print(f"  {x.split('|')[1].strip():6} {st[:110]}{flag}")
