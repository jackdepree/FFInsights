# ruff: noqa: E501, E702, E731, I001, E402
"""known-truths, player truths (2026-12-15): H258, H259, I839.
Pass rules committed before this ran (HUNCHES.md bd01169 and 84e23ab; IDEAS.md 6b6285f).
Run from pcf/:  python -u projects/known-truths/explore/players.py > projects/known-truths/explore/players.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import roc_auc_score

from common import LAST, RAW, c, fr, games, out, pbp, season_glob

rng = np.random.default_rng(20261216)
S = list(range(1999, LAST + 1))
P = pbp(["game_id", "season", "week", "posteam", "play_type", "epa", "passer_player_id", "receiver_player_id", "rusher_player_id", "qb_dropback"])
P = P.filter(c("play_type").is_in(["pass", "run"])).with_columns(c("season").cast(pl.Int64), c("week").cast(pl.Int64), team=fr("posteam"))
# each play credited to one player: the passer on dropbacks, else the rusher; targets credited to the receiver too
qb = P.filter(c("qb_dropback") == 1).select("season", "week", "team", "epa", pid="passer_player_id")
ru = P.filter(c("qb_dropback") != 1).select("season", "week", "team", "epa", pid="rusher_player_id")
rc = P.filter(c("receiver_player_id").is_not_null()).select("season", "week", "team", "epa", pid="receiver_player_id")
T = pl.concat([qb, ru, rc]).drop_nulls("pid")
teamplays = P.group_by("season", "week", "team").agg(tp=pl.len())
pos = season_glob("rosters", S).select(c("season").cast(pl.Int64), pid="gsis_id", pos="position").drop_nulls().unique(["pid", "season"])
pos = pos.filter(c("pos").is_in(["QB", "RB", "WR", "TE"]))


def agg(d, keys):
    a = d.group_by(["pid", *keys, "team"]).agg(n=pl.len(), e=c("epa").mean())
    tp = teamplays.join(d.select(*{"season", "week", "team", "pid", *keys}).unique(), on=["season", "week", "team"]).group_by(["pid", *keys, "team"]).agg(tp=c("tp").sum())
    a = a.join(tp, on=["pid", *keys, "team"]).with_columns(use=c("n") / c("tp"))
    # a player's main team in the period: most plays
    return a.sort("n", descending=True).group_by(["pid", *keys]).agg(team=c("team").first(), n=c("n").sum(), e=(c("e") * c("n")).sum() / c("n").sum(), use=(c("use") * c("tp")).sum() / c("tp").sum())


def auc_block(F, label, feats, train, test, name):
    tr, te = F.filter(train), F.filter(test)
    m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, random_state=0).fit(tr.select(feats).to_numpy(), tr[label].to_numpy())
    a = roc_auc_score(te[label].to_numpy(), m.predict_proba(te.select(feats).to_numpy())[:, 1])
    sh = []
    for i in range(19):
        yl = rng.permutation(tr[label].to_numpy())
        mm = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, random_state=i).fit(tr.select(feats).to_numpy(), yl)
        sh.append(roc_auc_score(te[label].to_numpy(), mm.predict_proba(te.select(feats).to_numpy())[:, 1]))
    yb = te[label].to_numpy(); pb = m.predict_proba(te.select(feats).to_numpy())[:, 1]
    bs = []
    for _ in range(500):
        i = rng.integers(0, len(yb), len(yb))
        if yb[i].min() != yb[i].max(): bs.append(roc_auc_score(yb[i], pb[i]))
    out(f"  {name}: AUC {a:.3f} (90% {np.percentile(bs, 5):.3f} to {np.percentile(bs, 95):.3f}); 19 shuffled labels {min(sh):.3f} to {max(sh):.3f}; test {te.height:,} ({int(yb.sum())} movers)")
    return a, max(sh)


# ---------------------------------------------------------------- H258
out("== H258: a team change shows in EPA a play and usage (team hidden) ==")
ps = agg(T, ["season"]).join(pos, on=["pid", "season"])
F = ps.join(ps.select("pid", season=c("season") - 1, team1="team", n1="n", e1="e", use1="use"), on=["pid", "season"]).filter((c("n") >= 50) & (c("n1") >= 50))
F = F.with_columns(moved=(c("team") != c("team1")).cast(pl.Int64), de=c("e1") - c("e"), du=c("use1") - c("use"), posc=c("pos").replace_strict({"QB": 0, "RB": 1, "WR": 2, "TE": 3}, return_dtype=pl.Int64))
feats = ["posc", "e", "e1", "de", "use", "use1", "du", "n", "n1"]
out(f"between seasons: {F.height:,} player pairs (50+ plays both), movers {F['moved'].mean():.1%}; fit on pairs starting 1999-2016, scored 2017-2023")
a1, s1 = auc_block(F, "moved", feats, c("season") <= 2016, c("season") >= 2017, "between seasons, EPA a play and usage")
auc_block(F, "moved", ["posc", "use", "use1", "du"], c("season") <= 2016, c("season") >= 2017, "  obvious-input check: usage alone")
# within season: weeks 1-8 against 9 on
H = T.with_columns(half=(c("week") >= 9).cast(pl.Int64))
ph = agg(H, ["season", "half"]).join(pos, on=["pid", "season"])
W = ph.filter(c("half") == 0).join(ph.filter(c("half") == 1).select("pid", "season", team1="team", n1="n", e1="e", use1="use"), on=["pid", "season"]).filter((c("n") >= 30) & (c("n1") >= 30))
W = W.with_columns(moved=(c("team") != c("team1")).cast(pl.Int64), de=c("e1") - c("e"), du=c("use1") - c("use"), posc=c("pos").replace_strict({"QB": 0, "RB": 1, "WR": 2, "TE": 3}, return_dtype=pl.Int64))
out(f"within seasons (weeks 1-8 against 9 on): {W.height:,} player-seasons (30+ plays each half), movers {int(W['moved'].sum())}")
a2, s2 = auc_block(W, "moved", feats, c("season") <= 2016, c("season") >= 2017, "within seasons")
held = ((a1 >= 0.65 and a1 > s1) and a2 >= 0.55) or ((a2 >= 0.65 and a2 > s2) and a1 >= 0.55)
out(f"  H258 pass rule (AUC 0.65+ above the shuffles on one, the other not below 0.55): {'PASS' if held else 'FAIL'}")

# ---------------------------------------------------------------- H259
out("\n== H259: shuffle age and decline can't be forecast ==")
pl_ = pl.scan_parquet(glob.glob(RAW + "players/*.parquet")[0]).filter(c("rookie_season").fill_null(0).cast(pl.Int64).le(LAST) & c("draft_year").fill_null(0).cast(pl.Int64).le(LAST)).select(pid="gsis_id", bd=c("birth_date").str.slice(0, 10).str.to_date("%Y-%m-%d", strict=False), dr=c("draft_round").cast(pl.Float64), dy=c("draft_year").cast(pl.Float64), rk=c("rookie_season").cast(pl.Float64)).collect()
A = ps.filter(c("n") >= 50).join(pl_, on="pid", how="left").filter(c("bd").is_not_null())
A = A.with_columns(age=(pl.date(c("season"), 9, 1) - c("bd")).dt.total_days() / 365.25, yrs=c("season") - pl.coalesce("rk", "dy"), posc=c("pos").replace_strict({"QB": 0, "RB": 1, "WR": 2, "TE": 3}, return_dtype=pl.Int64))
prev = ps.select("pid", season=c("season") + 1, e0="e", use0="use", n0="n")
nxt = ps.select("pid", season=c("season") - 1, e1="e", use1="use", n1="n")
A = A.join(prev, on=["pid", "season"], how="left").join(nxt, on=["pid", "season"], how="left").filter(c("season") <= 2023)
A = A.with_columns(use1=c("use1").fill_null(0.0), drop=(c("use1").fill_null(0.0) < 0.75 * c("use")).cast(pl.Int64))
feats = ["posc", "age", "yrs", "dr", "e", "use", "n", "e0", "use0", "n0"]
tr0, te0 = A.filter(c("season").is_between(2000, 2015)), A.filter(c("season") >= 2016)
out(f"player-seasons: train {tr0.height:,} (2000-2015), test {te0.height:,} (2016-2023); usage drop of 25%+ (or gone): {te0['drop'].mean():.1%}")


def shuffle_age(d, seed):
    r = np.random.default_rng(seed)
    parts = []
    for g in d.partition_by("posc"):
        parts.append(g.with_columns(age=pl.Series(r.permutation(g["age"].to_numpy()))))
    return pl.concat(parts)


def skill(tr, te, f):
    m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, random_state=0).fit(tr.select(f).to_numpy(), tr["drop"].to_numpy())
    p = m.predict_proba(te.select(f).to_numpy())[:, 1]
    a = roc_auc_score(te["drop"].to_numpy(), p) - 0.5
    trE, teE = tr.filter(c("n1") >= 50), te.filter(c("n1") >= 50)
    mr = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.06, random_state=0).fit(trE.select(f).to_numpy(), trE["e1"].to_numpy())
    y = teE["e1"].to_numpy()
    g = 1 - ((y - mr.predict(teE.select(f).to_numpy())) ** 2).sum() / ((y - trE["e1"].mean()) ** 2).sum()
    return a, g


# W37 first: a planted age decline on age alone is found with age in, lost with age shuffled
pl_tr = tr0.with_columns(drop=(pl.Series(rng.random(tr0.height)) < 1 / (1 + np.exp(-(tr0["age"].to_numpy() - 30) * 0.5))).cast(pl.Int64))
pl_te = te0.with_columns(drop=(pl.Series(rng.random(te0.height)) < 1 / (1 + np.exp(-(te0["age"].to_numpy() - 30) * 0.5))).cast(pl.Int64))
mA = HistGradientBoostingClassifier(max_iter=100, random_state=0).fit(pl_tr[["age"]].to_numpy(), pl_tr["drop"].to_numpy())
sa, sb = shuffle_age(pl_tr, 1), shuffle_age(pl_te, 2)
mS = HistGradientBoostingClassifier(max_iter=100, random_state=0).fit(sa[["age"]].to_numpy(), sa["drop"].to_numpy())
out(f"  W37: a planted age-only decline: AUC with age {roc_auc_score(pl_te['drop'], mA.predict_proba(pl_te[['age']].to_numpy())[:, 1]):.3f}, with age shuffled {roc_auc_score(sb['drop'], mS.predict_proba(sb[['age']].to_numpy())[:, 1]):.3f}")
full = skill(tr0, te0, feats)
noage = skill(tr0, te0, [f for f in feats if f != "age"])
shuf = [skill(shuffle_age(tr0, 10 + i), shuffle_age(te0, 50 + i), feats) for i in range(5)]
sh = np.mean(shuf, axis=0)
out(f"  usage drop: AUC over 0.5: full {full[0]:+.3f}, age shuffled {sh[0]:+.3f} (5 shuffles {min(s[0] for s in shuf):+.3f} to {max(s[0] for s in shuf):+.3f}), age left out {noage[0]:+.3f}; kept {sh[0] / full[0]:.0%} of the full model's skill")
out(f"  next season's EPA a play: error cut over the mean: full {full[1]:+.1%}, age shuffled {sh[1]:+.1%}, age left out {noage[1]:+.1%}; kept {sh[1] / full[1]:.0%}")
ages = te0["age"].to_numpy(); old = ages >= 30
out(f"  where age matters most: usage drop rate under 30 {te0.filter(c('age') < 30)['drop'].mean():.1%}, 30+ {te0.filter(c('age') >= 30)['drop'].mean():.1%}; r age with years in the league {np.corrcoef(A.drop_nulls(['age', 'yrs'])['age'], A.drop_nulls(['age', 'yrs'])['yrs'])[0, 1]:+.2f}")
held = sh[0] / full[0] < 0.2 and sh[1] / full[1] < 0.2
out(f"  H259 pass rule (shuffled keeps under 20% of the full model's skill, both targets): {'PASS' if held else 'FAIL'}")
# side: age shuffled AND years in the league and draft year left out (the proxies)
px = [f for f in feats if f not in ("yrs",)]
shp = np.mean([skill(shuffle_age(tr0, 70 + i), shuffle_age(te0, 90 + i), px) for i in range(3)], axis=0)
out(f"  side: age shuffled and years in the league left out: kept {shp[0] / full[0]:.0%} (usage drop) and {shp[1] / full[1]:.0%} (EPA)")

# ---------------------------------------------------------------- I839
out("\n== I839: the backup QB, our matched absence (F633: -3.1 points, 90% -4.7 to -1.5) against the market's move ==")
G = games().filter((c("game_type") == "REG") & c("spread_line").is_not_null()).with_columns(c("season").cast(pl.Int64))
tg = pl.concat([G.select("game_id", "season", "week", team=fr("home_team"), opp=fr("away_team"), qb="home_qb_id", sp=c("spread_line"), home=pl.lit(1.0)),
                G.select("game_id", "season", "week", team=fr("away_team"), opp=fr("home_team"), qb="away_qb_id", sp=-c("spread_line"), home=pl.lit(-1.0))])
reg = tg.group_by("team", "season", "qb").agg(k=pl.len()).sort("k", descending=True).group_by("team", "season").agg(regqb=c("qb").first())
tg = tg.join(reg, on=["team", "season"]).with_columns(backup=(c("qb") != c("regqb")))
tg = tg.join(tg.select("game_id", opp="team", obackup="backup"), on=["game_id", "opp"])
moves = []
for s in S:
    d = tg.filter(c("season") == s)
    fit = d.filter(~c("backup") & ~c("obackup") & (c("home") == 1))
    teams = sorted(set(d["team"])); ix = {t: i for i, t in enumerate(teams)}
    X = np.zeros((fit.height + 1, len(teams) + 1)); X[:fit.height, -1] = 1
    for r_, (t, o) in enumerate(zip(fit["team"], fit["opp"])):
        X[r_, ix[t]] += 1; X[r_, ix[o]] -= 1
    X[-1, :-1] = 1
    b = np.linalg.lstsq(X, np.r_[fit["sp"].to_numpy(), 0], rcond=None)[0]
    bk = d.filter(c("backup") & ~c("obackup"))
    pred = np.array([b[ix[t]] - b[ix[o]] + h * b[-1] for t, o, h in zip(bk["team"], bk["opp"], bk["home"])])
    moves += list(bk["sp"].to_numpy() - pred)
mv = np.array(moves)
bs = [rng.choice(mv, len(mv)).mean() for _ in range(4000)]
lo, hi = np.percentile(bs, [5, 95])
out(f"  {len(mv):,} backup starts (the team's QB isn't its most-started that season; the opponent's is): the spread moves {mv.mean():+.2f} points (90% {lo:+.2f} to {hi:+.2f})")
ok = abs(mv.mean() - (-3.1)) <= 1 and not (hi < -4.7 or lo > -1.5)
out(f"  I839 pass rule (ours within 1 point of the market's, intervals overlapping): {'PASS' if ok else 'FAIL'}")
# side: fill-ins only (the most-started QB started both before and after the backup game that season)
tg2 = tg.sort("team", "season", "week").with_columns(
    before=(~c("backup")).cast(pl.Int64).cum_sum().over("team", "season") - (~c("backup")).cast(pl.Int64),
    after=(~c("backup")).cast(pl.Int64).reverse().cum_sum().reverse().over("team", "season") - (~c("backup")).cast(pl.Int64))
fill = set(tg2.filter(c("backup") & (c("before") > 0) & (c("after") > 0)).select(pl.concat_str("game_id", "team")).to_series().to_list())
mv2 = []
for s in S:
    d = tg.filter(c("season") == s)
    fit = d.filter(~c("backup") & ~c("obackup") & (c("home") == 1))
    teams = sorted(set(d["team"])); ix = {t: i for i, t in enumerate(teams)}
    X = np.zeros((fit.height + 1, len(teams) + 1)); X[:fit.height, -1] = 1
    for r_, (t, o) in enumerate(zip(fit["team"], fit["opp"])):
        X[r_, ix[t]] += 1; X[r_, ix[o]] -= 1
    X[-1, :-1] = 1
    b = np.linalg.lstsq(X, np.r_[fit["sp"].to_numpy(), 0], rcond=None)[0]
    bk = d.filter(c("backup") & ~c("obackup"))
    for g_, t, o, h, sp in zip(bk["game_id"], bk["team"], bk["opp"], bk["home"], bk["sp"]):
        if g_ + t in fill: mv2.append(sp - (b[ix[t]] - b[ix[o]] + h * b[-1]))
mv2 = np.array(mv2); bs = [rng.choice(mv2, len(mv2)).mean() for _ in range(4000)]
out(f"  side, fill-ins only ({len(mv2)} starts, the regular started before and after): {mv2.mean():+.2f} points (90% {np.percentile(bs, 5):+.2f} to {np.percentile(bs, 95):+.2f})")
