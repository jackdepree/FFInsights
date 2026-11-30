# ruff: noqa: E501
"""dline-play, the second look (2026-11-30): H149 (the top two rushers), H150 (run defense's weakest link), the power
mean (exploratory), gravity (H149's side bet) and H152 (blitz interactions). Discovery only, 2019-2024 (player rates
from PFR start in 2018, and each season reads the season before). The 2025 vault untouched.

Players:
  - a player-game = a defensive snap count above 0 (snap counts), his team from the roster, his group (DL, OLB, ILB,
    S, CB) from roles-archetypes in that season (most snaps), else the roster position (DL -> DL, LB -> ILB).
  - pass snaps = his defensive snaps x his team's dropback share that game; run snaps the rest.
  - pass rush: PFR's pressures per pass snap. Run defense: stops (a tackle, alone or shared, on a designed run that
    failed, pbp's success = 0) per run snap, and PFR's missed tackles per defensive snap.
  - each player's rate for season S is his S-1 rate pulled to his group's mean by k snaps (k picked on the pairs, below);
    a player with no S-1 rate gets his group's mean. Run rates are divided by the group's mean (1 = average for his
    group), so linemen and linebackers sit on one scale.
  - the pass front = DL and OLB; the run front = DL, OLB and ILB. Regulars = 40%+ of the team's defensive snaps
    (season or game). Top one, top two and weakest are over the regulars; the average is snap-weighted over the front.
Intervals are 90%, from 2000 resamples of team-seasons. Gains: percent of the base forecast's squared error,
leave-one-season-out, weighted by dropbacks or carries at game level.

Run from pcf/:  python projects/dline-play/explore/second_look.py > projects/dline-play/explore/second_look.txt
"""

from __future__ import annotations

import warnings

import numpy as np
import polars as pl
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Lasso

warnings.filterwarnings("ignore", category=ConvergenceWarning)  # the lasso at the smallest penalties; the output is the same

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
B = 2000
SEED = get_config().seed
OUT = get_config().zone("interim") / "dline-play"
g_ = Gateway()
src = g_.source
PASS_FRONT, RUN_FRONT = ["DL", "OLB"], ["DL", "OLB", "ILB"]
REG = 0.40


def rng():
    return np.random.default_rng(SEED)


def r(x, y):
    return float(np.corrcoef(np.asarray(x, float), np.asarray(y, float))[0, 1])


def iv(v):
    return float(np.percentile(v, 5)), float(np.percentile(v, 95))


def pctiv(m, v):
    lo, hi = iv(v)
    return f"{100 * m:+.2f}% (90% {100 * lo:+.2f}% to {100 * hi:+.2f}%)"


def loso(df, y, feats, w=None):
    s = df["season"].to_numpy()
    X = np.column_stack([np.ones(df.height)] + [df[f].to_numpy().astype(float) for f in feats])
    Y = df[y].to_numpy().astype(float)
    W = np.ones(df.height) if w is None else df[w].to_numpy().astype(float)
    pred = np.full(df.height, np.nan)
    for t in np.unique(s):
        tr, te = s != t, s == t
        sw = np.sqrt(W[tr])
        b, *_ = np.linalg.lstsq(X[tr] * sw[:, None], Y[tr] * sw, rcond=None)
        pred[te] = X[te] @ b
    return Y, pred, W


def gain(df, y, new, base, w=None, cl=("defteam", "season")):
    Y, pn, W = loso(df, y, new, w)
    _, pb, _ = loso(df, y, base, w)
    en, eb = W * (Y - pn) ** 2, W * (Y - pb) ** 2
    k = df.select(*cl).with_columns(i=pl.int_range(pl.len())).group_by(*cl, maintain_order=True).agg("i")
    idx = k["i"].to_list()
    sn = np.array([en[i].sum() for i in idx])
    sb = np.array([eb[i].sum() for i in idx])
    gg, n = rng(), len(idx)
    bs = [1 - sn[j].sum() / sb[j].sum() for j in (gg.integers(0, n, n) for _ in range(B))]
    return pctiv(1 - en.sum() / eb.sum(), bs), 1 - en.sum() / eb.sum(), bs


