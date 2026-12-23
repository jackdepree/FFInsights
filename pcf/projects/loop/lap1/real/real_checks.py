"""'Is it real?' checks for H291-H296 (not tries, no lines except H295). Player games 2016-2024 from the scorer's search-stage history file
(2024 is the last season there; nothing from 2026). Each: effect, 90% interval from resampling game weeks, 199 shuffled copies, and a planted effect.
Run: python real_checks.py  -> prints a table, writes real_results.json"""
import json, sys
import numpy as np, polars as pl
c = pl.col
D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/loop_lap1/"
rng = np.random.default_rng(7)
H = pl.read_parquet(D + "search/history.parquet").filter(c("played"))

def boot(vals_fn, cl, n=400):
    """vals_fn(idx_array_of_row_indices)->float; cl = cluster ids; resample clusters."""
    u = np.unique(cl); groups = {k: np.where(cl == k)[0] for k in u}
    out = []
    for _ in range(n):
        pick = rng.choice(u, len(u))
        out.append(vals_fn(np.concatenate([groups[k] for k in pick])))
    return np.percentile(out, [5, 95])

def shuffled_within(flag, strata, unit=None):
    """permute flag within strata (at unit level if given)"""
    f = flag.copy()
    key = strata if unit is None else unit
    idx = {}
    for i, k in enumerate(strata): idx.setdefault(k, []).append(i)
    return idx

def diff_check(y, flag, cl, strata, name, plant, nshuf=199, unitflag=None):
    """mean(y|flag) - mean(y|~flag). plant: added to flagged rows. Shuffles: flags permuted within strata."""
    def stat(yy, ff, idx): 
        a, b = yy[idx][ff[idx]], yy[idx][~ff[idx]]
        return a.mean() - b.mean() if len(a) and len(b) else 0.0
    allidx = np.arange(len(y))
    eff = stat(y, flag, allidx); ci = boot(lambda i: stat(y, flag, i), cl)
    groups = {}
    for i, k in enumerate(strata): groups.setdefault(k, []).append(i)
    groups = [np.array(v) for v in groups.values()]
    sh = []
    for _ in range(nshuf):
        f2 = flag.copy()
        for g in groups: f2[g] = rng.permutation(flag[g])
        sh.append(stat(y, f2, allidx))
    sh = np.array(sh); p = float((np.abs(sh) >= abs(eff)).mean())
    y2 = y + plant * flag; eff2 = stat(y2, flag, allidx); ci2 = boot(lambda i: stat(y2, flag, i), cl, 200)
    return dict(name=name, n_flag=int(flag.sum()), n=len(y), effect=float(eff), ci90=[float(ci[0]), float(ci[1])], shuffle_p=p,
                shuffle_sd=float(sh.std()), plant=plant, planted_effect=float(eff2), planted_ci90=[float(ci2[0]), float(ci2[1])])

def corr_check(x, y, cl, strata, name, plant_k, nshuf=199):
    def stat(i): return float(np.corrcoef(x[i], y[i])[0, 1]) if len(i) > 5 and x[i].std() > 0 and y[i].std() > 0 else 0.0
    allidx = np.arange(len(x)); eff = stat(allidx); ci = boot(stat, cl, 300)
    groups = {}
    for i, k in enumerate(strata): groups.setdefault(k, []).append(i)
    groups = [np.array(v) for v in groups.values()]
    sh = []
    for _ in range(nshuf):
        x2 = x.copy()
        for g in groups: x2[g] = rng.permutation(x[g])
        sh.append(float(np.corrcoef(x2, y)[0, 1]))
    sh = np.array(sh)
    y2 = y + plant_k * (x - x.mean()) / x.std() * y.std()
    eff2 = float(np.corrcoef(x, y2)[0, 1]); ci2 = boot(lambda i: float(np.corrcoef(x[i], y2[i])[0, 1]), cl, 200)
    return dict(name=name, n=len(x), effect=eff, ci90=[float(ci[0]), float(ci[1])], shuffle_p=float((np.abs(sh) >= abs(eff)).mean()), shuffle_sd=float(sh.std()),
                plant=plant_k, planted_effect=eff2, planted_ci90=[float(ci2[0]), float(ci2[1])])

res = []
# ---------- shared: receivers' miss against their own 8-game average, as a share of that average
R = H.filter(c("pos").is_in(["WR", "TE", "RB"]) & (c("games_played") >= 4) & (c("receiving_yards_r8") >= 15)).with_columns(
    ((c("receiving_yards") - c("receiving_yards_r8")) / c("receiving_yards_r8")).clip(-1.5, 3).alias("miss"))
