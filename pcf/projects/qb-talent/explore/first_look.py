# ruff: noqa: E501
"""qb-talent's first look (2026-11-27): the noise ceiling and method 1, the two-domain screen.

Pre-registered in EXPLORATION.md (commit 7ea85e4) before this ran. Discovery only, 2016-2024.

Run from pcf/:  python projects/qb-talent/explore/first_look.py > projects/qb-talent/explore/first_look.txt
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import Lasso

sys.path.insert(0, str(Path(__file__).parent))
import common as cm  # noqa: E402
import data  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
d, g = data.load()
S = cm.seasons(g)
S100 = cm.seasons(g, 100)
SCREEN = [k for k in data.STATS if k != "epa"]
NOT_PREDICTORS = {"epa", "success", "first_down"}  # near-tautologies for EPA


def header(t: str) -> None:
    print("\n" + "=" * 100 + "\n" + t + "\n" + "=" * 100)


# ------------------------------------------------------------------ the noise ceiling
header("THE NOISE CEILING (200+ dropback QB seasons, 2016-2024)")
H = cm.halves(g, S)
for nm in ("epa", "cpoe"):
    n, dn = cm.num_den(nm)
    o = H.filter(c("odd"), c(dn) > 0).select("season", "id", a=c(n) / c(dn))
    e = H.filter(~c("odd"), c(dn) > 0).select("season", "id", b=c(n) / c(dn))
    j = o.join(e, on=["season", "id"])
    rr = cm.r(j["a"], j["b"])
    lo, hi = cm.boot_r(j["id"], j["a"], j["b"])
    sb = lambda x: 2 * x / (1 + x)  # noqa: E731
    p = cm.pairs(S).with_columns(ra=c(f"{n}_a") / c(f"{dn}_a"), rb=c(f"{n}_b") / c(f"{dn}_b"))
    rs = cm.r(p["ra"], p["rb"])
    print(f"{nm:5s} split-half r {rr:.3f} ({lo:.3f} to {hi:.3f}), stepped up to a season {sb(rr):.3f} ({sb(lo):.3f} to {sb(hi):.3f}); "
          f"QB seasons {j.height}; season-to-season r {rs:.3f} ({p.height} pairs) -> last season alone removes about {rs**2:.1%} of the spread; "
          f"the oracle (the target's own reliability) {sb(rr):.1%}")  # fmt: skip

# ------------------------------------------------------------------ domain 1
header("METHOD 1, DOMAIN 1: DOES IT FOLLOW HIM (200+ QB seasons; 100+ beside it)")


def domain1(s: pl.DataFrame, nm: str) -> dict:
    n, dn = cm.num_den(nm)
    first = data.STATS[nm][3]
    s = s.filter(c("season") >= first)
    h = cm.halves(g, s)
    o = h.filter(c("odd"), c(dn) > 0).select("season", "id", a=c(n) / c(dn))
    e = h.filter(~c("odd"), c(dn) > 0).select("season", "id", b=c(n) / c(dn))
    j = o.join(e, on=["season", "id"])
    p = cm.pairs(s).filter(c(f"{dn}_a") > 0, c(f"{dn}_b") > 0).with_columns(ra=c(f"{n}_a") / c(f"{dn}_a"), rb=c(f"{n}_b") / c(f"{dn}_b"))
    st_, mv = p.filter(~c("mover")), p.filter(c("mover"))
    rs, rm = cm.r(st_["ra"], st_["rb"]), cm.r(mv["ra"], mv["rb"])
    ids, ra, rb, mvf = p["id"].to_numpy(), p["ra"].to_numpy(), p["rb"].to_numpy(), p["mover"].to_numpy()
    u = np.unique(ids)
    idx = {k: np.where(ids == k)[0] for k in u}
    ks = []
    for _ in range(1000):
        pick = np.concatenate([idx[k] for k in cm.rng.choice(u, len(u))])
        m = mvf[pick]
        a1, a2 = cm.r(ra[pick][~m], rb[pick][~m]), cm.r(ra[pick][m], rb[pick][m])
        ks.append(a2 / a1 if a1 > 0.05 else np.nan)
    klo, khi = np.nanpercentile(ks, [5, 95]) if np.isfinite(ks).sum() > 50 else (np.nan, np.nan)
    k = cm.k_for(g, s, nm, 2024)
    return {"stat": nm, "group": data.STATS[nm][0], "years": f"{first}-24", "split_half": cm.r(j["a"], j["b"]),
            "stayers_r": rs, "movers_r": rm, "kept": rm / rs if rs > 0.05 else np.nan, "kept_lo": klo, "kept_hi": khi,
            "k": k, "pairs": st_.height, "movers": mv.height}  # fmt: skip


D1 = pl.DataFrame([domain1(S, nm) for nm in data.STATS])
D1b = pl.DataFrame([domain1(S100, nm) for nm in data.STATS]).select("stat", stayers_100=c("stayers_r"), movers_100=c("movers_r"), movers_n100=c("movers"))
D1 = D1.join(D1b, on="stat")
with pl.Config(tbl_rows=60, tbl_cols=20, tbl_width_chars=250, float_precision=3):
    print(D1)

# ------------------------------------------------------------------ domain 2
header("METHOD 1, DOMAIN 2: DOES IT MOVE HIS GAME EPA PER DROPBACK AND HIS GAME CPOE (QB games, 15+ dropbacks; out of fold by season)")
G = g.filter(c("db") >= cm.GAME_FLOOR).with_columns(y_epa=c("epa_x") / c("db"), y_cpoe=pl.when(c("has_cpoe") > 0).then(c("cpoe_n") / c("has_cpoe")), w_cpoe=c("has_cpoe"))


def oof_r2(df: pl.DataFrame, xs: list[str], y: str, w: str) -> float:
    df = df.filter(c(y).is_not_null(), c(w) > 0)
    X = np.column_stack([np.ones(df.height)] + [df[x].to_numpy() for x in xs])
    Y, W, sea = df[y].to_numpy(), df[w].to_numpy().astype(float), df["season"].to_numpy()
    sse = sst = 0.0
    for t in np.unique(sea):
        tr, te = sea != t, sea == t
        b = cm.st.wls(X[tr], Y[tr], W[tr])
        ybar = np.average(Y[tr], weights=W[tr])
        sse += np.sum(W[te] * (Y[te] - X[te] @ b) ** 2)
        sst += np.sum(W[te] * (Y[te] - ybar) ** 2)
    return 1 - sse / sst


def game_rate(df: pl.DataFrame, nm: str) -> pl.DataFrame:
    n, dn = cm.num_den(nm)
    return df.with_columns(pl.when(c(dn) > 0).then(c(n) / c(dn)).alias(f"x_{nm}"))


for nm in data.STATS:
    G = game_rate(G, nm)
rows = []
for nm in data.STATS:
    first = data.STATS[nm][3]
    sub = G.filter(c("season") >= first, c(f"x_{nm}").is_not_null())
    rows.append({"stat": nm, "r2_epa": np.nan if nm == "epa" else oof_r2(sub, [f"x_{nm}"], "y_epa", "db"),
                 "r2_cpoe": oof_r2(sub, [f"x_{nm}"], "y_cpoe", "w_cpoe") if nm != "cpoe" else np.nan,
                 "slope_epa": float(cm.st.wls(np.column_stack([np.ones(sub.height), sub[f"x_{nm}"].to_numpy()]), sub["y_epa"].to_numpy(), sub["db"].to_numpy().astype(float))[1])})  # fmt: skip
D2 = pl.DataFrame(rows)
# unique shares beside the other 2016+ stats (drop-one)
base16 = [k for k, v in data.STATS.items() if v[3] == 2016 and k not in NOT_PREDICTORS]
G16 = G.with_columns([c(f"x_{k}").fill_null(c(f"x_{k}").mean()) for k in base16])
full_e = oof_r2(G16, [f"x_{k}" for k in base16], "y_epa", "db")
full_c = oof_r2(G16, [f"x_{k}" for k in base16 if k != "cpoe"], "y_cpoe", "w_cpoe")
uniq = []
for k in base16:
    ue = full_e - oof_r2(G16, [f"x_{j}" for j in base16 if j != k], "y_epa", "db")
    uc = (full_c - oof_r2(G16, [f"x_{j}" for j in base16 if j not in (k, "cpoe")], "y_cpoe", "w_cpoe")) if k != "cpoe" else np.nan
    uniq.append({"stat": k, "unique_epa": ue, "unique_cpoe": uc})
D2 = D2.join(pl.DataFrame(uniq), on="stat", how="left")
print(f"All 2016+ stats together: {full_e:.1%} of game EPA per dropback's spread, {full_c:.1%} of game CPOE's (out of fold)")
with pl.Config(tbl_rows=60, tbl_cols=20, tbl_width_chars=250, float_precision=4):
    print(D2)

# ------------------------------------------------------------------ the corners and H129's rule
header("THE CORNERS (follows: stayers r 0.30+ and movers keep 50%+; matters: 2%+ of either outcome alone) AND H129'S RULE")
M = D1.join(D2, on="stat").with_columns(
    follows=(c("stayers_r") >= 0.30) & (c("kept").fill_nan(None).fill_null(0) >= 0.5),
    matters=(pl.max_horizontal(c("r2_epa").fill_nan(0), c("r2_cpoe").fill_nan(0)) >= 0.02) | (c("stat") == "epa"),
).with_columns(
    corner=pl.when(c("follows") & c("matters")).then(pl.lit("his and matters"))
    .when(c("follows")).then(pl.lit("his but small"))
    .when(c("matters")).then(pl.lit("matters but not his"))
    .otherwise(pl.lit("neither")),
    h129=(c("r2_epa").fill_nan(0) >= 0.05) & (c("stayers_r") < 0.15) & ((c("movers_r") < 0.04) | (c("movers_r") < c("stayers_r") / 4)),
)  # fmt: skip
with pl.Config(tbl_rows=60, tbl_cols=20, tbl_width_chars=250, float_precision=3):
    print(M.select("stat", "group", "years", "stayers_r", "movers_r", "kept", "r2_epa", "r2_cpoe", "unique_epa", "corner", "h129").sort("corner", "stat"))
h129_stats = M.filter(c("h129"))["stat"].to_list()
print("\nH129's rule met by:", h129_stats or "none")
near = M.filter(c("r2_epa") >= 0.05).select("stat", "r2_epa", "stayers_r", "movers_r")
print("Stats with 5%+ of game EPA's spread alone:\n", near)
M.write_parquet(data.CACHE / "screen.parquet")

# ------------------------------------------------------------------ the forecasts
header("THE FORECASTS: next season's EPA per dropback over the situation, 200+ in both seasons, targets 2018-2024")
B = cm.design(g, S, ["epa", "cpoe", "sack"])
y, w, tgt, ids, mv = (B[x].to_numpy() for x in ("y", "w", "target", "id", "mover"))
tgt = tgt.astype(int)
B = B.filter(c("target") >= 2017)
y, w, tgt, ids, mv = (B[x].to_numpy() for x in ("y", "w", "target", "id", "mover"))
base = cm.walk_ols(B["epa"].to_numpy(), y, w, tgt)
obv = cm.walk_ols(np.column_stack([B[k].fill_null(0).to_numpy() for k in ("epa", "cpoe", "sack")]), y, w, tgt)
test = tgt >= 2018
mean0 = np.zeros(len(y))
print("baseline (pulled EPA per dropback, second pull) against forecasting the league average:", cm.fmt(cm.gain(y[test], w[test], mean0[test], base[test], ids[test])))
print("obvious-input baseline (pulled EPA, CPOE, sack rate) against the baseline:", cm.fmt(cm.gain(y[test], w[test], base[test], obv[test], ids[test])))


def cleaned_feature(stat: str, kind: str = "slope") -> np.ndarray:
    """His t-1 EPA per dropback with the stat's effect taken out, pulled and walked like the
    baseline, aligned to B's rows."""
    name = f"clean_{stat}_{kind}"
    gg, ss = g, S
    if kind == "xyac":
        data.STATS[name] = ("x", "epa_noyac_x", "db", 2016)
    else:
        # per feature season s: beta from games of seasons <= s; cleaned num per game
        n, dn = cm.num_den(stat)
        parts = []
        first = data.STATS[stat][3]
        for s_ in range(max(first, 2016), 2024):
            hist = G.filter(c("season") <= s_, c("season") >= first, c(f"x_{stat}").is_not_null())
            beta = float(cm.st.wls(np.column_stack([np.ones(hist.height), hist[f"x_{stat}"].to_numpy()]), hist["y_epa"].to_numpy(), hist["db"].to_numpy().astype(float))[1])
            mu = float(g.filter(c("season") == s_)[n].sum() / g.filter(c("season") == s_)[dn].sum())
            parts.append(g.filter(c("season") == s_).with_columns(
                cl=pl.when(c(dn) > 0).then(c("epa_x") - beta * c("db") * (c(n) / c(dn) - mu)).otherwise(c("epa_x"))))
        gg = pl.concat(parts + [g.filter(c("season") == 2024).with_columns(cl=c("epa_x"))])
        gg = gg.filter(c("season") >= first)
        ss = cm.seasons(gg.with_columns(epa_x=c("cl")).drop("cl"))
        gg = gg.with_columns(epa_x=c("cl")).drop("cl")
        data.STATS[name] = ("x", "epa_x", "db", first)
    f = cm.stat_frame(gg, ss, name).select("season", "id", c("m1").alias("f"))
    out = B.join(f, on=["season", "id"], how="left", maintain_order="left")["f"].to_numpy()
    del data.STATS[name]
    return out


