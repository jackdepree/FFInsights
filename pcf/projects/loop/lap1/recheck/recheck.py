"""The rechecks in PLAN.md. Games 2016-2024 from the scorer's search-stage history; nothing later."""
import numpy as np, polars as pl
c = pl.col
R = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/"
rng = np.random.default_rng(11)
H = pl.read_parquet(R + "interim/loop_lap1/search/history.parquet").filter(c("played"))
assert H["season"].max() == 2024
names = pl.concat([pl.read_parquet(R + f"tables/player_game/roster/season={y}/data.parquet", columns=["gsis_id", "full_name"]) for y in range(2016, 2025)]).unique("gsis_id")
nm = dict(names.iter_rows())
q = lambda v: "%+.3f to %+.3f" % tuple(np.percentile(v, [5, 95]))

# ---- 1. lift
rec = H.filter(c("pos").is_in(["WR", "TE", "RB"]) & (c("targets") > 0) & c("qb_top_id").is_not_null())
cell = rec.group_by("season", "gsis_id", "pos", qb="qb_top_id").agg(t=c("targets").sum(), y=c("receiving_yards").sum())
main = cell.sort("t", descending=True).group_by("season", "gsis_id", maintain_order=True).agg(pos=c("pos").first(), qb=c("qb").first(), tq=c("t").first(), t=c("t").sum(), y=c("y").sum())
mv = main.join(main.with_columns(season=c("season") + 1), on=["season", "gsis_id"], suffix="_old")
mv = mv.filter((c("qb") != c("qb_old")) & (c("t") >= 30) & (c("t_old") >= 30) & (c("season") >= 2018)).with_columns(d=c("y") / c("t") - c("y_old") / c("t_old")).sort("season", "gsis_id")
def lifts(before, without=None, L_r=60., L_q=150.):
    a = cell.filter((c("season") < before) & (c("gsis_id") != (without or "")))
    a = a.with_columns(e=c("y") - c("t") * (c("y").sum().over("pos") / c("t").sum().over("pos")))
    ru, r = np.unique(a["gsis_id"].to_numpy(), return_inverse=True); qu, k = np.unique(a["qb"].to_numpy(), return_inverse=True)
    t, e = a["t"].to_numpy().astype(float), a["e"].to_numpy()
    W = np.zeros((len(ru), len(qu))); np.add.at(W, (r, k), t)
    Dr, Dq = W.sum(1) + L_r, W.sum(0) + L_q
    A = np.diag(Dq) - W.T @ (W / Dr[:, None])
    b = np.bincount(k, e, len(qu)) - W.T @ (np.bincount(r, e, len(ru)) / Dr)
    return dict(zip(qu, np.linalg.solve(A, b))), dict(zip(qu, W.sum(0)))
x, ok = [], []
for s, g, qn, qo in mv.select("season", "gsis_id", "qb", "qb_old").iter_rows():
    f, n = lifts(s, g); good = n.get(qn, 0) >= 200 and n.get(qo, 0) >= 200
    ok.append(good); x.append(f.get(qn, 0) - f.get(qo, 0))
x, ok, d, se = np.array(x), np.array(ok), mv["d"].to_numpy(), mv["season"].to_numpy()
x, d, se = x[ok], d[ok], se[ok]
def slope(x, d): return np.cov(x, d)[0, 1] / x.var(ddof=1)
def report(lab, x, d):
    n = len(x); bs = []
    for _ in range(2000):
        i = rng.integers(0, n, n); bs.append(slope(x[i], d[i]))
    sh = np.array([slope(np.concatenate([rng.permutation(x[se == s]) for s in np.unique(se)]), d) for _ in range(1000)])
    s0 = slope(x, d); print(f"{lab}: n={n} slope {s0:+.2f} (90% {q(bs)}), r {np.corrcoef(x,d)[0,1]:+.3f}, beats {np.mean(sh < s0):.1%} of shuffles; sd of lift gap {x.std():.2f} yards a target")
