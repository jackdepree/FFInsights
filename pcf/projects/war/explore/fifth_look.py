# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's fifth look (2026-12-14): knockouts (D) plus value over the actual backup (E) plus top-down (F), the
CEO's pick. The plan, technical calls and expectations were committed before this ran (247bcf3, BRIEF.md).
Scores H243-H246 and I806-I808. Carry, pooled_diff and the absence grid are copied from the fourth look.
Run from pcf/:  python projects/war/explore/fifth_look.py > projects/war/explore/fifth_look.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler

from common import FR, GROUPS, PPW, RAW, SIT, c, ci, load, out, war_v0

rng = np.random.default_rng(20261219)
pbp, plays, on = load()
W, resid = war_v0(plays, on)
names = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024)).select("gsis_id", "full_name").collect().unique("gsis_id")
ex_cols = ["game_id", "play_id", "shotgun", "qb_dropback", "pass_attempt", "sack", "rushing_yards", "run_gap", "run_location", "air_yards", "penalty", "penalty_player_id", "penalty_team",
           "passer_player_id", "receiver_player_id", "rusher_player_id"]
X_ = pl.scan_parquet(RAW + "pbp/season=*/*.parquet").filter(c("season").is_between(2016, 2024) & (c("season_type") == "REG")).select(ex_cols).collect().with_columns(c("play_id").cast(pl.Int64))
box = pl.concat([pl.scan_parquet(x).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Int64), box=c("defenders_in_box").cast(pl.Float64)).collect() for s in range(2016, 2025) for x in glob.glob(RAW + f"participation/season={s}/*.parquet")])
P = plays.select("row", "game_id", "play_id", "season", "week", "posteam", "defteam", "play_type", "epa", *SIT).join(X_, on=["game_id", "play_id"], how="left").join(box, on=["game_id", "play_id"], how="left")
P = P.with_columns([c(k).fill_null(0) for k in ("shotgun", "qb_dropback", "pass_attempt", "sack")]).with_columns(
    db=c("qb_dropback") == 1, tgt=(c("pass_attempt") == 1) & c("receiver_player_id").is_not_null() & (c("sack") == 0), run=(c("play_type") == "run") & (c("qb_dropback") == 0),
    ay=c("air_yards").fill_null(0).clip(-10, 60), gap=c("run_gap").fill_null("none"), loc=c("run_location").fill_null("none"))
P = P.with_columns(pl.col("gap").eq("end").cast(pl.Float64).alias("g_end"), pl.col("gap").eq("tackle").cast(pl.Float64).alias("g_tackle"), pl.col("gap").eq("guard").cast(pl.Float64).alias("g_guard"),
                   pl.col("loc").eq("middle").cast(pl.Float64).alias("l_mid"))
FEAT = {"db": [*SIT, "shotgun"], "tgt": [*SIT, "shotgun", "ay"], "run": [*SIT, "shotgun", "g_end", "g_tackle", "g_guard", "l_mid", "box"]}


def walk(job, ycol):
    """Each season's expected value from a linear fit on the seasons before (2016 on itself, W27)."""
    d = P.filter(c(job) & c(ycol).is_not_null()).select("row", "season", ycol, *FEAT[job])
    X = d.select([c(f).cast(pl.Float64).fill_null(c(f).cast(pl.Float64).mean()).fill_nan(0) for f in FEAT[job]]).to_numpy(); y = d[ycol].to_numpy().astype(float); s = d["season"].to_numpy()
    pr = np.zeros(len(y))
    for yr in range(2016, 2025):
        tr = s < yr if yr > 2016 else s == 2016
        sc = StandardScaler().fit(X[tr]); pr[s == yr] = LinearRegression().fit(sc.transform(X[tr]), y[tr]).predict(sc.transform(X[s == yr]))
    return pl.DataFrame({"row": d["row"], f"x_{job}_{ycol}": pr})


def carry(F, col, gap=3, lab="", quiet=False, groups=GROUPS):
    nx = F.select("pid", "side", season=c("season") - gap, v2=col, team2="team", n2="n")
    Pp = F.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).with_columns(mover=c("team") != c("team2"))
    res = {}
    for g in groups:
        q = Pp.filter(c("grp") == g)
        a, b, m = q[col].to_numpy(), q["v2"].to_numpy(), q["mover"].to_numpy()
        if len(a) < 20 or np.std(a) == 0 or np.std(b) == 0:
            res[g] = dict(r=np.nan, kept=np.nan, ok=False); continue
        rr = np.corrcoef(a, b)[0, 1]
        bs = [np.corrcoef(a[kk], b[kk])[0, 1] for kk in rng.integers(0, len(a), (500, len(a)))]
        cop = [np.corrcoef(a, q.with_columns(sh=c("v2").shuffle(seed=int(rng.integers(1e9))).over("season"))["sh"].to_numpy())[0, 1] for _ in range(19)]
        rs, rm = np.corrcoef(a[~m], b[~m])[0, 1], np.corrcoef(a[m], b[m])[0, 1]
        kept = rm / rs if rs > 0 else np.nan
        res[g] = dict(r=rr, kept=kept, ok=bool(ci(bs)[0] > 0 and rr > max(cop) and kept >= 0.5))
    if not quiet:
        out(f"  {lab}: {sum(x['ok'] for x in res.values())} of {len(groups)} | " + "; ".join(f"{g} r {x['r']:+.2f} kept {x['kept']:.0%}{'*' if x['ok'] else ''}" for g, x in res.items()))
    return res, Pp


