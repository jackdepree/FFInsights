"""PLAN.md checks 7 and 8. Seasons 2016-2024."""
import re, numpy as np
src = open("lift_snaps.py", encoding="utf-8").read().split("res = {}")[0]; exec(src)
cell = cells("targets")
m = cell.group_by("season", "gsis_id", "qb", "pos").agg(c("t").sum(), c("y").sum()).sort("t", descending=True).group_by("season", "gsis_id", maintain_order=True).agg(pos=c("pos").first(), qb=c("qb").first(), t=c("t").sum(), y=c("y").sum())
mv = m.join(m.with_columns(season=c("season") + 1), on=["season", "gsis_id"], suffix="_old").filter((c("qb") != c("qb_old")) & (c("t") >= 30) & (c("t_old") >= 30)).with_columns(new=c("y") / c("t"), old=c("y_old") / c("t_old")).sort("season", "gsis_id")
N, O, D = [], [], []
for s, g, q, q0, a, b in mv.filter(c("season") >= 2018).select("season", "gsis_id", "qb", "qb_old", "new", "old").iter_rows():
    f = fit(cell.filter((c("season") < s) & (c("gsis_id") != g)), False, 60, 150)[0]; u, v = f.get(q, (0, 0)), f.get(q0, (0, 0))
    if u[1] >= 200 and v[1] >= 200: N.append(u[0]); O.append(v[0]); D.append(a - b)
X = np.column_stack([np.ones(len(N)), N, O]); D = np.array(D); f = lambda i, d: np.linalg.lstsq(X[i], d[i], rcond=None)[0]
al = np.arange(len(D)); bs = np.array([f(rng.integers(0, len(D), len(D)), D) for _ in range(2000)]); lo, hi = np.percentile(bs, [5, 95], axis=0); e = f(al, D)
print(f"7. n={len(D)}: arriving at a lifter {e[1]:+.2f} ({lo[1]:+.2f} to {hi[1]:+.2f}); leaving a lifter {e[2]:+.2f} ({lo[2]:+.2f} to {hi[2]:+.2f}); planted -0.5 on leaving: {f(al, D - .5*np.array(O))[2]:+.2f}")
Z = np.column_stack([np.ones(mv.height), mv["old"].to_numpy(), (mv["pos"] == "RB").to_numpy(), (mv["pos"] == "TE").to_numpy()]).astype(float); w = np.minimum(mv["t"].to_numpy(), mv["t_old"].to_numpy()).astype(float)
def wls(Z, y, w): return np.linalg.solve((Z * w[:, None]).T @ Z, (Z * w[:, None]).T @ y)
y = mv["new"].to_numpy(); r = y - Z @ wls(Z, y, w); mv = mv.with_columns(r=pl.Series(r), w=pl.Series(w)); rows = []
for (q,), g in mv.group_by("qb_old"):
    if g.height >= 5:
        a, b = g["r"].to_numpy(), g["w"].to_numpy(); z = [np.average(a[i], weights=b[i]) for i in (rng.integers(0, len(a), len(a)) for _ in range(1000))]; rows.append((nm.get(q), len(a), np.average(a, weights=b), *np.percentile(z, [5, 95])))
rows.sort(key=lambda x: x[2]); show = lambda R: [f"{a} {x:+.2f} ({l:+.2f} to {h:+.2f}, {n})" for a, n, x, l, h in R]
print(f"8. {len(rows)} QBs, {mv.height} partings. Most missed:", show(rows[:6])); print("   least missed:", show(rows[-5:])); print("   the CEO's four:", [(i + 1, *show([x])) for i, x in enumerate(rows) if x[0] in ("Tom Brady", "Matthew Stafford", "Aaron Rodgers", "Patrick Mahomes")])
b = mv.filter(c("qb_old").is_in([k for k, v in nm.items() if v == "Tom Brady"])); print("   Brady's leavers:", [(s, nm.get(g), nm.get(q), round(o, 1), round(n, 1)) for s, g, q, o, n in b.select("season", "gsis_id", "qb", "old", "new").iter_rows()])
