# ruff: noqa: E501
"""Retro 14, step 2 (W18, 2026-12-22): what each piece of work cost, in tokens, charged by the folder the work ran in.
Retro 13's script with a new cut: retro 13's counting draft (57d8569, 2026-12-17 22:48 local). A message is charged to its
working folder (`cwd`): a worktree under .claude/worktrees is named by its folder, and a worktree that held two pieces of
work is split by its branch name at the time; everything else is the main checkout. Counted once per message id; subagents
count. Totals only. The last row of the window is whatever had run when the script did.
Run from pcf/:  python projects/retro/explore/retro14_costs.py > projects/retro/explore/retro14_costs.txt
(CLAUDE_TRANSCRIPTS overrides the transcripts folder; the default is ~/.claude/projects.)
"""

import json
import os
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_TRANSCRIPTS", Path.home() / ".claude" / "projects"))
SINCE = "2026-12-18T03:48"  # retro 13's counting draft (57d8569, 2026-12-17 22:48 local), in UTC
seen = set()
tot = {k: defaultdict(lambda: [0, 0, 0, 0, None, None]) for k in ("since",)}


def where(r):
    cwd = (r.get("cwd") or "").replace("\\", "/")
    m = re.search(r"\.claude/worktrees/([^/]+)", cwd)
    if not m:
        return "main checkout"
    folder = re.sub(r"-[0-9a-f]{6}$", "", m.group(1))
    br = re.sub(r"^(claude|pcf)/", "", r.get("gitBranch") or "")
    br = re.sub(r"-[0-9a-f]{6}$", "", br)
    return folder if br in ("", "main", "HEAD", folder) else f"{folder} -> {br}"


for d in ROOT.iterdir():
    if "FFInsights" not in d.name:
        continue
    for f in d.rglob("*.jsonl"):
        for line in f.open(encoding="utf-8", errors="replace"):
            if '"usage"' not in line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            m = r.get("message") or {}
            u, mid = m.get("usage"), m.get("id")
            if not u or not mid or mid in seen:
                continue
            seen.add(mid)
            ts = r.get("timestamp", "")[:10]
            for k in ("since",):
                if r.get("timestamp", "")[:16] < SINCE:
                    continue
                t = tot[k][where(r)]
                t[0] += u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                t[1] += u.get("cache_read_input_tokens", 0)
                t[2] += u.get("output_tokens", 0)
                t[3] += 1
                t[4] = min(t[4] or ts, ts)
                t[5] = max(t[5] or ts, ts)

for k, title in (("since", f"SINCE RETRO 13'S DRAFT ({SINCE} UTC on)"),):
    print(f"\n{title}")
    rows = sorted(tot[k].items(), key=lambda kv: -(kv[1][0] + kv[1][1] + kv[1][2]))
    print(f"{'folder (-> branch when a folder held a second build)':<56}{'messages':>9}{'fresh in (M)':>14}{'cached in (M)':>15}{'output (M)':>12}  dates")
    for b, (fi, ci, o, n, a, z) in rows:
        print(f"{b:<56}{n:>9}{fi / 1e6:>14.1f}{ci / 1e6:>15.1f}{o / 1e6:>12.2f}  {a} to {z}")
    s = [sum(v[i] for v in tot[k].values()) for i in range(4)]
    print(f"{'all':<56}{s[3]:>9}{s[0] / 1e6:>14.1f}{s[1] / 1e6:>15.1f}{s[2] / 1e6:>12.2f}")
