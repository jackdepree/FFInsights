"""Retro 16's costs since retro 15's commit (2026-12-24 10:40 -0500), at list-price weights; only totals are printed. By session group."""
import collections, glob, json, os, sys
from datetime import datetime
T0 = datetime.fromisoformat("2026-12-24T10:40:00-05:00")
P = {"opus": (5, 25, .5, 10), "sonnet": (3, 15, .3, 6), "haiku": (1, 5, .1, 2)}
sess = collections.defaultdict(lambda: [0, 0.0, "", collections.Counter()]); seen = set()
for f in glob.glob(os.path.expanduser("~/.claude/projects/*FFInsights*/**/*.jsonl"), recursive=True):
    if os.path.getmtime(f) < T0.timestamp(): continue
    root = f.replace("\\", "/").split("/projects/")[1].split("/")[1].replace(".jsonl", "")
    for l in open(f, encoding="utf-8", errors="ignore"):
        if '"usage"' not in l: continue
        try: d = json.loads(l)
        except ValueError: continue
        m = d.get("message") or {}; u = m.get("usage"); k = (m.get("id"), d.get("requestId"))
        if not u or k in seen or datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")) < T0: continue
        seen.add(k); p = P[next((x for x in P if x in m.get("model", "")), "sonnet")]
        i, o, r, w = u.get("input_tokens", 0), u.get("output_tokens", 0), u.get("cache_read_input_tokens", 0) or 0, u.get("cache_creation_input_tokens", 0) or 0
        s = sess[root]; s[0] += i + o + r + w; s[1] += (i * p[0] + o * p[1] + r * p[2] + w * p[3]) / 1e6; s[3][m.get("model", "?")] += 1; s[2] = d.get("gitBranch", "") or s[2]
tot = sum(s[1] for s in sess.values()); print(f"sessions {len(sess)}, list cost ${tot:.0f}")
for k, s in sorted(sess.items(), key=lambda x: -x[1][1])[:24]: print(f"{k[:8]} ${s[1]:6.1f} {100*s[1]/tot:3.0f}% {s[0]/1e6:6.1f}M {s[3].most_common(1)[0][0]:18s} {s[2]}")
