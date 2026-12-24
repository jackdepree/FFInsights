# ruff: noqa: E501
"""Retro 15, step 2's input (2026-12-24): every idea and hunch closed on this branch since retro 14's counting draft
(195e771) that retro 14 didn't already score (retro14_closed.txt).

"Closed" = an idea outside the Open table, or a hunch whose verdict cell starts with held / failed / unclear / in part.
Run from pcf/:  PYTHONIOENCODING=utf-8 python projects/retro/explore/retro15_closed.py > projects/retro/explore/retro15_closed.txt
"""

import re
import subprocess
from pathlib import Path

DRAFT = "195e771a"


def show(ref, name):
    return subprocess.run(["git", "show", f"{ref}:pcf/projects/{name}"], capture_output=True, check=True).stdout.decode("utf-8")


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def read(ref):
    out, sec, head = {}, None, None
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
            v = re.sub(r"[*_]", "", d.get("Verdict", ""))
            ceo = next((d[k] for k in d if k.startswith("CEO")), "")
            out[d["#"]] = {"closed": bool(re.match(r"\s*(held|failed|unclear|in part|mixed|partly|closed)", v, re.I)), "sec": "hunch",
                           "idea": d.get("Our bet", ""), "expect": f"CEO: {ceo} || Claude: {d.get('Claude expected', '')}", "status": d.get("Verdict", "")}
    return out


def key(s):
    return (s[0], int(re.match(r"\D(\d+)", s).group(1)), s)


before, now = read(DRAFT), read("HEAD")
scored = set(re.findall(r"^([IH]\d+\w?) \[", Path("projects/retro/explore/retro14_closed.txt").read_text(encoding="utf-8"), re.M))
closed = {k: v for k, v in now.items() if v["closed"] and not before.get(k, {}).get("closed") and k not in scored}
new_open = {k: v for k, v in now.items() if not v["closed"]}
born = {k for k in now if k not in before}
print(f"closed since {DRAFT}, not scored at retro 14: {len(closed)} ({sum(k[0] == 'I' for k in closed)} ideas, {sum(k[0] == 'H' for k in closed)} hunches)")
print(f"open now: {sum(k[0] == 'I' for k in new_open)} ideas, {sum(k[0] == 'H' for k in new_open)} hunches; rows born since the draft: {sum(k[0] == 'I' for k in born)} ideas, {sum(k[0] == 'H' for k in born)} hunches")
for k in sorted(closed, key=key):
    v = closed[k]
    org = "-" if k[0] == "H" else ("dream" if "`dream" in v["idea"][:40] else ("retro" if v["idea"].startswith("`retro") else "project"))
    print(f"\n{k} [{org}] {v['sec']}{' (born since)' if k in born else ''}\n  idea: {v['idea'][:200]}\n  expect: {v['expect'][:420]}\n  status: {v['status'][:420]}")
print("\n== Still open ==")
for k in sorted(new_open, key=key):
    v = new_open[k]
    print(f"\n{k} {v['sec']}{' (born since)' if k in born else ''}\n  idea: {v['idea'][:140]}\n  expect: {v['expect'][:200]}\n  status: {v['status'][:420]}")
