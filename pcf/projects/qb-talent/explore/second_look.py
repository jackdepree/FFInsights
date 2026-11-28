# ruff: noqa: E501
"""qb-talent's second look (2026-11-27): method 2, the factor model (H130) and the one-step ridge.

Pre-registered in EXPLORATION.md (commit 7ea85e4) before this ran. Discovery only, 2016-2024.

Run from pcf/:  python projects/qb-talent/explore/second_look.py > projects/qb-talent/explore/second_look.txt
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
K_REC = 60  # targets: a receiver's last-season measure is pulled by targets / (targets + 60)


def header(t: str) -> None:
    print("\n" + "=" * 100 + "\n" + t + "\n" + "=" * 100)


# ------------------------------------------------------------------ teammates' quality
att = d.filter(c("att") == 1, c("receiver_player_id").is_not_null())
rec_ngs = (
    read_part("player_game", "ngs", data.SEASONS, None)
    .filter(c("ngs_rec_avg_separation").is_not_null())
    .select("game_id", c("gsis_id").alias("receiver_player_id"), "ngs_rec_avg_separation", "ngs_rec_targets")
    .collect().unique(["game_id", "receiver_player_id"])
)  # fmt: skip
rs = att.group_by("season", "receiver_player_id").agg(
    tg=pl.len(),
    cpoe_r=(c("cp_resid").sum() / c("cp_resid").is_not_null().sum()),
    yacoe_r=(c("yacoe_n").sum() / c("has_xyac").sum()),
)
sep = (
    rec_ngs.join(d.select("game_id", "season").unique(), on="game_id")
    .group_by("season", "receiver_player_id")
    .agg(sep_r=(c("ngs_rec_avg_separation") * c("ngs_rec_targets")).sum() / c("ngs_rec_targets").sum())
)
rs = rs.join(sep, on=["season", "receiver_player_id"], how="left").with_columns(c("cpoe_r", "yacoe_r", "sep_r").fill_nan(None))
for m in ("cpoe_r", "yacoe_r", "sep_r"):
    mu = rs.filter(c(m).is_not_null()).select((c(m) * c("tg")).sum() / c("tg").filter(c(m).is_not_null()).sum()).item()
    rs = rs.with_columns(((c(m) - mu) * c("tg") / (c("tg") + K_REC)).fill_null(0.0).alias(m))
prior = rs.select("receiver_player_id", season=c("season") + 1, tg_prev="tg", cpoe_p="cpoe_r", yacoe_p="yacoe_r", sep_p="sep_r")


def receivers(by: list[str], weights: str) -> pl.DataFrame:
    """Target-weighted mean of receivers' last-season measures (unseen receivers count as 0)."""
    t = att.group_by(*by, "receiver_player_id").agg(tg=pl.len()).join(prior, on=["season", "receiver_player_id"], how="left")
    t = t.with_columns(c("cpoe_p", "yacoe_p", "sep_p").fill_null(0.0), tg_prev=c("tg_prev").fill_null(0))
    wcol = c("tg") if weights == "this" else c("tg_prev").cast(pl.Float64)
    return t.group_by(*by).agg(*[((c(m) * wcol).sum() / wcol.sum()).alias(m) for m in ("cpoe_p", "yacoe_p", "sep_p")])


rq_qb = receivers(["season", "id"], "this")  # his receivers, weighted by his targets
rq_team = receivers(["season", "posteam"], "last")  # a team's receivers in a season, by last season's targets