print("1. LIFT, receivers whose main QB changed"); report("  real", x, d); report("  planted (+0.5 yards per yard of lift gap)", x, d + 0.5 * x); report("  planted (+1.0)", x, d + 1.0 * x)
F, n = lifts(2025); big = {k: v for k, v in F.items() if n[k] >= 1000}; rk = sorted(big, key=big.get, reverse=True)
print("   lift ranking 2016-2024,", len(rk), "QBs with 1,000+ targets; top 8:", [(nm.get(k), round(big[k], 2)) for k in rk[:8]])
print("   bottom 5:", [(nm.get(k), round(big[k], 2)) for k in rk[-5:]])
four = ["Tom Brady", "Matthew Stafford", "Aaron Rodgers", "Patrick Mahomes"]
print("   the CEO's four:", [(nm.get(k), i + 1, round(big[k], 2)) for i, k in enumerate(rk) if nm.get(k) in four])
# spread: 1 - sum of squared target shares in the games he led, season by season
g = rec.group_by("season", "game_id", "gsis_id", qb="qb_top_id").agg(t=c("targets").sum()).with_columns(p=c("t") / c("t").sum().over("game_id", "qb"))
sp = g.group_by("season", "game_id", "qb").agg(even=1 - (c("p") ** 2).sum()).group_by("season", "qb").agg(even=c("even").mean(), n=pl.len()).filter(c("n") >= 8)
yy = sp.join(sp.with_columns(season=c("season") + 1), on=["season", "qb"], suffix="_old"); a, b = yy["even"].to_numpy(), yy["even_old"].to_numpy()
bs = [np.corrcoef(a[i], b[i])[0, 1] for i in (rng.integers(0, len(a), len(a)) for _ in range(2000))]
print(f"   spread repeats year to year: r {np.corrcoef(a,b)[0,1]:+.2f} (90% {q(bs)}), n={len(a)}")
car = sp.group_by("qb").agg(even=(c("even") * c("n")).sum() / c("n").sum(), n=c("n").sum()).filter(c("n") >= 30).sort("even", descending=True).with_row_index("rank", 1)
print("   spread ranks of", car.height, ":", [(nm.get(k), r) for r, k in car.select("rank", "qb").iter_rows() if nm.get(k) in four])
j = [(big[k], e) for k, e in car.select("qb", "even").iter_rows() if k in big]; print("   lift with spread across QBs: r %+.2f, n=%d" % (np.corrcoef(np.array(j).T)[0, 1], len(j)))

# ---- 2. dependence: backup in, against the main man back
tg = H.filter(c("qb_top_id").is_not_null()).group_by("team", "game_id").agg(qb=c("qb_top_id").first(), gw=c("gw").first(), season=c("season").first()).sort("team", "gw")
qbs = tg["qb"].to_list(); tm = tg["team"].to_list(); sea = tg["season"].to_list(); kind = []
from collections import Counter
for i in range(len(qbs)):
    p = [qbs[j] for j in range(max(0, i - 8), i) if tm[j] == tm[i] and sea[j] == sea[i]]
    if len(p) < 3: kind.append(None); continue
    m = Counter(p).most_common(1)[0][0]
    kind.append("same" if qbs[i] == p[-1] else "backup in" if p[-1] == m else "main man back" if qbs[i] == m else "other")
tg = tg.with_columns(kind=pl.Series(kind))
R0 = H.filter(c("pos").is_in(["WR", "TE", "RB"]) & (c("games_played") >= 4) & (c("receiving_yards_r8") >= 15)).join(tg.select("team", "game_id", "kind"), on=["team", "game_id"]).drop_nulls("kind")
def rel(df): return 100 * (df["receiving_yards"].sum() / df["receiving_yards_r8"].sum() - 1)
print("2. DEPENDENCE: receivers' yards against their last-8 average, by the QB's game, less the same-QB games")
base = rel(R0.filter(c("kind") == "same"))
for k in ("backup in", "main man back", "other"):
    a = R0.filter(c("kind") == k).group_by("team", "game_id").agg(c("receiving_yards").sum(), c("receiving_yards_r8").sum()); m = a.select("receiving_yards", "receiving_yards_r8").to_numpy()
    bs = [100 * (m[i, 0].sum() / m[i, 1].sum() - 1) - base for i in (rng.integers(0, len(m), len(m)) for _ in range(2000))]
    print(f"   {k}: {rel(a)-base:+.1f}% (90% {np.percentile(bs,5):+.1f} to {np.percentile(bs,95):+.1f}), {len(m)} team-games")