# ---------------------------------------------------------------- team games (from the first look)
tg = pl.read_parquet(OUT / "team_games.parquet").rename({"defteam": "team"}).with_columns(
    pass_share=c("n") / (c("n") + c("n_run").fill_null(0))
).sort("team", "season", "week")
for s, n, K, nm in (("pres_s", "n", 400, "l8_pres"), ("sack_s", "n", 400, "l8_sack"), ("stuff_s", "n_run", 200, "l8_stuff")):
    if s == "stuff_s":
        tg = tg.with_columns(stuff_s=c("stuff") * c("n_run"))
    tg = tg.with_columns(lg=c(s).sum().over("season") / c(n).sum().over("season"),
                         s8=c(s).shift(1).rolling_sum(8, min_samples=1).over("team"),
                         n8=c(n).shift(1).rolling_sum(8, min_samples=1).over("team"))
    tg = tg.with_columns(((c("s8").fill_null(0) + K * c("lg")) / (c("n8").fill_null(0) + K)).alias(nm)).drop("lg", "s8", "n8")
tg = tg.with_columns(ybc_s=c("ybc") * c("car"))

# ---------------------------------------------------------------- player-games
ro = src.part("player_game", "roster").select("gsis_id", "game_id", "team", "position")
sn = src.part("player_game", "snaps").filter(c("defense_snaps") > 0).select("gsis_id", "game_id", "defense_snaps")
pf = src.part("player_game", "pfr").select("gsis_id", "game_id", pr=c("pfr_def_def_pressures"), sk=c("pfr_def_def_sacks"), mt=c("pfr_def_def_missed_tackles"))
runs = src.part("play", "pbp").filter((c("season_type") == "REG") & (c("rush_attempt") == 1) & (c("qb_scramble").fill_null(0) == 0)
                                      & (c("qb_kneel").fill_null(0) == 0) & (c("success") == 0))
tk_cols = [k for k in runs.columns if k.endswith("_player_id") and ("tackle" in k) and not k.startswith("tackle_for_loss")]
stops = (runs.select("game_id", "play_id", *tk_cols).unpivot(index=["game_id", "play_id"], value_name="gsis_id").drop_nulls("gsis_id")
         .unique(["game_id", "play_id", "gsis_id"]).group_by("gsis_id", "game_id").agg(stops=pl.len()))
roles = g_.output("roles-archetypes", 1).filter(c("side") == "defense").sort("gsis_id", "season", "snaps", descending=[False, False, True])
grp = roles.group_by("gsis_id", "season", maintain_order=True).agg(c("group").first(), rpp=c("t1_rush_per_pass").first())

