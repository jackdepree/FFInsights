# ruff: noqa: E501, E702, E731, I001, E402
"""known-truths, league truths (2026-12-15): I834, I835, I836, I837, I838, I840, I843, I844.
Pass rules committed before this ran (IDEAS.md, 6b6285f).
Run from pcf/:  python -u projects/known-truths/explore/league.py > projects/known-truths/explore/league.txt
"""

from pcf.core.seal import seal

seal()

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from common import LAST, c, fr, games, out, pbp, season_glob

rng = np.random.default_rng(20261215)
S = list(range(1999, LAST + 1))
P = pbp(["game_id", "play_id", "season", "week", "posteam", "defteam", "home_team", "away_team", "play_type", "pass", "rush", "shotgun", "no_huddle",
         "down", "ydstogo", "yardline_100", "score_differential", "qtr", "epa", "success", "extra_point_result", "two_point_attempt", "field_goal_result",
         "kick_distance", "penalty", "penalty_type", "penalty_team", "touchback", "kickoff_attempt", "punt_attempt", "punter_player_id",
         "sack", "interception", "fumble_lost", "qb_dropback", "yards_gained", "own_kickoff_recovery", "return_yards", "fourth_down_converted", "fourth_down_failed",
         "game_seconds_remaining", "half_seconds_remaining", "wp", "air_yards", "receiver_player_id", "rusher_player_id", "passer_player_id"])
P = P.with_columns(c("qtr").cast(pl.Int64), c("down").cast(pl.Int64), c("season").cast(pl.Int64), c("week").cast(pl.Int64))
G = games().filter(c("game_type") == "REG").with_columns(c("season").cast(pl.Int64), c("week").cast(pl.Int64))


def one_break(x):
    """Best single split of a series into two means (least squares): index of the first point after the break."""
    best, k0 = np.inf, None
    for k in range(2, len(x) - 1):
        sse = ((x[:k] - x[:k].mean()) ** 2).sum() + ((x[k:] - x[k:].mean()) ** 2).sum()
        if sse < best: best, k0 = sse, k
    return k0


# ---------------------------------------------------------------- I834, I835
out("== I834: the 2015 extra-point move, read off the kicks (no dates given) ==")
xp = P.filter(c("extra_point_result").is_not_null()).group_by("season").agg(n=pl.len(), good=(c("extra_point_result") == "good").sum()).sort("season")
two = P.filter(c("two_point_attempt") == 1).group_by("season").agg(n2=pl.len()).sort("season")
k = xp.join(two, on="season", how="left").fill_null(0).with_columns(rate=c("good") / c("n"), tr=c("n2") / (c("n2") + c("n")) * 100)
out("  " + "  ".join(f"{s}: {r:.1%}" for s, r in zip(k["season"], k["rate"])))
x = k["rate"].to_numpy(); b = one_break(x); bs = k["season"][b]
out(f"  one break, no dates: the series splits before {bs}; make rate {x[:b].mean():.1%} -> {x[b:].mean():.1%} ({(x[b:].mean() - x[:b].mean()) * 100:+.1f} points)")
out(f"  I834 pass rule (the break at 2015): {'PASS' if bs == 2015 else 'FAIL'}; 2014 -> 2015: {(x[16] - x[15]) * 100:+.1f} points")
out("\n== I835: the same move from two-point tries alone (kicks hidden) ==")
w = k.filter(c("season") >= 2005)
tr_ = w["tr"].to_numpy(); jumps = np.diff(tr_); seas = w["season"].to_numpy()[1:]
out("  tries per 100 touchdown tries: " + "  ".join(f"{s}: {v:.1f}" for s, v in zip(w["season"], tr_)))
j = int(np.argmax(jumps))
out(f"  largest one-season jump: {seas[j]} ({jumps[j]:+.1f}); 2015's jump {jumps[list(seas).index(2015)]:+.1f}; next largest: " + ", ".join(f"{seas[i]} {jumps[i]:+.1f}" for i in np.argsort(-jumps)[1:4]))
out(f"  I835 pass rule (largest jump lands at 2015): {'PASS' if seas[j] == 2015 else 'FAIL'}")
b2 = one_break(tr_); out(f"  side: one break, no dates, on the try rate: before {w['season'][b2]}")