# ---- 3. calls
P = H.filter(c("pos").is_in(["WR", "TE", "RB"])).group_by("season", "gw", "game_id", "team", "opponent", "pos").agg(t=c("targets").sum(), y=c("receiving_yards").sum())
P = P.with_columns(sh=c("t") / c("t").sum().over("game_id", "team"))
T = H.group_by("season", "gw", "game_id", "team", "opponent").agg(t=c("carries").sum(), y=c("rushing_yards").sum(), att=c("attempts").sum(), spread=c("spread").first()).with_columns(sh=c("t") / (c("t") + c("att")), pos=pl.lit("RUN"))
A = pl.concat([P.select("season", "gw", "game_id", "team", "opponent", "pos", "t", "y", "sh"), T.select("season", "gw", "game_id", "team", "opponent", "pos", "t", "y", "sh")], how="vertical_relaxed").sort("gw")
roll = lambda x, k, o: c(x).shift(1).rolling_sum(k, min_samples=k).over(o)
A = A.sort("team", "pos", "gw").with_columns(own=c("sh").shift(1).rolling_mean(8, min_samples=6).over("team", "pos"), ownypt=roll("y", 8, ["team", "pos"]) / roll("t", 8, ["team", "pos"]))
A = A.sort("opponent", "pos", "gw").with_columns(w8=roll("y", 8, ["opponent", "pos"]) / roll("t", 8, ["opponent", "pos"]), w3=roll("y", 3, ["opponent", "pos"]) / roll("t", 3, ["opponent", "pos"]), v8=c("sh").shift(1).rolling_mean(8, min_samples=6).over("opponent", "pos"))
A = A.drop_nulls(["own", "w8", "w3", "ownypt"]).filter(c("t") > 0).join(T.select("game_id", "team", "spread"), on=["game_id", "team"])
A = A.with_columns(z8=(c("w8") - c("w8").mean().over("pos", "season")) / c("w8").std().over("pos", "season"), z3=(c("w3") - c("w3").mean().over("pos", "season")) / c("w3").std().over("pos", "season"), ds=100 * (c("sh") - c("own")), dy=c("y") / c("t") - c("ownypt"))
def ols(X, y, w=None):
    w = np.ones(len(y)) if w is None else w; X = np.column_stack([np.ones(len(y)), X]); return np.linalg.solve((X * w[:, None]).T @ X, (X * w[:, None]).T @ y)
print("3. CALLS: change in share (points) per one standard deviation of weakness, spread held; planted = +1 point")
for pos in ("WR", "TE", "RB", "RUN"):
    a = A.filter(c("pos") == pos).drop_nulls("spread"); X = a.select("z8", "spread").to_numpy(); y = a["ds"].to_numpy(); n = len(y); gi = np.unique(a["gw"].to_numpy(), return_inverse=True)[1]; idx = [np.flatnonzero(gi == u) for u in range(gi.max() + 1)]
    bb, b2, b3 = [], [], []; Z = a.select("z8", "z3").to_numpy(); yy2 = a["dy"].to_numpy(); w = a["t"].to_numpy().astype(float)
    for _ in range(1000):
        i = np.concatenate([idx[u] for u in rng.integers(0, len(idx), len(idx))]); bb.append(ols(X[i], y[i])[1]); o = ols(Z[i], yy2[i], w[i]); b2.append(o[1]); b3.append(o[2])
    o = ols(Z, yy2, w)
    print(f"   {pos}: share {ols(X,y)[1]:+.2f} ({q(bb)}), planted {ols(X,y+X[:,0])[1]:+.2f}, n={n} | yards a play next game: last eight {o[1]:+.3f} ({q(b2)}), extra from last three {o[2]:+.3f} ({q(b3)})")