def wcorr(x, y, w):
    return np.cov(x, y, aweights=w)[0, 1] / np.sqrt(np.cov(x, x, aweights=w)[0, 1] * np.cov(y, y, aweights=w)[0, 1])


def boot_pid(pid, f, n=1000):
    up_, inv = np.unique(pid, return_inverse=True)
    return np.array([f(np.bincount(rng.integers(0, len(up_), len(up_)), minlength=len(up_))[inv].astype(float)) for _ in range(n)])


# ================================================================ H243: the inverse twin (backs)
out("== H243: a lead back against his own top backup, rushing yards over expected a carry, same team-season ==")
R = P.filter(c("run") & c("rusher_player_id").is_not_null() & c("rushing_yards").is_not_null()).join(walk("run", "rushing_yards"), on="row")
R = R.with_columns(yoe=c("rushing_yards") - c("x_run_rushing_yards"))
bk = R.group_by("posteam", "season", "rusher_player_id").agg(n=pl.len(), yoe=c("yoe").mean()).join(on.filter(c("side") == "o").group_by("pid", "season").agg(grp=c("grp").first()), left_on=["rusher_player_id", "season"], right_on=["pid", "season"], how="left").filter(c("grp") == "RB")
bk = bk.sort("n", descending=True).with_columns(rk=c("n").rank("ordinal", descending=True).over("posteam", "season"))
pair = bk.filter(c("rk") == 1).join(bk.filter(c("rk") == 2), on=["posteam", "season"], suffix="_b").filter((c("n") >= 50) & (c("n_b") >= 50))


def h243(pr, lab, quiet=False):
    win = (pr["yoe"] > pr["yoe_b"]).to_numpy().astype(float); tm = pr["posteam"].to_numpy()
    bs = boot_pid(tm, lambda w: np.average(win, weights=w))
    if not quiet:
        out(f"  {lab}: starter higher in {win.mean():.0%} of {len(win)} team-seasons (90% {ci(bs)[0]:.0%} to {ci(bs)[1]:.0%}); starter {pr['yoe'].mean():+.2f} yards a carry, backup {pr['yoe_b'].mean():+.2f}")
    return win.mean(), ci(bs)


s243, (lo243, hi243) = h243(pair, "real")
out(f"  H243 (two thirds or more, interval above one half) -> {'holds' if s243 >= 2 / 3 and lo243 > 0.5 else 'fails'}")
diff = (pair["yoe"] - pair["yoe_b"]).to_numpy()
out(f"  the gap a carry: mean {diff.mean():+.2f} yards (90% {ci([diff[k].mean() for k in rng.integers(0, len(diff), (2000, len(diff)))])[0]:+.2f} to {ci([diff[k].mean() for k in rng.integers(0, len(diff), (2000, len(diff)))])[1]:+.2f}); by season: " +
    "; ".join(f"{s} {(q['yoe'] > q['yoe_b']).mean():.0%}" for (s,), q in sorted(pair.group_by("season"), key=lambda z: z[0])))
# W37 for H243: shuffled labels, and a planted +0.3 yards a carry on the starters
sh = [h243(pair.with_columns(u=pl.Series(rng.random(pair.height) < 0.5)).with_columns(yoe=pl.when(c("u")).then(c("yoe_b")).otherwise(c("yoe")), yoe_b=pl.when(c("u")).then(c("yoe")).otherwise(c("yoe_b"))), "", True)[0] for _ in range(50)]
out(f"  W37: labels shuffled within team-season give {np.mean(sh):.0%} (should be about 50%); with every starter's carries planted +0.3 yards: {h243(pair.with_columns(yoe=c('yoe') + 0.3), '', True)[0]:.0%}")

