# ruff: noqa: E501
"""Where tokens go: cost by session and by kind of token, cache rewrites, and what each tool put in the context.

One script for every retro (each used to write its own). Reads Claude Code's local transcripts and prints totals only.
From pcf/: python projects/retro/usage.py 2026-12-26T19:46   (UTC). List prices per million tokens, read 2026-12-22:
input, 5-minute write, 1-hour write, cache read, output."""
import collections, concurrent.futures as cf, glob, json, os, re, sys

PRICE = {"opus": (4, 5, 8, .2, 20), "sonnet": (2, 2.5, 4, .1, 10), "haiku": (.1, .125, .2, .01, .5), "haiku_long": (.5, .625, 1, .05, 2.5)}
SINCE = sys.argv[1] if len(sys.argv) > 1 else "2026-12-31T18:00"
ROOT = os.path.expanduser("~/.claude/projects/")
NAMES = {"464bd7da-2267-4d8f-a340-4eb8f6477482": "STRATEGY", "6601801e-4f4b-4355-a27e-f6737de233fd": "BUILD"}
LOGS = re.compile(r"(HUNCHES|IDEAS|FINDINGS|RETRO|KNOWLEDGE|CONSISTENCY|NIGHT_BATCHES)\.md|registry\.yaml")


def kind_of(name, inp):
    c = str(inp.get("command") or inp.get("file_path") or inp.get("path") or "")
    if LOGS.search(c):
        return "logs (" + name + ")"
    if name in ("Bash", "PowerShell"):
        for k, pat in (("tests", r"pytest"), ("git", r"\bgit (?!-C \S+ branch)"), ("python", r"python"), ("read files", r"\b(cat|sed -n|head|tail|grep)\b")):
            if re.search(pat, c):
                return "shell: " + k
        return "shell: other"
    return name


def one(path):
    seen, calls, res = {}, {}, collections.Counter()
    n, errs, seen_r = collections.Counter(), collections.Counter(), set()
    for line in open(path, encoding="utf-8", errors="ignore"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        ts, m = r.get("timestamp") or "", r.get("message") or {}
        if ts < SINCE or not isinstance(m, dict):
            continue
        if m.get("usage") and "claude" in str(m.get("model")):
            seen[m["id"]] = (m["model"], m["usage"], ts)
        for b in m.get("content") if isinstance(m.get("content"), list) else []:
            if b.get("type") == "tool_use":
                calls[b["id"]] = (kind_of(b["name"], b.get("input") or {}), len(json.dumps(b.get("input") or {})))
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls and b["tool_use_id"] not in seen_r:
                seen_r.add(b["tool_use_id"])
                k, sent = calls[b["tool_use_id"]]
                c = b.get("content")
                size = len(c) if isinstance(c, str) else sum(len(x.get("text", "")) for x in c or [] if isinstance(x, dict))
                n[k] += 1; res[k] += size; res[k + "|sent"] += sent; errs[k] += bool(b.get("is_error"))
    return path, seen, n, res, errs


def main():
    files = [f for f in glob.glob(ROOT + "*FFInsights*/**/*.jsonl", recursive=True)
             if os.path.getmtime(f) > __import__("datetime").datetime.fromisoformat(SINCE + ":00+00:00").timestamp()]
    with cf.ProcessPoolExecutor(6) as ex:
        out = list(ex.map(one, files))
    uniq, tools = {}, collections.defaultdict(lambda: [0, 0, 0, 0])
    for path, seen, n, res, errs in out:
        base = os.path.basename(path)[:-6]
        folder = path.replace("\\", "/").split("/projects/")[1].split("/")[0].split("worktrees-")[-1]
        who = next((v for k, v in NAMES.items() if k in path), folder)
        for i, v in seen.items():
            uniq.setdefault(i, (who, base) + v)
        g = who if who in NAMES.values() else "sessions"
        for k in n:
            t = tools[(g, k)]
            t[0] += n[k]; t[1] += res[k]; t[2] += res[k + "|sent"]; t[3] += errs[k]
    who = collections.defaultdict(lambda: collections.Counter())
    for w, b, model, u, ts in uniq.values():
        kind = next((k for k in ("opus", "sonnet", "haiku") if k in model), None)
        if not kind:
            continue
        hr = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
        v = [u.get("input_tokens") or 0, (u.get("cache_creation_input_tokens") or 0) - hr, hr, u.get("cache_read_input_tokens") or 0, u.get("output_tokens") or 0]
        ctx = sum(v[:4]); p = PRICE["haiku_long" if kind == "haiku" and ctx > 1e5 else kind]
        c = who[w]
        usd = [a * q / 1e6 for a, q in zip(v, p)]
        c["n"] += 1; c["ctx"] += ctx; c["out"] += v[4]
        c["$fresh"] += usd[0] + usd[1] + usd[2]; c["$read"] += usd[3]; c["$out"] += usd[4]; c["$"] += sum(usd)
        if v[1] + v[2] > 60000 and v[1] + v[2] > .6 * ctx:
            c["rewrites"] += 1; c["$rewrite"] += usd[1] + usd[2]
    tot = collections.Counter()
    print(f"since {SINCE} UTC; list prices\n{'who':44}{'req':>6}{'avg ctx':>9}{'out k':>7}{'$':>8}{'$read':>8}{'$write':>8}{'$out':>7}{'rewr':>5}{'$rewr':>7}")
    for w, c in sorted(who.items(), key=lambda x: -x[1]["$"]):
        tot.update(c)
        print(f"{w[:43]:44}{c['n']:6}{c['ctx']/c['n']/1e3:8.0f}k{c['out']/1e3:7.0f}{c['$']:8.2f}{c['$read']:8.2f}{c['$fresh']:8.2f}{c['$out']:7.2f}{c['rewrites']:5}{c['$rewrite']:7.2f}")
    c = tot
    if not c['n']:
        return print('no requests since then')
    print(f"{'ALL':44}{c['n']:6}{c['ctx']/c['n']/1e3:8.0f}k{c['out']/1e3:7.0f}{c['$']:8.2f}{c['$read']:8.2f}{c['$fresh']:8.2f}{c['$out']:7.2f}{c['rewrites']:5}{c['$rewrite']:7.2f}")
    for g in ("STRATEGY", "BUILD", "sessions"):
        rows = sorted(((k, t) for (a, k), t in tools.items() if a == g), key=lambda x: -(x[1][1] + x[1][2]))
        s = sum(t[1] + t[2] for _, t in rows) or 1
        print(f"\n{g}: characters put in the context by tool calls ({s/1e6:.1f}M)\n{'kind':36}{'calls':>6}{'back k':>8}{'sent k':>8}{'share':>7}{'errors':>7}")
        for k, t in rows[:14]:
            print(f"{k[:35]:36}{t[0]:6}{t[1]/1e3:8.0f}{t[2]/1e3:8.0f}{(t[1]+t[2])/s:7.0%}{t[3]:7}")


if __name__ == "__main__":
    main()
