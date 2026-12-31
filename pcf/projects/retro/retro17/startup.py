"""How full a session is before it does anything, and what fills it by the end. Totals only."""
import glob, json, os, statistics as st
S = "2026-12-26T19:46"; rows = []
for f in glob.glob(os.path.expanduser("~/.claude/projects/*FFInsights*/*.jsonl")):
    if "464bd7da" in f or "6601801e" in f: continue
    seen, att = {}, {}
    first_ts = None
    for l in open(f, encoding="utf-8", errors="ignore"):
        try: r = json.loads(l)
        except ValueError: continue
        ts = r.get("timestamp") or ""; first_ts = first_ts or (ts or None)
        m = r.get("message") or {}
        if isinstance(m, dict) and m.get("usage") and "claude" in str(m.get("model")):
            u = m["usage"]; seen[m["id"]] = ((u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0), u.get("cache_read_input_tokens") or 0, m["model"], ts)
    if not seen or (first_ts or "") < S: continue
    v = list(seen.values()); rows.append((os.path.dirname(f).split("worktrees-")[-1][-34:], v[0][2][7:17], len(v), v[0][0], v[0][1], v[min(5, len(v)-1)][0], max(x[0] for x in v), sum(x[0] for x in v)))
print(f"{'session':36}{'model':12}{'req':>5}{'first':>8}{'cached':>8}{'5th':>8}{'max':>9}")
for r in sorted(rows, key=lambda r: -r[2]): print(f"{r[0]:36}{r[1]:12}{r[2]:5}{r[3]:8}{r[4]:8}{r[5]:8}{r[6]:9}")
print("sessions", len(rows), "median first", st.median(r[3] for r in rows), "share of all context that is the first request's size", sum(r[2]*r[3] for r in rows)/sum(r[7] for r in rows))
