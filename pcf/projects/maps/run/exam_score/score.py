"""Score the run page's exam by EXAM_RULES.md ("The scoring", fixed before any answer or forecast)."""
import json, subprocess, sys
import numpy as np, pandas as pd
res = json.loads(subprocess.run(["git", "show", "claude/run-exam-1d35da:pcf/projects/maps/run/exam/answers/results.json"], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
ids = [str(i) for i in range(1, 31)]
y = np.array([res[i]["verdict"] == "TRUE" for i in ids], float)
typ = np.array([res[i]["type"] for i in ids]); close = np.array([res[i]["close"] for i in ids])
r = {}
for k in ("a1", "a2", "b1", "b2", "c1", "c2"):
    d = pd.read_csv(f"{k}.csv").set_index("claim")
    assert sorted(d.index) == list(range(1, 31)) and d.chance.between(1, 99).all()
    r[k] = d.chance.reindex(range(1, 31)).to_numpy(float) / 100
arm = {"page": (r["a1"] + r["a2"]) / 2, "summary": (r["b1"] + r["b2"]) / 2, "nothing": (r["c1"] + r["c2"]) / 2, "always 50": np.full(30, .5)}
se = {k: (v - y) ** 2 for k, v in arm.items()}
B = np.random.default_rng(1).integers(0, 30, (20000, 30))
def gap(a, b, m=None):
    d = se[a] - se[b]
    if m is not None:
        d = d[m]; b_ = np.random.default_rng(1).integers(0, len(d), (20000, len(d)))
    else: b_ = B
    q = np.percentile(d[b_].mean(1), [5, 95]); return f"{d.mean():+.3f} ({q[0]:+.3f} to {q[1]:+.3f})"
print("true claims", int(y.sum()), "of 30; close", int(close.sum()))
for k in arm: print(f"{k:10s} error {se[k].mean():.3f}  mean chance {arm[k].mean():.2f}  on true {arm[k][y==1].mean():.2f}  on false {arm[k][y==0].mean():.2f}")
for k in r: print(k, f"error {((r[k]-y)**2).mean():.3f} mean chance {r[k].mean():.2f}")
print("PAGE minus SUMMARY (minus = page better):", gap("page", "summary"))
print("page minus nothing:", gap("page", "nothing")); print("summary minus nothing:", gap("summary", "nothing"))
for k in ("page", "summary", "nothing"): print(k, "minus always 50:", gap(k, "always 50"))
for t in ("cause", "size", "neither"): print(t, int((typ == t).sum()), "claims, page minus summary:", gap("page", "summary", typ == t), {k: round(se[k][typ == t].mean(), 3) for k in arm})
print("without close calls, page minus summary:", gap("page", "summary", ~close))
for a, b in (("a1", "a2"), ("b1", "b2"), ("c1", "c2")): print(a, b, f"mean gap between the pair {np.abs(r[a]-r[b]).mean():.3f}")
def auc(p): a, b = p[y == 1], p[y == 0]; return np.mean([(i > j) + .5 * (i == j) for i in a for j in b])
print("ranks a true claim above a false one:", {k: round(auc(v), 2) for k, v in arm.items()})
print("claim answer page summary nothing")
for n in range(30): print(n + 1, "T" if y[n] else "F", *(f"{arm[k][n]:.2f}" for k in ("page", "summary", "nothing")), typ[n], "close" if close[n] else "")