# ================================================================ H246: each lineman's own number
out("\n== H246: each lineman's own number, with and without his flags ==")
mu_o = plays.group_by("posteam", "season").agg(tm=c("epa").mean()).rename({"posteam": "team"})
ol = on.filter((c("side") == "o") & (c("grp") == "OL")).join(plays.select("row", "epa"), on="row").join(mu_o, on=["team", "season"]).with_columns(d=c("epa") - c("tm"))
ols = ol.group_by("pid", "season").agg(n=pl.len(), dsum=c("d").sum(), team=c("team").mode().first())
# flags from every play, "no play" included (holding and false starts are logged as no play; fixed after the first run read 0)
fl = pbp.select("game_id", "play_id", "season", "posteam", "epa").join(X_.select("game_id", "play_id", "penalty", "penalty_player_id", "penalty_team"), on=["game_id", "play_id"])
fl = fl.with_columns(c("penalty_team").replace(FR)).filter((c("penalty") == 1) & c("penalty_player_id").is_not_null() & (c("penalty_team") == c("posteam")) & c("epa").is_not_null())
flag_cost = fl["epa"].mean() - plays["epa"].mean()
olf = fl.group_by(pid="penalty_player_id", season="season").agg(flags=pl.len()).with_columns(c("season").cast(pl.Int32))
ols = ols.join(olf, on=["pid", "season"], how="left").with_columns(c("flags").fill_null(0)).with_columns(frate=c("flags") / c("n"))
ols = ols.with_columns(fpts=(c("frate") - (c("flags").sum() / c("n").sum()).over("season")) * flag_cost)
pool = []
for s in range(2016, 2025):
    q = ols.filter(c("season").is_between(s - 2, s)).group_by("pid").agg(pn=c("n").sum(), pd=c("dsum").sum())
    pool.append(q.with_columns(season=pl.lit(s, pl.Int32)))
ols = ols.join(pl.concat(pool), on=["pid", "season"], how="left").with_columns(share=c("pd") / (c("pn") + 3000))  # shrunk toward 0 (K about the second look's pooled lineman)
ols = ols.with_columns(v_no=c("share") - c("share").mean().over("season"), v_fl=c("share") - c("share").mean().over("season") + c("fpts"), grp=pl.lit("OL"), side=pl.lit("o"))
out(f"  a flag's cost {flag_cost:+.2f} EPA; flags a lineman-season: median {ols.filter(c('n') >= 400)['flags'].median():.0f}")
Cn, Pn = carry(ols, "v_no", lab="without flags", groups=["OL"])
Cf, Pf = carry(ols, "v_fl", lab="with flags", groups=["OL"])
Cx, _ = carry(ols.with_columns(fo=c("fpts")), "fo", lab="flags alone", groups=["OL"])
J = Pf.select("pid", "season", a="v_fl", b="v2").join(Pn.select("pid", "season", a2="v_no", b2="v2"), on=["pid", "season"])
a, b, a2, b2 = (J[x].to_numpy() for x in ("a", "b", "a2", "b2"))
d246 = np.corrcoef(a, b)[0, 1] - np.corrcoef(a2, b2)[0, 1]; bs = boot_pid(J["pid"].to_numpy(), lambda w: wcorr(a, b, w) - wcorr(a2, b2, w))
out(f"  repeat with flags {np.corrcoef(a, b)[0, 1]:+.3f}, without {np.corrcoef(a2, b2)[0, 1]:+.3f}; difference {d246:+.3f} (90% {ci(bs)[0]:+.3f} to {ci(bs)[1]:+.3f})")
out(f"  H246 (carries with flags, and the repeat higher, interval above zero) -> {'holds' if Cf['OL']['ok'] and ci(bs)[0] > 0 else 'fails'}")

# ================================================================ values: VOE-WAR, E (over his backup), F (top-down)
lvl = resid.with_columns(lvl=c("teamtot") / c("alln"), vbar=c("credited") / c("alln")).select("team", "season", "side", "lvl", "vbar")
V = W.select("pid", "side", "season", "team", "grp", n="plays", rate_own="rate_own", pts="pts", rate="rate", repl="repl")
V = V.join(ols.select("pid", "season", ol_r=c("v_fl")).with_columns(side=pl.lit("o")), on=["pid", "season", "side"], how="left").with_columns(
    rate_own=pl.when(c("grp") == "OL").then(c("ol_r").fill_null(0)).otherwise(c("rate_own"))).drop("ol_r")
V = V.join(lvl, on=["team", "season", "side"], how="left").with_columns(F=c("lvl") + c("rate_own") - c("vbar"))
repF = V.filter(c("n").is_between(100, 400)).group_by("season", "grp").agg(replF=c("F").quantile(0.25), replE=c("rate_own").quantile(0.25))
V = V.join(repF, on=["season", "grp"], how="left").with_columns(F_avg=(c("F") - c("F").mean().over("season", "grp")) * c("n"), F_rep=(c("F") - c("replF")) * c("n"))
# E per player-season: over the play-weighted rate of the group teammates below him in plays
tm = on.group_by("pid", "side", "season", "team").agg(nt=pl.len())
tm = tm.join(V.select("pid", "side", "season", "grp", "rate_own"), on=["pid", "side", "season"], how="left").filter(c("grp").is_not_null())
rows = []
for (t, s, sd, g), q in tm.group_by(["team", "season", "side", "grp"]):
    q = q.sort("nt", descending=True); r_ = q["rate_own"].fill_null(0).to_numpy(); n_ = q["nt"].to_numpy().astype(float)
    for i in range(len(q)):
        below = slice(i + 1, None)
        br = np.average(r_[below], weights=n_[below]) if n_[below].sum() > 0 else np.nan
        rows.append((q["pid"][i], sd, s, t, br))