def score_feature(fv: np.ndarray, label: str, restrict=None) -> None:
    ok = np.isfinite(fv) & (test if restrict is None else restrict)
    fc = np.full(len(y), np.nan)
    fc[np.isfinite(fv)] = cm.walk_ols(fv[np.isfinite(fv)], y[np.isfinite(fv)], w[np.isfinite(fv)], tgt[np.isfinite(fv)], min_rows=cm.MIN_FIT if restrict is None else 10)
    ok &= np.isfinite(fc) & np.isfinite(base)
    print(f"  {label:58s} all {cm.fmt(cm.gain(y[ok], w[ok], base[ok], fc[ok], ids[ok]))}; movers {cm.fmt(cm.gain(y[ok & mv], w[ok & mv], base[ok & mv], fc[ok & mv], ids[ok & mv]))}")


print("\nH129's pay test: the cleaned rate against the raw rate (both pulled and walked the same way)")
for stc in sorted(set(h129_stats) | {"interception", "yac_over_exp", "fumble_lost", "int_not_worthy"}):
    first = data.STATS[stc][3]
    fv = cleaned_feature(stc)
    score_feature(fv, f"{stc} taken out (game slope)", None if first == 2016 else (tgt >= first + 1))
fv = cleaned_feature("yac_over_exp", "xyac")
score_feature(fv, "YAC replaced by nflverse's expected YAC EPA")