pg = (sn.join(ro, on=["gsis_id", "game_id"]).join(tg.select("team", "game_id", "season", "week", "pass_share"), on=["team", "game_id"])
      .filter(c("season") >= 2018)
      .join(pf, on=["gsis_id", "game_id"], how="left").join(stops, on=["gsis_id", "game_id"], how="left")
      .join(grp.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left"))
pg = pg.with_columns(
    group=pl.coalesce(c("group"), pl.when(c("position") == "DL").then(pl.lit("DL")).when(c("position") == "LB").then(pl.lit("ILB")).otherwise(pl.lit("DB"))),
    pr=c("pr").fill_null(0), sk=c("sk").fill_null(0), mt=c("mt").fill_null(0), stops=c("stops").fill_null(0),
    ps=c("defense_snaps") * c("pass_share"), rs=c("defense_snaps") * (1 - c("pass_share")),
    team_snaps=c("defense_snaps").max().over("team", "game_id"),
)
pg = pg.with_columns(gshare=c("defense_snaps") / c("team_snaps")).sort("gsis_id", "season", "week")
print(f"player-games 2018-2024 with defensive snaps: {pg.height:,}")

# ---------------------------------------------------------------- player-seasons and their pulled rates
pseason = pg.group_by("gsis_id", "season").agg(c("group").mode().first(), c("pr").sum(), c("sk").sum(), c("mt").sum(), c("stops").sum(),
                                               c("ps").sum(), c("rs").sum(), snaps=c("defense_snaps").sum()).sort("gsis_id", "season")


def pulled(ps_, num, den, groups, ks):
    """Pick the pull k (snaps) that best forecasts next season's raw rate on the pairs (pooled; discovery), return rates."""
    ps_ = ps_.with_columns(mu=c(num).sum().over("season", "group") / c(den).sum().over("season", "group"))
    nx = ps_.select("gsis_id", c("season") - 1, raw_n=c(num) / c(den), den_n=c(den))
    best = None
    for k in ks:
        t = ps_.with_columns(rate=(c(num) + k * c("mu")) / (c(den) + k)).join(nx, on=["gsis_id", "season"]).filter(c("group").is_in(groups) & (c("den_n") > 50))
        e = float((t["den_n"] * (t["raw_n"] - t["rate"]) ** 2).sum())
        if best is None or e < best[1]:
            best = (k, e)
    k = best[0]
    return ps_.with_columns(rate=(c(num) + k * c("mu")) / (c(den) + k), rel=((c(num) + k * c("mu")) / (c(den) + k)) / c("mu")), k


pr_rate, k_pr = pulled(pseason, "pr", "ps", PASS_FRONT, [50, 100, 200, 300, 500, 800])
st_rate, k_st = pulled(pseason, "stops", "rs", RUN_FRONT, [50, 100, 200, 300, 500, 800])
mt_rate, k_mt = pulled(pseason, "mt", "snaps", RUN_FRONT, [100, 200, 400, 800, 1600])
print(f"pulls picked: pressures {k_pr} pass snaps, stops {k_st} run snaps, missed tackles {k_mt} snaps")
prior = (pr_rate.select("gsis_id", season=c("season") + 1, p_pr=c("rate"))
         .join(st_rate.select("gsis_id", season=c("season") + 1, p_st=c("rel")), on=["gsis_id", "season"], how="full", coalesce=True)
         .join(mt_rate.select("gsis_id", season=c("season") + 1, p_mt=c("rel")), on=["gsis_id", "season"], how="full", coalesce=True))
gm = pr_rate.group_by("season", "group").agg(g_pr=c("mu").first()).with_columns(season=c("season") + 1)
pg = pg.join(prior, on=["gsis_id", "season"], how="left").join(gm, on=["season", "group"], how="left")
pg = pg.with_columns(new=c("p_pr").is_null(), p_pr=pl.coalesce(c("p_pr"), c("g_pr")), p_st=c("p_st").fill_null(1.0), p_mt=c("p_mt").fill_null(1.0)).filter(c("season") >= 2019)
x = pr_rate.join(pr_rate.select("gsis_id", c("season") - 1, raw_n=c("pr") / c("ps"), ps_n=c("ps")), on=["gsis_id", "season"]).filter(c("group").is_in(PASS_FRONT) & (c("ps") > 150) & (c("ps_n") > 150))
print(f"pressures per pass snap, DL and OLB with 150+ pass snaps both seasons: season-to-season r {r(x['pr'] / x['ps'], x['raw_n']):.2f} raw ({x.height} pairs)")


def power_mean(v, w, p):
    v, w = np.asarray(v, float), np.asarray(w, float)
    w = w / w.sum()
    if p == 0:
        return float(np.exp((w * np.log(v)).sum()))
    if np.isinf(p):
        return float(v.max() if p > 0 else v.min())
    return float((w * v ** p).sum() ** (1 / p))


PS = [-np.inf, -16, -8, -4, -2, -1, 0, 1, 2, 4, 8, 16, np.inf]


def fronts(rows, unit, share):
    """Aggregates per unit from player rows (prior rates and a share)."""
    out = []
    for key, t in rows.group_by(unit, maintain_order=True):
        rec = dict(zip(unit, key, strict=True))
        f = t.filter(c("group").is_in(PASS_FRONT))
        reg = f.filter(c(share) >= REG).sort("p_pr", descending=True)
        if reg.height >= 1 and f[share].sum() > 0:
            v = reg["p_pr"].to_numpy()
            rec.update(top1=v[0], top2=v[:2].mean(), weakest=v.min(), avg=float((f["p_pr"] * f[share]).sum() / f[share].sum()), n_reg=reg.height)
            for p in PS:
                rec[f"pm_{p}"] = power_mean(v, reg[share].to_numpy(), p)
        rf = t.filter(c("group").is_in(RUN_FRONT))
        rreg = rf.filter(c(share) >= REG)
        if rreg.height >= 1 and rf[share].sum() > 0:
            v = rreg["p_st"].to_numpy()
            rec.update(r_weak=v.min(), r_strong=v.max(), r_avg=float((rf["p_st"] * rf[share]).sum() / rf[share].sum()),
                       m_weak=rreg["p_mt"].max(), m_avg=float((rf["p_mt"] * rf[share]).sum() / rf[share].sum()))
            for p in PS:
                rec[f"rpm_{p}"] = power_mean(v, rreg[share].to_numpy(), p)
        out.append(rec)
    return pl.DataFrame(out)


# ---------------------------------------------------------------- team-season level
team_snaps = pg.group_by("team", "season", "game_id").agg(ts=c("team_snaps").first()).group_by("team", "season").agg(c("ts").sum())
psn = (pg.group_by("gsis_id", "team", "season").agg(c("group").mode().first(), c("p_pr").first(), c("p_st").first(), c("p_mt").first(), snaps=c("defense_snaps").sum())
       .join(team_snaps, on=["team", "season"]).with_columns(sshare=c("snaps") / c("ts")).sort("team", "season", "gsis_id"))
fs = fronts(psn, ["team", "season"], "sshare")
tsn = tg.filter(c("season") >= 2019).group_by("team", "season").agg(pres=c("pres_s").sum() / c("n").sum(), sack=c("sack_s").sum() / c("n").sum(),
                                                                       stuff=c("stuff_s").sum() / c("n_run").sum(), ybc=c("ybc_s").sum() / c("car").sum())
ts = tsn.join(fs, on=["team", "season"]).drop_nulls(["top1", "r_weak"]).sort("team", "season").rename({"team": "defteam"})
print(f"\nteam-seasons 2019-2024 with a front: {ts.height}; pass-rush regulars per front {ts['n_reg'].mean():.1f}")

print("\n== H149: the front's pressure rate from its rushers' earlier rates (team-season level, this season's pressure rate) ==")
for k in ("top1", "top2", "avg", "weakest"):
    print(f"   {k:<8} r with the team's pressure rate {r(ts[k], ts['pres']):+.3f}, with its sack rate {r(ts[k], ts['sack']):+.3f}")
s_, m_, b_ = gain(ts, "pres", ["top2"], ["top1"])
print(f"   H149 as worded, the top two against the top one (each alone): {s_}")
print(f"   for reference: the top two against the average {gain(ts, 'pres', ['top2'], ['avg'])[0]}; the top one against the average {gain(ts, 'pres', ['top1'], ['avg'])[0]}")

print("\n== The power mean (exploratory): where between the weakest and the best the front sits ==")
print("   r with the team-season's pressure rate by p (weighted by season snap share, over the regulars):")
print("   " + ", ".join(f"p={p}: {r(ts[f'pm_{p}'], ts['pres']):+.3f}" for p in PS))
print("   r with its stuff rate (run front, stops relative to the group) by p:")
print("   " + ", ".join(f"p={p}: {r(ts[f'rpm_{p}'], ts['stuff']):+.3f}" for p in PS))


def best_p(t, y, pre):
    vals = [abs(r(t[f"{pre}{p}"], t[y])) if t[f"{pre}{p}"].std() > 0 else -1 for p in PS]
    return PS[int(np.argmax(vals))]


def p_boot(y, pre):
    gg, n = rng(), ts.height
    out = []
    for _ in range(B):
        i = gg.integers(0, n, n)
        out.append(best_p(ts[i], y, pre))
    vals, cnt = np.unique([str(v) for v in out], return_counts=True)
    order = np.argsort(-cnt)
    return f"p = {best_p(ts, y, pre)}; across resamples: " + ", ".join(f"{vals[j]} {cnt[j] / B:.0%}" for j in order[:5])


print(f"   pass rush, best p: {p_boot('pres', 'pm_')}")
print(f"   run defense (stuff rate), best p: {p_boot('stuff', 'rpm_')}")
print(f"   run defense (yards before contact allowed), best p: {p_boot('ybc', 'rpm_')}")
# the fitted p inside the folds against the plain average (p = 1)
def pm_loso(y, pre):
    s = ts["season"].to_numpy()
    Y = ts[y].to_numpy()
    pred = np.full(ts.height, np.nan)
    for t in np.unique(s):
        tr = ts.filter(c("season") != t)
        p = best_p(tr, y, pre)
        X = np.column_stack([np.ones(ts.height), ts[f"{pre}{p}"].to_numpy()])
        b, *_ = np.linalg.lstsq(X[s != t], Y[s != t], rcond=None)
        pred[s == t] = X[s == t] @ b
    return pred


for y, pre, base in (("pres", "pm_", "pm_1"), ("stuff", "rpm_", "rpm_1"), ("ybc", "rpm_", "rpm_1")):
    pred = pm_loso(y, pre)
    _, pb, _ = loso(ts, y, [base])
    Y = ts[y].to_numpy()
    en, eb = (Y - pred) ** 2, (Y - pb) ** 2
    gg, n = rng(), len(Y)
    bs = [1 - en[i].sum() / eb[i].sum() for i in (gg.integers(0, n, n) for _ in range(B))]
    print(f"   {y}: the power mean with p fit inside the folds against the plain average of the regulars: {pctiv(1 - en.sum() / eb.sum(), bs)}")

print("\n== H150: run defense's weakest link (team-season level, this season's stuff rate and yards before contact allowed) ==")
for k in ("r_weak", "r_avg", "r_strong", "m_weak", "m_avg"):
    print(f"   {k:<8} r with stuff rate {r(ts[k], ts['stuff']):+.3f}, with yards before contact {r(ts[k], ts['ybc']):+.3f}")
print("   (r_ = stops per run snap over the group's mean; m_ = missed tackles per snap over the group's mean, where the weakest is the highest)")
for y in ("stuff", "ybc"):
    print(f"   H150 as worded, {y}: the weakest against the average (stops) {gain(ts, y, ['r_weak'], ['r_avg'])[0]}; the most missed tackles against the average {gain(ts, y, ['m_weak'], ['m_avg'])[0]}")

# ---------------------------------------------------------------- game level: the pays tests
print("\n== Pays: game level, beside the team's own last 8 (weighted by dropbacks or carries; intervals resample team-seasons) ==")
fg = fronts(pg.sort("team", "game_id", "gsis_id"), ["team", "game_id"], "gshare")
gt = tg.filter(c("season") >= 2019).join(fg, on=["team", "game_id"]).drop_nulls(["top1", "r_weak", "l8_pres", "l8_stuff"]).with_columns(
    pres=c("pres_s") / c("n"), sack=c("sack_s") / c("n")).rename({"team": "defteam"}).sort("defteam", "season", "week")
print(f"   team-games: {gt.height:,}")
print(f"   H149 pays, the top two beside the last 8: {gain(gt, 'pres', ['l8_pres', 'top2'], ['l8_pres'], 'n')[0]}; the top two against the top one, both beside the last 8: {gain(gt, 'pres', ['l8_pres', 'top2'], ['l8_pres', 'top1'], 'n')[0]}")
print(f"   the average beside the last 8: {gain(gt, 'pres', ['l8_pres', 'avg'], ['l8_pres'], 'n')[0]}; on sack rate, the top two beside the last 8 sacks: {gain(gt, 'sack', ['l8_sack', 'top2'], ['l8_sack'], 'n')[0]}")
gr = gt.drop_nulls(["stuff"]).filter(c("n_run") > 0)
print(f"   H150 pays, the weakest beside the last 8 stuff rate: {gain(gr, 'stuff', ['l8_stuff', 'r_weak'], ['l8_stuff'], 'n_run')[0]}; the average beside it: {gain(gr, 'stuff', ['l8_stuff', 'r_avg'], ['l8_stuff'], 'n_run')[0]}")

# ---------------------------------------------------------------- gravity
print("\n== Gravity (H149's side bet): the second-best rusher's pressures per pass snap with the star on the field and without him ==")
reg = psn.filter(c("group").is_in(PASS_FRONT) & (c("sshare") >= REG)).sort("team", "season", "p_pr", "gsis_id", descending=[False, False, True, False])
rk = reg.with_columns(rank=pl.int_range(pl.len()).over("team", "season"))
star = rk.filter(c("rank") == 0).select("team", "season", star=c("gsis_id"))
sec = rk.filter(c("rank") == 1).select("team", "season", second=c("gsis_id"))
games = pg.select("team", "season", "game_id").unique()
on = pg.select("gsis_id", "game_id", "pr", "ps")
z = (games.join(star, on=["team", "season"]).join(sec, on=["team", "season"])
     .join(on.rename({"gsis_id": "star", "pr": "_spr", "ps": "star_ps"}), on=["star", "game_id"], how="left")
     .join(on.rename({"gsis_id": "second"}), on=["second", "game_id"], how="inner"))
z = z.with_columns(with_star=c("star_ps").fill_null(0) > 0)
pair = z.group_by("team", "season", "second", "with_star").agg(c("pr").sum(), c("ps").sum()).pivot(on="with_star", index=["team", "season", "second"], values=["pr", "ps"]).drop_nulls()
pair = pair.filter((c("ps_false") >= 30) & (c("ps_true") >= 30)).with_columns(rw=c("pr_true") / c("ps_true"), ro=c("pr_false") / c("ps_false")).sort("team", "season")
d_ = (pair["ro"] - pair["rw"]).to_numpy()
w = np.minimum(pair["ps_false"].to_numpy(), pair["ps_true"].to_numpy())
gg, n = rng(), len(d_)
bs = [float((w[i] * d_[i]).sum() / w[i].sum()) for i in (gg.integers(0, n, n) for _ in range(B))]
lo, hi = iv(bs)
print(f"   {pair.height} team-seasons where the star missed games (30+ pass snaps each way for the second rusher): second rusher's rate with the star {(pair['pr_true'].sum() / pair['ps_true'].sum()):.4f}, without {(pair['pr_false'].sum() / pair['ps_false'].sum()):.4f}")
print(f"   without minus with, weighted: {(w * d_).sum() / w.sum():+.4f} (90% {lo:+.4f} to {hi:+.4f}) pressures per pass snap  (gravity predicts below zero)")

# ---------------------------------------------------------------- H152: blitz interactions
print("\n== H152: blitz interactions (blitz dropbacks only, game level, 2019-2024) ==")
pb = src.part("play", "pbp").filter((c("season_type") == "REG") & c("season").is_between(2019, 2024) & (c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) == 0)).select("game_id", "play_id", "season", "week", "defteam", "sack")
pa = src.part("play", "participation").select("game_id", "play_id", "was_pressure", "number_of_pass_rushers", "defense_players")
bz = pb.join(pa, on=["game_id", "play_id"]).filter(c("number_of_pass_rushers") >= 5).with_columns(
    pres=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64)), sack=c("sack").cast(pl.Float64)).filter(c("pres").is_not_null())
