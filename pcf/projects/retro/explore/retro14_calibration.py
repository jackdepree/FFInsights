# ruff: noqa: E501, E741
"""Retro 14, step 2 (2026-12-22): calibration since retro 13's counting draft (57d8569).

Window: batches N21, EA1 (ran 2026-12-17, not in retro 13's scores), N24, D13, N25, N26; explorations fantasy-projections
and outcome-distributions (their branches). The closed list is retro14_closed.txt; every id in it is scored or excluded
with a reason here (asserted).

Scoring: held = 1, held in part = 0.5, failed = 0. An idea is scored on the bet written for it, not on the row's section
(a row can graduate small while its bet failed: I384, I962). "Held by letter, killed in substance" = 0 (I1025). A test
closed as unable to see the effect, or unclear, is left out; a row "Killed: couldn't see it" counts 0 (I969). Odds are the
ones written in the batch's bets file or the row's first commit. Sizes: inside (i), above (a), below (b) the 80% range,
None where no range was written or the test could not measure.
Run from pcf/:  PYTHONIOENCODING=utf-8 uv run python projects/retro/explore/retro14_calibration.py > projects/retro/explore/retro14_calibration.txt
"""

import re
from pathlib import Path

import numpy as np

# hunch: (CEO %, Claude %, result (None = unclear, left out), size mark, note)
H = {
    265: (40, 35, 0, "i", ""), 266: (30, 35, 1, "i", "held very small"), 267: (20, 15, 0, "i", ""), 268: (25, 30, None, "i", "unclear"),
    269: (30, 55, .5, "i", "points yes, yards no"), 270: (40, 35, 0, "i", ""), 271: (15, 40, 0, "i", "outside on one of two bases"),
    272: (30, 20, 0, "i", ""), 273: (15, 20, 0, "i", ""), 274: (10, 50, 1, "a", ""), 277: (30, 20, 0, "i", ""), 278: (40, 75, 1, "i", ""),
    279: (15, 20, None, "i", "unclear"), 280: (60, 85, 1, "i", ""), 281: (15, 7, 0, "i", ""), 282: (35, 20, 0, "i", ""),
    283: (25, 20, 0, "i", ""), 285: (30, 30, 1, "a", "Claude's number written after round one's correlations"),
}
# Claude's side bets on hunches (claim, %, result)
SIDE = [("H266 adds beside the plain lasso", 65, 1), ("H269 running sum adds", 30, 0), ("H273 interval clear", 10, 0), ("H274 clearly beats the lasso", 10, 1),
        ("H279 average receiver shows both slopes", 65, 1), ("H285 touchdowns a larger share of a TE's points", 90, 0), ("H285 QB gains more when the TE scores", 35, 0)]

# idea: (odds %, result, size mark, batch, origin)
I = {}


def add(where, rows):
    for i, p, y, s, *o in rows:
        I[i] = (p, y, s, where, o[0] if o else "project")


add("N21", [(380, 45, 0, "i"), (381, 30, 0, "i"), (382, 30, 0, "i"), (384, 45, 0, "i"), (411, 40, 0, "i", "dream"), (419, 20, 0, None, "dream"),
            (420, 35, 0, "b", "dream"), (848, 30, 0, "i")])
add("EA1", [(879, 10, 0, "a"), (880, 20, 0, "i"), (881, 40, 0, "i")])
add("N24", [(510, 55, 1, "i"), (540, 60, 0, "i"), (541, 55, 0, "i"), (550, 30, 0, "b"), (551, 55, 0, "b"), (552, 55, 0, "b"), (553, 55, 1, "i"),
            (591, 35, 1, "a", "retro"), (611, 35, 0, "i"), (612, 65, 1, "i"), (613, 85, 1, "i"), (760, 55, 0, "i"),
            (908, 20, 0, "i", "dream"), (928, 25, 0, "i", "dream"), (943, 30, 0, "b", "dream"), (960, 40, 1, "i", "retro")])
add("D13", [(905, 12, 0, "i", "dream"), (907, 60, 0, "a", "dream"), (922, 25, 0, "i", "dream"), (923, 25, 0, "i", "dream"), (924, 30, 1, "a", "dream"),
            (927, 25, 0, "i", "dream"), (940, 30, 0, "i", "dream"), (941, 12, 0, "i", "dream"), (942, 25, 0, "i", "dream"), (944, 35, 0, "i", "dream"),
            (945, 30, 0, "i", "dream"), (946, 10, 0, None, "dream"), (947, 20, 0, "i", "dream"), (948, 15, 0, "i", "dream"), (980, 20, 0, None)])
add("N25/N26", [(710, 55, 1, "i"), (962, 75, 0, "i"), (965, 70, 1, "i"), (968, 40, 0, "i"), (969, 30, 0, "i"), (983, 50, 0, "i")])
add("fantasy-projections", [(990, 70, 1, "i"), (992, 55, 1, "i"), (993, 60, 0, "b"), (994, 45, 0, "i"), (996, 55, 0, "b"), (997, 30, 0, "i"),
                            (1000, 55, 0, "b"), (1001, 50, 0, "i"), (1005, 30, 0, "i"), (1006, 35, 0, "i")])
