# ruff: noqa: E501
"""The gap finder, first try: reads our own logs, no model and no Claude. Lists where we don't know something.

    python projects/autopilot/gaps.py > projects/autopilot/GAPS.md

1 experts that are built and that no other project's `depends_on` names; 2 findings and ideas that ended
"unclear", "not shown" or "couldn't see it"; 3 graduated ideas whose row says they aren't wired in or name no home;
4 how many findings each position has on forecasting, on whose it is and on causes (keyword counts, so rough);
5 how often each kind of idea has held lately, to rank with."""
import collections
import csv
import re
from pathlib import Path

import yaml

P = Path(__file__).resolve().parents[1]
rows = lambda f, k: [r.strip().strip("|").split("|") for r in (P / f).read_text(encoding="utf-8").splitlines() if re.match(rf"\| {k}\d", r)]  # noqa: E731
clean = lambda s, n=150: (lambda t: t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "...")(re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r"[*`]", "", s)).strip())  # noqa: E731
print("# Gaps in what we know, found by code\n\nMade by `gaps.py`. A list to think from, not a verdict.\n")

reg = yaml.safe_load((P / "registry.yaml").read_text(encoding="utf-8"))
pr = reg["projects"] if isinstance(reg, dict) else reg
used = collections.Counter(d for p in pr for d in p.get("depends_on") or [])
live = collections.Counter(d for p in pr if p["status"] in ("done", "building", "validating") for d in p.get("depends_on") or [])
done = [p for p in pr if p["status"] == "done" and p.get("cadence")]
print("## 1. Built, but no finished project reads it\n")
for p in done:
    if not live[p["id"]]:
        print(f"- `{p['id']}`: {used[p['id']]} planned reader(s). {clean(p.get('summary', ''), 110)}")

F, ideas, H = rows("FINDINGS.md", "F"), rows("IDEAS.md", "I"), rows("HUNCHES.md", "H")
weak = re.compile(r"couldn't see|can't see|cannot see|too weak|not shown|\bunclear\b", re.I)
print("\n## 2. We looked and couldn't tell\n")
hits = [(r[0].strip(), clean(r[1])) for r in F if weak.search(r[-2])] + [(r[0].strip(), clean(r[1])) for r in ideas if len(r) == 3 and re.match(r"\s*\**[^(]{0,60}(unclear|couldn't see|can't see|not shown)", r[2], re.I)]
hh = [(r[0].strip(), clean(r[5])) for r in H if len(r) > 9 and re.match(r"\s*\**[^(]{0,40}unclear", r[9], re.I)]
print(f"{len(hits)} findings and ideas, {len(hh)} hunches. The newest of each:\n")
key = lambda x: -int(re.search(r"\d+", x[0])[0])  # noqa: E731
for a, b in sorted(hits, key=key)[:12] + sorted(hh, key=key)[:12]:
    print(f"- {a}: {b}")

print("\n## 3. It worked, and nothing uses it yet\n")
for r in ideas:
    if len(r) == 3 and re.search(r"graduated", r[2][:40], re.I) and re.search(r"not wired|not shipped|unwired|isn't wired", r[2], re.I):
        print(f"- {r[0].strip()}: {clean(r[1])}")

print("\n## 4. Findings by position and question\n\n| Position | Forecasts | Whose is it | Causes |\n|---|---|---|---|")
POS = {"Quarterbacks": r"\bQBs?\b|quarterback", "Backs": r"\bRBs?\b|\bbacks?\b|runner|rusher\b", "Receivers": r"\bWRs?\b|receiver", "Tight ends": r"\bTEs?\b|tight end", "Offensive line": r"\bOL\b|linem[ae]n|\bline\b|tackle's", "Pass rush and front": r"\bDL\b|pass rush|edge|defensive line", "Linebackers": r"\bLBs?\b|linebacker", "Corners and safeties": r"\bDBs?\b|\bCBs?\b|corner|safet(y|ies)"}
Q = [r"next (game|season)|forecast|predict|error", r"mover|moves|follows|travel|the team's|his team|belongs", r"absen|matched|when .{0,30} is out|goes out|natural|because|cause"]
for name, pat in POS.items():
    got = [" ".join(r[1:6]) for r in F if re.search(pat, r[1] + " " + r[2])]
    print(f"| {name} | " + " | ".join(str(sum(bool(re.search(q, g, re.I)) for g in got)) for q in Q) + " |")

print("\n## 5. How often each kind of idea has held (Claude's ideas, retro 16)\n")
s = list(csv.DictReader((P / "retro/retro16/scores.csv").open(encoding="utf-8")))
by = collections.defaultdict(list)
for r in s:
    if r["id"].startswith("I") and r["outcome"] not in ("", "u", "?"):
        by[r["kind"]].append(float(r["outcome"]))
for k, v in sorted(by.items(), key=lambda x: -sum(x[1]) / len(x[1])):
    print(f"- {k}: {sum(v):g} of {len(v)}")