# team-game QB and the previous game's QB
TG = (H.filter(c("qb_top_id").is_not_null()).group_by(["team", "game_id"]).agg(qb=c("qb_top_id").first(), gw=c("gw").first(), season=c("season").first())
      .sort(["team", "gw"]).with_columns(prev_qb=c("qb").shift(1).over("team"), prev_gw=c("gw").shift(1).over("team")))
TG = TG.with_columns((c("prev_qb").is_not_null() & (c("qb") != c("prev_qb"))).alias("chg"))
RR = R.join(TG.select("team", "game_id", "chg", "qb"), on=["team", "game_id"], how="inner")

# ---------- H291: a QB change moves receivers' results (also a plain twin: no conditions)
y = RR["miss"].to_numpy(); f = RR["chg"].to_numpy().astype(bool)
res.append(("H291", diff_check(y, f, RR["gw"].to_numpy(), RR["gw"].to_numpy(), "receivers' miss vs own average, QB changed minus not (share of average)", 0.10)))
# H291 second reading: QB 'lift' from his earlier seasons vs the receivers' miss in the next
lift = (R.join(TG.select("team", "game_id", "qb"), on=["team", "game_id"]).group_by(["qb", "season"]).agg(n=pl.len(), m=c("miss").mean())
        .with_columns((c("season") + 1).alias("season"), (c("m") * c("n") / (c("n") + 100)).alias("lift_prev")).select("qb", "season", "lift_prev"))
L = RR.join(lift, on=["qb", "season"], how="inner")
res.append(("H291-lift", corr_check(L["lift_prev"].to_numpy(), L["miss"].to_numpy(), L["gw"].to_numpy(), L["gw"].to_numpy(), "QB's lift last season vs his receivers' miss this season (correlation)", 0.05)))

# ---------- H292: what a defense gave up to the position recently vs the receivers' miss
G = (H.filter(c("pos").is_in(["WR", "TE", "RB"])).group_by(["opponent", "game_id", "pos"]).agg(allowed=c("receiving_yards").sum(), gw=c("gw").first())
     .sort(["opponent", "pos", "gw"]).with_columns(a8=c("allowed").rolling_mean(8, min_samples=4).shift(1).over(["opponent", "pos"])))
RA = R.join(G.select("opponent", "game_id", "pos", "a8"), on=["opponent", "game_id", "pos"], how="inner").drop_nulls("a8")
x = ((RA["a8"] - RA.group_by("pos").agg(c("a8").mean().alias("mu"))["mu"][0] * 0) .to_numpy())  # raw level; position split below
RA = RA.with_columns(((c("a8") - c("a8").mean().over(["pos", "season"])) / c("a8").std().over(["pos", "season"])).alias("za"))
res.append(("H292", corr_check(RA["za"].to_numpy(), RA["miss"].to_numpy(), RA["gw"].to_numpy(), RA["gw"].to_numpy(), "defense's yards allowed to the position (last 8), standardised in season, vs receivers' miss (correlation)", 0.05)))

# ---------- H293 / I1094: do offenses repeat more than defenses? odd vs even games within a team-season
TGY = (H.group_by(["team", "game_id"]).agg(season=c("season").first(), week=c("week").first(), opp=c("opponent").first(),
        y=(c("passing_yards").sum() + c("rushing_yards").sum())).filter(c("season") <= 2024))
TGY = TGY.join(TGY.select(c("game_id"), c("team").alias("opp"), c("y").alias("allowed")), on=["game_id", "opp"], how="left")
def split_half(col, planted_sd=0.0):
    t = TGY.sort(["team", "season", "week"]).with_columns((pl.int_range(pl.len()).over(["team", "season"]) % 2).alias("h"))
    a = t.group_by(["team", "season", "h"]).agg(m=c(col).mean()).pivot(on="h", index=["team", "season"], values="m").drop_nulls()
    a0, a1 = a["0"].to_numpy(), a["1"].to_numpy()
    if planted_sd:
        e = rng.normal(0, planted_sd, len(a0)); a0, a1 = a0 + e, a1 + e
    return a0, a1, a["season"].to_numpy()
def gap(o0, o1, d0, d1, idx):
    return np.corrcoef(o0[idx], o1[idx])[0, 1] - np.corrcoef(d0[idx], d1[idx])[0, 1]