# ------------------------------------------------------------------ the score
header("THE SCORE: a lasso of the pulled t-1 stats (2016+ stats), screened inside the walk, against the baseline")
cand16 = [k for k, v in data.STATS.items() if v[3] == 2016 and k not in {"success", "first_down"}]
cand18 = [k for k, v in data.STATS.items() if v[3] <= 2018 and k not in {"success", "first_down"}]
X16 = cm.design(g, S, cand18).filter(c("target") >= 2017)
assert X16.select("id", "target").equals(B.select("id", "target"))
PARITY = np.array([sum(map(ord, i)) % 2 for i in ids])  # a fixed two-fold split by QB id
ALPHAS = [0.0005, 0.001, 0.002, 0.004, 0.008, 0.016]


def screen_before(t: int, names: list[str]) -> list[str]:
    """The stats passing both domains on seasons before t."""
    s_ = S.filter(c("season") < t)
    keep = []
    for nm in names:
        n, dn = cm.num_den(nm)
        first = data.STATS[nm][3]
        p = cm.pairs(s_.filter(c("season") >= first)).filter(c(f"{dn}_a") > 0, c(f"{dn}_b") > 0)
        p = p.with_columns(ra=c(f"{n}_a") / c(f"{dn}_a"), rb=c(f"{n}_b") / c(f"{dn}_b"))
        rs = cm.r(p.filter(~c("mover"))["ra"], p.filter(~c("mover"))["rb"])
        rm = cm.r(p.filter(c("mover"))["ra"], p.filter(c("mover"))["rb"])
        kept = rm / rs if rs > 0.05 and np.isfinite(rm) else 0.0
        if nm == "epa":
            mat = True
        else:
            sub = G.filter(c("season") < t, c("season") >= first, c(f"x_{nm}").is_not_null())
            def r2(yc, wc):
                q = sub.filter(c(yc).is_not_null(), c(wc) > 0)
                X = np.column_stack([np.ones(q.height), q[f"x_{nm}"].to_numpy()])
                b = cm.st.wls(X, q[yc].to_numpy(), q[wc].to_numpy().astype(float))
                W = q[wc].to_numpy().astype(float)
                e = q[yc].to_numpy() - X @ b
                m = np.average(q[yc].to_numpy(), weights=W)
                return 1 - np.sum(W * e**2) / np.sum(W * (q[yc].to_numpy() - m) ** 2)
            mat = max(r2("y_epa", "db"), r2("y_cpoe", "w_cpoe") if nm != "cpoe" else 0) >= 0.02
        if rs >= 0.30 and kept >= 0.5 and mat:
            keep.append(nm)
    return keep