# ---------------------------------------------------------------- I836
def home_edge(d, ycol):
    """Least squares per season: y = h + r_home - r_away; returns h."""
    teams = sorted(set(d["home_team"]) | set(d["away_team"])); ix = {t: i for i, t in enumerate(teams)}
    X = np.zeros((d.height, len(teams) + 1)); X[:, -1] = 1
    for r, (h, a) in enumerate(zip(d["home_team"], d["away_team"])):
        X[r, ix[h]] += 1; X[r, ix[a]] -= 1
    X = np.vstack([X, np.r_[np.ones(len(teams)), 0]]); y = np.r_[d[ycol].to_numpy(), 0]
    return np.linalg.lstsq(X, y, rcond=None)[0][-1]


out("\n== I836: empty stadiums at the margin and on EPA (each season's home edge, both teams' strength held fixed) ==")
pe = P.filter(c("play_type").is_in(["pass", "run"])).group_by("game_id", "posteam").agg(e=c("epa").mean())
GG = G.filter(c("result").is_not_null() & (c("location") == "Home")).join(pe.rename({"posteam": "home_team", "e": "eh"}), on=["game_id", "home_team"]).join(
    pe.rename({"posteam": "away_team", "e": "ea"}), on=["game_id", "away_team"]).with_columns(ed=c("eh") - c("ea"))
rows = []
for s in S:
    d = GG.filter(c("season") == s)
    hm, he = home_edge(d, "result"), home_edge(d, "ed")
    bm, be = [], []
    for _ in range(300):
        dd = d[rng.integers(0, d.height, d.height)]
        bm.append(home_edge(dd, "result")); be.append(home_edge(dd, "ed"))
    rows.append((s, hm, he, np.array(bm), np.array(be)))
out("  season: home edge in points (90%), in EPA a play")
for s, hm, he, bm, be in rows:
    out(f"  {s}: {hm:+.2f} ({np.percentile(bm, 5):+.2f} to {np.percentile(bm, 95):+.2f})   {he:+.3f}")
hm = np.array([r[1] for r in rows]); he = np.array([r[2] for r in rows]); i20 = S.index(2020)
ref = [S.index(s) for s in range(2010, 2020)]
dm = np.array([rows[i20][3] - np.mean([rows[i][3] for i in ref], axis=0)]).ravel()
out(f"  2020 rank (1 = lowest of {len(S)}): margin {int((hm < hm[i20]).sum()) + 1}, EPA {int((he < he[i20]).sum()) + 1}")
out(f"  2020 against 2010-2019: {hm[i20] - hm[ref].mean():+.2f} points (90% {np.percentile(dm, 5):+.2f} to {np.percentile(dm, 95):+.2f}); EPA {he[i20] - he[ref].mean():+.3f}")
out(f"  I836 pass rule (2020 lowest on both): {'PASS' if hm.argmin() == i20 and he.argmin() == i20 else 'FAIL'}")
out("  note: no neutral-site games; 2020 had some limited crowds. Elo's walk-forward history covers 2016 on only, so the season's own least-squares ratings stand in for Elo (both teams' strength held fixed).")

# ---------------------------------------------------------------- I837
out("\n== I837: empty stadiums from the flags: the away offense's pre-snap penalties ==")
PS = ["False Start", "Delay of Game"]
pen = P.filter((c("penalty") == 1) & c("penalty_type").is_in(PS) & (c("penalty_team") == c("posteam"))).group_by("game_id", "posteam").agg(n=pl.len().cast(pl.Int64))
gg = G.filter(c("location") == "Home").select("game_id", "season", "home_team", "away_team").join(pen.rename({"posteam": "home_team", "n": "nh"}), on=["game_id", "home_team"], how="left").join(
    pen.rename({"posteam": "away_team", "n": "na"}), on=["game_id", "away_team"], how="left").fill_null(0).with_columns(gap=c("na") - c("nh"))
ps = gg.group_by("season").agg(gap=c("gap").mean(), n=pl.len(), sd=c("gap").std()).sort("season")
out("  away minus home false starts and delays a game: " + "  ".join(f"{s}: {v:+.2f}" for s, v in zip(ps["season"], ps["gap"])))
gv = ps["gap"].to_numpy(); s20 = list(ps["season"]).index(2020); r10 = [list(ps["season"]).index(s) for s in range(2010, 2020)]
g20 = gg.filter(c("season") == 2020)["gap"].to_numpy(); g1019 = gg.filter(c("season").is_between(2010, 2019))["gap"].to_numpy()
bd = [rng.choice(g20, len(g20)).mean() - rng.choice(g1019, len(g1019)).mean() for _ in range(2000)]
out(f"  2020 rank (1 = smallest of {len(gv)}): {int((gv < gv[s20]).sum()) + 1}; 2020 against 2010-2019: {gv[s20] - gv[r10].mean():+.2f} a game (90% {np.percentile(bd, 5):+.2f} to {np.percentile(bd, 95):+.2f})")
out(f"  I837 pass rule (2020 smallest): {'PASS' if gv.argmin() == s20 else 'FAIL'}")