quick = d.filter(c("has_ttt") == 1, c("ttt") < 2.5, c("has_pressure") == 1).group_by("season", "posteam").agg(quick_pr=c("pressure").mean())
runs = (
    read_part("play", "pbp", data.SEASONS, None)
    .filter(c("season_type") == "REG", c("play_type") == "run", c("qb_dropback") == 0, c("qb_kneel") != 1, c("epa").is_not_null())
    .group_by("season", "posteam").agg(run_epa=c("epa").mean()).collect()
)  # fmt: skip
line = quick.join(runs, on=["season", "posteam"], how="full", coalesce=True)
line = line.with_columns([(c(m) - c(m).mean().over("season")).fill_null(0.0) for m in ("quick_pr", "run_epa")])
dd = d.group_by("season", "posteam", "defteam").agg(sv=c("epa_x").sum(), nv=pl.len())
dt = dd.group_by("season", "defteam").agg(S=c("sv").sum(), N=c("nv").sum())
opp = dd.join(dt, on=["season", "defteam"]).with_columns(opp_def=(c("S") - c("sv")) / (c("N") - c("nv"))).select("season", "posteam", "defteam", "opp_def")
faced = (
    g.join(opp, on=["season", "posteam", "defteam"], how="left")
    .group_by("season", "id").agg(opp_def=(c("opp_def") * c("db")).sum() / c("db").sum())
)  # fmt: skip
F = (
    S.select("season", "id", "team", "db", "epa_x")
    .join(rq_qb, on=["season", "id"], how="left")
    .join(line, left_on=["season", "team"], right_on=["season", "posteam"], how="left")
    .join(faced, on=["season", "id"], how="left")
    .with_columns(y=c("epa_x") / c("db"))
    .with_columns(y=c("y") - (c("epa_x").sum() / c("db").sum()).over("season"))
)
FACT = ["cpoe_p", "yacoe_p", "sep_p", "quick_pr", "run_epa", "opp_def"]
F = F.with_columns([c(m).fill_nan(None).fill_null(0.0) for m in FACT]).with_columns(opp_def=c("opp_def") - c("opp_def").mean().over("season"))

header("METHOD 2: HIS TEAMMATES' FACTORS AND HIS SEASON EPA PER DROPBACK (200+ QB seasons)")
print("Each factor's correlation with his season EPA per dropback (over the situation), and the factors together, out of fold by season:")
for m in FACT:
    print(f"  {m:9s} r {cm.r(F[m], F['y'], F['db']):+.3f}")
X = np.column_stack([np.ones(F.height)] + [F[m].to_numpy() for m in FACT])
Y, W, SEA = F["y"].to_numpy(), F["db"].to_numpy().astype(float), F["season"].to_numpy()
sse = sst = 0.0
for t in np.unique(SEA):
    tr, te = SEA != t, SEA == t
    b = cm.st.wls(X[tr], Y[tr], W[tr])
    sse += np.sum(W[te] * (Y[te] - X[te] @ b) ** 2)
    sst += np.sum(W[te] * (Y[te] - np.average(Y[tr], weights=W[tr])) ** 2)
print(f"  together: {1 - sse / sst:.1%} of the spread of his season EPA per dropback (out of fold by season)")
b_all = cm.st.wls(X, Y, W)
print("  weights (all seasons, for reading only):", ", ".join(f"{m} {v:+.3f}" for m, v in zip(["const", *FACT], b_all)))

# ------------------------------------------------------------------ alpha and the forecasts
k_epa = {yr: cm.k_for(g, S, "epa", yr) for yr in range(2016, 2025)}
rows = []
for s_ in range(2016, 2024):
    tr = F.filter(c("season") <= s_)
    Xt = np.column_stack([np.ones(tr.height)] + [tr[m].to_numpy() for m in FACT])
    b = cm.st.wls(Xt, tr["y"].to_numpy(), tr["db"].to_numpy().astype(float))
    cur = F.filter(c("season") == s_)
    Xc = np.column_stack([np.ones(cur.height)] + [cur[m].to_numpy() for m in FACT])
    alpha = cur["y"].to_numpy() - Xc @ b
    n = cur["db"].to_numpy().astype(float)
    rows.append(cur.select("season", "id").with_columns(alpha=pl.Series(alpha), m1_alpha=pl.Series(n / (n + k_epa[s_]) * alpha),
                                                         **{f"b_{m}": pl.lit(float(v)) for m, v in zip(FACT, b[1:])}))  # fmt: skip
