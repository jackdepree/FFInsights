# ruff: noqa: E501
"""MIXTURE.md's tests. Run from pcf/ with PYTHONPATH=src: python -u projects/player-or-team/mixture.py"""
import os, sys, time
from pathlib import Path
import numpy as np, polars as pl
from scipy.optimize import minimize
from pcf.experts.war import data as D, gate as T, project as P, ratings as R

c = pl.col; t0 = time.time()
OUT = Path(os.environ["PCF_DATA_DIR"]) / "outputs"
WAR = OUT / "war" / "a8774897749247efa568f2b4e8a69108"
CACHE = Path(os.environ["SCRATCH"]) / "mixture_units.parquet"
K = ["game_id", "team", "side"]

def prep():
    f = D.frames(); print(f"frames {time.time()-t0:.0f}s", flush=True)
    U = P.unit_games(f.plays); W = P.weigh(P.lineup(f, U), P.played_from_snaps(f), U)
    m = R.meta(R.on_field(f))
    hist = pl.read_parquet(WAR / "history.parquet").unique(["gsis_id", "season", "side"])
    G = R.centre(hist.select(pid="gsis_id", season="season", side="side", grp="group", rate="rate"), "rate")
    W = W.join(m.select("pid", "side", season=c("season") + 1, n="n", old="team"), on=["pid", "season", "side"], how="left")
    clue = W.group_by(K).agg(
        known=(c("w") * (c("n").fill_null(0) >= 300)).sum() / c("w").sum(),
        stay=(c("w") * (c("old") == c("team")).fill_null(False)).sum() / c("w").sum())
    u = pl.read_parquet(WAR / "units.parquet").select(*K, "season", "week", "Pv", "Pg", "P820", "Pgu", shipped_mean="mean")
    u = u.join(U.select(*K, "uvg", "uv0", "std", "cumK"), on=K).join(clue, on=K)
    u = P.add(u, P.project(W, G.filter(c("grp") == "QB"), "rate", "Pqb"))
    u = P.add(u, P.project(W, G, "rate", "Pall"))
    def one(folder, q, name):
        fs = max((OUT / folder).glob("*/history.parquet"), key=os.path.getmtime)
        x = pl.read_parquet(fs).filter(c("quantity") == q)
        return x, name
    q, _ = one("qb-talent/value", "value_points_game", "qb")
    u = u.join(q.select("game_id", "team", side=pl.lit("o"), qb="mean", backup="backup"), on=K, how="left")
    q, _ = one("line-play/in_season", "pressure_next_game", "ol")
    u = u.join(q.select("game_id", "team", side=pl.lit("o"), ol="mean"), on=K, how="left")
    for qn, nm in (("front_pass_next_game", "fp"), ("front_run_next_game", "fr")):
        q, _ = one("dline-play/in_season", qn, nm)
        side_team = "team"
        q = q.select("game_id", "team", "defteam", v="mean").unique(["game_id", "team"])
        same = (q["team"] == q["defteam"]).mean(); print(nm, "rows keyed by the defense:", same)
        u = u.join(q.select("game_id", team="defteam", side=pl.lit("d"), **{nm: "v"}), on=K, how="left")
    u.write_parquet(CACHE)

if not CACHE.exists(): prep()
u = pl.read_parquet(CACHE).sort("season", "week", "game_id", "team", "side")
print("rows", u.height, "check: rebuilt WAR column against the saved one r", round(float(np.corrcoef(u["Pg"], u["Pall"])[0, 1]), 4))
for x in ("qb", "ol", "fp", "fr"):
    s = "o" if x in ("qb", "ol") else "d"; print(x, "missing", f"{u.filter(c('side')==s)[x].is_null().mean():.1%}")