# ---------------------------------------------------------------- I838
out("\n== I838: wind on long kicks, from Open-Meteo's gusts in place of the schedule's wind ==")
from pcf.data.sources import open_meteo as om
ko = G.filter(c("gametime").is_not_null()).with_columns(
    kickoff=(c("gameday") + " " + c("gametime")).str.strptime(pl.Datetime("us"), "%Y-%m-%d %H:%M").dt.replace_time_zone("America/New_York").dt.convert_time_zone("UTC"))
arch = om.read_saved("archive", dict(zip(ko["game_id"], ko["kickoff"].to_list())))
FG = P.filter(c("field_goal_result").is_not_null() & (c("kick_distance") >= 45)).with_columns(make=(c("field_goal_result") == "made").cast(pl.Int64))
FG = FG.join(G.select("game_id", "roof", "wind"), on="game_id").filter(c("roof").is_in(["outdoors", "open"])).join(arch.select("game_id", "gust"), on="game_id", how="left")
FG = FG.drop_nulls(["wind", "gust", "kick_distance"])
out(f"  45+ yard field goals outdoors with both measures: {FG.height:,}; r schedule wind with gusts {np.corrcoef(FG['wind'].to_numpy(), FG['gust'].to_numpy())[0, 1]:+.2f}")


def wslope(d, col):
    X = np.c_[d["kick_distance"].to_numpy(), d["season"].to_numpy(), d[col].to_numpy()]
    m = LogisticRegression(C=1e6, max_iter=2000).fit(X, d["make"].to_numpy())
    p = d["make"].mean()
    return m.coef_[0][-1] * p * (1 - p) * 5 * 100  # make-rate points per 5 mph


gids = FG["game_id"].unique().to_numpy(); byg = FG.partition_by("game_id", as_dict=True)
res = {}
for col in ("wind", "gust"):
    est = wslope(FG, col); bs_ = []
    for _ in range(400):
        pick = rng.choice(gids, len(gids)); bs_.append(wslope(pl.concat([byg[(g,)] for g in pick]), col))
    res[col] = (est, *np.percentile(bs_, [5, 95]))
    out(f"  {col}: {est:+.2f} points of make rate per 5 mph (90% {res[col][1]:+.2f} to {res[col][2]:+.2f})")
ok = res["gust"][2] < 0 and res["wind"][1] <= res["gust"][0] <= res["wind"][2]
out(f"  I838 pass rule (gusts below zero, inside the schedule wind's interval): {'PASS' if ok else 'FAIL'}")

# ---------------------------------------------------------------- I840
out("\n== I840: a new play-caller changes the calls ==")
from pcf.experts.coaching_choices import data as CD
st = CD.staff().with_columns(team=fr("team"))
hc = G.filter(c("week") == 1).select(
    "season", pl.concat_list("home_team", "away_team").alias("t"), pl.concat_list("home_coach", "away_coach").alias("h")).explode("t", "h").rename({"t": "team", "h": "hc"}).with_columns(team=fr("team"))
neutral = P.filter(c("play_type").is_in(["pass", "run"]) & c("down").is_in([1, 2]) & (c("qtr") <= 3) & c("score_differential").abs().le(7) & (c("half_seconds_remaining") > 120))
pr = neutral.with_columns(team=fr("posteam")).group_by("team", "season").agg(pr=c("pass").mean(), n=pl.len())
T = pr.join(st, on=["team", "season"], how="left").join(hc, on=["team", "season"], how="left").sort("team", "season")
T = T.with_columns(pr0=c("pr").shift(1).over("team"), oc0=c("oc").shift(1).over("team"), hc0=c("hc").shift(1).over("team"), s0=c("season").shift(1).over("team"))
T = T.filter((c("s0") == c("season") - 1) & (c("season") >= 2007) & c("oc").is_not_null() & c("oc0").is_not_null() & c("hc").is_not_null() & c("hc0").is_not_null())
T = T.with_columns(new=((c("oc") != c("oc0")) | (c("hc") != c("hc0"))), mv=(c("pr") - c("pr0")).abs() * 100)
a = T.filter(c("new"))["mv"].to_numpy(); b_ = T.filter(~c("new"))["mv"].to_numpy()
bd = [rng.choice(a, len(a)).mean() - rng.choice(b_, len(b_)).mean() for _ in range(4000)]
out(f"  team-seasons 2007-2024: {len(a)} with a new head coach or coordinator, {len(b_)} without")
out(f"  neutral pass rate moved (points, absolute): new {a.mean():.2f}, same {b_.mean():.2f}; difference {a.mean() - b_.mean():+.2f} (90% {np.percentile(bd, 5):+.2f} to {np.percentile(bd, 95):+.2f})")
out(f"  I840 pass rule (interval above zero): {'PASS' if np.percentile(bd, 5) > 0 else 'FAIL'}")
out("  stand-in: who calls the plays isn't in free data; a new head coach or a new opening offensive coordinator stands in")