add("outcome-distributions", [(1014, 80, 1, "i"), (1015, 45, 0, "i"), (1016, 45, 0, "i"), (1018, 35, 1, "i"), (1019, 30, 0, "i"), (1020, 30, 0, "i"),
                              (1021, 15, 0, "i"), (1022, 20, 0, "i"), (1023, 12, 0, "i"), (1024, 25, 0, "i"), (1025, 30, 0, "i"), (1026, 45, 0, None),
                              (1027, 20, 0, "i"), (1028, 60, 1, "a"), (1030, 30, 0, "i"), (1055, 65, 1, "a"), (1057, 30, 1, "i")])
AFTER = {980: "written after a crude reading", 1055: "written after round one's ties were seen", 1057: "written after round one's ties were seen"}
EXCLUDED = {
    "not planned, or closed untested": [563, 570, 730, 884, 890, 906, 925, 926, 984],
    "test could not see it, or unclear": [901, 902, 1003, 1017],
    "no bet of its own": [961],
    "same event as a hunch (H285)": [1056],
}
MODEL = {901: "opus", 902: "opus", 905: "opus", 907: "opus", 908: "opus", 922: "haiku", 923: "haiku", 924: "haiku", 927: "haiku", 928: "haiku",
         **{i: "sonnet" for i in range(940, 949)}}
# the run sessions' added bets, by batch: (label, %, result)
EXTRA = {
    "N21": [("I380 ties bins", 50, 1), ("I382 sign", 60, 1), ("I384 rows not worse", 70, 1)],
    "EA1": [("I879 values identical", 95, 1), ("I879 verdicts unchanged", 90, 1), ("I880 team board", 10, 0), ("I881 yards", 30, 0), ("I881 first downs", 20, 0),
            ("I881 success, no 2020 training", 35, 0), ("H260 still failed", 90, 1)],
    "N24 (second readings)": [("I611 dressed larger", 65, 1), ("I510a reproduces", 75, 1), ("I510a walk-forward", 30, 0), ("I510a inactive only", 35, 0),
                              ("I550 log loss", 25, 0), ("I553 beats trees", 40, 0), ("I612 passer alone", 55, 1), ("I902 card only", 20, 0),
                              ("I908 yards", 15, 0), ("I613 five jobs", 70, 1), ("I551 full rule", 45, 0), ("I960 strict", 25, 0)],
    "N24 group 1's own odds on the same pass rules": [("I540", 50, 0), ("I541", 40, 0), ("I591", 35, 1), ("I760", 55, 0), ("I928", 15, 0), ("I943", 20, 0)],
    "D13 (added)": [("I922 plant", 80, 1), ("I923 lag-1", 40, 0), ("I924 B repeats", 45, 1), ("I924 disattenuated", 55, 1), ("I927 2% bar", 8, 0),
                    ("I944 plants", 85, 1), ("I945 passing", 20, 0), ("I945 rushing", 20, 0), ("I947 net of placebo", 12, 0)],
    "N25": [("F908 fix", 90, 1), ("shipped values unaffected", 80, 1), ("I613 build passes", 92, 1), ("I510a table", 85, 1)],
}


def brier(p, y):
    return float(np.mean((np.asarray(p, float) - np.asarray(y, float)) ** 2))


def line(label, pairs):
    if pairs:
        p, y = [a / 100 for a, _ in pairs], [b for _, b in pairs]
        print(f"  {label:44} n {len(pairs):3}  held {sum(y):5.1f} ({100 * np.mean(y):3.0f}%)  average odds {100 * np.mean(p):3.0f}%  Brier {brier(p, y):.3f}")


def bands(pairs):
    for lo, hi in ((0, 35), (35, 56), (56, 101)):
        line(f"  odds {lo}-{hi - 1}%", [x for x in pairs if lo <= x[0] < hi])


def cover(label, marks):
    marks = [m for m in marks if m]
    if marks:
        print(f"  {label:44} {marks.count('i'):3} of {len(marks):3} inside ({100 * marks.count('i') / len(marks):3.0f}%)  above {marks.count('a')}  below {marks.count('b')}")


closed = Path("projects/retro/explore/retro14_closed.txt").read_text(encoding="utf-8")
ids = {m.group(1) for m in re.finditer(r"^([IH]\d+\w?) \[", closed, re.M)}
ex = {i for v in EXCLUDED.values() for i in v}
have = {f"I{i}" for i in [*I, *ex]} | {f"H{h}" for h in H}
assert not ids - have, f"closed but not accounted: {sorted(ids - have)}"
assert not set(I) & ex
print(f"closed list {len(ids)} ids, all accounted for. Scored here but not in the list (open rows or bets): {sorted(have - ids)}")
print("excluded: " + "; ".join(f"{k}: {', '.join(f'I{i}' for i in v)}" for k, v in EXCLUDED.items()))

