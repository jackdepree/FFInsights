# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's second look (2026-12-14): WAR v0 (VOE's credited jobs plus a share of the unit), the ten checks
written in BRIEF.md before this ran, and ideas I792 (VOE as the plus-minus's prior), I793 (the
absence-calibrated scale) and I794 (three seasons pooled). H232's net runs in net_look.py.
Run from pcf/:  python projects/war/explore/second_look.py > projects/war/explore/second_look.txt
"""

from pcf.core.seal import seal

seal()

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl

from common import GROUPS, LAM, PPW, RAW, FR, c, ci, fit, load, out, team_seasons, war_v0

rng = np.random.default_rng(20261215)
pbp, plays, on = load()
ts, tg = team_seasons(plays)
W, resid = war_v0(plays, on)
names = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024)).select("gsis_id", "full_name").collect().unique("gsis_id")
out(f"plays {plays.height:,}; player-seasons in WAR v0 {W.height:,}")

# ---------------------------------------------------------------- WAR v0, the headline
out("\n== WAR v0, 2023 (credited jobs + a share of the unit, over replacement; wins at 35.5 points) ==")
for g in GROUPS:
    top = W.filter((c("season") == 2023) & (c("grp") == g) & (c("plays") >= 200)).join(names, left_on="pid", right_on="gsis_id", how="left").sort("pts", descending=True).head(4)
    out(f"  {g}: " + "; ".join(f"{r['full_name']} ({r['team']}) {r['pts']:+.0f} pts, {r['wins']:+.1f} wins" for r in top.iter_rows(named=True)))
sp_ = W.filter(c("plays") >= 200).group_by("grp").agg(sd=c("pts").std(), p90=c("pts").quantile(0.9), unit=(c("ushare") / c("plays")).std(), own=(c("own") / c("plays")).std())
out("  spread of points over replacement (200+ plays): " + "; ".join(f"{r['grp']} sd {r['sd']:.0f}, top tenth {r['p90']:+.0f}" for r in sp_.sort("grp").iter_rows(named=True)))
out("  per play, the credited part's spread against the unit share's: " + "; ".join(f"{r['grp']} {r['own']:.3f} / {r['unit']:.3f}" for r in sp_.sort("grp").iter_rows(named=True)))

# ---------------------------------------------------------------- the value families
out("\n== The value families (each season; values in EPA a play) ==")
RAPM = pl.concat([fit(plays, on, [s]).with_columns(season=pl.lit(s, pl.Int32)) for s in range(2016, 2025)])
prior = W.select("pid", "side", "season", prior=c("rate_own"))
PRI = pl.concat([fit(plays, on, [s], prior=prior.filter(c("season") == s).drop("season")).with_columns(season=pl.lit(s, pl.Int32)) for s in range(2016, 2025)])
POOL = pl.concat([fit(plays, on, [s - 2, s - 1, s] if s >= 2018 else list(range(2016, s + 1))).with_columns(season=pl.lit(s, pl.Int32)) for s in range(2016, 2025)])
meta = W.select("pid", "side", "season", "team", "grp", n=c("plays"))
FAM = {"plus-minus (first look)": RAPM, "I792 VOE prior": PRI, "I794 three seasons": POOL,
       "WAR v0": W.select("pid", "side", "season", value="rate", plays="plays"), "VOE credited only": W.select("pid", "side", "season", value="rate_own", plays="plays")}
FAM = {k: v.select("pid", "side", "season", "value").join(meta, on=["pid", "side", "season"]).with_columns(vc=c("value") - c("value").mean().over("season", "grp")) for k, v in FAM.items()}


# ---------------------------------------------------------------- check 1: the fake league
out("\n== Check 1: a fake league (2019's lineups, known values, 2019's real EPA shuffled as noise) ==")
SD = {"QB": 0.04, "RB": 0.01, "WR": 0.012, "TE": 0.01, "OL": 0.008, "DL": 0.01, "LB": 0.008, "DB": 0.008}
seas = [2018, 2019, 2020]
o3 = on.filter(c("season").is_in(seas))
ids = o3.select("pid", "side", "grp").unique(["pid", "side"])
truth = ids.with_columns(true=pl.Series(rng.normal(0, 1, ids.height)) * c("grp").replace_strict(SD, default=0.008))
noise = plays.filter(c("season").is_in(seas)).select("row", "epa")
noise = noise.with_columns(nz=pl.Series(rng.permutation(noise["epa"].to_numpy())))


def fake_y(p, o, pos_of):
    t = o.join(truth, on=["pid", "side"], how="left").with_columns(c("true").fill_null(0))
    s = t.group_by("row").agg(eff=pl.when(c("side") == "o").then(c("true")).otherwise(-c("true")).sum())
    q = p.select("row").join(s, on="row", how="left").join(noise, on="row", how="left").with_columns(c("eff").fill_null(0))
    return (q["eff"] + q["nz"]).to_numpy() - p["epa"].to_numpy()


noisy_prior = truth.with_columns(prior=c("true") + pl.Series(rng.normal(0, 1, truth.height)) * c("grp").replace_strict(SD, default=0.008)).select("pid", "side", "prior")


def recovery(est, lab):
    j = est.join(truth, on=["pid", "side"]).filter(c("plays") >= 200)
    rows = []
    for g in GROUPS:
        q = j.filter(c("grp") == g)
        sl = np.polyfit(q["true"], q["value"], 1)[0]; r = np.corrcoef(q["true"], q["value"])[0, 1]
        rows.append(f"{g} {sl:.0%}/{r:+.2f}")
    out(f"  {lab}: size recovered / rank r by group: " + "; ".join(rows))


recovery(fit(plays, on, [2019], y_add=fake_y), "plain plus-minus, lambda 10000, one season")
recovery(fit(plays, on, [2019], y_add=fake_y, lam=300), "plain plus-minus, lambda 300, one season")
recovery(fit(plays, on, seas, y_add=fake_y), "three seasons pooled (I794), lambda 10000")
recovery(fit(plays, on, [2019], y_add=fake_y, prior=noisy_prior), "with a prior as noisy as the truth's spread (I792's idea)")

# ---------------------------------------------------------------- W37 on the families; check 3
out("\n== W37 on the plus-minus family (40 offensive players with 300+ plays, +0.05 EPA a play, 2019) ==")
base = {"plain": fit(plays, on, [2019]), "I792 VOE prior": fit(plays, on, [2019], prior=prior.filter(c("season") == 2019).drop("season")),
        "I794 three seasons": fit(plays, on, [2017, 2018, 2019])}
cand = base["plain"].filter((c("side") == "o") & (c("plays") >= 300))["pid"].to_numpy()
pick = list(rng.choice(cand, 40, replace=False))


def plant(p, o, pos_of, pick=pick):
    hit = o.filter((c("side") == "o") & c("pid").is_in(pick) & (c("season") == 2019))["row"].unique().to_numpy()
    a = np.zeros(p.height); a[pos_of[hit]] = 0.05
    return a


REC = {}
for k, b in base.items():
    kw = {"prior": prior.filter(c("season") == 2019).drop("season")} if k == "I792 VOE prior" else {}
    seas_ = [2017, 2018, 2019] if k == "I794 three seasons" else [2019]
    f = fit(plays, on, seas_, y_add=plant, **kw).join(b.select("pid", "side", v0="value"), on=["pid", "side"])
    d = f.filter((c("side") == "o") & c("pid").is_in(pick)).with_columns(dv=c("value") - c("v0"))["dv"].to_numpy()
    REC[k] = d.mean() / 0.05
    out(f"  {k}: comes back at {d.mean() / 0.05:.0%} (90% of players {np.percentile(d, 5) / 0.05:.0%} to {np.percentile(d, 95) / 0.05:.0%})")

out("\n== Check 3: a planted team effect (+0.05 EPA a play on every offensive play of SF, BAL and KC, 2019) ==")
TEAMS = ["SF", "BAL", "KC"]


def team_plant(p, o, pos_of):
    return np.where(p["posteam"].is_in(TEAMS).to_numpy(), 0.05, 0.0)


tpl = plays.filter((c("season") == 2019) & c("posteam").is_in(TEAMS)).height
for k in ("plain", "I792 VOE prior"):
    kw = {"prior": prior.filter(c("season") == 2019).drop("season")} if k == "I792 VOE prior" else {}
    f = fit(plays, on, [2019], y_add=team_plant, **kw).join(base[k].select("pid", "side", v0="value"), on=["pid", "side"])
    d = f.filter(c("side") == "o").join(on.filter((c("season") == 2019) & (c("side") == "o") & c("team").is_in(TEAMS)).group_by("pid").agg(n=pl.len()), on="pid")
    absorbed = ((d["value"] - d["v0"]) * d["n"]).sum() / (0.05 * tpl)
    out(f"  {k}: the three teams' players absorb {absorbed:.0%} of the planted team effect (the rest stays in the league intercept)")
out("  WAR v0: by construction the unit share hands a team effect to its players by plays (the unit is where it lives)")

# ---------------------------------------------------------------- carry, every family
out("\n== Carry by group (season s to s+1, 200+ plays both; carries = repeat interval above zero, above 19 copies, movers keep half) ==")
CARRY = {}
for k, F in FAM.items():
    nx = F.select("pid", "side", season=c("season") - 1, v2="vc", team2="team", n2="n")
    P = F.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).with_columns(mover=c("team") != c("team2"))
    res = []
    for g in GROUPS:
        q = P.filter(c("grp") == g)
        a, b, m = q["vc"].to_numpy(), q["v2"].to_numpy(), q["mover"].to_numpy()
        r = np.corrcoef(a, b)[0, 1]
        bs = [np.corrcoef(a[kk], b[kk])[0, 1] for kk in rng.integers(0, len(a), (500, len(a)))]
        cop = [np.corrcoef(a, q.with_columns(sh=c("v2").shuffle(seed=int(rng.integers(1e9))).over("season"))["sh"].to_numpy())[0, 1] for _ in range(19)]
        rs, rm = np.corrcoef(a[~m], b[~m])[0, 1], np.corrcoef(a[m], b[m])[0, 1]
        kept = rm / rs if rs > 0 else np.nan
        ok = ci(bs)[0] > 0 and r > max(cop) and kept >= 0.5
        res.append((g, r, kept, ok))
    CARRY[k] = res
    out(f"  {k}: {sum(x[3] for x in res)} of 8 | " + "; ".join(f"{g} r {r:+.2f} kept {kept:.0%}{'*' if ok else ''}" for g, r, kept, ok in res))

out("  (pooled values share two of their three seasons with the next season's: their consecutive repeat is inflated by the overlap; VOE's offensive values are pooled too)")
out("\n== Carry with no shared seasons: value at s against value at s+3 (200+ plays both; mover = a different team at s+3) ==")
for k, F in FAM.items():
    nx = F.select("pid", "side", season=c("season") - 3, v2="vc", team2="team", n2="n")
    P = F.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).with_columns(mover=c("team") != c("team2"))
    res = []
    for g in GROUPS:
        q = P.filter(c("grp") == g)
        a, b, m = q["vc"].to_numpy(), q["v2"].to_numpy(), q["mover"].to_numpy()
        r = np.corrcoef(a, b)[0, 1]
        bs = [np.corrcoef(a[kk], b[kk])[0, 1] for kk in rng.integers(0, len(a), (500, len(a)))]
        cop = [np.corrcoef(a, q.with_columns(sh=c("v2").shuffle(seed=int(rng.integers(1e9))).over("season"))["sh"].to_numpy())[0, 1] for _ in range(19)]
        rs, rm = np.corrcoef(a[~m], b[~m])[0, 1], np.corrcoef(a[m], b[m])[0, 1]
        kept = rm / rs if rs > 0 else np.nan
        ok = ci(bs)[0] > 0 and r > max(cop) and kept >= 0.5
        res.append((g, r, kept, ok, len(a), int(m.sum())))
    out(f"  {k}: {sum(x[3] for x in res)} of 8 | " + "; ".join(f"{g} r {r:+.2f} kept {kept:.0%} (n {n}, {mv} movers){'*' if ok else ''}" for g, r, kept, ok, n, mv in res))

# ---------------------------------------------------------------- the roster sums: H228's design for every family
out("\n== The coming roster's sum against last season's team rate (walk-forward 2019-2024; F440's design) ==")
ros = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024) & (c("week") == 1) & (c("game_type") == "REG")).select("season", "team", "gsis_id").collect()
ros = ros.with_columns(c("team").replace(FR), c("season").cast(pl.Int32)).unique()
tplays = plays.group_by("posteam", "season").agg(tp=pl.len(), tgm=c("game_id").n_unique()).rename({"posteam": "team"})


def roster_sum(F):
    x = F.join(tplays, on=["team", "season"], how="left").with_columns(share=(c("n") / (c("tp") / c("tgm") * 17)).clip(0, 1), season=c("season") + 1)
    r = ros.join(x, left_on=["gsis_id", "season"], right_on=["pid", "season"], suffix="_old").with_columns(ct=c("vc") * c("share"))
    return r.group_by("season", "team").agg(o_sum=c("ct").filter(c("side") == "o").sum(), d_sum=c("ct").filter(c("side") == "d").sum())


T0 = ts.join(ts.select("team", season=c("season") + 1, m0="margin", o0="off", d0="dfn"), on=["team", "season"])
SUMS = {k: roster_sum(F) for k, F in FAM.items()}


def walk_err(t, y, base_, extra, years=range(2019, 2025)):
    e0, e1 = [], []
    for yr in years:
        tr, te = t["season"].to_numpy() < yr, t["season"].to_numpy() == yr
        X0 = np.column_stack([np.ones(t.height)] + [t[b].to_numpy() for b in base_]); X1 = np.column_stack([X0] + [t[x].to_numpy() for x in extra])
        yy = t[y].to_numpy()
        e0 += list((yy[te] - X0[te] @ np.linalg.lstsq(X0[tr], yy[tr], rcond=None)[0]) ** 2); e1 += list((yy[te] - X1[te] @ np.linalg.lstsq(X1[tr], yy[tr], rcond=None)[0]) ** 2)
    return np.array(e0), np.array(e1)


ERR = {}
for k, S in SUMS.items():
    t = T0.join(S, on=["team", "season"]).sort("season")
    line = []
    for y, b_, ex, lab in (("margin", ["m0"], ["o_sum", "d_sum"], "margin"), ("off", ["o0"], ["o_sum"], "offense"), ("dfn", ["d0"], ["d_sum"], "defense")):
        e0, e1 = walk_err(t, y, b_, ex)
        ERR[(k, lab)] = (e0, e1)
        g = 1 - e1.sum() / e0.sum(); bs = [1 - e1[kk].sum() / e0[kk].sum() for kk in rng.integers(0, len(e0), (2000, len(e0)))]
        line.append(f"{lab} {g:+.1%} ({ci(bs)[0]:+.1%} to {ci(bs)[1]:+.1%})")
    out(f"  {k}: " + "; ".join(line))
out("  I792's rule, the prior-informed sum against VOE's own (paired, same team-seasons):")
for lab in ("margin", "offense", "defense"):
    a, b = ERR[("I792 VOE prior", lab)][1], ERR[("VOE credited only", lab)][1]
    d = [1 - a[kk].sum() / b[kk].sum() for kk in rng.integers(0, len(a), (2000, len(a)))]
    out(f"    {lab}: {1 - a.sum() / b.sum():+.1%} ({ci(d)[0]:+.1%} to {ci(d)[1]:+.1%})")
out("  does the unit share add to the credited jobs? WAR v0 against VOE credited only:")
for lab in ("margin", "offense", "defense"):
    a, b = ERR[("WAR v0", lab)][1], ERR[("VOE credited only", lab)][1]
    d = [1 - a[kk].sum() / b[kk].sum() for kk in rng.integers(0, len(a), (2000, len(a)))]
    out(f"    {lab}: {1 - a.sum() / b.sum():+.1%} ({ci(d)[0]:+.1%} to {ci(d)[1]:+.1%})")

# ---------------------------------------------------------------- check 4: the wrong side
out("\n== Check 4: the wrong side (a team's defense sum forecasting its own offense, and the reverse) ==")
for k in ("WAR v0", "VOE credited only", "plus-minus (first look)"):
    t = T0.join(SUMS[k], on=["team", "season"])
    for y, b_, wrong, lab in (("off", "o0", "d_sum", "defense sum -> offense"), ("dfn", "d0", "o_sum", "offense sum -> defense")):
        X = np.column_stack([np.ones(t.height), t[b_], t[wrong]]); yy = t[y].to_numpy()
        bb = [np.linalg.lstsq(X[kk], yy[kk], rcond=None)[0][2] for kk in rng.integers(0, t.height, (2000, t.height))]
        sdx = t[wrong].std(); sdy = np.std(yy)
        out(f"  {k}, {lab}: {np.linalg.lstsq(X, yy, rcond=None)[0][2] * sdx / sdy:+.2f} sd per sd (90% {ci(bb)[0] * sdx / sdy:+.2f} to {ci(bb)[1] * sdx / sdy:+.2f})")

# ---------------------------------------------------------------- absences: H229's design, checks 5, 8, 9; I793
out("\n== Absences (a starter with 60%+ of the 3 games before, out this game; same team-season compared) ==")
gp = on.group_by("pid", "side", "season", "team", "game_id", "week").agg(n=pl.len())
tgp = pl.concat([plays.group_by("posteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"posteam": "team"}).with_columns(side=pl.lit("o")),
                 plays.group_by("defteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))])
gp = gp.join(tgp, on=["team", "season", "game_id", "week", "side"]).with_columns(sh=c("n") / c("tp"))
reg = gp.select("pid", "side", "season", "team").unique()
grid = tgp.join(reg, on=["season", "team", "side"]).join(gp.select("pid", "side", "season", "team", "week", "sh"), on=["pid", "side", "season", "team", "week"], how="left").with_columns(c("sh").fill_null(0)).sort("pid", "side", "season", "team", "week")
grid = grid.with_columns(prior=c("sh").shift(1).rolling_mean(3).over("pid", "side", "season", "team"), ng=c("sh").shift(1).cum_count().over("pid", "side", "season", "team"),
                         nxt_game=c("game_id").shift(-1).over("pid", "side", "season", "team"), prev_game=c("game_id").shift(1).over("pid", "side", "season", "team"), prev_sh=c("sh").shift(1).over("pid", "side", "season", "team"))
ab = grid.filter((c("ng") >= 3) & (c("prior") >= 0.6) & (c("sh") == 0) & (c("week") > 3))
inj = pl.concat([pl.scan_parquet(f).select(c("season").cast(pl.Int32), c("week").cast(pl.Int32), "gsis_id", "report_status", "game_type").collect() for s in range(2017, 2025) for f in __import__("glob").glob(RAW + f"injuries/season={s}/*.parquet")])
inj = inj.filter(c("game_type") == "REG").with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32), announced=c("report_status").is_in(["Out", "Doubtful"])).group_by("gsis_id", "season", "week").agg(c("announced").any())
ab = ab.join(inj, left_on=["pid", "season", "week"], right_on=["gsis_id", "season", "week"], how="left").with_columns(c("announced").fill_null(False))
gE = pl.concat([plays.group_by("posteam", "season", "game_id").agg(e=c("epa").mean()).rename({"posteam": "team"}).with_columns(side=pl.lit("o")),
                plays.group_by("defteam", "season", "game_id").agg(e=-c("epa").mean()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))]).filter(c("season") >= 2017)


def absence_slope(vals, lab, sel=None, fake=False, years=None, scale=None, quiet=False):
    """vals: (pid, side, season, v) per play over replacement, from the season before."""
    a = ab if sel is None else ab.filter(sel)
    if fake:  # the placebo: the absence moved to the game before, which he played
        a = a.filter(c("prev_sh") > 0).with_columns(game_id=c("prev_game"))
    a = a.join(vals.with_columns(season=c("season") + 1), on=["pid", "side", "season"])
    if scale is not None:
        a = a.with_columns(v=c("v") * c("grp").replace_strict(scale, default=1.0))
    m = a.with_columns(cost=c("v") * c("prior")).group_by("season", "team", "game_id", "side").agg(c("cost").sum())
    g = gE.join(m, on=["season", "team", "game_id", "side"], how="left").with_columns(c("cost").fill_null(0))
    if years is not None:
        g = g.filter(c("season").is_in(years))
    g = g.with_columns(ed=c("e") - c("e").mean().over("season", "team", "side"), cd=c("cost") - c("cost").mean().over("season", "team", "side"))
    x, y = -g["cd"].to_numpy(), g["ed"].to_numpy(); gid = g["game_id"].to_numpy()
    s = np.polyfit(x, y, 1)[0]
    ug, inv = np.unique(gid, return_inverse=True)
    order = np.argsort(inv); bounds = np.searchsorted(inv[order], np.arange(len(ug) + 1))
    bs = []
    for _ in range(500):
        pk = rng.integers(0, len(ug), len(ug))
        kk = np.concatenate([order[bounds[p]:bounds[p + 1]] for p in pk])
        bs.append(np.polyfit(x[kk], y[kk], 1)[0])
    lo, hi = ci(bs)
    if not quiet:
        out(f"  {lab}: slope {s:+.2f} (90% {lo:+.2f} to {hi:+.2f}); {a.height:,} absences")
    return s, lo, hi


v0v = W.select("pid", "side", "season", "grp", v=c("rate") - c("repl"))
vown = W.select("pid", "side", "season", "grp", v=c("rate_own") - c("rate_own").quantile(0.25).over("season", "grp"))
absence_slope(v0v, "WAR v0, all")
absence_slope(vown, "VOE credited only, all")
out("  check 5, fake dates (each absence moved to the game before, which he played):")
absence_slope(v0v, "  WAR v0, placebo", fake=True)
out("  check 9, announced (Out or Doubtful on the report) against unannounced:")
absence_slope(v0v, "  announced", sel=c("announced"))
absence_slope(v0v, "  unannounced", sel=~c("announced"))
out("  check 8's first design, QBs only:")
qa = absence_slope(vown, "  a QB's credited value, QB absences", sel=c("pid").is_in(W.filter(c("grp") == "QB")["pid"].unique().to_list()))

rv = RAPM.join(meta, on=["pid", "side", "season"]).with_columns(vc=c("value") - c("value").mean().over("season", "grp"))
rrep = rv.filter(c("n").is_between(100, 400)).group_by("season", "grp").agg(rp=c("vc").quantile(0.25))
rvv = rv.join(rrep, on=["season", "grp"]).select("pid", "side", "season", "grp", v=c("vc") - c("rp"))
out("\n== I793: the plus-minus's scale set by absences (fit 2017-2020, checked 2021-2024) ==")
absence_slope(rvv, "the plain plus-minus, 2021-2024, unscaled", years=list(range(2021, 2025)))
scale = {}
for g in GROUPS:
    s, lo, hi = absence_slope(rvv, f"  {g} slope, 2017-2020", sel=c("pid").is_in(meta.filter(c("grp") == g)["pid"].unique().to_list()), years=list(range(2017, 2021)), quiet=True)
    scale[g] = float(np.clip(s, 1.0, 10.0))
out("  each group's scale (clipped to 1-10): " + "; ".join(f"{g} {v:.1f}" for g, v in scale.items()))
s93, lo93, hi93 = absence_slope(rvv, "rescaled, 2021-2024", years=list(range(2021, 2025)), scale=scale)
wscale = float(np.mean([scale[g] for g in ("QB", "RB", "WR", "TE", "OL")]))
out(f"  the planted check after rescaling (offense's average scale {wscale:.1f}): {REC['plain'] * wscale:.0%} of the planted 0.05")
out(f"  I793 by its rule (slope 0.5-2.0 with its interval above zero, and planted 50%+): {'holds' if (0.5 <= s93 <= 2.0 and lo93 > 0 and REC['plain'] * wscale >= 0.5) else 'fails'}")

# ---------------------------------------------------------------- check 6: known truths; check 8's second design
out("\n== Check 6: known truths ==")
top = W.filter(c("plays") >= 200).with_columns(rk=c("pts").rank("ordinal", descending=True).over("season")).filter(c("rk") <= 20)
out(f"  QBs in each season's top 20 of WAR v0: {top.filter(c('grp') == 'QB').height / 9:.1f} of 20 on average; groups in the top 20: " + ", ".join(f"{r['grp']} {r['len']}" for r in top.group_by("grp").len().sort("len", descending=True).iter_rows(named=True)))
qbs = on.filter((c("side") == "o") & (c("grp") == "QB")).group_by("team", "season", "pid").agg(n=pl.len()).sort("n", descending=True).unique(["team", "season"], keep="first").select("team", "season", qb="pid")
ch = qbs.join(qbs.select("team", season=c("season") + 1, qb_old="qb"), on=["team", "season"]).filter(c("qb") != c("qb_old"))
qv = W.filter(c("grp") == "QB").select("pid", season=c("season") + 1, qv="rate_own")
ch = ch.join(qv.rename({"pid": "qb"}), on=["qb", "season"]).join(qv.rename({"pid": "qb_old", "qv": "qv_old"}), on=["qb_old", "season"])
ch = ch.join(ts.select("team", "season", "off"), on=["team", "season"]).join(ts.select("team", season=c("season") + 1, off0="off"), on=["team", "season"])
x, y = (ch["qv"] - ch["qv_old"]).to_numpy(), (ch["off"] - ch["off0"]).to_numpy()
s = np.polyfit(x, y, 1)[0]; bs = [np.polyfit(x[kk], y[kk], 1)[0] for kk in rng.integers(0, len(x), (2000, len(x)))]
out(f"  a QB change ({len(x)} team-seasons, both QBs valued the season before): offense EPA a play moves {s:+.2f} per EPA a play of QB difference (90% {ci(bs)[0]:+.2f} to {ci(bs)[1]:+.2f})")
out(f"\n== Check 8: two designs agree on a QB's size? absences {qa[0]:+.2f} ({qa[1]:+.2f} to {qa[2]:+.2f}) against QB changes {s:+.2f} ({ci(bs)[0]:+.2f} to {ci(bs)[1]:+.2f}) -> {'overlap' if max(qa[1], ci(bs)[0]) <= min(qa[2], ci(bs)[1]) else 'apart'}")

# ---------------------------------------------------------------- check 7: the books
out("\n== Check 7: the books (how much of a team-season's EPA beyond the league its credited jobs account for) ==")
for sd_ in ("o", "d"):
    r = resid.filter(c("side") == sd_)
    sl = np.polyfit(r["credited"], r["teamtot"], 1)[0]; rr = np.corrcoef(r["credited"], r["teamtot"])[0, 1]
    out(f"  {'offense' if sd_ == 'o' else 'defense'}: credited jobs explain {rr ** 2:.0%} of the team-season total (slope {sl:.2f}); the unit share carries the rest by construction")
rs = RAPM.join(on.group_by("pid", "side", "season", "team").agg(n=pl.len()), on=["pid", "side", "season"]).with_columns(t=c("value") * c("n"))
rs = rs.group_by("team", "season", "side").agg(c("t").sum()).join(resid.select("team", "season", "side", "teamtot"), on=["team", "season", "side"])
out(f"  the plain plus-minus's players add up to {np.polyfit(rs['teamtot'], rs['t'], 1)[0]:.0%} of their team's total (r {np.corrcoef(rs['teamtot'], rs['t'])[0, 1]:+.2f})")

# ---------------------------------------------------------------- check 10: specialists
out("\n== Check 10: specialists through the same shrinkage ==")
kk_ = pbp.filter(((c("field_goal_attempt") == 1) | (c("extra_point_attempt") == 1)) & c("epa").is_not_null()).select("kicker_player_id", "season", "week", "epa", "posteam").rename({"kicker_player_id": "pid"})
pu_ = pbp.filter((c("punt_attempt") == 1) & c("epa").is_not_null()).select("punter_player_id", "season", "week", "epa", "posteam").rename({"punter_player_id": "pid"})
qbmax = W.filter((c("grp") == "QB") & (c("plays") >= 200)).group_by("season").agg(c("pts").max())["pts"].mean()
for d_, lab in ((kk_, "kickers"), (pu_, "punters")):
    h = d_.with_columns(half=c("week") % 2).group_by("pid", "season", "half").agg(t=c("epa").sum(), n=pl.len())
    hh = h.filter(c("half") == 0).join(h.filter(c("half") == 1), on=["pid", "season"]).filter((c("n") >= 12) & (c("n_right") >= 12))
    rh = np.corrcoef(hh["t"] / hh["n"], hh["t_right"] / hh["n_right"])[0, 1]; rf = 2 * rh / (1 + rh) if rh > 0 else max(rh, 0.01)
    nf = (hh["n"] + hh["n_right"]).mean(); K = nf * (1 - rf) / rf
    s_ = d_.group_by("pid", "season").agg(t=c("epa").sum(), n=pl.len()).filter(c("n") >= 20).with_columns(shr=c("t") * c("n") / (c("n") + K))
    out(f"  {lab}: halves r {rh:+.2f}, K = {K:,.0f} kicks; shrunk points a season: top {s_['shr'].max():+.1f}, sd {s_['shr'].std():.1f}; the average season's top QB {qbmax:+.0f}; a {lab[:-1]} above the top QB: {(s_['shr'] > qbmax).sum()}")

# ---------------------------------------------------------------- check 2: a planted interaction
out("\n== Check 2: a planted QB x receivers interaction, found by H230's test? (VOE's per-play values from the season before, fit 2017-2020, test 2021-2024; 9 copies) ==")
pv = W.select("pid", "side", season=c("season") + 1, pv="rate_own")
z = on.filter(c("season") >= 2017).join(pv, on=["pid", "side", "season"], how="left").with_columns(c("pv").fill_null(0))
agg = z.group_by("row").agg(**{g: c("pv").filter(c("grp") == g).sum() for g in GROUPS})
A = plays.filter(c("season") >= 2017).select("row", "season", "game_id", "posteam", "epa").join(agg, on="row").with_columns(REC=c("WR") + c("TE")).sort("row")
zq = ((A["QB"] - A["QB"].mean()) / A["QB"].std()).to_numpy(); zr = ((A["REC"] - A["REC"].mean()) / A["REC"].std()).to_numpy()
tr, te = A["season"].to_numpy() <= 2020, A["season"].to_numpy() >= 2021
Xb = np.column_stack([np.ones(A.height)] + [A[g].to_numpy() for g in GROUPS + ["REC"]])
gid = A["game_id"].to_numpy(); ug, inv = np.unique(gid[te], return_inverse=True); tidx = np.where(te)[0]
order = np.argsort(inv); bnd = np.searchsorted(inv[order], np.arange(len(ug) + 1))
for gam in (0.0, 0.005, 0.01, 0.02, 0.05):
    y = A["epa"].to_numpy() + gam * zq * zr
    b0 = np.linalg.lstsq(Xb[tr], y[tr], rcond=None)[0]; e0 = (y - Xb @ b0) ** 2
    Xp = np.column_stack([Xb, zq * zr]); b1 = np.linalg.lstsq(Xp[tr], y[tr], rcond=None)[0]; e1 = (y - Xp @ b1) ** 2
    g = 1 - e1[te].sum() / e0[te].sum()
    bs = []
    for _ in range(300):
        pk = rng.integers(0, len(ug), len(ug)); kk = tidx[np.concatenate([order[bnd[p]:bnd[p + 1]] for p in pk])]
        bs.append(1 - e1[kk].sum() / e0[kk].sum())
    cop = []
    for _ in range(9):
        sh = A.with_columns(s=pl.Series(zr)).with_columns(c("s").shuffle(seed=int(rng.integers(1e9))).over("season", "posteam"))["s"].to_numpy()
        Xs = np.column_stack([Xb, zq * sh]); bc = np.linalg.lstsq(Xs[tr], y[tr], rcond=None)[0]
        cop.append(1 - ((y - Xs @ bc) ** 2)[te].sum() / e0[te].sum())
    out(f"  planted {gam:.3f} EPA per sd squared: gain {g:+.4%} ({ci(bs)[0]:+.4%} to {ci(bs)[1]:+.4%}), copies' best {max(cop):+.4%} -> {'found' if ci(bs)[0] > 0 and g > max(cop) else 'missed'}")
out("\nDone.")
