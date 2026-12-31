"""What `pcf brain show` would have sent back for this period's real row lookups (transcripts, totals only)."""
import glob, json, os, re, statistics as st
from pcf.core import brain
SINCE = "2026-12-26T19:46"
rows = {r.id for r in brain.everything()}
old = new = n = 0; ratio = []
for f in glob.glob(os.path.expanduser("~/.claude/projects/C--Users-jacka-Documents-GitHub-FFInsights*/*.jsonl")):
    if os.path.getmtime(f) < 1.7981e9: continue
    calls = {}
    for line in open(f, encoding="utf8", errors="ignore"):
        if "tool_use" not in line and "tool_result" not in line: continue
        try: r = json.loads(line)
        except ValueError: continue
        if (r.get("timestamp") or "") < SINCE: continue
        for x in (r.get("message") or {}).get("content") or []:
            if not isinstance(x, dict): continue
            if x.get("type") == "tool_use" and x["name"] in ("Bash", "PowerShell", "Grep"):
                q = json.dumps(x["input"])
                ids = [i for i in dict.fromkeys(brain.ID.findall(q)) if i in rows]
                if ids and re.search(r"HUNCHES|IDEAS|FINDINGS", q) and re.search(r"grep|Grep|pattern", q) and not re.search(r"write_bytes|write_text|git commit|\.write\(|brain", q): calls[x["id"]] = ids
            elif x.get("type") == "tool_result" and x.get("tool_use_id") in calls:
                c = x["content"]; size = len(c) if isinstance(c, str) else sum(len(y.get("text", "")) for y in c)
                a = len(brain.show(calls[x["tool_use_id"]])); old += size; new += a; n += 1; ratio.append(a / max(size, 1))
print(f"{n} lookups by id: {old:,} characters came back; `brain show` sends {new:,} ({new / old:.0%}); median lookup {st.median(ratio):.0%}")
