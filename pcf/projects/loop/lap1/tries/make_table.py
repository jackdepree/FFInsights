import json, re
from pathlib import Path
L = [json.loads(x) for x in Path("C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/loop_lap1/tries.jsonl").read_text().splitlines()]
S = [x for x in L if x["stage"] == "search" and x["status"] == "ok" and x["by"] in ("search1", "search-sonnet")]
G = [x for x in L if x["stage"] == "gate" and x["status"] == "ok" and x["by"] == "search-sonnet"]
seen = {}
for x in S: seen[x["try"]] = x  # first run of each try file is kept below
first = {}
for x in S: first.setdefault(x["try"], x)
# direction as written and observed (corr of column with over, from tools.py), by try
OBS = json.loads(Path("tries/direction.json").read_text())
rows = []
for i, (k, x) in enumerate(first.items(), 1):
    R = x["result"]; bs = max(R["by_stat"].items(), key=lambda kv: abs(kv[1][0]))
    d = OBS[k]
    rows.append(f"| {i} | {k} | {d['claim']} | {d['write']} | {d['odds']} | {R['gain'][0]:+.3f}% ({R['gain'][1]:+.3f} to {R['gain'][2]:+.3f}) | {R['copies_beaten']}/19 | {bs[0]} {bs[1][0]:+.3f}% | {d['obs']} | {'PASS' if x['search_bar'] else 'no'}{d['flag']} |")
print("\n".join(rows))
print()
for x in G:
    R = x["result"]; bs = max(R["by_stat"].items(), key=lambda kv: abs(kv[1][0]))
    print(f"| {x['try']} | {R['gain'][0]:+.3f}% ({R['gain'][1]:+.3f} to {R['gain'][2]:+.3f}) | {R['copies_beaten']}/19 | {R['quarter']['all'][0]:.1f}% vs opponent {R['quarter']['opponent'][0]:.1f}% | {bs[0]} {bs[1][0]:+.3f}% | {'PASS' if x['gate'] else 'no'} |")
print(len(first), "tries;", sum(1 for x in first.values() if x["search_bar"]), "pass search bar")
