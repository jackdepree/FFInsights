# ruff: noqa: E501
"""qb-talent's fourth look (2026-11-27): the CEO's re-test of H129 and H130 with defensive strength,
pace and the run game. Pre-registered in EXPLORATION.md ("Fourth look", commit f5f2c79) before this
ran. Discovery only, 2016-2024.

Run from pcf/:  python projects/qb-talent/explore/fourth_look.py > projects/qb-talent/explore/fourth_look.txt
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.linear_model import Ridge

sys.path.insert(0, str(Path(__file__).parent))
import common as cm  # noqa: E402
import data  # noqa: E402

from pcf.data.tables.store import read_part  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
d, g = data.load()
S = cm.seasons(g)
LO = dict(how="left", maintain_order="left")


def header(t: str) -> None:
    print("\n" + "=" * 100 + "\n" + t + "\n" + "=" * 100)


# ------------------------------------------------------------------ the controls, per QB game
dd = d.group_by("season", "posteam", "defteam").agg(sv=c("epa_x").sum(), nv=pl.len())
dt = dd.group_by("season", "defteam").agg(S_=c("sv").sum(), N_=c("nv").sum())
opp = dd.join(dt, on=["season", "defteam"]).with_columns(opp_def=(c("S_") - c("sv")) / (c("N_") - c("nv"))).select("season", "posteam", "defteam", "opp_def")
pace = read_part("team_game", "pace", data.SEASONS, None).select("game_id", c("team").alias("posteam"), "plays", "pace_oe", "no_huddle").collect().unique(["game_id", "posteam"])
runs = (
    read_part("play", "pbp", data.SEASONS, None)
    .filter(c("season_type") == "REG", c("play_type") == "run", c("qb_dropback") == 0, c("qb_kneel") != 1, c("epa").is_not_null())
    .group_by("season", "posteam").agg(run_epa=c("epa").mean()).collect()
)  # fmt: skip
CTRL = ["opp_def", "plays", "pace_oe", "no_huddle", "run_epa"]
g = (
    g.join(opp, on=["season", "posteam", "defteam"], **LO)
    .join(pace, on=["game_id", "posteam"], **LO)
    .join(runs, on=["season", "posteam"], **LO)
)
g = g.with_columns([(c(k).cast(pl.Float64) - c(k).cast(pl.Float64).mean().over("season")).fill_null(0.0).fill_nan(0.0).alias(f"k_{k}") for k in CTRL])
G = g.filter(c("db") >= cm.GAME_FLOOR).with_columns(y_epa=c("epa_x") / c("db"))
for nm in data.STATS:
    n, dn = cm.num_den(nm)
    G = G.with_columns(pl.when(c(dn) > 0).then(c(n) / c(dn)).alias(f"x_{nm}"))
KC = [f"k_{k}" for k in CTRL]


def oof_r2(df: pl.DataFrame, xs: list[str], y: str = "y_epa", w: str = "db") -> float:
    df = df.filter(c(y).is_not_null(), c(w) > 0)
    X = np.column_stack([np.ones(df.height)] + [df[x].to_numpy() for x in xs])
    Y, W, sea = df[y].to_numpy(), df[w].to_numpy().astype(float), df["season"].to_numpy()
    sse = sst = 0.0
    for t in np.unique(sea):
        tr, te = sea != t, sea == t
        b = cm.st.wls(X[tr], Y[tr], W[tr])
        sse += np.sum(W[te] * (Y[te] - X[te] @ b) ** 2)
        sst += np.sum(W[te] * (Y[te] - np.average(Y[tr], weights=W[tr])) ** 2)
    return 1 - sse / sst


header("THE CONTROLS ALONE: their share of game EPA per dropback (out of fold by season)")
r2c = oof_r2(G, KC)
print(f"  all five together: {r2c:.1%}")
for k in KC:
    print(f"  {k:12s} {oof_r2(G, [k]):+.2%}")

# ------------------------------------------------------------------ opponent-adjusted rates
ga = g
for nm in data.STATS:
    n, dn = cm.num_den(nm)
    if n not in ga.columns:
        continue
    t3 = ga.group_by("season", "posteam", "defteam").agg(a=c(n).sum(), b=c(dn).sum())
    t2 = t3.group_by("season", "defteam").agg(A=c("a").sum(), Bd=c("b").sum())
    lg = ga.group_by("season").agg(lg=c(n).sum() / c(dn).sum())
    o = t3.join(t2, on=["season", "defteam"]).join(lg, on="season").with_columns(
        dev=pl.when(c("Bd") - c("b") > 0).then((c("A") - c("a")) / (c("Bd") - c("b")) - c("lg")).otherwise(0.0)
    ).select("season", "posteam", "defteam", c("dev").alias("_dev"))
    ga = ga.join(o, on=["season", "posteam", "defteam"], **LO).with_columns((c(n) - c(dn) * c("_dev").fill_null(0.0)).alias(n)).drop("_dev")
Sa = cm.seasons(ga)

header("H129 WITH THE CONTROLS: each stat beside the controls, and its repeat on opponent-adjusted rates")
rows = []
for nm in data.STATS:
    if nm in ("epa", "success", "first_down"):
        continue
    n, dn = cm.num_den(nm)
    first = data.STATS[nm][3]
    sub = G.filter(c("season") >= first, c(f"x_{nm}").is_not_null())
    base_c = oof_r2(sub, KC)
    inc = oof_r2(sub, [*KC, f"x_{nm}"]) - base_c
    p = cm.pairs(Sa.filter(c("season") >= first)).filter(c(f"{dn}_a") > 0, c(f"{dn}_b") > 0)
    p = p.with_columns(ra=c(f"{n}_a") / c(f"{dn}_a"), rb=c(f"{n}_b") / c(f"{dn}_b"))
    rs = cm.r(p.filter(~c("mover"))["ra"], p.filter(~c("mover"))["rb"])
    rm = cm.r(p.filter(c("mover"))["ra"], p.filter(c("mover"))["rb"])
    rule = inc >= 0.05 and rs < 0.15 and (rm < 0.04 or rm < rs / 4)
    rows.append({"stat": nm, "increment": inc, "of_residual": inc / (1 - base_c), "stayers_adj": rs, "movers_adj": rm,
                 "kept": rm / rs if rs > 0.05 else float("nan"), "h129": bool(rule)})  # fmt: skip
T = pl.DataFrame(rows).sort("increment", descending=True)
with pl.Config(tbl_rows=60, tbl_width_chars=200, float_precision=3):
    print(T)
print("H129's rule met by:", T.filter(c("h129"))["stat"].to_list() or "none")

# ------------------------------------------------------------------ H129's pay test with the controls
header("H129'S PAY TEST WITH THE CONTROLS: cleaned opponent-adjusted EPA against opponent-adjusted EPA")
B0 = cm.design(g, S, ["epa"]).filter(c("target") >= 2017)
y, w, tgt, ids, mv = (B0[x].to_numpy() for x in ("y", "w", "target", "id", "mover"))
tgt = tgt.astype(int)
test = tgt >= 2018
base = cm.walk_ols(B0["epa"].to_numpy(), y, w, tgt)


def feature(gg: pl.DataFrame, name: str, num: str, first: int = 2016) -> np.ndarray:
    data.STATS[name] = ("x", num, "db", first)
    ss = cm.seasons(gg.filter(c("season") >= first))
    f = cm.stat_frame(gg.filter(c("season") >= first), ss, name).select("season", "id", c("m1").alias("f"))
    del data.STATS[name]
    return B0.select("season", "id").join(f, on=["season", "id"], **LO)["f"].to_numpy()


def walk(fv: np.ndarray, extra=None) -> np.ndarray:
    ok = np.isfinite(fv)
    out = np.full(len(y), np.nan)
    out[ok] = cm.walk_ols(fv[ok], y[ok], w[ok], tgt[ok])
    return out


adj_epa = feature(ga, "adj_epa", "epa_x")
base_adj = walk(adj_epa)
print("opponent-adjusted EPA per dropback against the original baseline:", cm.fmt(cm.gain(y[test], w[test], base[test], base_adj[test], ids[test])))
for stc in sorted(set(T.filter(c("h129"))["stat"].to_list()) | {"interception", "yac_over_exp", "fumble_lost", "int_not_worthy"}):
    n, dn = cm.num_den(stc)
    first = data.STATS[stc][3]
    parts = []
    for s_ in range(first, 2025):
        hist = G.filter(c("season") <= s_, c("season") >= first, c(f"x_{stc}").is_not_null())
        X = np.column_stack([np.ones(hist.height)] + [hist[k].to_numpy() for k in KC] + [hist[f"x_{stc}"].to_numpy()])
        beta = float(cm.st.wls(X, hist["y_epa"].to_numpy(), hist["db"].to_numpy().astype(float))[-1])
        raw = g.filter(c("season") == s_)
        mu = float(raw[n].sum() / raw[dn].sum())
        parts.append(ga.filter(c("season") == s_).with_columns(
            cl=pl.when(raw[dn] > 0).then(c("epa_x") - beta * c("db") * (pl.Series(raw[n]) / pl.Series(raw[dn]) - mu)).otherwise(c("epa_x"))))  # fmt: skip
    gc = pl.concat(parts)
    fv = feature(gc, "clean", "cl", first)
    fc = walk(fv)
    m = test & np.isfinite(fc) & np.isfinite(base_adj)
    print(f"  {stc:15s} cleaned, against adjusted EPA: all {cm.fmt(cm.gain(y[m], w[m], base_adj[m], fc[m], ids[m]))}; movers {cm.fmt(cm.gain(y[m & mv], w[m & mv], base_adj[m & mv], fc[m & mv], ids[m & mv]))}")

# ------------------------------------------------------------------ H130 with the controls
header("H130 WITH THE CONTROLS: the factor model plus pace, and next season's schedule, pace and run game")
att = d.filter(c("att") == 1, c("receiver_player_id").is_not_null())
rs_ = att.group_by("season", "receiver_player_id").agg(
    tg=pl.len(), cpoe_r=c("cp_resid").sum() / c("cp_resid").is_not_null().sum(), yacoe_r=c("yacoe_n").sum() / c("has_xyac").sum()
).with_columns(c("cpoe_r", "yacoe_r").fill_nan(None))
for m_ in ("cpoe_r", "yacoe_r"):
    mu = rs_.filter(c(m_).is_not_null()).select((c(m_) * c("tg")).sum() / c("tg").sum()).item()
    rs_ = rs_.with_columns(((c(m_) - mu) * c("tg") / (c("tg") + 60)).fill_null(0.0).alias(m_))
prior = rs_.select("receiver_player_id", season=c("season") + 1, tg_prev="tg", cpoe_p="cpoe_r", yacoe_p="yacoe_r")


def receivers(by, weights):
    t = att.group_by(*by, "receiver_player_id").agg(tg=pl.len()).join(prior, on=["season", "receiver_player_id"], how="left")
    t = t.with_columns(c("cpoe_p", "yacoe_p").fill_null(0.0), tg_prev=c("tg_prev").fill_null(0))
    wc = c("tg") if weights == "this" else c("tg_prev").cast(pl.Float64)
    return t.group_by(*by).agg(*[((c(m_) * wc).sum() / wc.sum()).alias(m_) for m_ in ("cpoe_p", "yacoe_p")])


quick = d.filter(c("has_ttt") == 1, c("ttt") < 2.5, c("has_pressure") == 1).group_by("season", "posteam").agg(quick_pr=c("pressure").mean())
tpace = pace.join(d.select("game_id", "season").unique(), on="game_id").group_by("season", "posteam").agg(c("plays").mean().cast(pl.Float64), c("pace_oe").mean(), c("no_huddle").mean())
team = quick.join(runs, on=["season", "posteam"], how="full", coalesce=True).join(tpace, on=["season", "posteam"], how="full", coalesce=True)
TEAMF = ["quick_pr", "run_epa", "plays", "pace_oe", "no_huddle"]
team = team.with_columns([(c(k) - c(k).mean().over("season")).fill_null(0.0).fill_nan(0.0) for k in TEAMF])
faced = g.group_by("season", "id").agg(opp_def=(c("opp_def") * c("db")).sum() / c("db").sum())
FACT = ["cpoe_p", "yacoe_p", *TEAMF, "opp_def"]
F = (
    S.select("season", "id", "team", "db", "epa_x")
    .join(receivers(["season", "id"], "this"), on=["season", "id"], **LO)
    .join(team, left_on=["season", "team"], right_on=["season", "posteam"], **LO)
    .join(faced, on=["season", "id"], **LO)
    .with_columns(y=c("epa_x") / c("db"))
    .with_columns(y=c("y") - (c("epa_x").sum() / c("db").sum()).over("season"))
)
F = F.with_columns([c(k).fill_nan(None).fill_null(0.0) for k in FACT]).with_columns(opp_def=c("opp_def") - c("opp_def").mean().over("season"))
X = np.column_stack([np.ones(F.height)] + [F[k].to_numpy() for k in FACT])
Y, W, SEA = F["y"].to_numpy(), F["db"].to_numpy().astype(float), F["season"].to_numpy()
sse = sst = 0.0
for t in np.unique(SEA):
    tr, te = SEA != t, SEA == t
    b = cm.st.wls(X[tr], Y[tr], W[tr])
    sse += np.sum(W[te] * (Y[te] - X[te] @ b) ** 2)
    sst += np.sum(W[te] * (Y[te] - np.average(Y[tr], weights=W[tr])) ** 2)
print(f"  the factors with pace: {1 - sse / sst:.1%} of his season EPA per dropback's spread (out of fold); pace's own correlations: "
      + ", ".join(f"{k} {cm.r(F[k], F['y'], F['db']):+.3f}" for k in ("plays", "pace_oe", "no_huddle")))  # fmt: skip
k_epa = {yr: cm.k_for(g, S, "epa", yr) for yr in range(2016, 2025)}
arows = []
for s_ in range(2016, 2024):
    tr = F.filter(c("season") <= s_)
    b = cm.st.wls(np.column_stack([np.ones(tr.height)] + [tr[k].to_numpy() for k in FACT]), tr["y"].to_numpy(), tr["db"].to_numpy().astype(float))
    cur = F.filter(c("season") == s_)
    alpha = cur["y"].to_numpy() - np.column_stack([np.ones(cur.height)] + [cur[k].to_numpy() for k in FACT]) @ b
    n_ = cur["db"].to_numpy().astype(float)
    arows.append(cur.select("season", "id").with_columns(m1_alpha=pl.Series(n_ / (n_ + k_epa[s_]) * alpha), **{f"b_{k}": pl.lit(float(v)) for k, v in zip(FACT, b[1:])}))
A = pl.concat(arows)
# next season: his new team's receivers (by last-season targets), its last-season line, run game and pace, and the schedule
sched = (
    g.select("season", "posteam", "defteam", "game_id").unique()
    .join(dt.select(season=c("season") + 1, defteam="defteam", d_prev=c("S_") / c("N_")), on=["season", "defteam"], how="left")
    .group_by("season", "posteam").agg(sched=c("d_prev").mean())
    .with_columns(sched=(c("sched") - c("sched").mean().over("season")).fill_null(0.0))
)  # fmt: skip
newt = (
    S.select(target=c("season"), id="id", team_t="team")
    .join(receivers(["season", "posteam"], "last").rename({"season": "target", "posteam": "team_t"}), on=["target", "team_t"], **LO)
    .join(team.select(target=c("season") + 1, team_t="posteam", **{f"{k}_new": k for k in TEAMF}), on=["target", "team_t"], **LO)
    .join(sched.rename({"season": "target", "posteam": "team_t"}), on=["target", "team_t"], **LO)
)  # fmt: skip
B = B0.join(A, on=["season", "id"], **LO).join(newt, on=["target", "id"], **LO)
B = B.with_columns([c(k).fill_null(0.0).fill_nan(0.0) for k in ["cpoe_p", "yacoe_p", "sched", *[f"{k}_new" for k in TEAMF]]])
B = B.with_columns(pred_new=c("b_cpoe_p") * c("cpoe_p") + c("b_yacoe_p") * c("yacoe_p") + c("b_opp_def") * c("sched")
                   + pl.sum_horizontal([c(f"b_{k}") * c(f"{k}_new") for k in TEAMF]))  # fmt: skip
fa = cm.walk_ols(B["m1_alpha"].fill_null(0).to_numpy(), y, w, tgt)
fb = cm.walk_ols(np.column_stack([B["m1_alpha"].fill_null(0).to_numpy(), B["pred_new"].fill_null(0).to_numpy()]), y, w, tgt)
fe = cm.walk_ols(np.column_stack([B0["epa"].to_numpy(), B["pred_new"].fill_null(0).to_numpy()]), y, w, tgt)
for lab, f in (("(a') alpha with pace", fa), ("(b') plus next season's teammates, schedule, pace and run game", fb), ("(reading) pulled EPA plus (b')'s new-season part", fe)):
    print(f"  {lab:66s} all {cm.fmt(cm.gain(y[test], w[test], base[test], f[test], ids[test]))}")
    m = test & mv
    print(f"  {'':66s} movers {cm.fmt(cm.gain(y[m], w[m], base[m], f[m], ids[m]))}")

# ------------------------------------------------------------------ the ridge with play-level controls
header("THE RIDGE' : the one-step ridge plus play-level no-huddle, the game's pace and the team's run game")
nh = read_part("play", "pbp", data.SEASONS, None).select("game_id", "play_id", "no_huddle").collect().unique(["game_id", "play_id"])
dp = (
    d.join(nh, on=["game_id", "play_id"], **LO)
    .join(pace.select("game_id", "posteam", g_pace="pace_oe"), on=["game_id", "posteam"], **LO)
    .join(runs, on=["season", "posteam"], **LO)
)
LAMBDAS = [25, 100, 400, 1600, 6400]


def qb_coefs(season: int, lam: float, dense: bool) -> pl.DataFrame:
    p = dp.filter(c("season") == season)
    cols, names = [], []
    for col, key in (("id", "q"), ("receiver_player_id", "r"), ("posteam", "o"), ("defteam", "d")):
        v = p[col].fill_null("none").to_list()
        u = sorted(set(v))
        ix = {k: i for i, k in enumerate(u)}
        cols.append(sp.csr_matrix((np.ones(len(v)), (np.arange(len(v)), [ix[k] for k in v])), shape=(len(v), len(u))))
        names += [(key, k) for k in u]
    if dense:
        for k in ("no_huddle", "g_pace", "run_epa"):
            x = p[k].cast(pl.Float64).fill_null(0.0).to_numpy()
            cols.append(sp.csr_matrix(((x - x.mean()) / (x.std() + 1e-9))[:, None]))
            names.append(("z", k))
    m = Ridge(alpha=lam, fit_intercept=True, solver="sparse_cg", max_iter=5000).fit(sp.hstack(cols).tocsr(), p["epa_x"].to_numpy())
    q = [(k, b) for (kk, k), b in zip(names, m.coef_) if kk == "q"]
    return pl.DataFrame({"id": [a for a, _ in q], "q": [b for _, b in q]}).with_columns(season=pl.lit(season))


for dense in (False, True):
    fr = {}
    for lam in LAMBDAS:
        cf = pl.concat([qb_coefs(s_, lam, dense) for s_ in range(2016, 2024)])
        q = B0.select("season", "id").join(cf, on=["season", "id"], **LO)["q"].fill_null(0.0).to_numpy()
        fr[lam] = cm.walk_ols(q, y, w, tgt)
    ridge = np.full(len(y), np.nan)
    for t in range(2018, 2025):
        prev = (tgt < t) & (tgt >= 2018)
        lam = 400 if prev.sum() == 0 else min(LAMBDAS, key=lambda L: np.nansum(w[prev] * (y[prev] - fr[L][prev]) ** 2))
        ridge[tgt == t] = fr[lam][tgt == t]
    lab = "ridge' (with the play-level controls)" if dense else "ridge (as in the second look, rerun)"
    print(f"  {lab}: inner walk {cm.fmt(cm.gain(y[test], w[test], base[test], ridge[test], ids[test]))}; lambda 6400 {cm.fmt(cm.gain(y[test], w[test], base[test], fr[6400][test], ids[test]))}")
    m = test & mv
    print(f"      movers {cm.fmt(cm.gain(y[m], w[m], base[m], ridge[m], ids[m]))}")

# ------------------------------------------------------------------ a reading after the run
header("A READING AFTER THE RUN (not pre-registered): how firm is interceptions' 0.143 against the 0.15 bar?")
for lab, gg in (("raw rates", g), ("opponent-adjusted", ga)):
    for fl in (200, 100):
        ss = cm.seasons(gg, fl)
        p = cm.pairs(ss).filter(c("att_a") > 0, c("att_b") > 0).with_columns(ra=c("interception_a") / c("att_a"), rb=c("interception_b") / c("att_b"))
        st_ = p.filter(~c("mover"))
        lo, hi = cm.boot_r(st_["id"], st_["ra"], st_["rb"])
        mv_ = p.filter(c("mover"))
        print(f"  {lab:18s} floor {fl}: stayers r {cm.r(st_['ra'], st_['rb']):.3f} (90% {lo:.3f} to {hi:.3f}, {st_.height} pairs); movers r {cm.r(mv_['ra'], mv_['rb']):+.3f} ({mv_.height})")