# ---------------------------------------------------------------- I843
def partial(y, base, x, groups, nb=1000):
    """partial r of x with y beyond base (least squares), 90% resampling groups; plus 19 shuffled copies of x."""
    def pr(yy, BB, xx):
        B1 = np.c_[np.ones(len(yy)), BB]
        ry = yy - B1 @ np.linalg.lstsq(B1, yy, rcond=None)[0]; rx = xx - B1 @ np.linalg.lstsq(B1, xx, rcond=None)[0]
        return np.corrcoef(ry, rx)[0, 1]
    est = pr(y, base, x)
    u, inv = np.unique(groups, return_inverse=True); order = np.argsort(inv); cuts = np.split(order, np.cumsum(np.bincount(inv))[:-1])
    bs = []
    for _ in range(nb):
        idx = np.concatenate([cuts[k] for k in rng.integers(0, len(u), len(u))]); bs.append(pr(y[idx], base[idx], x[idx]))
    sh = [pr(y, base, rng.permutation(x)) for _ in range(19)]
    return est, np.percentile(bs, 5), np.percentile(bs, 95), min(sh), max(sh)


out("\n== I843: three known zeros (negative controls), each through a partial r with its interval and 19 shuffled copies ==")
ok = []
# (a) jersey number on next season's EPA a touch, beside this season's
tch = P.filter(c("play_type").is_in(["pass", "run"])).with_columns(pid=pl.coalesce("receiver_player_id", "rusher_player_id")).filter(c("pid").is_not_null() & (c("passer_player_id").is_null() | (c("pid") != c("passer_player_id"))))
ps_ = tch.group_by("pid", "season").agg(e=c("epa").mean(), n=pl.len()).filter(c("n") >= 50)
ros = season_glob("rosters", S).select(c("season").cast(pl.Int64), pid="gsis_id", jn=c("jersey_number").cast(pl.Float64)).drop_nulls().unique(["pid", "season"])
J = ps_.join(ps_.select("pid", season=c("season") - 1, e1="e"), on=["pid", "season"]).join(ros, on=["pid", "season"]).drop_nulls()
r = partial(J["e1"].to_numpy(), J[["e"]].to_numpy(), J["jn"].to_numpy(), J["pid"].to_numpy())
ok.append(r[1] < 0 < r[2] and r[3] <= r[0] <= r[4])
out(f"  (a) jersey number on next season's EPA a touch ({J.height:,} player pairs): r {r[0]:+.3f} (90% {r[1]:+.3f} to {r[2]:+.3f}); shuffled band {r[3]:+.3f} to {r[4]:+.3f}")
# (b) the opposing punter's last-season gross average on a team's pass EPA a dropback, beside both teams' last-season pass EPA
pu = P.filter((c("punt_attempt") == 1) & c("punter_player_id").is_not_null() & c("kick_distance").is_not_null()).group_by("punter_player_id", "season").agg(avg=c("kick_distance").mean(), n=pl.len()).filter(c("n") >= 20)
gp = P.filter(c("punt_attempt") == 1).group_by("game_id", "posteam").agg(pp=c("punter_player_id").drop_nulls().mode().first())
db = P.filter(c("qb_dropback") == 1).group_by("game_id", "season", "posteam", "defteam").agg(e=c("epa").mean())
ts = db.group_by("posteam", "season").agg(off=c("e").mean()); td = db.group_by("defteam", "season").agg(dfn=c("e").mean())
B = db.join(gp.rename({"posteam": "defteam"}), on=["game_id", "defteam"]).join(pu.select(pp="punter_player_id", season=c("season") + 1, avg="avg"), on=["pp", "season"]).join(
    ts.with_columns(season=c("season") + 1), on=["posteam", "season"]).join(td.with_columns(season=c("season") + 1), on=["defteam", "season"]).drop_nulls()
