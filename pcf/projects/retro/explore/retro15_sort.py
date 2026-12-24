# ruff: noqa: E501
"""Retro 15, step 1 (2026-12-24): every open idea and hunch with its home, the home's state, and the parse checks
(W17, W24, W29, W33). The homes are read by hand from each row's status and NIGHT_BATCHES.md; the script asserts every
open row is placed exactly once.

Run from pcf/:  PYTHONIOENCODING=utf-8 python projects/retro/explore/retro15_sort.py > projects/retro/explore/retro15_sort.txt
"""

import re
from pathlib import Path

P = Path("projects")


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


rows, section, order = {}, None, []
for line in (P / "IDEAS.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("## "):
        section = line[3:].strip()
    elif re.match(r"\| *I\d+\w? *\|", line):
        c = cells(line)
        order.append(c[0])
        rows[c[0]] = (section, c[-1])
head, hopen = None, []
for line in (P / "HUNCHES.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("| #"):
        head = cells(line)
    elif re.match(r"\| *H\d+\w? *\|", line):
        d = dict(zip(head, cells(line)))
        v = re.sub(r"[*_]", "", d.get("Verdict", ""))
        if not re.match(r"\s*(held|failed|unclear|in part|mixed|partly|closed)", v, re.I):
            hopen.append(d["#"])
iopen = [k for k, (s, _) in rows.items() if s == "Open"]

# home: (state, data group, cost, ids)
HOMES = {
    "night batch N11 (February 2027)": ("unrun; waits for 2026's season", "2026 results", "session", "I6 I8 I42 I173 I211 I256"),
    "career-snaps' build": ("unrun; not kicked off", "snap histories", "session", "I201 I202 I205"),
    "kicker-dst's build": ("unrun; not kicked off", "kicking plays", "session", "I264 I1074"),
    "night batch N20": ("unrun", "roles v2", "session", "I700 I709 I729"),
    "night batch N22": ("unrun", "WAR's board", "quick", "I832 I833"),
    "night batch N23": ("unrun", "margin and snap ranges", "quick", "I786b I789b I883"),
    "night batch D14": ("unrun", "dreams: mixed", "session", "I900 I903 I904 I921 I1071 I1073 I1075 I1076 I1077"),
    "outcome-distributions' build": ("unrun", "ranges", "quick", "I1078"),
    "game-simulator's build, v1 brief": ("unrun; brief agreed", "play-by-play draws", "session", "I1125 I1126 I1127 I1128 I1130 I1136 I1137 I1138 I1139"),
    "game-simulator, 'waiting for v2' (FLAG: v2 is named, not scheduled)": ("the v1 brief defers them to a v2 that has no date", "play-by-play draws", "session", "I255 I443 I521 I780 I781 I782 I783"),
    "game-simulator, 'forecasts, not realism' (FLAG: v1 won't test them)": ("the v1 brief sets them aside", "game forecasts", "quick", "I587 I920"),
    "team-capital's build": ("unrun; brief agreed", "contracts", "session", "I882 I1143 I1145 I1146 H327"),
    "team-capital's next version (FLAG: not a listed build)": ("needs deals signed from 2025 on", "contracts", "expensive (waits for data)", "I1144"),
    "the loop's leftovers (FLAG: no batch number, 'waits for a batch')": ("unrun; the loop is parked", "player-season receiving and rushing", "session", "I1098 I1099 I1116 H297 H310 H311 H312"),
    "the older-seasons batch": ("unrun; ready", "2013-2015 participation", "session", "I1133 H325"),
    "the pass map's version 2 (FLAG: not in NIGHT_BATCHES.md)": ("unrun; nothing schedules it", "2022-2024 charting", "quick", "I1147 H326"),
    "the money expert (not kicked off)": ("unrun", "contracts and team decisions", "session", "H18"),
    "no home (FLAG: W17)": ("open for a game-plan part, no build named", "backup starts", "quick", "H141"),
}
placed: list[str] = []
for _, (_, _, _, ids) in HOMES.items():
    placed += ids.split()
opened = set(iopen) | set(hopen)
assert len(placed) == len(set(placed)), "placed twice"
assert set(placed) == opened, f"open, not placed: {sorted(opened - set(placed))}; placed, not open: {sorted(set(placed) - opened)}"

print(f"open: {len(iopen)} ideas, {len(hopen)} hunches\n")
for home, (state, data, cost, ids) in HOMES.items():
    print(f"{home}\n  state: {state} | data: {data} | cost: {cost}\n  {len(ids.split())}: {', '.join(ids.split())}")
flagged = [i for h, v in HOMES.items() if "FLAG" in h for i in v[3].split()]
print(f"\nflagged homes (W17 / W24): {len(flagged)} of {len(placed)}: {', '.join(flagged)}")

stale = [k for k in iopen if "its exploration), unrun" in rows[k][1]]
print(f"\nrows whose home text is stale (says an exploration that has run): {', '.join(stale) or 'none'}")
dup = sorted({k for k in order if order.count(k) > 1})
print(f"ids on more than one row: {', '.join(dup) or 'none'}")


def verdict(status):
    m = re.match(r"\**\s*(graduated|killed|closed)", status, re.I)
    return m.group(1).lower() if m else None


print("\n== W33: rows in Open that carry a verdict ==")
print(", ".join(k for k in iopen if verdict(rows[k][1])) or "none")
print("\n== rows filed in the wrong closed table (Graduated holding Killed or Closed, or the reverse) ==")
for sec, bad in (("Graduated", ("killed", "closed")), ("Killed", ("graduated",))):
    hit = [k for k, (s, st) in rows.items() if s.startswith(sec) and verdict(st) in bad]
    print(f"in {sec}: {len(hit)}: {', '.join(hit)}")
tagged = [k for k, (_, st) in rows.items() if re.search(r"`(combine|range|column|cause)`", st)]
alltext = (P / "IDEAS.md").read_text(encoding="utf-8")
print(f"\n== P43's kind tags written in IDEAS.md == {len(re.findall(r'`(?:combine|range|column|cause)`', alltext))}")
