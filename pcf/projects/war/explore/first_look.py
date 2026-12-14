# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's first look (2026-12-14): a shrunk plus-minus over all 22 players, the noise ceiling, W37's
planted check, the reliability grade, and the CEO's hunches H226-H231 against the pass rules written
in HUNCHES.md before this ran.

The value: a ridge regression of each pass or run play's EPA on who was on the field (participation,
2016-2024), offense +1 and defense +1 in separate columns, fit one season at a time. A player's value
is EPA a play added (offense) or prevented (defense, sign flipped), against his teammates (they share
the play) and against the eleven he faced. This is the CEO's two deltas in one fit (way b of the brief).
Values that feed a forecast come from the season before only (W27). Regular season; 2025 never read.
Run from pcf/:  python projects/war/explore/first_look.py > projects/war/explore/first_look.txt
"""

from pcf.core.seal import seal

seal()

import glob

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.linear_model import Ridge

from pcf.config import get_config

c = pl.col
rng = np.random.default_rng(20261214)
RAW = str(get_config().zone("raw") / "nflverse") + "/"
SEASONS = list(range(2016, 2025))
FR = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX"}
COARSE = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE", "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL", "OL": "OL",
          "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL", "OLB": "LB", "ILB": "LB", "MLB": "LB", "LB": "LB", "CB": "DB", "DB": "DB", "FS": "DB", "SS": "DB", "S": "DB"}  # fmt: skip
GROUPS = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]
OFF = {"QB", "RB", "WR", "TE", "OL"}
STARTERS = {"QB": 1, "RB": 1, "WR": 3, "TE": 1, "OL": 5, "DL": 4, "LB": 3, "DB": 4}
MIN_PLAYS = 200


def out(*a):
    print(*a, flush=True)


def ci(x):
    return np.percentile(x, 5), np.percentile(x, 95)


# ---------------------------------------------------------------- the plays
pbp = pl.scan_parquet(RAW + "pbp/season=*/*.parquet").filter(c("season").is_between(2016, 2024) & (c("season_type") == "REG")).select(
    "game_id", "play_id", "season", "week", "posteam", "defteam", "home_team", "play_type", "epa", "two_point_attempt",
    "kicker_player_id", "punter_player_id", "field_goal_attempt", "extra_point_attempt", "punt_attempt").collect()
pbp = pbp.with_columns(c("posteam").replace(FR), c("defteam").replace(FR), c("home_team").replace(FR), c("season").cast(pl.Int32), c("week").cast(pl.Int32))
PF = [f for s in SEASONS for f in glob.glob(RAW + f"participation/season={s}/*.parquet")]  # 2016-2024 only: the vault's files are never opened
part = pl.concat([pl.scan_parquet(f).select("nflverse_game_id", c("play_id").cast(pl.Int64), "offense_players", "defense_players").collect() for f in PF])
part = part.filter(c("nflverse_game_id").str.slice(0, 4).cast(pl.Int32) <= 2024).rename({"nflverse_game_id": "game_id"}).with_columns(c("play_id").cast(pbp["play_id"].dtype))
plays = pbp.filter(c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & c("epa").is_not_null() & c("epa").is_not_nan())
plays = plays.join(part, on=["game_id", "play_id"]).filter((c("offense_players").str.len_chars() > 0) & (c("defense_players").str.len_chars() > 0))
plays = plays.with_row_index("row")
out(f"pass and run plays with who was on the field, 2016-2024: {plays.height:,}")

ros = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024)).select("season", "week", "team", "gsis_id", "position", "game_type").collect()
ros = ros.with_columns(c("team").replace(FR), c("season").cast(pl.Int32), c("week").cast(pl.Int32), grp=c("position").replace_strict(COARSE, default=None))
pos = ros.filter(c("grp").is_not_null()).group_by("gsis_id", "season").agg(c("grp").mode().first())
pos_any = ros.filter(c("grp").is_not_null()).group_by("gsis_id").agg(c("grp").mode().first().alias("grp_any"))


def explode(side):
    col = "offense_players" if side == "o" else "defense_players"
    team = "posteam" if side == "o" else "defteam"
    return plays.select("row", "season", "week", "game_id", team, pid=c(col).str.split(";")).explode("pid").rename({team: "team"}).filter(c("pid").str.len_chars() > 0)


on = pl.concat([explode("o").with_columns(side=pl.lit("o")), explode("d").with_columns(side=pl.lit("d"))])
on = on.join(pos, left_on=["pid", "season"], right_on=["gsis_id", "season"], how="left").join(pos_any, left_on="pid", right_on="gsis_id", how="left")
on = on.with_columns(grp=pl.coalesce("grp", "grp_any")).drop("grp_any")
out(f"player-plays: {on.height:,}; with a position {on['grp'].is_not_null().mean():.1%}")


# ---------------------------------------------------------------- the ridge plus-minus
def fit(season, weeks=None, y_add=None, lam=None):
    """Values for one season: EPA a play added (offense) and prevented (defense)."""
    p = plays.filter(c("season") == season)
    if weeks is not None:
        p = p.filter(c("week").is_in(weeks))
    rows = p["row"].to_numpy()
    rix = {r: i for i, r in enumerate(rows)}
    o = on.filter(c("row").is_in(rows))
    keys = (o["side"] + ":" + o["pid"]).to_numpy()
    cols, j = np.unique(keys, return_inverse=True)
    i = np.array([rix[r] for r in o["row"].to_numpy()])
    X = sp.csr_matrix((np.ones(len(i)), (i, j)), shape=(len(rows), len(cols)))
    y = p["epa"].to_numpy().copy()
    if y_add is not None:
        y = y + y_add(p, o, rix)
    m = Ridge(alpha=lam or LAM, fit_intercept=True, solver="sparse_cg", tol=1e-6, max_iter=5000).fit(X, y)
    side = np.array([k[0] for k in cols]); pid = np.array([k[2:] for k in cols])
    val = np.where(side == "o", m.coef_, -m.coef_)
    n = np.asarray(X.sum(axis=0)).ravel()
    return pl.DataFrame({"pid": pid, "side": side, "value": val, "plays": n.astype(int)}).with_columns(season=pl.lit(season, pl.Int32))


# lambda by odd/even weeks, 2016-2017 (a fit on odd weeks scores even weeks' plays)
def score_lam(lam, season):
    f = fit(season, weeks=list(range(1, 18, 2)), lam=lam)
    p = plays.filter((c("season") == season) & (c("week") % 2 == 0))
    o = on.filter(c("row").is_in(p["row"].to_numpy())).join(f.select("pid", "side", "value"), on=["pid", "side"], how="left").with_columns(c("value").fill_null(0))
    s = o.group_by("row").agg(pred=pl.when(c("side") == "o").then(c("value")).otherwise(-c("value")).sum())
    q = p.join(s, on="row", how="left").with_columns(c("pred").fill_null(0))
    e = q["epa"].to_numpy(); pr = q["pred"].to_numpy()
    return 1 - np.mean((e - e.mean() - (pr - pr.mean())) ** 2) / np.var(e)


out("\n== The shrinkage, chosen on odd weeks scoring even weeks (share of a play's EPA variance explained) ==")
best = {}
for lam in (300, 1000, 3000, 10000, 30000):
    sc = [score_lam(lam, s) for s in (2016, 2017)]
    best[lam] = np.mean(sc)
    out(f"  lambda {lam:6}: {sc[0]:+.4%} {sc[1]:+.4%}")
LAM = max(best, key=best.get)
out(f"  chosen: {LAM}")

V = pl.concat([fit(s) for s in SEASONS])
team_of = on.group_by("pid", "season", "side").agg(c("team").mode().first(), c("grp").first())
V = V.join(team_of, on=["pid", "season", "side"], how="left")
V = V.with_columns(vc=c("value") - c("value").mean().over("season", "grp"))  # centred on the position's mean
out(f"player-seasons valued: {V.height:,}; with {MIN_PLAYS}+ plays: {(V['plays'] >= MIN_PLAYS).sum():,}")

# ---------------------------------------------------------------- W37: the planted check
out("\n== W37: a planted effect must come back (2019; 40 offensive players with 300+ plays given +0.05 EPA a play) ==")
base19 = V.filter(c("season") == 2019)
cand = base19.filter((c("side") == "o") & (c("plays") >= 300))["pid"].to_numpy()
for trial in range(3):
    pick = set(rng.choice(cand, 40, replace=False))
    ctrl = set(rng.choice([x for x in cand if x not in pick], 40, replace=False))

    def add(p, o, rix, pick=pick):
        hit = o.filter((c("side") == "o") & c("pid").is_in(list(pick)))["row"].unique().to_numpy()
        a = np.zeros(p.height)
        a[[rix[r] for r in hit]] = 0.05
        return a

    for lam in ((LAM, 3000, 1000, 300, 100) if trial == 0 else (LAM,)):
        b0 = base19 if lam == LAM else fit(2019, lam=lam)
        f = fit(2019, y_add=add, lam=lam).join(b0.select("pid", "side", v0="value"), on=["pid", "side"])
        d = f.with_columns(dv=c("value") - c("v0"))
        pk = d.filter((c("side") == "o") & c("pid").is_in(list(pick)))["dv"].to_numpy()
        ck = d.filter((c("side") == "o") & c("pid").is_in(list(ctrl)))["dv"].to_numpy()
        out(f"  trial {trial + 1}, lambda {lam}: planted come back at {pk.mean():+.4f} ({pk.mean() / 0.05:.0%} of 0.05; 90% of players {np.percentile(pk, 5):+.4f} to {np.percentile(pk, 95):+.4f}); unplanted {ck.mean():+.4f}")

# ---------------------------------------------------------------- noise ceiling
out("\n== The noise ceiling ==")
sched = pl.scan_parquet(RAW + "schedules/games.parquet").filter(c("season").is_between(2016, 2024) & (c("game_type") == "REG")).collect()
sched = sched.with_columns(c("home_team").replace(FR), c("away_team").replace(FR))
tg = pl.concat([sched.select("season", "game_id", "week", team="home_team", pf="home_score", pa="away_score"),
                sched.select("season", "game_id", "week", team="away_team", pf="away_score", pa="home_score")]).with_columns(margin=c("pf") - c("pa"), win=(c("pf") > c("pa")).cast(pl.Float64) + 0.5 * (c("pf") == c("pa")).cast(pl.Float64))
ts = tg.group_by("team", "season").agg(margin=c("margin").mean(), wins=c("win").sum(), g=pl.len())
oe = plays.group_by("posteam", "season").agg(off=c("epa").mean()).rename({"posteam": "team"})
de = plays.group_by("defteam", "season").agg(dfn=c("epa").mean()).rename({"defteam": "team"})
ts = ts.join(oe, on=["team", "season"]).join(de, on=["team", "season"]).sort("team", "season")
nx = ts.with_columns(c("season") - 1).rename({"margin": "margin1", "off": "off1", "dfn": "dfn1", "wins": "wins1", "g": "g1"})
tt = ts.join(nx, on=["team", "season"])
for a, b, lab in (("margin", "margin1", "margin a game"), ("off", "off1", "offense EPA a play"), ("dfn", "dfn1", "defense EPA a play allowed")):
    out(f"  a team's {lab} repeats season to season: r {np.corrcoef(tt[a], tt[b])[0, 1]:+.2f} ({tt.height} pairs); so last season explains {np.corrcoef(tt[a], tt[b])[0, 1] ** 2:.0%} of the next")
w = np.polyfit(ts["margin"].to_numpy() * ts["g"].to_numpy(), ts["wins"].to_numpy(), 1)
PPW = 1 / w[0]
out(f"  points a win costs (season wins on season point margin): {PPW:.1f} points")

halves = {s: (fit(s, weeks=list(range(1, 19, 2))), fit(s, weeks=list(range(2, 19, 2)))) for s in SEASONS}
out("  split-half repeat of a player's value (odd weeks against even, players with 100+ plays in each half), and the stabilization point K:")
KS = {}
for g in GROUPS:
    rs, ns = [], []
    for s, (a, b) in halves.items():
        j = a.join(b, on=["pid", "side"]).join(V.filter(c("season") == s).select("pid", "side", "grp"), on=["pid", "side"]).filter((c("grp") == g) & (c("plays") >= 100) & (c("plays_right") >= 100))
        if j.height > 10:
            rs.append(np.corrcoef(j["value"], j["value_right"])[0, 1]); ns.append(j["plays"].mean() + j["plays_right"].mean())
    rh = float(np.mean(rs)); rf = 2 * rh / (1 + rh) if rh > 0 else rh; nfull = float(np.mean(ns))
    K = nfull * (1 - rf) / rf if rf > 0 else np.inf
    KS[g] = K
    out(f"    {g}: halves r {rh:+.2f} -> full season {rf:+.2f} at {nfull:.0f} plays; K = {K:,.0f} plays")

# ---------------------------------------------------------------- headline: points and wins
REPL = V.filter(c("plays").is_between(100, 400)).group_by("season", "grp").agg(repl=c("vc").quantile(0.25))
V = V.join(REPL, on=["season", "grp"], how="left").with_columns(pts=(c("vc") - c("repl")) * c("plays"))
V = V.with_columns(wins=c("pts") / PPW, grade=c("plays") / (c("plays") + c("grp").replace_strict({g: float(KS[g]) if np.isfinite(KS[g]) else 1e9 for g in GROUPS}, default=1e9)))
out(f"\n== The headline, 2023 (points over replacement from his own plays; wins = points / {PPW:.1f}; grade = chance his number holds) ==")
names = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season") == 2023).select("gsis_id", "full_name").collect().unique("gsis_id")
for g in GROUPS:
    top = V.filter((c("season") == 2023) & (c("grp") == g) & (c("plays") >= MIN_PLAYS)).join(names, left_on="pid", right_on="gsis_id", how="left").sort("pts", descending=True).head(5)
    out(f"  {g}: " + "; ".join(f"{r['full_name']} {r['pts']:+.0f} pts, {r['wins']:+.1f} wins, grade {r['grade']:.0%}" for r in top.iter_rows(named=True)))
spread = V.filter(c("plays") >= MIN_PLAYS).group_by("grp").agg(sd=c("pts").std(), top=c("pts").quantile(0.9)).sort("grp")
out("  spread of points over replacement (players with 200+ plays): " + "; ".join(f"{r['grp']} sd {r['sd']:.0f}, top tenth {r['top']:+.0f}" for r in spread.iter_rows(named=True)))

# ---------------------------------------------------------------- H226: carry
out("\n== H226: does each group's value repeat and follow movers? (season s to s+1, 200+ plays both) ==")
nx = V.select("pid", "side", season=c("season") - 1, v2="vc", team2="team", plays2="plays")
P = V.join(nx, on=["pid", "side", "season"]).filter((c("plays") >= MIN_PLAYS) & (c("plays2") >= MIN_PLAYS)).with_columns(mover=c("team") != c("team2"))
passed = 0
for g in GROUPS:
    q = P.filter(c("grp") == g)
    a, b, m = q["vc"].to_numpy(), q["v2"].to_numpy(), q["mover"].to_numpy()
    r = np.corrcoef(a, b)[0, 1]
    bs, ks = [], []
    for _ in range(2000):
        k = rng.integers(0, len(a), len(a))
        bs.append(np.corrcoef(a[k], b[k])[0, 1])
        st, mv = k[~m[k]], k[m[k]]
        if len(mv) > 5:
            rs_, rm_ = np.corrcoef(a[st], b[st])[0, 1], np.corrcoef(a[mv], b[mv])[0, 1]
            ks.append(rm_ / rs_ if rs_ > 0.02 else np.nan)
    cop = []
    for _ in range(19):
        bb = q.with_columns(sh=c("v2").shuffle(seed=int(rng.integers(1e9))).over("season"))["sh"].to_numpy()
        cop.append(np.corrcoef(a, bb)[0, 1])
    rs_, rm_ = np.corrcoef(a[~m], b[~m])[0, 1], np.corrcoef(a[m], b[m])[0, 1]
    kept = rm_ / rs_ if rs_ > 0 else np.nan
    lo, hi = ci(bs); klo, khi = np.nanpercentile(ks, 5), np.nanpercentile(ks, 95)
    ok = (lo > 0) and (r > max(cop)) and (kept >= 0.5)
    passed += ok
    out(f"  {g}: n {len(a)} ({m.sum()} movers); repeat r {r:+.2f} ({lo:+.2f} to {hi:+.2f}), copies' best {max(cop):+.2f}; stayers {rs_:+.2f}, movers {rm_:+.2f}, kept {kept:.0%} ({klo:.0%} to {khi:.0%}) -> {'carries' if ok else 'no'}")
out(f"  groups that carry: {passed} of 8 (the claim needs 6; VOE's record 4 of 6)")
out("  the obvious input (plays on the field): value's r with plays, by group: " + "; ".join(f"{g} {np.corrcoef(V.filter((c('grp') == g) & (c('plays') >= MIN_PLAYS))['vc'], V.filter((c('grp') == g) & (c('plays') >= MIN_PLAYS))['plays'])[0, 1]:+.2f}" for g in GROUPS))

# ---------------------------------------------------------------- H227: starters and backups
out("\n== H227: is a starter's value (from the season before, centred on the position's mean) above his backup's? ==")
use = on.group_by("pid", "season", "team", "side").agg(n=pl.len(), grp=c("grp").first())
use = use.with_columns(rank=c("n").rank("ordinal", descending=True).over("season", "team", "grp"))
use = use.with_columns(starter=c("rank") <= c("grp").replace_strict(STARTERS, default=0))
prev = V.select("pid", "side", season=c("season") + 1, pv="vc")
u = use.join(prev, on=["pid", "side", "season"]).filter(c("starter") | (c("n") >= 100))
pairs = u.filter(c("starter")).join(u.filter(~c("starter")), on=["season", "team", "grp"], suffix="_b")
share = (pairs["pv"] > pairs["pv_b"]).mean()
bs = [(pairs["pv"].to_numpy()[k] > pairs["pv_b"].to_numpy()[k]).mean() for k in rng.integers(0, pairs.height, (2000, pairs.height))]
cop = []
for _ in range(19):
    z = u.with_columns(st=c("starter").shuffle(seed=int(rng.integers(1e9))).over("season", "team", "grp"))
    pz = z.filter(c("st")).join(z.filter(~c("st")), on=["season", "team", "grp"], suffix="_b")
    cop.append((pz["pv"] > pz["pv_b"]).mean())
out(f"  pairs {pairs.height:,}: starter above backup {share:.0%} (90% {ci(bs)[0]:.0%} to {ci(bs)[1]:.0%}); shuffled labels' best {max(cop):.0%}; the claim needs 90%")
for g in GROUPS:
    q = pairs.filter(c("grp") == g)
    out(f"    {g}: {q.height:,} pairs, {(q['pv'] > q['pv_b']).mean():.0%}")

# ---------------------------------------------------------------- team sums: H228, H231
out("\n== H228 and H231: the coming roster's summed value (week-1 roster, values and usage from the season before) ==")
pg = on.group_by("pid", "season", "side").agg(n=pl.len(), g=c("game_id").n_unique())
tplays = plays.group_by("posteam", "season").agg(tp=pl.len(), tg=c("game_id").n_unique()).rename({"posteam": "team"})
pg = pg.join(V.select("pid", "side", "season", "vc", "grp", "team"), on=["pid", "side", "season"])
pg = pg.join(tplays, on=["team", "season"], how="left").with_columns(share=(c("n") / (c("tp") / c("tg") * 17)).clip(0, 1))
w1 = ros.filter((c("week") == 1) & (c("game_type") == "REG")).select("season", "team", "gsis_id").unique()
R = w1.join(pg.with_columns(season=c("season") + 1), left_on=["gsis_id", "season"], right_on=["pid", "season"], suffix="_old")
R = R.with_columns(contrib=c("vc") * c("share"))
S = R.group_by("season", "team").agg(o_sum=c("contrib").filter(c("side") == "o").sum(), d_sum=c("contrib").filter(c("side") == "d").sum(),
                                     **{f"s_{g}": c("contrib").filter(c("grp") == g).sum() for g in GROUPS})
T = ts.join(S, on=["team", "season"]).join(ts.select("team", season=c("season") + 1, m0="margin", o0="off", d0="dfn"), on=["team", "season"]).sort("season")
out(f"  team-seasons with a roster sum and a last season: {T.height} ({T['season'].min()}-{T['season'].max()})")


def walk(y, base, extra, t, years=range(2019, 2025)):
    e0, e1, rows = [], [], []
    for yr in years:
        tr, te = t["season"].to_numpy() < yr, t["season"].to_numpy() == yr
        X0 = np.column_stack([np.ones(len(t))] + [t[b].to_numpy() for b in base])
        X1 = np.column_stack([X0] + [t[x].to_numpy() for x in extra])
        yy = t[y].to_numpy()
        b0 = np.linalg.lstsq(X0[tr], yy[tr], rcond=None)[0]; b1 = np.linalg.lstsq(X1[tr], yy[tr], rcond=None)[0]
        e0 += list((yy[te] - X0[te] @ b0) ** 2); e1 += list((yy[te] - X1[te] @ b1) ** 2)
    e0, e1 = np.array(e0), np.array(e1)
    g = 1 - e1.sum() / e0.sum()
    bs = [1 - e1[k].sum() / e0[k].sum() for k in rng.integers(0, len(e0), (2000, len(e0)))]
    return g, ci(bs)


res = {}
for y, base, extra, lab in (("margin", ["m0"], ["o_sum", "d_sum"], "margin a game"), ("off", ["o0"], ["o_sum"], "offense EPA a play"), ("dfn", ["d0"], ["d_sum"], "defense EPA a play allowed")):
    tt_ = T.with_columns(d_sum=-c("d_sum")) if y == "dfn" else T
    g, (lo, hi) = walk(y, base, extra, tt_)
    cop = []
    for _ in range(19):
        sh = tt_.with_columns([c(x).shuffle(seed=int(rng.integers(1e9))).over("season") for x in extra])
        cop.append(walk(y, base, extra, sh)[0])
    res[lab] = (g, lo, hi, max(cop))
    out(f"  {lab}: the roster sum beside last season's rate, walk-forward 2019-2024: {g:+.1%} of squared error (90% {lo:+.1%} to {hi:+.1%}); shuffled sums' best {max(cop):+.1%}")
ok = all(v[1] > 0 for v in res.values())
out(f"  H228 by its rule (all three intervals above zero): {'holds' if ok else 'fails'}")

out("  H231: the eight groups' sums entered together on the next season's margin a game (2017-2024, clusters by team):")
Xg = np.column_stack([np.ones(T.height)] + [T[f"s_{g}"].to_numpy() for g in GROUPS])
yv = T["margin"].to_numpy(); teams = T["team"].to_numpy(); ut = np.unique(teams)
b = np.linalg.lstsq(Xg, yv, rcond=None)[0]
bb = []
for _ in range(2000):
    pick_ = rng.choice(ut, len(ut))
    k = np.concatenate([np.where(teams == x)[0] for x in pick_])
    bb.append(np.linalg.lstsq(Xg[k], yv[k], rcond=None)[0])
bb = np.array(bb)
n_ok = 0
for i, g in enumerate(GROUPS, 1):
    lo, hi = ci(bb[:, i]); n_ok += lo > 0
    out(f"    {g}: {b[i]:+.1f} points a game per EPA a play of summed value (90% {lo:+.1f} to {hi:+.1f})")
out(f"    groups with an interval above zero: {n_ok} of 8 (the claim needs 8)")

# ---------------------------------------------------------------- specialists: the gut check
out("\n== Specialists: the gut check (kicks valued in points over expected, EPA on the kick) ==")
k = pbp.filter((c("field_goal_attempt") == 1) | (c("extra_point_attempt") == 1)).group_by("kicker_player_id", "season").agg(kp=c("epa").sum(), kn=pl.len(), team=c("posteam").mode().first()).rename({"kicker_player_id": "pid"})
pu = pbp.filter(c("punt_attempt") == 1).group_by("punter_player_id", "season").agg(pp=c("epa").sum(), pn=pl.len(), team=c("posteam").mode().first()).rename({"punter_player_id": "pid"})
for d_, v_, n_, lab, mn in ((k, "kp", "kn", "kickers", 30), (pu, "pp", "pn", "punters", 30)):
    j = d_.join(d_.select("pid", season=c("season") - 1, nxt=c(v_), n2=c(n_)), on=["pid", "season"]).filter((c(n_) >= mn) & (c("n2") >= mn))
    out(f"  {lab}: points over expected a season repeat r {np.corrcoef(j[v_], j['nxt'])[0, 1]:+.2f} ({j.height} pairs); spread sd {d_.filter(c(n_) >= mn)[v_].std():.1f} points a season")
kt = k.sort("kn", descending=True).unique(["team", "season"], keep="first").select("team", season=c("season") + 1, k0=c("kp") / 17)
pt = pu.sort("pn", descending=True).unique(["team", "season"], keep="first").select("team", season=c("season") + 1, p0=c("pp") / 17)
G = T.join(kt, on=["team", "season"], how="left").join(pt, on=["team", "season"], how="left").fill_null(0)
X = np.column_stack([np.ones(G.height), G["m0"], G["k0"], G["p0"]]); bk = np.linalg.lstsq(X, G["margin"].to_numpy(), rcond=None)[0]
bbk = []
for _ in range(2000):
    kk = rng.integers(0, G.height, G.height); bbk.append(np.linalg.lstsq(X[kk], G["margin"].to_numpy()[kk], rcond=None)[0])
bbk = np.array(bbk)
out(f"  last season's team kicker's points a game -> next season's margin: {bk[2]:+.2f} a point (90% {ci(bbk[:, 2])[0]:+.2f} to {ci(bbk[:, 2])[1]:+.2f}); punter {bk[3]:+.2f} ({ci(bbk[:, 3])[0]:+.2f} to {ci(bbk[:, 3])[1]:+.2f})")
out("  the gut check: a kick's point can't be worth more than a point next season (the coefficient should sit between 0 and its repeat r)")

# ---------------------------------------------------------------- H229: absences
out("\n== H229: does a missing starter cost his team what his value says? (same team-season, his share of the 3 games before) ==")
gp = on.group_by("pid", "side", "season", "team", "game_id", "week").agg(n=pl.len())
tgp = plays.group_by("posteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"posteam": "team"})
tgd = plays.group_by("defteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"defteam": "team"})
gp = pl.concat([gp.filter(c("side") == "o").join(tgp, on=["team", "season", "game_id", "week"]), gp.filter(c("side") == "d").join(tgd, on=["team", "season", "game_id", "week"])])
gp = gp.with_columns(sh=c("n") / c("tp"))
games = pl.concat([tgp.with_columns(side=pl.lit("o")), tgd.with_columns(side=pl.lit("d"))]).sort("week")
reg = gp.select("pid", "side", "season", "team").unique()
grid = games.join(reg, on=["season", "team", "side"]).join(gp.select("pid", "side", "season", "team", "week", "sh"), on=["pid", "side", "season", "team", "week"], how="left").with_columns(c("sh").fill_null(0)).sort("pid", "side", "season", "team", "week")
grid = grid.with_columns(prior=c("sh").shift(1).rolling_mean(3).over("pid", "side", "season", "team"), ng=c("sh").shift(1).cum_count().over("pid", "side", "season", "team"))
absent = grid.filter((c("ng") >= 3) & (c("prior") >= 0.6) & (c("sh") == 0) & (c("week") > 3))
absent = absent.join(V.select("pid", "side", season=c("season") + 1, pv="vc", rp="repl", grp=c("grp")), on=["pid", "side", "season"])
absent = absent.with_columns(cost=(c("pv") - c("rp")) * c("prior"))
miss = absent.group_by("season", "team", "game_id", "side").agg(cost=c("cost").sum(), qb=(c("grp") == "QB").any(), n_out=pl.len())
gE = pl.concat([plays.group_by("posteam", "season", "game_id").agg(e=c("epa").mean(), np_=pl.len()).rename({"posteam": "team"}).with_columns(side=pl.lit("o")),
                plays.group_by("defteam", "season", "game_id").agg(e=-c("epa").mean(), np_=pl.len()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))])
gE = gE.filter(c("season") >= 2017).join(miss, on=["season", "team", "game_id", "side"], how="left").with_columns(c("cost").fill_null(0), c("qb").fill_null(False))
gE = gE.with_columns(ed=c("e") - c("e").mean().over("season", "team", "side"), cd=c("cost") - c("cost").mean().over("season", "team", "side"))
out(f"  team-games 2017-2024: {gE.height:,}; with a starter out: {(gE['cost'] != 0).sum():,} ({absent.height:,} absences, {absent.filter(c('grp') == 'QB').height} QBs)")


def slope(d, lab):
    x, y_ = -d["cd"].to_numpy(), d["ed"].to_numpy()
    gid = d["game_id"].to_numpy(); ug = np.unique(gid)
    s = np.polyfit(x, y_, 1)[0]
    idx = {g: np.where(gid == g)[0] for g in ug}
    bs = []
    for _ in range(1000):
        k = np.concatenate([idx[g] for g in rng.choice(ug, len(ug))])
        bs.append(np.polyfit(x[k], y_[k], 1)[0])
    lo, hi = ci(bs)
    out(f"  {lab}: slope {s:+.2f} EPA a play lost per EPA a play of missing value (90% {lo:+.2f} to {hi:+.2f}); the claim needs above zero and 0.5-2.0")
    return s, lo


s_all, lo_all = slope(gE, "all positions, both sides")
slope(gE.filter(~c("qb") | (c("side") == "d")), "without games missing a QB")
slope(gE.filter(c("side") == "d"), "defense only")
out(f"  H229 by its rule: {'holds' if lo_all > 0 and 0.5 <= s_all <= 2.0 else 'fails'}")

# ---------------------------------------------------------------- H230: the four pairs
out("\n== H230: the CEO's four pairs, beside every group's own on-field value (fit 2017-2020, test 2021-2024; values from the season before) ==")
pv = V.select("pid", "side", season=c("season") + 1, pv="vc")
z = on.filter(c("season") >= 2017).join(pv, on=["pid", "side", "season"], how="left").with_columns(c("pv").fill_null(0))
agg = z.group_by("row").agg(**{f"{g}": c("pv").filter(c("grp") == g).sum() for g in GROUPS})
A = plays.filter(c("season") >= 2017).select("row", "season", "game_id", "posteam", "epa", "play_type").join(agg, on="row").with_columns(REC=c("WR") + c("TE"))
PAIRS = {"QB x receivers": ("QB", "REC"), "receivers x coverage": ("REC", "DB"), "backs x the line": ("RB", "OL"), "the line x the line": ("OL", "DL")}
BASE = GROUPS + ["REC"]
tr, te = A["season"].to_numpy() <= 2020, A["season"].to_numpy() >= 2021
yv = A["epa"].to_numpy(); gid = A["game_id"].to_numpy()
ugt = np.unique(gid[te]); gidx = {g: np.where(gid == g)[0] for g in ugt}


def gain(Xb, Xp):
    b0 = np.linalg.lstsq(Xb[tr], yv[tr], rcond=None)[0]; b1 = np.linalg.lstsq(Xp[tr], yv[tr], rcond=None)[0]
    e0 = (yv - Xb @ b0) ** 2; e1 = (yv - Xp @ b1) ** 2
    return e0, e1


Xb = np.column_stack([np.ones(A.height)] + [A[g].to_numpy() for g in BASE])
e0b, _ = gain(Xb, Xb)
for lab, (p1, p2) in PAIRS.items():
    Xp = np.column_stack([Xb, A[p1].to_numpy() * A[p2].to_numpy()])
    e0, e1 = gain(Xb, Xp)
    g = 1 - e1[te].sum() / e0[te].sum()
    bs = []
    for _ in range(500):
        k = np.concatenate([gidx[x] for x in rng.choice(ugt, len(ugt))])
        bs.append(1 - e1[k].sum() / e0[k].sum())
    cop = []
    for _ in range(19):
        sh = A.with_columns(c(p2).shuffle(seed=int(rng.integers(1e9))).over("season", "posteam"))[p2].to_numpy()
        Xs = np.column_stack([Xb, A[p1].to_numpy() * sh])
        a0, a1 = gain(Xb, Xs); cop.append(1 - a1[te].sum() / a0[te].sum())
    lo, hi = ci(bs)
    out(f"  {lab}: {g:+.4%} of a play's squared error (90% {lo:+.4%} to {hi:+.4%}); shuffled partners' best {max(cop):+.4%} -> {'adds' if lo > 0 and g > max(cop) else 'no'}")
b0 = np.linalg.lstsq(Xb[tr], yv[tr], rcond=None)[0]
out(f"  for scale: the groups' own values explain {1 - ((yv[te] - Xb[te] @ b0) ** 2).sum() / ((yv[te] - yv[tr].mean()) ** 2).sum():+.3%} of a held-out play's squared error")
