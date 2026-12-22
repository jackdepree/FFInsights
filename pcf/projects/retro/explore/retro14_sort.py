# ruff: noqa: E501, E741, B905
"""Retro 14, step 1 (2026-12-22): parse IDEAS.md and HUNCHES.md on this branch and the two project branches.

An id is open if it sits in an Open table (ideas) or has no verdict (hunches) on the branch that last changed it. A row
left in Open on a project branch that forked before this branch closed it is stale, and is listed apart.
Run from pcf/:  PYTHONIOENCODING=utf-8 uv run python projects/retro/explore/retro14_sort.py > projects/retro/explore/retro14_sort.txt
"""

import re
import subprocess

BRANCHES = {"HEAD": "HEAD", "fp": "pcf/fantasy-projections", "od": "pcf/outcome-distributions"}


def show(ref, path):
    return subprocess.run(["git", "show", f"{ref}:pcf/projects/{path}"], capture_output=True, check=True).stdout.decode("utf-8")


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def ideas(ref):
    out, sec = {}, None
    for line in show(ref, "IDEAS.md").splitlines():
        if line.startswith("## "):
            sec = line[3:].strip()
        elif re.match(r"\| *I\d+\w? *\|", line):
            c = cells(line)
            if c[0] in out:
                print(f"  duplicated row on {ref}: {c[0]} (identical: {out[c[0]] == (sec, c)})")
            out[c[0]] = (sec, c)
    return out


def hunches(ref):
    out = {}
    head = None
    for line in show(ref, "HUNCHES.md").splitlines():
        if line.startswith("| #"):
            head = cells(line)
        elif re.match(r"\| *H\d+\w? *\|", line):
            c = cells(line)
            if c[0] in out:
                print(f"  duplicated hunch row on {ref}: {c[0]}")
            out[c[0]] = (dict(zip(head, c)), c, len(c) == len(head))
    return out


I = {k: ideas(v) for k, v in BRANCHES.items()}
H = {k: hunches(v) for k, v in BRANCHES.items()}
base = ideas(subprocess.run(["git", "merge-base", "HEAD", BRANCHES["od"]], capture_output=True, check=True, text=True).stdout.strip())

print("== Ideas: rows per branch and section ==")
for k, d in I.items():
    n = {}
    for sec, _ in d.values():
        n[sec] = n.get(sec, 0) + 1
    print(f"  {k:5} {len(d)} {n}")

ids = sorted({i for d in I.values() for i in d}, key=lambda s: (int(re.match(r"I(\d+)", s).group(1)), s))
open_, stale = [], []
for i in ids:
    where = {k: d[i][0] for k, d in I.items() if i in d}
    if "Open" not in where.values():
        continue
    closed = [k for k, s in where.items() if s != "Open"]
    if closed:
        stale.append((i, where))
    else:
        k = "HEAD" if "HEAD" in where else ("od" if "od" in where else "fp")
        open_.append((i, k, where))

print(f"\n== Open ideas, all three branches merged: {len(open_)} ==")
print(f"   on HEAD: {sum(k == 'HEAD' for _, k, _ in open_)}; only on a project branch: {sum(k != 'HEAD' for _, k, _ in open_)}")
for i, k, where in open_:
    c = I[k][i][1]
    diff = {b: I[b][i][1][-1] for b in where}
    flag = "  [branches differ]" if len(set(diff.values())) > 1 else ""
    org = "dream" if "`dream" in c[1][:40] else ("retro" if re.match(r"`retro", c[1]) else "project")
    st = c[-1]
    w33 = "  W33?" if re.search(r"graduat|killed|not planned|failed|\bheld\b|unclear|closed", st, re.I) else ""
    print(f"  {i:6} {k:4} {org:7}{flag}{w33}\n         idea: {c[1][:170]}\n         expect: {c[-2][:200]}\n         status: {st[:330]}")

print(f"\n== Open on one branch, closed on another (stale copies): {len(stale)} ==")
for i, where in stale:
    print(f"  {i}: " + ", ".join(f"{k}={s}" for k, s in where.items()))

print("\n== Hunches: rows per branch ==")
for k, d in H.items():
    print(f"  {k:5} {len(d)}  malformed: {[h for h, v in d.items() if not v[2]]}")
hids = sorted({h for d in H.values() for h in d}, key=lambda s: (int(re.match(r"H(\d+)", s).group(1)), s))
print("\n== Hunches whose verdict cell lacks a closing verdict, or that differ between branches ==")
for h in hids:
    v = {k: d[h][0].get("Verdict", "?") for k, d in H.items() if h in d}
    newest = v.get("od") if (v.get("HEAD") is None) else v.get("HEAD")
    head = re.sub(r"[*_]", "", newest or "")[:60]
    settled = re.match(r"\s*(held|failed|unclear|in part|held in part|mixed|partly)", head, re.I)
    differ = len(set(v.values())) > 1
    if not settled or re.match(r"\s*(mixed|partly)", head, re.I) or re.search(r"proposed", head, re.I) or differ:
        print(f"  {h}: " + " || ".join(f"{k}: {x[:220]}" for k, x in v.items() if differ or k == next(iter(v))))