pri_rpp = grp.select("gsis_id", season=c("season") + 1, rpp=c("rpp"), pgroup=c("group"))
fifth = (bz.select("game_id", "play_id", "season", ids=c("defense_players").str.split(";")).explode("ids").rename({"ids": "gsis_id"})
         .join(pri_rpp, on=["gsis_id", "season"], how="left").filter(c("pgroup").is_in(["ILB", "S", "CB"]))
         .group_by("game_id", "play_id").agg(fifth=c("rpp").max()))
bz = bz.join(fifth, on=["game_id", "play_id"], how="left")
bg = bz.group_by("defteam", "season", "week", "game_id").agg(nb=pl.len(), bpres=c("pres").mean(), bsack=c("sack").mean(), fifth=c("fifth").mean()).sort("defteam", "season", "week")
allb = pb.join(pa, on=["game_id", "play_id"]).filter(c("number_of_pass_rushers") >= 5).with_columns(
    pres=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64)), sack=c("sack").cast(pl.Float64)).filter(c("pres").is_not_null())
# the team's own last-8 blitz pressure and sack rate (pulled by 150 blitz dropbacks), from 2019 games only, so 2019's start is thin
bg = bg.with_columns(ps_=c("bpres") * c("nb"), ss_=c("bsack") * c("nb"))
bg = bg.with_columns(lgp=c("ps_").sum().over("season") / c("nb").sum().over("season"), lgs=c("ss_").sum().over("season") / c("nb").sum().over("season"),
                     s8=c("ps_").shift(1).rolling_sum(8, min_samples=1).over("defteam"), k8=c("ss_").shift(1).rolling_sum(8, min_samples=1).over("defteam"),
                     n8=c("nb").shift(1).rolling_sum(8, min_samples=1).over("defteam"))