u = u.with_columns(late=(c("week") >= 5).cast(pl.Float64), *[c(x).fill_null(0) for x in ("qb", "ol", "fp", "fr", "known", "stay")])
u = u.with_columns(upd=c("late") * (c("Pgu") - c("Pg")), o=(c("side") == "o").cast(pl.Float64))
FORM, SHIP = ["uv0", "std"], ["uv0", "std", "Pv", "Pg", "P820", "upd"]
pct = lambda g: f"{100*g[0]:+.2f}% (90% {100*g[1]:+.2f} to {100*g[2]:+.2f})"
def cmp(name, a, b, seasons, side=None):
    A, B = (x.filter(c("season").is_in(list(seasons))) for x in (a, b))
    if side: A, B = A.filter(c("side") == side), B.filter(c("side") == side)
    g = T.error_gain(A, B); per = [100 * T.error_gain(A.filter(c("season") == s), B.filter(c("season") == s), nb=2)[0] for s in seasons]
    print(f"  {name}: {pct(g)}; seasons " + " ".join(f"{x:+.2f}" for x in per), flush=True); return g

# ---- the gate
CL = ["cumL", "known", "stay", "o"]
def clues(d):
    d = d.with_columns(cumL=(1 + c("cumK")).log())
    return d.with_columns([((c(x) - c(x).mean()) / c(x).std()).alias("z_" + x) for x in CL])
def experts(d, y="uvg"):
    e = [T.walk_forward(d, cols, range(2019, 2025), y=y)["pred"].to_numpy() for cols in (FORM, [*FORM, "Pv"], [*FORM, "Pg", "P820", "upd"])]
    return np.column_stack([x.astype(float) for x in e])
def gate(d, E, y="uvg", lam=1.0, tests=range(2021, 2025)):
    Z = np.column_stack([np.ones(d.height), *[d["z_" + x].to_numpy() for x in CL]]); t = d[y].to_numpy(); s = d["season"].to_numpy(); pred = np.full(d.height, np.nan); sd2 = t.var()
    def mix(th, Z, E):
        L = np.column_stack([np.zeros(len(Z)), Z @ th[:5], Z @ th[5:]]); L -= L.max(1, keepdims=True); w = np.exp(L); w /= w.sum(1, keepdims=True); return (w * E).sum(1), w
    for q in tests:
        tr = (s >= 2019) & (s < q); te = s == q
        def loss(th):
            p, w = mix(th, Z[tr], E[tr]); r = p - t[tr]
            g = [((2 * r * w[:, k] * (E[tr][:, k] - p))[:, None] * Z[tr]).sum(0) for k in (1, 2)]
            return (r @ r) / sd2 + lam * th @ th, np.concatenate(g) / sd2 + 2 * lam * th
        th = minimize(loss, np.zeros(10), jac=True, method="L-BFGS-B").x; pred[te] = mix(th, Z[te], E[te])[0]
    return d.with_columns(pred=pl.Series(pred).fill_nan(None))
d = clues(u); Y4, Y5 = range(2021, 2025), range(2020, 2025)
ship = T.walk_forward(d, SHIP, Y5); E = experts(d)
print("\nI1255, the gate (gain over WAR's shipped columns refit walk-forward)")
cmp("team form alone", ship, T.walk_forward(d, FORM, Y5), Y4)
cmp("VOE alone", ship, d.with_columns(pred=pl.Series(E[:, 1]).fill_nan(None)), Y4)
cmp("WAR alone", ship, d.with_columns(pred=pl.Series(E[:, 2]).fill_nan(None)), Y4)
cmp("plain average of VOE and WAR", ship, d.with_columns(pred=pl.Series(E[:, 1:].mean(1)).fill_nan(None)), Y4)
bend = [f"{a}_{b}" for a in ("Pv", "Pg") for b in ("cumL", "known", "stay")]
def bent(d): return d.with_columns([(c(a) * c("z_" + b)).alias(f"{a}_{b}") for a in ("Pv", "Pg") for b in ("cumL", "known", "stay")])
cmp("weights that bend with the clues", ship, T.walk_forward(bent(d), [*SHIP, *bend], Y5), Y4)
real = {lam: cmp(f"learned gate, penalty {lam}", ship, gate(d, E, lam=lam), Y4) for lam in (0.1, 1.0, 10.0)}
def insample(d, cols):
    x = d.filter(c("season").is_in(list(Y4))); X = T._design(x, cols, True); y = x["uvg"].to_numpy(); return ((y - X @ np.linalg.lstsq(X, y, rcond=None)[0]) ** 2).sum(), x.height
