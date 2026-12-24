"""Scores the brain test. Readers' chances are in readers.csv: reader,kind,q,chance (0-100).
Score = mean squared gap between the chance and what happened (50 to everything = 0.25). Lower is better.
Interval: resample groups of related questions with replacement, 90%, for each difference."""
import csv, pathlib, random
from collections import defaultdict

HERE = pathlib.Path(__file__).parent
ans = {r["q"]: (int(r["answer"]), r["group"]) for r in csv.DictReader(open(HERE / "answers.csv", encoding="utf-8"))}
rows = list(csv.DictReader(open(HERE / "readers.csv", encoding="utf-8")))
sq = defaultdict(dict)   # reader -> q -> squared gap
kind = {}
for r in rows:
    c = float(r["chance"]); assert 0 <= c <= 100
    sq[r["reader"]][r["q"]] = (c / 100 - ans[r["q"]][0]) ** 2
    kind[r["reader"]] = r["kind"]
for rd, d in sq.items():
    assert set(d) == set(ans), f"{rd} missed questions"
by_q = {k: {q: sum(sq[r][q] for r in kind if kind[r] == k) / sum(1 for r in kind if kind[r] == k) for q in ans}
        for k in sorted(set(kind.values()))}
print("reader scores")
for rd in sorted(sq):
    print(f"  {rd:8s} {kind[rd]:6s} {sum(sq[rd].values()) / len(ans):.4f}")
print("by kind")
for k, d in by_q.items():
    print(f"  {k:6s} {sum(d.values()) / len(d):.4f}")
groups = defaultdict(list)
for q, (_, g) in ans.items():
    groups[g].append(q)
names = sorted(groups)

def interval(a, b, n=20000, seed=15):
    rng = random.Random(seed); out = []
    for _ in range(n):
        qs = [q for g in rng.choices(names, k=len(names)) for q in groups[g]]
        out.append(sum(by_q[a][q] - by_q[b][q] for q in qs) / len(qs))
    out.sort()
    return out[int(.05 * n)], out[int(.95 * n)]

for a, b in (("map", "lists"), ("map", "none"), ("lists", "none")):
    d = sum(by_q[a][q] - by_q[b][q] for q in ans) / len(ans)
    lo, hi = interval(a, b)
    print(f"{a} minus {b}: {d:+.4f} (90% {lo:+.4f} to {hi:+.4f}); negative means {a} is better")
print("by question: answer, group, then each kind's squared gap, and map minus lists")
for q in sorted(ans, key=lambda x: by_q['map'][x] - by_q['lists'][x]):
    print(f"  {q:4s} {ans[q][0]} {ans[q][1]:8s} " + " ".join(f"{k}={by_q[k][q]:.3f}" for k in by_q) + f"  diff={by_q['map'][q] - by_q['lists'][q]:+.3f}")