bg = bg.with_columns(l8_bp=(c("s8").fill_null(0) + 150 * c("lgp")) / (c("n8").fill_null(0) + 150), l8_bs=(c("k8").fill_null(0) + 150 * c("lgs")) / (c("n8").fill_null(0) + 150))
bt = bg.join(gt.select("defteam", "game_id", "top1", "weakest"), on=["defteam", "game_id"]).drop_nulls(["fifth", "top1"]).sort("defteam", "season", "week")
bt = bt.with_columns(fifth=c("fifth") - c("fifth").mean(), top1=c("top1") - c("top1").mean(), weakest=c("weakest") - c("weakest").mean())
bt = bt.with_columns(i_tw=c("top1") * c("weakest"), i_tf=c("top1") * c("fifth"), i_wf=c("weakest") * c("fifth"))
NEW = ["top1", "weakest", "fifth", "i_tw", "i_tf", "i_wf"]
print(f"   team-games with blitzes and a front: {bt.height:,}; blitz dropbacks per game {bt['nb'].mean():.1f}")


def lasso_loso(df, y, base, new, wcol="nb"):
    """The base plus the new inputs through a lasso, its penalty picked by an inner leave-one-season-out; inside the folds."""
    s = df["season"].to_numpy()
    cols = base + new
    X = np.column_stack([df[k].to_numpy().astype(float) for k in cols])
    Y = df[y].to_numpy().astype(float)
    W = df[wcol].to_numpy().astype(float)
    pred = np.full(df.height, np.nan)
    alphas = [1e-5, 3e-5, 1e-4, 3e-4, 1e-3, 3e-3]
    for t in np.unique(s):
        tr = s != t
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-12
        Z = (X - mu) / sd
        best = None
        for a in alphas:
            e = 0.0
            for u in np.unique(s[tr]):
                a_tr, a_te = tr & (s != u), tr & (s == u)
                m = Lasso(alpha=a, max_iter=20000).fit(Z[a_tr], Y[a_tr], sample_weight=W[a_tr])
                e += float((W[a_te] * (Y[a_te] - m.predict(Z[a_te])) ** 2).sum())
            if best is None or e < best[1]:
                best = (a, e)
        m = Lasso(alpha=best[0], max_iter=20000).fit(Z[tr], Y[tr], sample_weight=W[tr])
        pred[~tr] = m.predict(Z[~tr])
    return Y, pred, W