def lasso_walk(names_for_t, seed=None, shuffle=False, restrict_from=2018, alphas=None) -> tuple[np.ndarray, dict]:
    alphas = ALPHAS if alphas is None else alphas
    fc = np.full(len(y), np.nan)
    used = {}
    for t in range(restrict_from, 2025):
        names = names_for_t(t)
        used[t] = names
        if not names:
            fc[tgt == t] = base[tgt == t]
            continue
        X = np.column_stack([X16[k].fill_null(0).to_numpy() for k in names])
        tr, te = tgt < t, tgt == t
        # scaled on the features of every row up to t (features only, no outcome): a stat whose
        # k came from one season can be nearly constant in the training rows (fumbles in 2016)
        known = tgt <= t
        mu, sd = np.average(X[known], axis=0, weights=w[known]), X[known].std(axis=0) + 1e-9
        Z = (X - mu) / sd
        trs = np.unique(tgt[tr])
        best, bscore = alphas[0], np.inf
        for a in alphas:
            sse = 0.0
            folds = [(tr & (tgt != u), tr & (tgt == u)) for u in trs] if len(trs) >= 2 else [
                (tr & (PARITY == 0), tr & (PARITY == 1))]
            for ftr, fte in folds:
                if ftr.sum() < 10 or fte.sum() == 0:
                    continue
                m = Lasso(alpha=a, max_iter=20000).fit(Z[ftr], y[ftr], sample_weight=w[ftr])
                sse += np.sum(w[fte] * (y[fte] - m.predict(Z[fte])) ** 2)
            if sse < bscore:
                best, bscore = a, sse
        order = np.arange(tr.sum())
        if shuffle:
            order = np.random.default_rng(seed).permutation(order)
        Ztr, ytr, wtr = Z[tr][order], y[tr][order], w[tr][order]
        m = Lasso(alpha=best, max_iter=20000, selection="random" if seed is not None else "cyclic", random_state=seed).fit(Ztr, ytr, sample_weight=wtr)
        fc[te] = m.predict(Z[te])
    return fc, used