A = pl.concat(rows)
B = cm.design(g, S, ["epa"]).filter(c("target") >= 2017)
B = B.join(A, on=["season", "id"], how="left")
# his new teammates at t (receivers by their t-1 targets, his new team's line last season)
newt = (
    S.select(target=c("season"), id="id", team_t="team")
    .join(rq_team.rename({"season": "target", "posteam": "team_t"}), on=["target", "team_t"], how="left")
    .join(line.select(target=c("season") + 1, team_t="posteam", quick_new="quick_pr", run_new="run_epa"), on=["target", "team_t"], how="left")
)  # fmt: skip
B = B.join(newt, on=["target", "id"], how="left").with_columns(c("cpoe_p", "yacoe_p", "sep_p", "quick_new", "run_new").fill_null(0.0))
B = B.with_columns(
    pred_new=c("b_cpoe_p") * c("cpoe_p") + c("b_yacoe_p") * c("yacoe_p") + c("b_sep_p") * c("sep_p")
    + c("b_quick_pr") * c("quick_new") + c("b_run_epa") * c("run_new")
)  # fmt: skip
y, w, tgt, ids, mv = (B[x].to_numpy() for x in ("y", "w", "target", "id", "mover"))
tgt = tgt.astype(int)
test = tgt >= 2018
base = cm.walk_ols(B["epa"].to_numpy(), y, w, tgt)
fa = cm.walk_ols(B["m1_alpha"].to_numpy(), y, w, tgt)
fb = cm.walk_ols(np.column_stack([B["m1_alpha"].to_numpy(), B["pred_new"].to_numpy()]), y, w, tgt)
fc_both = cm.walk_ols(np.column_stack([B["epa"].to_numpy(), B["m1_alpha"].to_numpy()]), y, w, tgt)

header("H130'S TEST: next season's EPA per dropback from his pulled alpha, against his pulled EPA per dropback")
for lab, f in (("(a) his pulled alpha alone", fa), ("(b) alpha plus his new teammates' quality", fb), ("(reading) pulled EPA and alpha together", fc_both)):
    print(f"  {lab:45s} all {cm.fmt(cm.gain(y[test], w[test], base[test], f[test], ids[test]))}")
    m = test & mv
    print(f"  {'':45s} movers {cm.fmt(cm.gain(y[m], w[m], base[m], f[m], ids[m]))}")
print("  alpha's season-to-season r (200+ pairs):", f"{cm.r(B['alpha'], B['y']):+.3f}", "against EPA's", f"{cm.r(B['epa'], B['y']):+.3f}")
for t in range(2018, 2025):
    m = tgt == t
    eb = np.sum(w[m] * (y[m] - base[m]) ** 2)
    print(f"  {t}: (a) {1 - np.sum(w[m] * (y[m] - fa[m]) ** 2) / eb:+.2%}, (b) {1 - np.sum(w[m] * (y[m] - fb[m]) ** 2) / eb:+.2%}, pairs {m.sum()}")

# ------------------------------------------------------------------ the one-step ridge
header("THE ONE-STEP VERSION: a play-level ridge with the QB, the targeted receiver, his offense and the defense")
LAMBDAS = [25, 100, 400, 1600, 6400]


def qb_coefs(season: int, lam: float) -> pl.DataFrame:
    p = d.filter(c("season") == season)
    cols, names = [], []
    for col, key in (("id", "q"), ("receiver_player_id", "r"), ("posteam", "o"), ("defteam", "d")):
        v = p[col].fill_null("none").to_list() if col == "receiver_player_id" else p[col].to_list()
        u = sorted(set(v))
        ix = {k: i for i, k in enumerate(u)}
        cols.append(sp.csr_matrix((np.ones(len(v)), (np.arange(len(v)), [ix[k] for k in v])), shape=(len(v), len(u))))
        names += [(key, k) for k in u]
    Xs = sp.hstack(cols).tocsr()
    m = Ridge(alpha=lam, fit_intercept=True, solver="sparse_cg", max_iter=5000).fit(Xs, p["epa_x"].to_numpy())
    q = [(k, b) for (kk, k), b in zip(names, m.coef_) if kk == "q"]
    return pl.DataFrame({"id": [a for a, _ in q], "q": [b for _, b in q]}).with_columns(season=pl.lit(season))


