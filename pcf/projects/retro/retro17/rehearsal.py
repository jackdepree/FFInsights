"""Retro 17's rehearsal (RULES.md): is finishing a sack a skill over a career, and does a rusher's pressure rate travel?"""
import runpy, sys, io, contextlib
import numpy as np, polars as pl
sys.path.insert(0, "projects/voe/pass_rush")
with contextlib.redirect_stdout(io.StringIO()):
    m = runpy.run_path("projects/voe/pass_rush/real_finish.py")
core, g, c = m["core"], m["g"], pl.col; rng = np.random.default_rng(17)
def r(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); j = rng.integers(0, len(a), (2000, len(a)))
    z = [np.corrcoef(a[i], b[i])[0, 1] for i in j]; return np.corrcoef(a, b)[0, 1], *np.percentile(z, [5, 95])
men = core.men_table(g).filter(c("grp").is_not_null())
grp = men.group_by("gsis_id").agg(grp=c("grp").mode().sort().first())
s = g.filter(c("pfr").is_not_null()).group_by("gsis_id", "season").agg(sk=c("sk").sum(), p=c("pfr").sum())
s = s.join(men.select("gsis_id", "season", "snaps"), on=["gsis_id", "season"]).filter((c("snaps") >= 150) & (c("p") > 0))
h = s.with_columns(odd=c("season") % 2).group_by("gsis_id", "odd").agg(sk=c("sk").sum(), p=c("p").sum()).filter(c("p") >= 40)
x = h.filter(c("odd") == 1).join(h.filter(c("odd") == 0), on="gsis_id", suffix="2").join(grp, on="gsis_id")
print("1. Sacks per pressure, odd seasons against even, 40+ pressures a side")
for k in ("edge", "interior"):
    d = x.filter(c("grp") == k); a, b = d["sk"] / d["p"], d["sk2"] / d["p2"]; q = r(a, b); base = float((d["sk"].sum() + d["sk2"].sum()) / (d["p"].sum() + d["p2"].sum()))
    cov = np.cov(a, b)[0, 1]
    def plant(sd):
        t = np.clip(rng.normal(base, sd, (400, d.height)), .02, .95); u = rng.binomial(d["p"].to_numpy().round().astype(int), t) / d["p"].to_numpy(); v = rng.binomial(d["p2"].to_numpy().round().astype(int), t) / d["p2"].to_numpy()
        z = np.array([np.corrcoef(i, j)[0, 1] for i, j in zip(u, v)]); return z.mean(), (z > 1.645 / np.sqrt(d.height)).mean()
    print(f"  {k}: r {q[0]:+.2f} (90% {q[1]:+.2f} to {q[2]:+.2f}), {d.height} men, share {base:.3f}, true spread between men about {100*np.sqrt(max(cov,0)):.1f} points; planted 6 points: r {plant(.06)[0]:.2f}, found {plant(.06)[1]:.0%}; planted 3: r {plant(.03)[0]:.2f}, found {plant(.03)[1]:.0%}; none: found {plant(0)[1]:.0%}")
    e = d.with_columns(T=c("sk") + c("sk2"), N=c("p") + c("p2")).with_columns(f=c("T") / c("N"))
    k_ = base * (1 - base) / cov if cov > 0 else 1e9; print(f"    pull toward average worth {k_:.0f} pressures")
print("2. Pressures a pass snap, season to season, 200+ snaps both years")
tm = g.group_by("gsis_id", "season").agg(team=c("defteam").mode().sort().first(), nt=c("defteam").n_unique())
y = s.filter(c("snaps") >= 200).with_columns(rate=c("p") / c("snaps")).join(tm, on=["gsis_id", "season"]).filter(c("nt") == 1).join(grp, on="gsis_id")
j = y.join(y.with_columns(season=c("season") - 1), on=["gsis_id", "season"], suffix="2")
for k in ("edge", "interior"):
    for lab, f in (("stayed", c("team") == c("team2")), ("moved", c("team") != c("team2"))):
        d = j.filter((c("grp") == k) & f); q = r(d["rate"], d["rate2"]); print(f"  {k}, {lab}: r {q[0]:+.2f} (90% {q[1]:+.2f} to {q[2]:+.2f}), {d.height} pairs")
