"""Retro 17: every bet closed since retro 16 (ca3e15f2). Outcome read by rule from the verdict's own first words, then
fixed by hand in FIX where the words mislead. held 1, part .5, failed 0, u = couldn't tell."""
import csv, pathlib, re, subprocess, collections, sys
HERE = pathlib.Path(__file__).parent; P = HERE.parents[1]
FIX = dict(x.split(":") for x in (HERE / "fix.txt").read_text().split()) if (HERE / "fix.txt").exists() else {}
def now(f): return (P / f).read_text(encoding="utf8")
def then(f): return subprocess.run(["git", "show", f"ca3e15f2:./{f}"], capture_output=True, cwd=P).stdout.decode("utf8")
def closed(t):
    return {m[1]: [x.strip() for x in m[0].split("|")] for m in re.finditer(r"^\| (I\d+) \|.*$", t[t.index("## Graduated"):], re.M)}
def outcome(v):
    v = re.sub(r"[*`]", "", v).lower()[:260]
    if v.startswith(("held in part", "graduated in part")): return ".5"
    if re.match(r"(held|passed|graduated|passes its gates|yes)\b", v) and "not shown" not in v[:40]: return "1"
    v = v[:150]
    if re.match(r"(did not|by the 1-in-5)", v): return "0"
    if re.search(r"can't see|couldn't see|cannot see|not planned|not tested|not opened|not run|can't tell|couldn't tell|unclear|unanswered|not answered|answered nearby|repeat of|duplicate|unsettled|moved to|no test|untested|stopped|not settled|can't be|folded", v): return "u"
    if re.match(r"(graduated: )?(in part|held in part|half|partly|partial|mixed)", v) or "graduated in part" in v or "in part" in v[:60]: return ".5"
    if re.match(r"(killed|failed|not |no|a tie|closed: (failed|just|no|a tie)|tie|lost|worse|closed as not)", v): return "0"
    if re.match(r"(graduated|held|yes|passed|closed: held|shipped|settled: yes|kept)", v): return "1"
    return "?"
def odds(k, v, o):
    m = re.search(r"(?:Claude's|Opus's|Sonnet's|Haiku's|odds(?: given:?)?) (\d+)%", v) or re.search(r"^[^\[]{0,200}\((\d+)%\)", v)
    return FIRST.get(k) or (int(m[1]) if m else int(o[1]) if o else None)
def first_rows():
    """Odds as first written: closed rows drop them, so read every version of an open row from git."""
    log = subprocess.run(["git", "log", "--all", "-p", "--reverse", "--unified=0", "--format=", "--since=2026-12-16", "--", "IDEAS.md"], capture_output=True, cwd=P).stdout.decode("utf8", "ignore")
    got = {}
    for m in re.finditer(r"^\+\| (I\d+) \|(.*)$", log, re.M):
        c = m[2].split("|")
        if len(c) >= 6:
            o = re.search(r"(\d+)%", c[4 - 1] or "") or re.search(r"(\d+)%", m[2])
            if o: got.setdefault(m[1], int(o[1]))
    return got
FIRST = first_rows()
old, new = closed(then("IDEAS.md")), closed(now("IDEAS.md")); rows = []; late = []
for k, c in new.items():
    if k in old: continue
    v = c[-2]  # older closed rows keep their open shape, with the verdict in the last cell
    days = re.findall(r"2026-12-(\d\d)", v)
    if days and max(map(int, days)) < 26: late.append(k); continue  # closed before retro 16, merged after it
    text = re.sub(r"[*`]", "", c[2]); tag = " ".join(text.split()[:3]).lower()
    lab = "play-lab" in v; kind = "PLAY LAB" if lab else next((x for x in ("cause", "method", "combine", "column", "range", "project", "dream") if re.search(rf"\b{x}\b", tag)), "other")
    o = re.search(r"odds[^)]{0,60}?(\d+)%", text) or re.search(r"(\d+)%", text)
    rows.append([k, odds(k, v, o), FIX.get(k, outcome(v)), kind, text[:90], re.sub(r"[*`]", "", v)[:150]])
if __name__ == "__main__":
    w = csv.writer(open(HERE / "ideas.csv", "w", newline="", encoding="utf8")); w.writerow("id odds outcome kind idea verdict".split()); w.writerows(rows)
    print(collections.Counter(r[2] for r in rows), "no odds", sum(r[1] is None for r in rows), "closed earlier, left out:", len(late))
    def line(n, s):
        g = [r for r in s if r[2] not in "u?" and r[1] is not None]; u = sum(r[2] == "u" for r in s)
        if g: v = [float(r[2]) for r in g]; print(f"{n:22} all {len(s):3} couldn't tell {u:3} settled {len(g):3} held {sum(v):5.1f} = {sum(v)/len(v):4.0%} odds {sum(r[1] for r in g)/len(g):3.0f}% brier {sum((r[1]/100-x)**2 for r,x in zip(g,v))/len(v):.3f}")
    line("all", rows)
    for k in sorted({r[3] for r in rows}): line(k, [r for r in rows if r[3] == k])
    for a, b in ((0, 25), (26, 40), (41, 60), (61, 100)): line(f"odds {a}-{b}", [r for r in rows if r[1] is not None and a <= r[1] <= b])
    for r in rows:
        if r[2] == "?" or "-v" in sys.argv: print(r[0], r[1], r[2], r[3], "|", r[4][:60], "|", r[5])