o0, o1, so = split_half("y"); d0, d1, sd_ = split_half("allowed")
n = min(len(o0), len(d0)); o0, o1, d0, d1, so = o0[:n], o1[:n], d0[:n], d1[:n], so[:n]  # same team-seasons in same order after the sort
allidx = np.arange(n); eff = float(gap(o0, o1, d0, d1, allidx))
ci = np.percentile([gap(o0, o1, d0, d1, rng.integers(0, n, n)) for _ in range(500)], [5, 95])
sh = np.array([gap(o0, o1, d0, rng.permutation(d1), allidx) - gap(o0, rng.permutation(o1), d0, d1, allidx) * 0 for _ in range(199)])
sh2 = np.array([np.corrcoef(o0, rng.permutation(o1))[0, 1] - np.corrcoef(d0, rng.permutation(d1))[0, 1] for _ in range(199)])
# planted: a persistent offense-only team-season effect of sd = half the existing between-team sd; the gap should move up
pe = rng.normal(0, 0.5 * o0.std(), n); o0p, o1p = o0 + pe, o1 + pe
effp = float(gap(o0p, o1p, d0, d1, allidx)); cip = np.percentile([gap(o0p, o1p, d0, d1, rng.integers(0, n, n)) for _ in range(300)], [5, 95])
r_o, r_d = float(np.corrcoef(o0, o1)[0, 1]), float(np.corrcoef(d0, d1)[0, 1])
res.append(("H293", dict(name="odd-vs-even-game split-half correlation across team-seasons: offense minus defense (yards per game)", n=n, offense_r=r_o, defense_r=r_d, effect=eff,
    ci90=[float(ci[0]), float(ci[1])], shuffle_p=float((np.abs(sh2) >= abs(eff)).mean()), shuffle_sd=float(sh2.std()), plant="offense-only team effect, sd = half of between-team sd", planted_effect=effp, planted_ci90=[float(cip[0]), float(cip[1])])))

# ---------- H294: backup QB: quick-catch profile gains more
P = R.with_columns(((c("catch_rate_r8") - c("catch_rate_r8").mean().over(["pos", "season"])) / c("catch_rate_r8").std().over(["pos", "season"])
                    + (c("yac_per_rec_r8") - c("yac_per_rec_r8").mean().over(["pos", "season"])) / c("yac_per_rec_r8").std().over(["pos", "season"])
                    - (c("air_per_target_r8") - c("air_per_target_r8").mean().over(["pos", "season"])) / c("air_per_target_r8").std().over(["pos", "season"])).alias("prof")).drop_nulls("prof")
qbatt = H.filter(c("pos") == "QB").select("gsis_id", "game_id", qb_att_r8=c("attempts_r8"))
TG2 = TG.join(qbatt.rename({"gsis_id": "qb"}), on=["qb", "game_id"], how="left").with_columns((c("chg") & (c("qb_att_r8").fill_null(0) < 20)).alias("backup"))
PP = P.join(TG2.select("team", "game_id", "backup"), on=["team", "game_id"]).with_columns((c("prof") > c("prof").quantile(2 / 3)).alias("hi"), (c("prof") < c("prof").quantile(1 / 3)).alias("lo")).filter(c("hi") | c("lo"))
y = PP["miss"].to_numpy(); hi = PP["hi"].to_numpy(); bk = PP["backup"].to_numpy().astype(bool)
def did(yy, bb, idx):
    h, b, yv = hi[idx], bb[idx], yy[idx]
    cells = [yv[h & b], yv[~h & b], yv[h & ~b], yv[~h & ~b]]
    return (cells[0].mean() - cells[1].mean()) - (cells[2].mean() - cells[3].mean()) if all(len(x) for x in cells) else 0.0
cl = PP["gw"].to_numpy(); allidx = np.arange(len(y)); eff = did(y, bk, allidx); ci = boot(lambda i: did(y, bk, i), cl)
tgk = PP.select(pl.concat_str(["team", "game_id"]).alias("k"))["k"].to_numpy(); gwk = PP["gw"].to_numpy()
units = {}
for i, k in enumerate(tgk): units.setdefault(k, []).append(i)
ukeys = list(units); ubk = np.array([bk[units[k][0]] for k in ukeys]); ugw = np.array([gwk[units[k][0]] for k in ukeys])
sh = []
for _ in range(199):
    p_ = ubk.copy()
    for g in np.unique(ugw): m = ugw == g; p_[m] = rng.permutation(ubk[m])
    b2 = bk.copy()
    for k, v in zip(ukeys, p_): b2[units[k]] = v
    sh.append(did(y, b2, allidx))