for who, col in (("CEO", 0), ("Claude", 1)):
    pairs = [(v[col], v[2]) for v in H.values() if v[2] is not None]
    print(f"\n== Hunches, {who} (H268, H279 unclear, left out) ==")
    line("all", pairs)
    bands(pairs)
line("Claude, without H285 (number written after)", [(v[1], v[2]) for k, v in H.items() if v[2] is not None and k != 285])
line("Claude's side bets on hunches", [(p, y) for _, p, y in SIDE])

print("\n== Claude's ideas (all models), one bet a row ==")
pairs = [(v[0], v[1]) for v in I.values()]
line("all", pairs)
bands(pairs)
line("without the odds written after a result", [(v[0], v[1]) for k, v in I.items() if k not in AFTER])
line("odds written after a result", [(v[0], v[1]) for k, v in I.items() if k in AFTER])
print("  " + "; ".join(f"I{k}: {v}" for k, v in AFTER.items()))
for o in ("project", "retro", "dream"):
    line(f"origin {o}", [(v[0], v[1]) for v in I.values() if v[4] == o])
for w in dict.fromkeys(v[3] for v in I.values()):
    line(w, [(v[0], v[1]) for v in I.values() if v[3] == w])

print("\n== The run sessions' added bets (not ideas) ==")
for k, v in EXTRA.items():
    line(k, [(p, y) for _, p, y in v])
line("all except group 1's repeats", [(p, y) for k, v in EXTRA.items() if "group 1" not in k for _, p, y in v])

print("\n== Claude's 80% ranges ==")
cover("ideas", [v[2] for v in I.values()])
cover("hunches", [v[3] for v in H.values()])
cover("all", [v[2] for v in I.values()] + [v[3] for v in H.values()])
for w in dict.fromkeys(v[3] for v in I.values()):
    cover(w, [v[2] for v in I.values() if v[3] == w])
cover("dream", [v[2] for v in I.values() if v[4] == "dream"])
for s in ("a", "b"):
    print(f"  {'above' if s == 'a' else 'below'}: " + ", ".join([f"I{k}" for k, v in I.items() if v[2] == s] + [f"H{k}" for k, v in H.items() if v[3] == s]))
print("\n== P40: under 75% on the next 40 sized bets after retro 13 ==")
new = [v[2] for v in I.values() if v[3] in ("N24", "D13", "N25/N26") and v[2]]
cover("N24 + D13 + N25 + N26", new)
later = [v[2] for v in I.values() if v[3] == "fantasy-projections" and v[2]] + [v[3] for k, v in H.items() if k <= 274]
need = 40 - len(new)
cover(f"those, then fantasy-projections (all {len(later)})", new + later)
print(f"  {need} more needed after the batches; the order inside an exploration is not recorded, so the 40th bet is not fixed.")
print(f"  fewest and most inside over any choice of those {need}: {new.count('i') + max(0, need - sum(m != 'i' for m in later))} to {new.count('i') + min(need, later.count('i'))} of 40")

print("\n== Dreams of retro 13, by model (I980 is not a dream) ==")
for m in ("opus", "haiku", "sonnet"):
    run = [i for i, mm in MODEL.items() if mm == m]
    meas = [i for i in run if i in I]
    d13 = [i for i in meas if I[i][3] == "D13"] + ([901] if m == "opus" else [])
    print(f"  {m:6} written 9  run {len(run)}  measured {len(meas)}  paid {sum(I[i][1] for i in meas)}  expected {sum(I[i][0] for i in meas) / 100:.1f}  in D13 {len(d13)} paid {sum(I[i][1] for i in d13 if i in I)}")
    cover(f"  {m} sizes", [I[i][2] for i in meas])
d = [i for i in MODEL if I.get(i, (0, 0, 0, ""))[3] == "D13"] + [901]
print(f"  D13 ran {len(d)} dreams, {sum(I[i][1] for i in d if i in I)} paid (the prediction: at least 3 of 14)")

# W25: how often each origin pays. All time: the tables on this branch (retro 13's parse). The window: the scored ideas above.
tally: dict[str, list[int]] = {}
for x in Path("projects/IDEAS.md").read_text(encoding="utf-8").splitlines():
    if not re.match(r"\| I\d+\w? \|", x):
        continue
    f = [s.strip() for s in x.split("|")]
    o = "dream" if "`dream" in f[2] else ("retro" if "`retro" in f[2] else "project")
    head = f[-2].split(":", 1)[0] if f[-2].startswith("**") else f[-2][:60]
    vm = re.search(r"graduat|held|confirmed|killed|failed|not planned", head, re.I)
    if vm:
        tally.setdefault(o, []).append(int(vm.group(0).lower() not in ("killed", "failed", "not planned")))
print("\n== W25: share of closed ideas that paid, all time (tables on this branch) ==")
for o, ys in tally.items():
    print(f"  {o:8} closed {len(ys):3}  paid {sum(ys):3} ({100 * np.mean(ys):.0f}%)")