a, n = insample(d, SHIP); b, _ = insample(bent(d), [*SHIP, *bend]); print(f"  ceiling (fit on the test seasons, flattered by about {100*6/n:.2f}%): {100*(1-b/a):+.2f}%")
cop = []
for s in range(19):
    idx = d.with_row_index("i").with_columns(j=c("i").shuffle(seed=s).over("season", "side"))["j"].to_numpy()
    x = d.with_columns([d["z_" + k][idx].alias("z_" + k) for k in CL if k != "o"])
    cop.append(T.error_gain(ship.filter(c("season") >= 2021), gate(x, E).filter(c("season") >= 2021), nb=2)[0])
print(f"  beats {sum(real[1.0][0] > x for x in cop)} of 19 copies (best copy {100*max(cop):+.2f}%)")
for size in (0.05, 0.1, 0.2):
    p = d.with_columns(uvg=c("uvg") + size * d["uvg"].std() * c("z_known") * (c("Pg") - c("Pg").mean()) / c("Pg").std())
    sp = T.walk_forward(p, SHIP, Y5); print(f"  planted {size} sd:", end=""); cmp("learned gate", sp, gate(p, experts(p)), Y4); cmp("    bending weights", sp, T.walk_forward(bent(p), [*SHIP, *bend], Y5), Y4)

# ---- specialists in the seats
print("\nI1256, qb-talent in the seat (offense, 2020-2024)")
off = d.filter(c("side") == "o"); so = T.walk_forward(off, SHIP, Y5, side=False)
add = T.walk_forward(off, [*SHIP, "qb"], Y5, side=False); g = cmp("beside everything shipped (decides)", so, add, Y5)
sw = off.with_columns(Pno=c("Pg") - c("Pqb")); cmp("the seat swapped: WAR without its quarterback, plus qb-talent", so, T.walk_forward(sw, ["uv0", "std", "Pv", "Pno", "upd", "qb"], Y5, side=False), Y5)
cmp("WAR with its own quarterback taken out", so, T.walk_forward(sw, ["uv0", "std", "Pv", "Pno", "upd"], Y5, side=False), Y5)
cop = [T.error_gain(so.filter(c("season") >= 2020), T.walk_forward(T.shuffled(off, "qb", s, ("season", "week")), [*SHIP, "qb"], Y5, side=False).filter(c("season") >= 2020), nb=2)[0] for s in range(19)]
print(f"  beats {sum(g[0] > x for x in cop)} of 19 copies (best {100*max(cop):+.2f}%)")
for lab, fl in (("a backup starts", c("backup").fill_null(False)), ("the usual starter", ~c("backup").fill_null(False)), ("weeks 1-4", c("week") <= 4), ("weeks 5 on", c("week") >= 5)):
    A, B = so.filter(fl & (c("season") >= 2020)), add.filter(fl & (c("season") >= 2020)); print(f"    {lab} ({A.height} games): {pct(T.error_gain(A, B))}")
p = T.planted(off.with_columns(fake=c("qb").shuffle(seed=99).over("season", "week")), "fake", 0.1); cmp("planted 0.1 sd in a made-up seat", T.walk_forward(p, SHIP, Y5, side=False), T.walk_forward(p, [*SHIP, "fake"], Y5, side=False), Y5)
print("\nI1257, line-play and dline-play in the line seats (both sides, beside the quarterback)")
SP = ["qb", "ol", "fp", "fr"]
b1, b2 = T.walk_forward(d, [*SHIP, "qb"], Y5), T.walk_forward(d, [*SHIP, *SP], Y5); g = cmp("both sides (decides)", b1, b2, Y5); cmp("offense", b1, b2, Y5, "o"); cmp("defense", b1, b2, Y5, "d")
cop = []
for s in range(19):
    x = d
    for k in ("ol", "fp", "fr"): x = T.shuffled(x, k, s)
    cop.append(T.error_gain(b1.filter(c("season") >= 2020), T.walk_forward(x, [*SHIP, *SP], Y5).filter(c("season") >= 2020), nb=2)[0])
print(f"  beats {sum(g[0] > x for x in cop)} of 19 copies"); cmp("all specialists over shipped", ship, b2, Y5)
print(f"{time.time()-t0:.0f}s")
