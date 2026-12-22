"""Tokens this session has used so far, in millions, counting context that was re-read. Reads only this worktree's own transcript."""

import json
import re
from pathlib import Path

root = next(p for p in Path(__file__).resolve().parents if (p / ".git").exists())
folder = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root))
seen = {}
for f in folder.rglob("*.jsonl"):
    for line in open(f, encoding="utf-8", errors="ignore"):
        if '"usage"' in line:
            m = json.loads(line).get("message") or {}
            if m.get("usage"):
                seen[m.get("id")] = m["usage"]
keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
print(f"{sum(u.get(k) or 0 for u in seen.values() for k in keys) / 1e6:.1f} million tokens")