def lasso_gain(df, y, base, new):
    Y, pn, W = lasso_loso(df, y, base, new)
    _, pb, _ = loso(df, y, base, "nb")
    en, eb = W * (Y - pn) ** 2, W * (Y - pb) ** 2
    return 1 - en.sum() / eb.sum(), en, eb


for y, base in (("bsack", ["l8_bs", "l8_bp"]), ("bpres", ["l8_bp"])):
    g0, en, eb = lasso_gain(bt, y, base, NEW)
    k = bt.select("defteam", "season").with_columns(i=pl.int_range(pl.len())).group_by("defteam", "season", maintain_order=True).agg("i")["i"].to_list()
    sn_ = np.array([en[i].sum() for i in k])
    sb_ = np.array([eb[i].sum() for i in k])
    gg, n = rng(), len(k)
    bs = [1 - sn_[j].sum() / sb_[j].sum() for j in (gg.integers(0, n, n) for _ in range(B))]
    # 19 copies with the new inputs shuffled among teams in the same week
    gg2 = rng()
    copies = []
    for _ in range(19):
        sh = bt.with_columns(_u=pl.Series(gg2.random(bt.height))).sort("season", "week", "_u")
        perm = sh.select(NEW)
        sh2 = bt.sort("season", "week").with_columns([perm[k2].alias(k2) for k2 in NEW])
        copies.append(lasso_gain(sh2, y, base, NEW)[0])
    beat = sum(g0 > v for v in copies)
    print(f"   {y}: the interaction lasso beside the team's last-8 blitz rates, against the last 8 alone: {pctiv(g0, bs)}; beats {beat} of 19 shuffled copies (copies {min(copies) * 100:+.2f}% to {max(copies) * 100:+.2f}%)")
