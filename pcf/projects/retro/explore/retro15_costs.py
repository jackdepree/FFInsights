# ruff: noqa: E501
"""Retro 15, audit part 1 (2026-12-24): tokens by piece of work since retro 13's counting draft.

retro14_costs.py's charging rule (the working folder, split by branch where a folder held two builds; once per message id;
subagents count) with loop/cost.py's list prices. Main-checkout messages are split by transcript: the two long chats
against the rest. Totals only; no transcript text is read into the output. A message's cost is at API list price, not what
the CEO's plan charges. Run from pcf/:  python projects/retro/explore/retro15_costs.py > projects/retro/explore/retro15_costs.txt
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "loop"))
from cost import CHAT, price  # noqa: E402

ROOT = Path.home() / ".claude" / "projects"
SINCE = "2026-12-18T03:48"
seen: set = set()
rows: dict = defaultdict(lambda: [0, 0, 0, 0, 0.0, None, None, defaultdict(int)])
unpriced: dict = defaultdict(int)
ways: dict = defaultdict(lambda: [0, 0, 0.0])  # way -> messages, tokens, USD

# Way of working, hand-mapped from the folder (-> branch) name. Opus messages are the two orchestrator chats and their
# reviews wherever they ran, so they are one row of their own and are not charged to any way.
RULES = [
    (r"pass-map", "pass map"), (r"funnel|pilot-scorer", "funnel pilot"), (r"-> game-simulator|-> team-capital|opportunity-round3|fantasy-v1", None),
    (r"loop-lap", "search loop"), (r"od-explore|fp-explore|fp-brief|team-capital-explore|team-capital-second-look", "exploration or brief"),
    (r"retro-?1[345](?!-dream)|retro14-sort|retro15-", "retro"), (r"n24-|n25-|n26-|n27-|d13-|batch-n21", "night batch"),
]


def way(b, kind):
    if kind == "opus":
        return "orchestrators (Opus: both chats and reviews)"
    if "opportunity-round3" in b or "fantasy-v1" in b:
        return "build"
    if "-> game-simulator" in b:
        return "exploration or brief"
    for rx, w in RULES:
        if w and re.search(rx, b):
            return w
    return "other: " + b


def where(r, f):
    cwd = (r.get("cwd") or "").replace("\\", "/")
    m = re.search(r"\.claude/worktrees/([^/]+)", cwd)
    if not m:
        return "main: strategy chat" if CHAT in str(f) else f"main: session {f.relative_to(ROOT).parts[1][:8]}"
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
            if r.get("timestamp", "")[:16] < SINCE:
                continue
            b = where(r, f)
            t = rows[b]
            fresh = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
            cached, out = u.get("cache_read_input_tokens", 0), u.get("output_tokens", 0)
            try:
                kind, _, usd = price(str(m.get("model")), u)
            except ValueError:
                kind, usd = "other", 0.0
                unpriced[str(m.get("model"))] += fresh + cached + out
            ts = r.get("timestamp", "")[:10]
            t[0] += 1
            t[1] += fresh
            t[2] += cached
            t[3] += out
            t[4] += usd
            t[5] = min(t[5] or ts, ts)
            t[6] = max(t[6] or ts, ts)
            t[7][kind] += fresh + cached + out
            w = ways[way(b, kind)]
            w[0] += 1
            w[1] += fresh + cached + out
            w[2] += usd

if __name__ == "__main__":
    print(f"SINCE {SINCE} UTC. folder (-> branch)\tmessages\tfresh M\tcached M\toutput M\tUSD list\tfirst\tlast\tshare of tokens by model")
    for b, v in sorted(rows.items(), key=lambda kv: -kv[1][4]):
        tot = v[1] + v[2] + v[3]
        mix = " ".join(f"{k}:{100 * n / tot:.0f}%" for k, n in sorted(v[7].items(), key=lambda kv: -kv[1]) if tot and n)
        print(f"{b}\t{v[0]}\t{v[1] / 1e6:.2f}\t{v[2] / 1e6:.2f}\t{v[3] / 1e6:.3f}\t{v[4]:.2f}\t{v[5]}\t{v[6]}\t{mix}")
    s = [sum(v[i] for v in rows.values()) for i in range(5)]
    print(f"all\t{s[0]}\t{s[1] / 1e6:.2f}\t{s[2] / 1e6:.2f}\t{s[3] / 1e6:.3f}\t{s[4]:.2f}")
    print("\nBY WAY OF WORKING\tmessages\ttokens M\tUSD list")
    for k, v in sorted(ways.items(), key=lambda kv: -kv[1][2]):
        print(f"{k}\t{v[0]}\t{v[1] / 1e6:.1f}\t{v[2]:.2f}")
    print("unpriced models (tokens):", dict(unpriced))
