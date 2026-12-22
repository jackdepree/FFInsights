# ruff: noqa: E501, B905
"""Retro 14, step 2's input (2026-12-22): every idea and hunch closed since retro 13's counting draft, on all three branches.

"Closed since" = not closed in the files at retro 13's draft commit (absent or open) and closed now on this branch or a
project branch. The score script reads this list and must account for every id in it.
Run from pcf/:  PYTHONIOENCODING=utf-8 uv run python projects/retro/explore/retro14_closed.py > projects/retro/explore/retro14_closed.txt
"""

import re
import subprocess

DRAFT = subprocess.run(["git", "log", "--format=%h", "--diff-filter=A", "--", "projects/retro/retro13_draft.md"], capture_output=True, check=True, text=True).stdout.split()[-1]
REFS = ["HEAD", "pcf/fantasy-projections", "pcf/outcome-distributions"]


def show(ref, name):
    q = subprocess.run(["git", "show", f"{ref}:pcf/projects/{name}"], capture_output=True, check=True)
    return q.stdout.decode("utf-8")


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def read(ref):
    out = {}
    sec = head = None
    for line in show(ref, "IDEAS.md").splitlines():
        if line.startswith("## "):
            sec = line[3:].strip()
        elif re.match(r"\| *I\d+\w? *\|", line):
            c = cells(line)
            out[c[0]] = {"closed": sec != "Open", "sec": sec, "idea": c[1], "expect": c[-2], "status": c[-1]}
    for line in show(ref, "HUNCHES.md").splitlines():
        if line.startswith("| #"):
            head = cells(line)
        elif re.match(r"\| *H\d+\w? *\|", line):
            d = dict(zip(head, cells(line)))
            v = re.sub(r"[*_]", "", d["Verdict"])
            out[d["#"]] = {"closed": bool(re.match(r"\s*(held|failed|unclear|in part)", v, re.I)), "sec": "hunch", "idea": d["Our bet"],
                           "expect": f"CEO: {d.get(chr(67) + 'EO' + chr(39) + 's confidence and expected size', '')} || Claude: {d.get('Claude expected', '')}", "status": d["Verdict"]}
    return out


before = read(DRAFT)
now = [read(r) for r in REFS]
closed = {}
for d in now:
    for k, v in d.items():
        if v["closed"] and not before.get(k, {}).get("closed") and k not in closed:
            closed[k] = v
print(f"retro 13 draft commit {DRAFT}; closed since: {len(closed)} ({sum(k[0] == 'I' for k in closed)} ideas, {sum(k[0] == 'H' for k in closed)} hunches)")
for k in sorted(closed, key=lambda s: (s[0], int(re.match(r"\D(\d+)", s).group(1)), s)):
    v = closed[k]
    org = "-" if k[0] == "H" else ("dream" if "`dream" in v["idea"][:40] else ("retro" if v["idea"].startswith("`retro") else "project"))
    print(f"\n{k} [{org}] {v['sec']}\n  idea: {v['idea'][:150]}\n  expect: {v['expect'][:330]}\n  status: {v['status'][:260]}")