screened, used = lasso_walk(lambda t: screen_before(t, cand16))
print("stats entering, by target season:")
for t, u in used.items():
    print(f"  {t}: {', '.join(u) if u else '(none: the baseline)'}")
print("screened lasso against the baseline:", cm.fmt(cm.gain(y[test], w[test], base[test], screened[test], ids[test])))
print("screened lasso against the obvious-input baseline:", cm.fmt(cm.gain(y[test], w[test], obv[test], screened[test], ids[test])))
alls, _ = lasso_walk(lambda t: cand16)
print("all-stats lasso (2016+ stats) against the baseline:", cm.fmt(cm.gain(y[test], w[test], base[test], alls[test], ids[test])))
# a second reading (after the run): the first grid stops below the penalty that empties the
# model (about 0.03 here), so the inner walk could never choose "EPA alone, barely touched"
WIDE = ALPHAS + [0.024, 0.032, 0.048, 0.064]
sw, usedw = lasso_walk(lambda t: screen_before(t, cand16), alphas=WIDE)
aw, _ = lasso_walk(lambda t: cand16, alphas=WIDE)
print("second reading, a wider penalty grid (up to 0.064): screened", cm.fmt(cm.gain(y[test], w[test], base[test], sw[test], ids[test])),
      "; all-stats", cm.fmt(cm.gain(y[test], w[test], base[test], aw[test], ids[test])))  # fmt: skip