sh = np.array(sh); y2 = y + 0.15 * (hi & bk); eff2 = did(y2, bk, allidx); ci2 = boot(lambda i: did(y2, bk, i), cl, 200)
res.append(("H294", dict(name="backup QB x quick-catch profile (top third minus bottom third), difference in differences of the miss (share)", n=len(y), n_flag=int(bk.sum()),
    effect=float(eff), ci90=[float(ci[0]), float(ci[1])], shuffle_p=float((np.abs(sh) >= abs(eff)).mean()), shuffle_sd=float(sh.std()), plant=0.15, planted_effect=float(eff2), planted_ci90=[float(ci2[0]), float(ci2[1])])))

# ---------- H295: on the lines (2024 + 2025 wk 1-13): is the closing line's error bigger after a Questionable teammate than after an Out one?
GL = pl.read_parquet(D + "gate/lines.parquet"); GO = pl.read_parquet(D + "gate/outcomes.parquet").filter(~c("void") & ~c("push"))
X = GL.join(GO.select("gsis_id", "game_id", "stat", "y", "gw"), on=["gsis_id", "game_id", "stat", "gw"]).filter(c("pos") != "QB").with_columns(
    ((c("y") - c("close")) / c("close").clip(1)).alias("e"))
X = X.with_columns(c("out_tgt_share").fill_null(0), c("q_tgt_share").fill_null(0)).filter(c("stat").is_in(["receiving_yards", "receptions"]))
Xq = X.filter((c("q_tgt_share") >= 0.05) & (c("out_tgt_share") < 0.01)); Xo = X.filter((c("out_tgt_share") >= 0.05) & (c("q_tgt_share") < 0.01))
Z = pl.concat([Xq.with_columns(pl.lit(True).alias("fq")), Xo.with_columns(pl.lit(False).alias("fq"))])
for lab, ycol, plant in (("signed", Z["e"].to_numpy(), 0.10), ("absolute", np.abs(Z["e"].to_numpy()), 0.10)):
    res.append(("H295-" + lab, diff_check(ycol, Z["fq"].to_numpy().astype(bool), Z["gw"].to_numpy(), Z["gw"].to_numpy(), f"closing line error ({lab}, share of line): teammate Questionable minus teammate Out", plant)))

# ---------- H296: when the top receiver is quiet, does the same QB send the extra targets to the same kind of man?
Hq = H.filter(c("pos").is_in(["WR", "TE", "RB"]) & c("qb_top_id").is_not_null() & (c("targets_r8") >= 3))
star = Hq.sort("targets_r8", descending=True).group_by(["game_id", "team"]).agg(star_id=c("gsis_id").first(), star_r8=c("targets_r8").first(), star_t=c("targets").first())
ev = star.filter(c("star_t") < 0.5 * c("star_r8")).select("game_id", "team", "star_id")
E = Hq.join(ev, on=["game_id", "team"]).filter(c("gsis_id") != c("star_id")).with_columns((c("targets") - c("targets_r8")).alias("up"))
E = E.group_by(["game_id", "team", "qb_top_id", "pos"]).agg(up=c("up").mean(), gw=c("gw").first(), season=c("season").first())
E = E.with_columns((c("up") - c("up").mean().over("pos")).alias("dev")).sort(["qb_top_id", "pos", "gw"])
E = E.with_columns(prior=(c("dev").cum_sum().shift(1).over(["qb_top_id", "pos"]) / (pl.int_range(pl.len()).over(["qb_top_id", "pos"]) + 2)), k=pl.int_range(pl.len()).over(["qb_top_id", "pos"])).filter(c("k") >= 1)
x = E["prior"].to_numpy(); yv = E["dev"].to_numpy()
res.append(("H296", corr_check(x, yv, E["gw"].to_numpy(), E["season"].to_numpy(), "the QB's earlier quiet-star games' lift (by position, vs league) vs this quiet-star game's lift (correlation; events with a QB's 2nd or later)", 0.10)))
print(json.dumps({k: v for k, v in res}, indent=1, default=float) if False else "")
json.dump([dict(h=k, **v) for k, v in res], open("real_results.json", "w"), indent=1, default=float)
for k, v in res:
    print(k, v["name"][:90]); print("   n=%s effect %+.4f 90%% [%+.4f, %+.4f]  shuffle sd %.4f, shuffle p %.2f | planted %s -> %+.4f [%+.4f, %+.4f]" % (v["n"], v["effect"], v["ci90"][0], v["ci90"][1], v["shuffle_sd"], v["shuffle_p"], v["plant"], v["planted_effect"], v["planted_ci90"][0], v["planted_ci90"][1]))
    if "n_flag" in v: print("   flagged rows", v["n_flag"])
    if "offense_r" in v: print("   offense split-half r %.3f, defense %.3f" % (v["offense_r"], v["defense_r"]))