BE = pl.DataFrame(rows, schema=["pid", "side", "season", "team", "brate"], orient="row").group_by("pid", "side", "season").agg(c("brate").mean())
V = V.join(BE, on=["pid", "side", "season"], how="left").with_columns(c("brate").fill_nan(None)).with_columns(c("brate").fill_null(c("replE"))).with_columns(E=(c("rate_own") - c("brate")) * c("n"))
V = V.with_columns(vc=c("rate_own") - c("rate_own").mean().over("season", "grp"), e_pp=c("E") / c("n"), f_pp=c("F") - c("F").mean().over("season", "grp"))
out("\n== Carry, s against s+3 (the first look's rule) ==")
carry(V, "vc", lab="VOE credited (the base)")
CE, _ = carry(V, "e_pp", lab="E, over his backup, a play")
CF, _ = carry(V, "f_pp", lab="F, top-down, a play")

out("\n== The 2023 board: F (top-down) in points over the average at his position and over replacement; E over his own backup ==")
for g in GROUPS:
    top = V.filter((c("season") == 2023) & (c("grp") == g) & (c("n") >= 300)).join(names, left_on="pid", right_on="gsis_id", how="left").sort("F_rep", descending=True).head(4)
    out(f"  {g}: " + "; ".join(f"{q['full_name']} ({q['team']}) {q['F_rep']:+.0f} rep / {q['F_avg']:+.0f} avg / E {q['E']:+.0f}" for q in top.iter_rows(named=True)))
neg = V.filter((c("season") == 2023) & (c("n") >= 300)).group_by("grp").agg(neg_avg=(c("F_avg") < 0).mean(), neg_rep=(c("F_rep") < 0).mean()).sort("grp")
out("  share of 300+ play players below zero: " + "; ".join(f"{q['grp']} {q['neg_avg']:.0%} (average zero) / {q['neg_rep']:.0%} (replacement zero)" for q in neg.iter_rows(named=True)))