r = partial(B["e"].to_numpy(), B[["off", "dfn"]].to_numpy(), B["avg"].to_numpy(), B["posteam"].to_numpy() + B["season"].cast(pl.String).to_numpy())
ok.append(r[1] < 0 < r[2] and r[3] <= r[0] <= r[4])
pos = season_glob("rosters", S).select(c("season").cast(pl.Int64), pid="gsis_id", pos="position").drop_nulls().unique(["pid", "season"])
J2 = J.join(pos, on=["pid", "season"]).filter(c("pos").is_in(["WR", "RB", "TE"]))
Bp = np.c_[J2["e"].to_numpy(), (J2["pos"] == "WR").cast(pl.Float64).to_numpy(), (J2["pos"] == "TE").cast(pl.Float64).to_numpy()]
r2 = partial(J2["e1"].to_numpy(), Bp, J2["jn"].to_numpy(), J2["pid"].to_numpy())
out(f"      side, with position held fixed (WR, RB, TE; {J2.height:,}): r {r2[0]:+.3f} (90% {r2[1]:+.3f} to {r2[2]:+.3f}); shuffled band {r2[3]:+.3f} to {r2[4]:+.3f}")
out(f"  (b) the opposing punter's last-season average on pass EPA a dropback ({B.height:,} team-games): r {r[0]:+.3f} (90% {r[1]:+.3f} to {r[2]:+.3f}); shuffled band {r[3]:+.3f} to {r[4]:+.3f}")
# (c) team names in alphabetical order on the margin, beside the spread
teams = sorted(set(G["home_team"])); al = {t: i for i, t in enumerate(teams)}
M = G.filter(c("result").is_not_null() & c("spread_line").is_not_null()).with_columns(ab=c("home_team").replace_strict(al, return_dtype=pl.Float64) - c("away_team").replace_strict(al, return_dtype=pl.Float64))
r = partial(M["result"].to_numpy().astype(float), M[["spread_line"]].to_numpy(), M["ab"].to_numpy(), M["game_id"].to_numpy())
ok.append(r[1] < 0 < r[2] and r[3] <= r[0] <= r[4])
out(f"  (c) alphabetical order on the margin beside the spread ({M.height:,} games): r {r[0]:+.3f} (90% {r[1]:+.3f} to {r[2]:+.3f}); shuffled band {r[3]:+.3f} to {r[4]:+.3f}")
out(f"  I843 pass rule (all three inside the interval and the shuffled band): {'PASS' if all(ok) else 'FAIL'} ({sum(ok)} of 3)")
# W37: plant a real effect in (c) and check the same test finds it
Mp = M.with_columns(result=c("result") + 0.15 * c("ab"))
r = partial(Mp["result"].to_numpy().astype(float), Mp[["spread_line"]].to_numpy(), Mp["ab"].to_numpy(), Mp["game_id"].to_numpy())
out(f"  W37: planted +0.15 points a name-step into (c): r {r[0]:+.3f} (90% {r[1]:+.3f} to {r[2]:+.3f}); shuffled band {r[3]:+.3f} to {r[4]:+.3f}")


# ---------------------------------------------------------------- I844
out("\n== I844: the hidden-date contest: 30 league weekly rates, no dates, one changepoint method ==")
pp = P.filter(c("play_type").is_in(["pass", "run"]))
ko_ = P.filter(c("kickoff_attempt") == 1)
gwk = G.filter(c("result").is_not_null()).with_columns(ot=(c("overtime") == 1).cast(pl.Float64), tie=(c("result") == 0).cast(pl.Float64), hw=(c("result") > 0).cast(pl.Float64))
W = pp.group_by("season", "week").agg(
    pass_rate=c("pass").mean(), shotgun=c("shotgun").mean(), no_huddle=c("no_huddle").mean(), epa=c("epa").mean(), success=c("success").mean(),
    sack=(c("sack") == 1).sum() / (c("qb_dropback") == 1).sum(), int_=(c("interception") == 1).sum() / (c("pass") == 1).sum(), fum=(c("fumble_lost") == 1).mean(),
    ypa=c("yards_gained").filter(c("pass") == 1).mean(), ypc=c("yards_gained").filter(c("rush") == 1).mean(), air=c("air_yards").mean(),
    fourth_go=(c("down") == 4).sum() / pl.len(), plays=pl.len())