aw2, _ = lasso_walk(lambda t: [k for k in cand16 if k != "epa"] + ["epa"], alphas=WIDE)
scr_e, _ = lasso_walk(lambda t: sorted(set(screen_before(t, cand16)) | {"epa"}), alphas=WIDE)
print("  the screened stats plus his own EPA (always in), wider grid:", cm.fmt(cm.gain(y[test], w[test], base[test], scr_e[test], ids[test])))
t19 = tgt >= 2019
alls18, _ = lasso_walk(lambda t: cand18 if t >= 2020 else cand16)
print("with PFR's stats (bad throws, drops, PFR pressures; in the fits from target 2020), targets 2019-2024, against the baseline:",
      cm.fmt(cm.gain(y[t19], w[t19], base[t19], alls18[t19], ids[t19])))  # fmt: skip
print("  the same seasons, all-stats 2016+ lasso:", cm.fmt(cm.gain(y[t19], w[t19], base[t19], alls[t19], ids[t19])))
mvt = test & mv
print("movers (screened lasso):", cm.fmt(cm.gain(y[mvt], w[mvt], base[mvt], screened[mvt], ids[mvt])))
# per season
print("per target season (screened lasso against the baseline, squared-error gain):")
for t in range(2018, 2025):
    m = tgt == t
    eb, em = np.sum(w[m] * (y[m] - base[m]) ** 2), np.sum(w[m] * (y[m] - screened[m]) ** 2)
    ea = np.sum(w[m] * (y[m] - alls[m]) ** 2)
    print(f"  {t}: screened {1 - em / eb:+.2%}, all-stats {1 - ea / eb:+.2%}, pairs {m.sum()}")

header("THE FITTING NOISE: the all-stats lasso under 20 seeds and shuffled row order")
gs = []
for sd in range(20):
    fc, _ = lasso_walk(lambda t: cand16, seed=sd, shuffle=True)
    gs.append(cm.gain(y[test], w[test], base[test], fc[test], ids[test], draws=1)["gain"])
print(f"gain over seeds: mean {np.mean(gs):+.3%}, sd {np.std(gs):.3%}, range {min(gs):+.3%} to {max(gs):+.3%}")
np.save(data.CACHE / "m1_forecasts.npy", np.vstack([y, w, tgt, base, obv, screened, alls]))
B.select("season", "id", "target", "mover").write_parquet(data.CACHE / "m1_rows.parquet")
