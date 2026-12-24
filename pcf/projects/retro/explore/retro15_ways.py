# ruff: noqa: E501
"""Retro 15, audit part 1 (2026-12-24): what each way of working gave back since retro 13's counting draft.

Ideas: every idea scored since retro 13 (retro 14's rows and retro 15's, from the two calibration scripts), by the way it
was TESTED. Retro 14's homes N21, EA1, N24, D13, N25/N26 are night batches; fantasy-projections and outcome-distributions
were explorations then. Findings: rows added to FINDINGS.md since commit 57d8569 (retro 13's counting draft), and how many
a file outside their own trail cites (a weak, early measure of "later work used it").
Run from pcf/:  PYTHONIOENCODING=utf-8 python projects/retro/explore/retro15_ways.py > projects/retro/explore/retro15_ways.txt
"""

import contextlib
import io
import re
import subprocess
from collections import defaultdict
from pathlib import Path

r: dict = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(Path("projects/retro/explore/retro15_calibration.py").read_text(encoding="utf-8"), "retro15", "exec"), r)

tab: dict = defaultdict(lambda: [0, 0.0, 0.0])
ids: dict = defaultdict(list)
for i, v in r["r14"]["I"].items():
    w = "exploration" if v[3] in ("fantasy-projections", "outcome-distributions") else "night batch"
    tab[w][0] += 1
    tab[w][1] += v[1]
    tab[w][2] += v[0] / 100
    ids[w].append(i)
for i, v in r["I"].items():
    tab[v[3]][0] += 1
    tab[v[3]][1] += v[1]
    tab[v[3]][2] += v[0] / 100
    ids[v[3]].append(i)
print("IDEAS scored since retro 13, by the way they were tested\nway\tscored\theld (in part 0.5)\texpected at Claude's odds")
for w, (n, h, e) in sorted(tab.items(), key=lambda kv: -kv[1][0]):
    print(f"{w}\t{n}\t{h:g}\t{e:.1f}")

old = subprocess.run(["git", "show", "57d8569:pcf/projects/FINDINGS.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
new = Path("projects/FINDINGS.md").read_text(encoding="utf-8")
row = re.compile(r"^\| *(F\d+) *\|(.*)$", re.M)
had = {m[1] for m in row.finditer(old)}
fresh = [(m[1], m[2]) for m in row.finditer(new) if m[1] not in had]
SKIP = {"FINDINGS.md", "RETRO.md", "KNOWLEDGE.md", "IDEAS.md", "HUNCHES.md", "CONSISTENCY.md"}
texts = {}
for p in [*Path("projects").rglob("*.md"), Path("projects/registry.yaml"), *Path("src").rglob("*.py")]:
    if p.name not in SKIP and "retro" not in p.parts:
        texts[p] = p.read_text(encoding="utf-8", errors="replace")


def way_of(src):
    s = src.lower()
    for pat, w in ((r"pass map|maps/pass", "pass map"), (r"haiku_pilot|funnel", "funnel pilot"), (r"loop/|search loop", "search loop"),
                   (r"night batch|batches/", "night batch"), (r"results\.md|'s build| build\b", "build"), (r"exploration|review2?\.md", "exploration")):
        if re.search(pat, s):
            return w
    return "unclassed"


f: dict = defaultdict(lambda: [0, 0, []])
for fid, rest in fresh:
    cells = [c.strip() for c in rest.strip().strip("|").split("|")]
    w = way_of(cells[-1])
    home = set(re.findall(r"\(([\w\-./]+\.md)\)", cells[-1]))
    homes = {h.split("/")[-2] for h in home if "/" in h}
    cited = [p for p, t in texts.items() if re.search(rf"\b{fid}\b", t) and not homes & set(p.parts)]
    f[w][0] += 1
    f[w][1] += bool(cited)
    f[w][2].append(fid)
print(f"\nFINDINGS rows added since retro 13's draft: {len(fresh)}\nway (from the row's source cell)\trows\tcited outside their own project")
for w, (n, c, fl) in sorted(f.items(), key=lambda kv: -kv[1][0]):
    print(f"{w}\t{n}\t{c}\te.g. {' '.join(fl[:6])}")