W2 = P.group_by("season", "week").agg(
    pen=(c("penalty") == 1).mean(), fs=(c("penalty_type") == "False Start").mean(), dpi=(c("penalty_type") == "Defensive Pass Interference").mean(),
    hold=(c("penalty_type") == "Offensive Holding").mean(), rtp=(c("penalty_type") == "Roughing the Passer").mean(),
    xp=(c("extra_point_result") == "good").sum() / c("extra_point_result").is_not_null().sum(),
    two=(c("two_point_attempt") == 1).sum() / ((c("two_point_attempt") == 1).sum() + c("extra_point_result").is_not_null().sum()),
    fg=(c("field_goal_result") == "made").sum() / c("field_goal_result").is_not_null().sum(),
    fg_dist=c("kick_distance").filter(c("field_goal_result").is_not_null()).mean(),
    punts=(c("punt_attempt") == 1).sum())
W3 = ko_.group_by("season", "week").agg(tb=(c("touchback") == 1).mean(), ret=c("return_yards").filter(c("touchback") != 1).mean(), onside=(c("own_kickoff_recovery") == 1).mean(), kos=pl.len())
W4 = gwk.group_by("season", "week").agg(hw=c("hw").mean(), hm=c("result").mean(), ot=c("ot").mean(), tie=c("tie").mean(), pts=c("total").mean(), ng=pl.len())
WW = W.join(W2, on=["season", "week"]).join(W3, on=["season", "week"]).join(W4, on=["season", "week"]).sort("season", "week").with_columns(punts=c("punts") / c("ng"), plays=c("plays") / c("ng"), kos=c("kos") / c("ng"))
meas = [m for m in WW.columns if m not in ("season", "week", "ng")]
out(f"  {len(meas)} measures over {WW.height} weeks: {', '.join(meas)}")
seasons_w = WW["season"].to_numpy()


def pelt(x, beta):
    """Optimal partitioning (piecewise-constant mean), penalty beta per break; returns break indices."""
    n = len(x); cs = np.r_[0, np.cumsum(x)]; cs2 = np.r_[0, np.cumsum(x * x)]
    cost = lambda i, j: (cs2[j] - cs2[i]) - (cs[j] - cs[i]) ** 2 / (j - i)
    F = np.r_[-beta, np.full(n, np.inf)]; last = np.zeros(n + 1, int)
    for j in range(1, n + 1):
        v = [F[i] + cost(i, j) + beta for i in range(max(0, j - 400), j - 1)]
        if not v: F[j] = cost(0, j); continue
        i = int(np.argmin(v)); F[j] = v[i]; last[j] = i
    br, j = [], n
    while j > 0:
        i = last[j]
        if i > 0: br.append(i)
        j = i
    return sorted(br)


out("  touchback rate by season: " + "  ".join(f"{a}: {b:.0%}" for a, b in WW.group_by("season").agg(c("tb").mean()).sort("season").iter_rows()))
TRUE = [2011, 2015, 2016, 2017, 2018, 2020, 2021, 2023, 2024]
found = {}
for m in meas:
    x = WW[m].to_numpy().astype(float); x = np.where(np.isfinite(x), x, np.nanmean(x))
    sig = np.median(np.abs(np.diff(x))) / 0.6745 / np.sqrt(2)
    sig = sig if sig > 0 else np.std(np.diff(x)) / np.sqrt(2)  # a series mostly flat week to week (ties, onside)
    z = x / sig
    for b in pelt(z, beta=3 * np.log(len(z))):
        found.setdefault(int(seasons_w[b]), []).append(m)
fs = sorted(found)
hit = [t for t in TRUE if any(abs(f - t) <= 1 for f in fs)]
exact = [t for t in TRUE if t in fs]
false = [f for f in fs if not any(abs(f - t) <= 1 for t in TRUE)]
out("  break seasons found (measures): " + "; ".join(f"{f} ({len(found[f])}: {', '.join(found[f][:4])}{'...' if len(found[f]) > 4 else ''})" for f in fs))
out(f"  true breaks found within one season: {len(hit)} of 9 {hit}; exactly: {len(exact)} of 9 {exact}; false breaks: {len(false)} {false}")
out(f"  I844 pass rule (6+ of 9 within one season, 2 or fewer false): {'PASS' if len(hit) >= 6 and len(false) <= 2 else 'FAIL'}")
out("  caution: with breaks in 2011 and 2015-2024, 'within one season' covers 2010-2025 but for 2013; only 1999-2009 and 2013 can be false")