# ================================================================ D: knockouts
out("\n== D: absences of regulars, by kind ==")
gp = on.group_by("pid", "side", "season", "team", "game_id", "week").agg(n=pl.len())
tgp = pl.concat([plays.group_by("posteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"posteam": "team"}).with_columns(side=pl.lit("o")),
                 plays.group_by("defteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))])
gp = gp.join(tgp, on=["team", "season", "game_id", "week", "side"]).with_columns(sh=c("n") / c("tp"))
reg = gp.select("pid", "side", "season", "team").unique()
grid = tgp.join(reg, on=["season", "team", "side"]).join(gp.select("pid", "side", "season", "team", "week", "sh"), on=["pid", "side", "season", "team", "week"], how="left").with_columns(c("sh").fill_null(0)).sort("pid", "side", "season", "team", "week")
grid = grid.with_columns(prior=c("sh").shift(1).rolling_mean(3).over("pid", "side", "season", "team"), ng=c("sh").shift(1).cum_count().over("pid", "side", "season", "team"),
                         prev_game=c("game_id").shift(1).over("pid", "side", "season", "team"), prev_sh=c("sh").shift(1).over("pid", "side", "season", "team"))
ab = grid.filter((c("ng") >= 3) & (c("prior") >= 0.6) & (c("sh") == 0) & (c("week") > 3) & (c("season") >= 2017))
rs = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024)).select(c("season").cast(pl.Int32), c("week").cast(pl.Int32), pid="gsis_id", status="status").collect().unique(["season", "week", "pid"])
ij = pl.concat([pl.read_parquet(x).select(c("season").cast(pl.Int32), c("game_type").cast(pl.Utf8), c("week").cast(pl.Int32), pid=c("gsis_id").cast(pl.Utf8), rep=c("report_status").cast(pl.Utf8))
                for s in range(2016, 2025) for x in glob.glob(RAW + f"injuries/season={s}/*.parquet")]).filter(c("season").is_between(2016, 2024) & (c("game_type") == "REG")).drop("game_type").unique(["season", "week", "pid"])
ab = ab.join(rs, on=["season", "week", "pid"], how="left").join(ij, on=["season", "week", "pid"], how="left").with_columns(
    kind=pl.when(c("status") == "SUS").then(pl.lit("suspension")).when(c("rep").is_in(["Out", "Doubtful"]) | c("status").is_in(["RES", "PUP"])).then(pl.lit("injury"))
    .when(c("rep") == "Questionable").then(pl.lit("late")).when(c("rep").is_null() & (c("status").is_in(["ACT", "INA"]) | c("status").is_null())).then(pl.lit("coach")).otherwise(pl.lit("other")))
ab = ab.join(V.select("pid", "side", "season", "grp"), on=["pid", "side", "season"], how="left")
out("  absences 2017-2024: " + "; ".join(f"{q['kind']} {q['len']:,}" for q in ab.group_by("kind").len().sort("len", descending=True).iter_rows(named=True)))
out("  suspensions by group: " + "; ".join(f"{q['grp']} {q['len']}" for q in ab.filter(c("kind") == "suspension").group_by("grp").len().sort("grp").iter_rows(named=True)))

# backups in the absence game: same group teammates whose share rose against their usual share in games he played
gpw = gp.select("pid", "side", "season", "team", "week", "sh")
# predicted losses use LAST season's values (as the fourth look); rookies and missing get replacement level
Vp = V.select("pid", "side", season=c("season") + 1, r_own="rate_own", r_rate="rate", r_F="F", n_prev="n")
reps = V.group_by("season", "grp").agg(repE=c("rate_own").quantile(0.25), repW=c("rate").quantile(0.25), repF=c("F").quantile(0.25)).with_columns(season=c("season") + 1)
pgames = gp.group_by("pid", "side", "season").agg(g=c("game_id").n_unique(), npl=c("n").sum())


def predicted(abx):
    """For each absence: predicted points lost a game by E (over the backups who took his plays), VOE-WAR (over replacement) and F (over replacement)."""
    A = abx.join(Vp, on=["pid", "side", "season"], how="left").join(reps, on=["season", "grp"], how="left")
    A = A.with_columns(r_own=c("r_own").fill_null(c("repE")), r_rate=c("r_rate").fill_null(c("repW")), r_F=c("r_F").fill_null(c("repF")))
    A = A.with_columns(ppg=c("prior") * c("tp"))  # his usual plays a game (share of the last 3 games times the game's plays)
    # backups: teammates of the same group, same team-season, whose share this week exceeds their season mean share by 0.1+
    mates = gpw.join(V.select("pid", "side", "season", "grp"), on=["pid", "side", "season"], how="left")
    mates = mates.with_columns(msh=c("sh").mean().over("pid", "side", "season", "team"))
    Ak = A.select("pid", "side", "season", "team", "week", "grp").with_row_index("aid")
    rise = Ak.join(mates.rename({"pid": "bid"}), on=["side", "season", "team", "week", "grp"]).filter((c("bid") != c("pid")) & (c("sh") - c("msh") > 0.1)).with_columns(w=c("sh") - c("msh"))
    rise = rise.join(Vp.select(bid="pid", side="side", season="season", b_own="r_own"), on=["bid", "side", "season"], how="left").join(reps.select("season", "grp", "repE"), on=["season", "grp"], how="left")
    rise = rise.with_columns(b_own=c("b_own").fill_null(c("repE"))).group_by("aid").agg(b_own=(c("b_own") * c("w")).sum() / c("w").sum())
    A = A.with_row_index("aid").join(rise, on="aid", how="left").with_columns(b_own=c("b_own").fill_null(c("repE")))
    return A.with_columns(pE=(c("r_own") - c("b_own")) * c("ppg"), pW=(c("r_rate") - c("repW")) * c("ppg"), pF=(c("r_F") - c("repF")) * c("ppg"))


mu = plays.group_by("season").agg(mu=c("epa").mean())
gE = pl.concat([plays.join(mu, on="season").group_by("posteam", "season", "game_id", "week").agg(e=(c("epa") - c("mu")).sum()).rename({"posteam": "team"}).with_columns(side=pl.lit("o")),
                plays.join(mu, on="season").group_by("defteam", "season", "game_id", "week").agg(e=-(c("epa") - c("mu")).sum()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))]).filter(c("season") >= 2017)
gE = gE.sort("team", "side", "season", "week").with_columns(form=c("e").shift(1).rolling_mean(3, min_samples=1).over("team", "side", "season"))
KINDS = ["injury", "suspension", "late", "coach", "other"]


def design(A, cols):
    """Game-level rows: the unit's points (less its team-season mean), the summed predicted loss per column, and form."""
    m = A.group_by("season", "team", "game_id", "side").agg([c(x).sum() for x in cols])
    g = gE.join(m, on=["season", "team", "game_id", "side"], how="left").with_columns([c(x).fill_null(0) for x in cols]).filter(c("form").is_not_null())
    g = g.with_columns([(c(x) - c(x).mean().over("season", "team", "side")).alias(x) for x in ["e", "form", *cols]])
    return g


def slopes(g, cols, nb=500):
    """Points lost per point predicted: -coef of each column, form controlled; resampled by game."""
    X = np.column_stack([g[x].to_numpy() for x in cols] + [g["form"].to_numpy()]); y = g["e"].to_numpy(); gid = g["game_id"].to_numpy()
    b0 = -np.linalg.lstsq(X, y, rcond=None)[0][:len(cols)]
    ug, inv = np.unique(gid, return_inverse=True); order = np.argsort(inv); bounds = np.searchsorted(inv[order], np.arange(len(ug) + 1))
    bs = []
    for _ in range(nb):
        kk = np.concatenate([order[bounds[q]:bounds[q + 1]] for q in rng.integers(0, len(ug), len(ug))])
        bs.append(-np.linalg.lstsq(X[kk], y[kk], rcond=None)[0][:len(cols)])
    return b0, np.array(bs)


def run_kind(ab_, fake):
    a_ = ab_.filter(c("prev_sh") > 0).with_columns(game_id=c("prev_game")) if fake else ab_
    # the fake game must be matched to the real week for the team-game join: use the previous game's own week
    if fake:
        a_ = a_.drop("week").join(gE.select("game_id", "team", "side", "week").unique(), on=["game_id", "team", "side"], how="inner")
    return predicted(a_)


A_real, A_fake = run_kind(ab, False), run_kind(ab, True)
out(f"  predicted loss a game, mean: E {A_real['pE'].mean():+.2f}, VOE-WAR {A_real['pW'].mean():+.2f}, F {A_real['pF'].mean():+.2f} points; absences with a backup found: {(A_real['b_own'] != A_real['repE']).mean():.0%}")
RES = {}
for lab, col in (("E, over his backup (I806)", "pE"), ("VOE-WAR, over replacement", "pW"), ("F, top-down over replacement (I808)", "pF")):
    gr, gf = design(A_real, [col]), design(A_fake, [col])
    b, bs = slopes(gr, [col]); bf, bsf = slopes(gf, [col])
    net = bs[:, 0] - bsf[:, 0]
    RES[col] = (b[0], bs[:, 0], bf[0], bsf[:, 0], gr)
    out(f"  {lab}: real {b[0]:+.2f} (90% {ci(bs[:, 0])[0]:+.2f} to {ci(bs[:, 0])[1]:+.2f}), fake dates {bf[0]:+.2f} ({ci(bsf[:, 0])[0]:+.2f} to {ci(bsf[:, 0])[1]:+.2f}); real minus fake {b[0] - bf[0]:+.2f} ({ci(net)[0]:+.2f} to {ci(net)[1]:+.2f})")
# W37 for D: predicted loss shuffled across absences
Ash = A_real.with_columns(pE=c("pE").shuffle(seed=7))
bsh, bssh = slopes(design(Ash, ["pE"]), ["pE"], 300)
out(f"  W37: E's predicted loss shuffled across absences: slope {bsh[0]:+.2f} (90% {ci(bssh[:, 0])[0]:+.2f} to {ci(bssh[:, 0])[1]:+.2f}); should be about zero")
# I806 also asks: E's error lower than VOE-WAR's (the same games, each with its own fitted slope and form)
gE_, gW_ = RES["pE"][4], RES["pW"][4]
def sse_by_game(g, col):
    X = np.column_stack([g[col].to_numpy(), g["form"].to_numpy()]); y = g["e"].to_numpy(); bb = np.linalg.lstsq(X, y, rcond=None)[0]
    return (y - X @ bb) ** 2
eE, eW = sse_by_game(gE_, "pE"), sse_by_game(gW_, "pW")
bsd = [1 - eE[k].sum() / eW[k].sum() for k in rng.integers(0, len(eE), (2000, len(eE)))]
out(f"  E against VOE-WAR, the unit's points a game: error {1 - eE.sum() / eW.sum():+.2%} (90% {ci(bsd)[0]:+.2%} to {ci(bsd)[1]:+.2%}) lower with E")
bE, bsE, bfE, bsfE, _ = RES["pE"]; netE = bsE - bsfE
i806 = (0.5 <= bE - bfE <= 1.5) and ci(netE)[0] > 0 and ci(bsd)[0] > 0
out(f"  I806 (E's net slope inside 0.5-1.5, interval above zero, and E's error lower) -> {'holds' if i806 else 'fails'}")
bW, bsW, bfW, bsfW, _ = RES["pW"]; bF, bsF, bfF, bsfF, _ = RES["pF"]
dd = np.abs(1 - (bsW - bsfW)) - np.abs(1 - (bsF - bsfF))
out(f"  I808: F's net slope {bF - bfF:+.2f} against VOE-WAR's {bW - bfW:+.2f}; nearer 1 by {np.abs(1 - (bW - bfW)) - np.abs(1 - (bF - bfF)):+.2f} (90% {ci(dd)[0]:+.2f} to {ci(dd)[1]:+.2f}); F carries in {sum(x['ok'] for x in CF.values())} of 8 -> "
    f"{'holds' if sum(x['ok'] for x in CF.values()) >= 6 and ci(dd)[0] > 0 else 'fails'}")

out("\n== D by kind (E's predicted loss split by the kind of absence) ==")
KC = [f"pE_{k}" for k in KINDS]
def split_kind(A):
    return A.with_columns([pl.when(c("kind") == k).then(c("pE")).otherwise(0.0).alias(f"pE_{k}") for k in KINDS])
b, bs = slopes(design(split_kind(A_real), KC), KC); bf, bsf = slopes(design(split_kind(A_fake), KC), KC)
for i, k in enumerate(KINDS):
    out(f"  {k}: real {b[i]:+.2f} (90% {ci(bs[:, i])[0]:+.2f} to {ci(bs[:, i])[1]:+.2f}), fake {bf[i]:+.2f} ({ci(bsf[:, i])[0]:+.2f} to {ci(bsf[:, i])[1]:+.2f}); net {b[i] - bf[i]:+.2f} ({ci(bs[:, i] - bsf[:, i])[0]:+.2f} to {ci(bs[:, i] - bsf[:, i])[1]:+.2f})")
# H244: injuries and suspensions pooled against late scratches, each net of its own placebo
KC2 = ["pE_is", "pE_late", "pE_rest"]
def split2(A):
    return A.with_columns(pE_is=pl.when(c("kind").is_in(["injury", "suspension"])).then(c("pE")).otherwise(0.0), pE_late=pl.when(c("kind") == "late").then(c("pE")).otherwise(0.0),
                          pE_rest=pl.when(c("kind").is_in(["coach", "other"])).then(c("pE")).otherwise(0.0))
b2_, bs2 = slopes(design(split2(A_real), KC2), KC2); bf2, bsf2 = slopes(design(split2(A_fake), KC2), KC2)
d244 = (bs2[:, 0] - bsf2[:, 0]) - (bs2[:, 1] - bsf2[:, 1])
out(f"  H244: injuries and suspensions net {b2_[0] - bf2[0]:+.2f}, late scratches net {b2_[1] - bf2[1]:+.2f}; difference {(b2_[0] - bf2[0]) - (b2_[1] - bf2[1]):+.2f} (90% {ci(d244)[0]:+.2f} to {ci(d244)[1]:+.2f}) -> {'holds' if ci(d244)[0] > 0 else 'fails'}")
i_s, i_i = KINDS.index("suspension"), KINDS.index("injury")
out(f"  I807: suspensions' fake slope {bf[i_s]:+.2f} ({ci(bsf[:, i_s])[0]:+.2f} to {ci(bsf[:, i_s])[1]:+.2f}), injuries' {bf[i_i]:+.2f} -> "
    f"{'holds' if abs(bf[i_s]) <= 0.1 and ci(bsf[:, i_s])[0] < 0 < ci(bsf[:, i_s])[1] and abs(bf[i_s]) < abs(bf[i_i]) else 'fails'}")

out("\n== D by group (E's predicted loss, all kinds) ==")
GC = [f"pE_{g}" for g in GROUPS]
def split_g(A):
    return A.with_columns([pl.when(c("grp") == g).then(c("pE")).otherwise(0.0).alias(f"pE_{g}") for g in GROUPS])
b, bs = slopes(design(split_g(A_real), GC), GC); bf, bsf = slopes(design(split_g(A_fake), GC), GC)
nby = A_real.group_by("grp").len()
for i, g in enumerate(GROUPS):
    nn = nby.filter(c("grp") == g)["len"]
    out(f"  {g} ({nn[0] if len(nn) else 0:,} absences): real {b[i]:+.2f} ({ci(bs[:, i])[0]:+.2f} to {ci(bs[:, i])[1]:+.2f}), fake {bf[i]:+.2f}; net {b[i] - bf[i]:+.2f} ({ci(bs[:, i] - bsf[:, i])[0]:+.2f} to {ci(bs[:, i] - bsf[:, i])[1]:+.2f})")

# ================================================================ H245: the form before an absence
out("\n== H245: offense's credited value a play in the 3 games before an absence, against his season without them ==")
XS = P.select("row")
for job in ("db", "tgt", "run"):
    XS = XS.join(walk(job, "epa"), on="row", how="left")
Q = P.join(XS, on="row")
cr = pl.concat([Q.filter(c("db")).select("season", "week", "game_id", pid=pl.coalesce("passer_player_id", "rusher_player_id"), res=c("epa") - c("x_db_epa")),
                Q.filter(c("tgt")).select("season", "week", "game_id", pid="receiver_player_id", res=c("epa") - c("x_tgt_epa")),
                Q.filter(c("run")).select("season", "week", "game_id", pid="rusher_player_id", res=c("epa") - c("x_run_epa"))]).filter(c("pid").is_not_null())
pg = cr.group_by("pid", "season", "week").agg(rs=c("res").sum(), k=pl.len())
abo = ab.filter((c("side") == "o") & c("grp").is_in(["QB", "RB", "WR", "TE"])).select("pid", "season", "week", "kind", "grp").with_row_index("aid")
x = abo.join(pg.rename({"week": "w"}), on=["pid", "season"]).filter(c("w") != c("week")).sort("aid", "w")
x = x.with_columns(before=(c("w") < c("week")), rk=pl.when(c("w") < c("week")).then(c("w")).otherwise(None).rank("ordinal", descending=True).over("aid"))
x = x.with_columns(near=c("before") & (c("rk") <= 3))
D5 = x.group_by("aid", "pid", "kind", "grp").agg(rn=c("rs").filter(c("near")).sum() / c("k").filter(c("near")).sum(), ro=c("rs").filter(~c("near")).sum() / c("k").filter(~c("near")).sum(),
                                                   kn=c("k").filter(c("near")).sum(), ko=c("k").filter(~c("near")).sum()).filter((c("kn") >= 20) & (c("ko") >= 40))
sdg = cr.group_by("pid", "season").agg(r=c("res").mean(), k=pl.len()).filter(c("k") >= 100).join(on.filter(c("side") == "o").group_by("pid", "season").agg(grp=c("grp").first()), on=["pid", "season"]).group_by("grp").agg(sd=c("r").std())
D5 = D5.join(sdg, on="grp").with_columns(dip=(c("rn") - c("ro")) / c("sd"))
DIP = {}
for k in KINDS:
    q = D5.filter(c("kind") == k)
    if q.height < 10:
        out(f"  {k}: {q.height} absences (too few)"); continue
    dv = q["dip"].to_numpy(); bs = boot_pid(q["pid"].to_numpy(), lambda w: np.average(dv, weights=w))
    DIP[k] = (dv.mean(), bs)
    out(f"  {k} ({q.height:,} absences): {dv.mean():+.3f} sd (90% {ci(bs)[0]:+.3f} to {ci(bs)[1]:+.3f}); {(q['rn'] - q['ro']).mean():+.3f} EPA a play")
lt, inj = DIP["late"], DIP["injury"]
dl = lt[1] - inj[1]  # independent resamples: wide, conservative
ok245 = ci(lt[1])[1] < 0 and ci(inj[1])[1] < 0 and lt[0] < inj[0]
out(f"  late minus injury {lt[0] - inj[0]:+.3f} sd (90% {ci(dl)[0]:+.3f} to {ci(dl)[1]:+.3f}); H245 (both dips below zero, the late dip larger) -> {'holds' if ok245 else 'fails'}")
out("\nDone.")

# ---------------- added after the first full run, to read the group slopes (no earlier number changes: appended last)
out("\n== Points lost per absence (a count of absent regulars by group, form controlled, net of fake dates) against E's mean prediction ==")
CC = [f"n_{g}" for g in GROUPS]
def count_g(A):
    return A.with_columns([pl.when(c("grp") == g).then(1.0).otherwise(0.0).alias(f"n_{g}") for g in GROUPS])
b, bs = slopes(design(count_g(A_real), CC), CC); bf, bsf = slopes(design(count_g(A_fake), CC), CC)
for i, g in enumerate(GROUPS):
    pm = A_real.filter(c("grp") == g)["pE"].mean()
    out(f"  {g}: an absence costs {b[i]:+.2f} points (90% {ci(bs[:, i])[0]:+.2f} to {ci(bs[:, i])[1]:+.2f}), fake {bf[i]:+.2f}; net {b[i] - bf[i]:+.2f} ({ci(bs[:, i] - bsf[:, i])[0]:+.2f} to {ci(bs[:, i] - bsf[:, i])[1]:+.2f}); E predicted {pm:+.2f}")
out("Done (extra).")

# ---------------- sensitivity, unscored (added after reading the run): the placebo's fake game may be the game he got hurt in.
# Here the fake game must be one he played in full (60%+ of the unit's plays), and the real absences are limited to the same ones.
out("\n== Sensitivity (unscored): the fake game played in full (60%+ of plays) ==")
ab_c = ab.filter(c("prev_sh") >= 0.6)
A_r2, A_f2 = predicted(ab_c), run_kind(ab_c, True)
out(f"  {ab_c.height:,} absences of {ab.height:,} keep a full previous game")
b, bs = slopes(design(count_g(A_r2), CC), CC); bf, bsf = slopes(design(count_g(A_f2), CC), CC)
for i, g in enumerate(GROUPS):
    out(f"  {g}: an absence costs {b[i]:+.2f} points ({ci(bs[:, i])[0]:+.2f} to {ci(bs[:, i])[1]:+.2f}), fake {bf[i]:+.2f}; net {b[i] - bf[i]:+.2f} ({ci(bs[:, i] - bsf[:, i])[0]:+.2f} to {ci(bs[:, i] - bsf[:, i])[1]:+.2f})")
for lab, col in (("E", "pE"), ("VOE-WAR", "pW"), ("F", "pF")):
    b, bs = slopes(design(A_r2, [col]), [col]); bf, bsf = slopes(design(A_f2, [col]), [col])
    out(f"  {lab} slope: real {b[0]:+.2f}, fake {bf[0]:+.2f}; net {b[0] - bf[0]:+.2f} ({ci(bs[:, 0] - bsf[:, 0])[0]:+.2f} to {ci(bs[:, 0] - bsf[:, 0])[1]:+.2f})")
b, bs = slopes(design(split2(A_r2), KC2), KC2); bf, bsf = slopes(design(split2(A_f2), KC2), KC2)
out(f"  H244's split: injuries and suspensions net {b[0] - bf[0]:+.2f} ({ci(bs[:, 0] - bsf[:, 0])[0]:+.2f} to {ci(bs[:, 0] - bsf[:, 0])[1]:+.2f}), late net {b[1] - bf[1]:+.2f} ({ci(bs[:, 1] - bsf[:, 1])[0]:+.2f} to {ci(bs[:, 1] - bsf[:, 1])[1]:+.2f})")
out("Done (sensitivity).")