coef = {lam: pl.concat([qb_coefs(s_, lam) for s_ in range(2016, 2024)]) for lam in LAMBDAS}
fr = {}
for lam in LAMBDAS:
    q = B.select("season", "id").join(coef[lam], on=["season", "id"], how="left", maintain_order="left")["q"].fill_null(0.0).to_numpy()
    fr[lam] = cm.walk_ols(q, y, w, tgt)
# the penalty by an inner walk: for each t, the lambda with the lowest error on targets before t
ridge = np.full(len(y), np.nan)
pick = {}
for t in range(2018, 2025):
    prev = (tgt < t) & (tgt >= 2018)
    if prev.sum() == 0:
        lam = 400  # no earlier test season: the middle of the grid
    else:
        lam = min(LAMBDAS, key=lambda L: np.nansum(w[prev] * (y[prev] - fr[L][prev]) ** 2))
    pick[t] = lam
    ridge[tgt == t] = fr[lam][tgt == t]
print("lambda picked by target season:", pick)
for lam in LAMBDAS:
    print(f"  lambda {lam:5d}: {cm.fmt(cm.gain(y[test], w[test], base[test], fr[lam][test], ids[test]))}")
print("ridge (inner walk) against the baseline: all", cm.fmt(cm.gain(y[test], w[test], base[test], ridge[test], ids[test])))
m = test & mv
print("                                       movers", cm.fmt(cm.gain(y[m], w[m], base[m], ridge[m], ids[m])))
np.save(data.CACHE / "m2_forecasts.npy", np.vstack([y, w, tgt, base, fa, fb, ridge]))

# ------------------------------------------------------------------ readings after the run
header("READINGS AFTER THE RUN (not pre-registered): the grid's edge, and the obvious input (volume)")
for lam in (25600, 102400):
    cf = pl.concat([qb_coefs(s_, lam) for s_ in range(2016, 2024)])
    q = B.select("season", "id").join(cf, on=["season", "id"], how="left", maintain_order="left")["q"].fill_null(0.0).to_numpy()
    f = cm.walk_ols(q, y, w, tgt)
    print(f"  lambda {lam:6d}: {cm.fmt(cm.gain(y[test], w[test], base[test], f[test], ids[test]))}")
vol = B.select("season", "id").join(S.select("season", "id", "db"), on=["season", "id"], how="left", maintain_order="left")["db"].to_numpy().astype(float)
volc = vol - np.array([np.mean(vol[tgt == t]) for t in tgt])
fv = cm.walk_ols(np.column_stack([B["epa"].to_numpy(), volc]), y, w, tgt)
print("  baseline plus his dropbacks last season (centred):", cm.fmt(cm.gain(y[test], w[test], base[test], fv[test], ids[test])))
tot = B["epa"].to_numpy() * 0 + B.select("season", "id").join(S.select("season", "id", "epa_x"), on=["season", "id"], how="left", maintain_order="left")["epa_x"].to_numpy()
ft = cm.walk_ols(tot - np.array([np.mean(tot[tgt == t]) for t in tgt]), y, w, tgt)
print("  his total EPA last season (rate x volume) alone:", cm.fmt(cm.gain(y[test], w[test], base[test], ft[test], ids[test])))
fvb = cm.walk_ols(np.column_stack([B["m1_alpha"].to_numpy(), B["pred_new"].to_numpy(), volc]), y, w, tgt)
print("  H130 (b) plus his dropbacks, against the baseline plus his dropbacks:", cm.fmt(cm.gain(y[test], w[test], fv[test], fvb[test], ids[test])))
