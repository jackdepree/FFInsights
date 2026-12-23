"""'Is it real?' checks for H298-H303 and I1107. Not tries: no forecast or line is scored.

Reads only the scorer's search-stage input files (2013-2022) and keeps 2016-2022. Each check gives an effect, a
90% interval (whole players or weeks redrawn), 199 shuffled copies and a planted effect.
Run: python real_checks.py  -> prints and writes real_results.json
"""

import json
import os
import subprocess
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
K = ["gsis_id", "game_id"]
HERE = Path(__file__).resolve().parent


def data_dir():
    if os.environ.get("LAP2_HOME"):
        return Path(os.environ["LAP2_HOME"]) / "search"
    common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=HERE,
                            capture_output=True, text=True, check=True).stdout.strip()  # fmt: skip
    return Path(common).parent / "pcf" / "data" / "interim" / "loop_lap2" / "search"


D = data_dir()
rng = np.random.default_rng(7)
T = {n: pl.read_parquet(D / f"{n}.parquet") for n in ("rows", "plays", "stats", "snaps", "ngs", "participation", "qb_games", "pregame", "roster", "injuries")}
assert max(T["rows"]["season"].max(), T["plays"]["season"].max()) <= 2022
for n in ("plays", "stats", "snaps", "ngs", "participation", "qb_games", "pregame", "roster", "injuries"):
    if "season" in T[n].columns:
        T[n] = T[n].filter(c("season") >= 2016)
    else:
        T[n] = T[n].filter(c("gw") >= 201600)

NAMES = {"00-0030506": "Travis Kelce", "00-0019596": "Tom Brady", "00-0037740": "Garrett Wilson", "00-0036963": "Jaylen Waddle",
         "00-0036912": "DeVonta Smith", "00-0036322": "Jerry Jeudy", "00-0035659": "Terry McLaurin"}  # fmt: skip


def ols(X, y):
    A = np.column_stack([np.ones(len(y)), X])
    return np.linalg.lstsq(A, y, rcond=None)[0]


def check(X, y, cluster, shuffle_within, plant, col=0, n_boot=400, n_shuf=199):
    """Slope of y on X[:, col] (other columns held). Interval: clusters redrawn. Shuffle: that column permuted
    inside `shuffle_within`. Planted: `plant` x the column added to y, which the slope must find."""
    X = np.asarray(X, float).reshape(len(y), -1)
    y = np.asarray(y, float)
    _, inv = np.unique(cluster, return_inverse=True)
    groups = [np.flatnonzero(inv == k) for k in range(inv.max() + 1)]
    _, inv_s = np.unique(shuffle_within, return_inverse=True)
    blocks = [np.flatnonzero(inv_s == k) for k in range(inv_s.max() + 1)]

    def slope(Xa, ya):
        return float(ols(Xa, ya)[1 + col])

    boot = []
    for _ in range(n_boot):
        idx = np.concatenate([groups[k] for k in rng.integers(0, len(groups), len(groups))])
        boot.append(slope(X[idx], y[idx]))
    sh = []
    for _ in range(n_shuf):
        X2 = X.copy()
        for b in blocks:
            X2[b, col] = X[rng.permutation(b), col]
        sh.append(slope(X2, y))
    sh = np.array(sh)
    est = slope(X, y)
    lo, hi = np.quantile(boot, [0.05, 0.95])
    planted = slope(X, y + plant * X[:, col])
    return {"n": int(len(y)), "effect": est, "ci90": [float(lo), float(hi)],
            "shuffle_p": float((np.abs(sh - sh.mean()) >= abs(est - sh.mean())).mean()), "shuffle_sd": float(sh.std()),
            "plant": plant, "planted_effect": planted,
            "planted_seen": bool(abs(planted - est - plant) < 1e-6 and abs(plant) > 2 * sh.std())}  # fmt: skip


def z(v):
    v = np.asarray(v, float)
    return (v - v.mean()) / v.std()


OUT = {}


def report(key, name, res, unit):
    OUT[key] = {"name": name, "unit": unit, **res}


# ------------------------------------------------------------------ shared tables
pos = T["roster"].select("gsis_id", "season", "position").unique(["gsis_id", "season"], keep="last", maintain_order=True)
plays = T["plays"].filter(c("season_type") == "REG")
db = plays.filter(c("qb_dropback") == 1)

# targets, catches, yards per dropback on the field (participation)
part = T["participation"].select("game_id", "play_id", "season", "offense_players", "defense_man_zone_type")
on = part.join(db.select("game_id", "play_id", "posteam", rec="receiver_player_id", y=c("receiving_yards").fill_null(0)),
               on=["game_id", "play_id"], how="inner")  # fmt: skip
on = on.with_columns(gsis_id=c("offense_players").str.split(";")).explode("gsis_id").filter(c("gsis_id") != "")
on = on.with_columns(tg=(c("rec") == c("gsis_id")).fill_null(False).cast(pl.Int32))
on = on.with_columns(yy=pl.when(c("tg") == 1).then(c("y")).otherwise(0.0))

# weekly Next Gen receiving, regular season, season means per receiver
ng = T["ngs"].filter(c("ngs_rec_targets").is_not_null()).join(T["rows"].select(*K, "position", "team", "week", "season", "gw").rename({"season": "s", "gw": "g"}), on=K, how="inner")
ngr = ng.filter(c("week") <= 18)
S = ngr.group_by("gsis_id", season=c("s"), position=c("position")).agg(
    sep=(c("ngs_rec_avg_separation") * c("ngs_rec_targets")).sum() / c("ngs_rec_targets").sum(),
    dep=(c("ngs_rec_avg_intended_air_yards") * c("ngs_rec_targets")).sum() / c("ngs_rec_targets").sum(),
    games=pl.len(), team=c("team").mode().sort().first())  # fmt: skip
S = S.filter((c("games") >= 6) & c("position").is_in(["WR", "TE"]) & c("sep").is_not_null() & c("dep").is_not_null())
# separation with depth held fixed, within season and position
parts = []
for (season, p), g in S.group_by(["season", "position"], maintain_order=True):
    b = ols(g["dep"].to_numpy(), g["sep"].to_numpy())
    parts.append(g.with_columns(res=c("sep") - (b[0] + b[1] * c("dep"))))
S = pl.concat(parts).sort("season", "gsis_id")
ts = S.group_by("team", "season").agg(tsum=c("res").sum(), tn=pl.len())
S = S.join(ts, on=["team", "season"]).sort("season", "gsis_id")

# ------------------------------------------------------------------ H298: sacks and the chances receivers get
q = T["qb_games"].filter(c("gw") % 100 <= 18)
cp = plays.filter(c("cpoe").is_not_null() & c("passer_player_id").is_not_null()).group_by(gsis_id=c("passer_player_id"), season=c("season")).agg(cpoe=c("cpoe").mean())
qs = q.group_by("gsis_id", "season").agg(db=c("dropbacks").sum(), sacks=c("sacks").sum()).filter(c("db") >= 200)
qs = qs.join(cp, on=["gsis_id", "season"]).with_columns(rate=c("sacks") / c("db"))
# next season, in games the same QB started
starts = T["pregame"].select("game_id", posteam="team", gsis_id="qb_id")
g = plays.join(starts, on=["game_id", "posteam"], how="inner")
g = g.group_by("gsis_id", "season").agg(
    dropbacks=c("qb_dropback").sum(), comp=(c("complete_pass") * c("qb_dropback")).sum(),
    targets=(c("receiver_player_id").is_not_null() & (c("pass_attempt") == 1)).sum(),
    drives=pl.struct("game_id", "drive").n_unique()).filter(c("dropbacks") >= 200)  # fmt: skip
g = g.with_columns(cpd=c("comp") / c("dropbacks"), tpd=c("targets") / c("drives"))
g_qb = g
j = qs.with_columns(season=c("season") + 1).join(g, on=["gsis_id", "season"], how="inner").sort("season", "gsis_id")
X = np.column_stack([j["rate"].to_numpy() * -100, j["cpoe"].to_numpy()])  # per point of sack rate avoided
for key, col, plant, what, unit in (("H298-completions", "cpd", 0.01, "completions per dropback", "per point of last season's sack rate avoided, accuracy held"),
                                     ("H298-targets", "tpd", 0.20, "targets per drive", "per point of last season's sack rate avoided, accuracy held")):  # fmt: skip
    report(key, f"QB's sack rate last season vs {what} this season", check(X, j[col].to_numpy(), j["gsis_id"].to_numpy(), j["season"].to_numpy(), plant), unit)
brady = qs.filter(c("gsis_id") == "00-0019596").sort("season")
rank = qs.with_columns(pct=(c("rate").rank() / pl.len()).over("season")).filter(c("gsis_id") == "00-0019596").sort("season")
OUT["H298-brady"] = {"name": "Brady: sack rate and his place among QBs with 200+ dropbacks (0 = fewest)",
                     "by_season": {int(r["season"]): [round(r["rate"], 3), round(r["pct"], 2)] for r in rank.to_dicts()}}  # fmt: skip

# ------------------------------------------------------------------ H299: how much openness is the team's
prev = S.select("gsis_id", season=c("season") + 1, own="res", old="team")
j = S.join(prev, on=["gsis_id", "season"], how="inner").filter(c("team") != c("old"))
tm = S.select("team", season=c("season") + 1, gsis_id2="gsis_id", r="res")
new = j.select("gsis_id", "season", "team").join(tm, on=["team", "season"], how="inner").filter(c("gsis_id2") != c("gsis_id"))
new = new.group_by("gsis_id", "season").agg(mates_before=c("r").mean())
j = j.join(new, on=["gsis_id", "season"]).sort("season", "gsis_id")
X = np.column_stack([j["mates_before"].to_numpy(), j["own"].to_numpy()])
report("H299-team", "movers: new team's receivers' openness (year before) vs his openness after, own held", check(X, j["res"].to_numpy(), j["gsis_id"].to_numpy(), j["season"].to_numpy(), 0.30), "yards of separation per yard")
report("H299-own", "movers: his own openness the year before vs after", check(X, j["res"].to_numpy(), j["gsis_id"].to_numpy(), j["season"].to_numpy(), 0.30, col=1), "yards per yard")
kel = S.with_columns(pct=(c("res").rank() / pl.len()).over("season", "position"), mates=(c("tsum") - c("res")) / (c("tn") - 1)).filter(c("gsis_id") == "00-0030506").sort("season")
OUT["H299-kelce"] = {"name": "Kelce: depth-adjusted separation (yards), its percentile among TEs, team-mates' average",
                     "by_season": {int(r["season"]): [round(r["res"], 2), round(r["pct"], 2), round(r["mates"], 2)] for r in kel.to_dicts()}}  # fmt: skip

# ------------------------------------------------------------------ H300: open and not thrown to
R = on.group_by("gsis_id", "season").agg(dbk=pl.len(), tg=c("tg").sum(), y=c("yy").sum()).filter(c("dbk") >= 150)
R = R.with_columns(rate=c("tg") / c("dbk"), ypd=c("y") / c("dbk"))
x = S.join(R, on=["gsis_id", "season"], how="inner")
g_ = ["season", "position"]
x = x.with_columns(zsep=(c("sep") - c("sep").mean().over(g_)) / c("sep").std().over(g_),
                   zrate=(c("rate") - c("rate").mean().over(g_)) / c("rate").std().over(g_))  # fmt: skip
x = x.with_columns(gap=c("zsep") - c("zrate")).sort("season", "gsis_id")
nx = x.select("gsis_id", season=c("season") - 1, gap1="gap", rate1="rate", ypd1="ypd", zrate1="zrate", zsep1="zsep")
j = x.join(nx, on=["gsis_id", "season"], how="inner").sort("season", "gsis_id")
report("H300-repeats", "the gap (openness minus target rate, in SDs) one season vs the next", check(j["gap"].to_numpy(), j["gap1"].to_numpy(), j["gsis_id"].to_numpy(), j["season"].to_numpy(), 0.2), "SD per SD")
X = np.column_stack([j["zsep"].to_numpy(), j["zrate"].to_numpy()])
report("H300-targets-follow", "openness this season vs target rate next season, this season's rate held", check(X, j["zrate1"].to_numpy(), j["gsis_id"].to_numpy(), j["season"].to_numpy(), 0.15), "SD of target rate per SD of openness")
report("H300-yards-follow", "openness this season vs yards per dropback next season, this season's rate held", check(X, j["ypd1"].to_numpy(), j["gsis_id"].to_numpy(), j["season"].to_numpy(), 0.015), "yards per dropback per SD of openness")
named = x.with_columns(pct=(c("gap").rank() / pl.len()).over("season", "position")).filter(c("gsis_id").is_in(list(NAMES))).sort("gsis_id", "season")
OUT["H300-names"] = {"name": "the CEO's five: percentile of the gap among their position, by season (1 = most open for their targets)",
                     "by_player": {NAMES[i]: {int(r["season"]): round(r["pct"], 2) for r in g.to_dicts()} for (i,), g in named.group_by(["gsis_id"], maintain_order=True)}}  # fmt: skip

# ------------------------------------------------------------------ H301: a smaller cushion than usual, same receiver
m = ng.filter(c("position").is_in(["WR", "TE"])).select(*K, "position", "s", "g", cush="ngs_rec_avg_cushion", air="ngs_rec_avg_intended_air_yards").drop_nulls().sort("gsis_id", "g")
big = plays.filter((c("complete_pass") == 1) & (c("receiving_yards") >= 40)).group_by(gsis_id=c("receiver_player_id"), game_id=c("game_id")).agg(big=pl.lit(1.0).max())
m = m.join(big, on=K, how="left").with_columns(c("big").fill_null(0))
# his usual: the same season's other games (the depth role held fixed by comparing him with himself)
m = m.with_columns(n=pl.len().over("gsis_id", "s")).filter(c("n") >= 5)
m = m.with_columns(*[(c(v) - (c(v).sum().over("gsis_id", "s") - c(v)) / (c("n") - 1)).alias("d_" + v) for v in ("cush", "air", "big")]).sort("g", "gsis_id")
X = -m["d_cush"].to_numpy()  # per yard closer than his usual
ws = (m["gsis_id"] + "_" + m["s"].cast(pl.String)).to_numpy()
report("H301-depth", "cushion smaller than his usual vs depth of his targets (same game)", check(X, m["d_air"].to_numpy(), m["g"].to_numpy(), ws, 0.3), "air yards per yard closer")
report("H301-huge", "cushion smaller than his usual vs chance of a 40+ yard catch (same game)", check(X, m["d_big"].to_numpy(), m["g"].to_numpy(), ws, 0.01), "chance per yard closer")

# ------------------------------------------------------------------ H302: expected yards from separation, and the gap
feats = ["ngs_rec_avg_separation", "ngs_rec_avg_cushion", "ngs_rec_avg_intended_air_yards", "ngs_rec_targets"]
n = ng.select("gsis_id", "s", "g", "ngs_rec_yards", *feats).drop_nulls().sort("g", "gsis_id")
out = []
for season in sorted(n["s"].unique().to_list())[1:]:
    tr, here = n.filter(c("s") < season), n.filter(c("s") == season)
    b = ols(tr.select(feats).to_numpy().astype(float), tr["ngs_rec_yards"].to_numpy().astype(float))
    out.append(here.with_columns(exp=pl.Series(b[0] + here.select(feats).to_numpy().astype(float) @ b[1:])))
e = pl.concat(out).with_columns(gap=c("ngs_rec_yards") - c("exp")).sort("gsis_id", "g")
e = e.with_columns(*[c(v).shift(1).rolling_mean(8, min_samples=4).over("gsis_id").alias(v + "8") for v in ("ngs_rec_yards", "exp", "gap")]).drop_nulls(["exp8", "gap8", "ngs_rec_yards8"])
e = e.filter(c("s") >= 2019).sort("g", "gsis_id")
# past yards = expected + gap, so: with past yards held, does the split of it matter?
X = np.column_stack([e["exp8"].to_numpy(), e["ngs_rec_yards8"].to_numpy()])
report("H302-split", "next game's yards on expected yards (last 8), real yards held: does the split matter", check(X, e["ngs_rec_yards"].to_numpy(), e["g"].to_numpy(), e["g"].to_numpy(), 0.15), "yards per expected yard, over real yards")

# ------------------------------------------------------------------ H303: lost snaps, kept efficiency
games = T["pregame"].select("game_id", "team", "season", "gw").sort("team", "gw").with_columns(no=pl.int_range(pl.len()).over("team", "season"))
ro = T["roster"].select("gsis_id", "game_id", "team").unique(["gsis_id", "game_id"], keep="last", maintain_order=True)
s = T["snaps"].filter(c("offense_snaps") > 0).select("gsis_id", "game_id", "gw", "season", "offense_snaps", "offense_pct")
s = s.join(ro, on=K).join(games.select("game_id", "team", "no"), on=["game_id", "team"]).join(T["stats"].select("gsis_id", "game_id", "targets", "receiving_yards"), on=K, how="left")
s = s.join(pos, on=["gsis_id", "season"]).filter(c("position").is_in(["WR", "TE", "RB"])).with_columns(c("targets").fill_null(0), c("receiving_yards").fill_null(0)).sort("gsis_id", "gw")
hurt = T["injuries"].filter(c("report_status").is_in(["Out", "Doubtful"]) | (c("practice_status").str.starts_with("Did Not") & ~c("practice_primary_injury").fill_null("").str.to_lowercase().str.contains("not injury"))).select("gsis_id", "gw")
hurt = set(zip(hurt["gsis_id"].to_list(), hurt["gw"].to_list()))
events = []
for (pid, season), g in s.group_by(["gsis_id", "season"], maintain_order=True):
    pct, sn, tg, yd = [g[v].to_numpy().astype(float) for v in ("offense_pct", "offense_snaps", "targets", "receiving_yards")]
    no, gw = g["no"].to_numpy(), g["gw"].to_numpy()
    last_event = -10
    for i in range(6, len(pct) - 2):  # games i-2..i are the last three; at least 4 before them
        a = slice(max(0, i - 10), i - 2)
        b = slice(i - 2, i + 1)
        p8, p3 = pct[a].mean(), pct[b].mean()
        if p8 - p3 < 0.15 or i - last_event < 4 or tg[b].sum() + tg[a].sum() == 0:
            continue
        last_event = i
        kept = (tg[b].sum() / sn[b].sum() >= tg[a].sum() / sn[a].sum() or yd[b].sum() / sn[b].sum() >= yd[a].sum() / sn[a].sum()) and tg[b].sum() > 0
        # injury return: a missed team game inside the window, or an injury report around it
        back = bool((np.diff(no[a.start: i + 1]) != 1).any() or any((pid, int(w) - k) in hurt for w in gw[b] for k in (0, 1)))
        regain3 = (pct[i + 1: i + 4].mean() - p3) / (p8 - p3)
        regain_all = (pct[i + 1:].mean() - p3) / (p8 - p3)
        events.append((pid, season, float(kept), back, p8 - p3, p3, regain3, regain_all))
ev = pl.DataFrame(events, schema=["gsis_id", "season", "kept", "back", "drop", "now", "regain3", "regain_all"], orient="row")
ok = ev.filter(~c("back")).sort("season", "gsis_id")
X = np.column_stack([ok["kept"].to_numpy(), ok["drop"].to_numpy(), ok["now"].to_numpy()])
for key, col, what in (("H303-next3", "regain3", "over the next 3 games"), ("H303-rest", "regain_all", "over the rest of the season")):
    report(key, f"share of the lost snaps won back {what}: kept efficiency or target share, minus didn't (drop and level held)",
           check(X, ok[col].to_numpy(), ok["gsis_id"].to_numpy(), ok["season"].to_numpy(), 0.10), "share of the drop")  # fmt: skip
OUT["H303-counts"] = {"name": "events: mean share of the drop won back (next 3 games; rest of season)",
                      "groups": {f"{'injury return' if r['back'] else 'not injury'}, {'kept' if r['kept'] else 'did not keep'}": [r["n"], round(r["a"], 3), round(r["b"], 3)]
                                 for r in ev.group_by("back", "kept").agg(n=pl.len(), a=c("regain3").mean(), b=c("regain_all").mean()).sort("back", "kept").to_dicts()}}  # fmt: skip

# ------------------------------------------------------------------ I1107: a zone soft spot that is the player's
zc = on.filter(c("defense_man_zone_type").is_in(["MAN_COVERAGE", "ZONE_COVERAGE"])).with_columns(zone=c("defense_man_zone_type") == "ZONE_COVERAGE")
g = zc.group_by("gsis_id", "season", "zone").agg(n=pl.len(), y=c("yy").sum())
zz = g.filter(c("zone")).select("gsis_id", "season", zn="n", zy="y").join(g.filter(~c("zone")).select("gsis_id", "season", mn="n", my="y"), on=["gsis_id", "season"])
zz = zz.filter((c("zn") >= 100) & (c("mn") >= 100)).join(pos, on=["gsis_id", "season"]).filter(c("position").is_in(["WR", "TE"]))
zz = zz.with_columns(zr=c("zy") / c("zn"), mr=c("my") / c("mn"), team_n=c("zn"))
zz = zz.with_columns(zr=c("zr") - c("zr").mean().over("season", "position"), mr=c("mr") - c("mr").mean().over("season", "position")).sort("season", "gsis_id")
team = on.group_by("gsis_id", "season").agg(team=c("posteam").mode().sort().first())
zz = zz.join(team, on=["gsis_id", "season"])
nx = zz.select("gsis_id", season=c("season") - 1, zr1="zr", team1="team")
j = zz.join(nx, on=["gsis_id", "season"], how="inner").sort("season", "gsis_id")
X = np.column_stack([j["zr"].to_numpy(), j["mr"].to_numpy()])
report("I1107-repeats", "zone yards per dropback vs next season's, man figure held", check(X, j["zr1"].to_numpy(), j["gsis_id"].to_numpy(), j["season"].to_numpy(), 0.15), "yards per yard")
mv = j.filter(c("team") != c("team1"))
report("I1107-movers", "the same, receivers who changed teams", check(np.column_stack([mv["zr"].to_numpy(), mv["mr"].to_numpy()]), mv["zr1"].to_numpy(), mv["gsis_id"].to_numpy(), mv["season"].to_numpy(), 0.30), "yards per yard")
kz = zz.with_columns(pz=(c("zr").rank() / pl.len()).over("season", "position"), pm=(c("mr").rank() / pl.len()).over("season", "position")).filter(c("gsis_id") == "00-0030506").sort("season")
OUT["I1107-kelce"] = {"name": "Kelce: percentile among TEs of zone and of man yards per dropback",
                      "by_season": {int(r["season"]): [round(r["pz"], 2), round(r["pm"], 2)] for r in kz.to_dicts()}}  # fmt: skip

(HERE / "real_results.json").write_text(json.dumps(OUT, indent=1), encoding="utf-8")
for k, v in OUT.items():
    print(k, "|", v["name"])
    if "effect" in v:
        print(f"   n={v['n']} effect {v['effect']:+.4f} 90% [{v['ci90'][0]:+.4f}, {v['ci90'][1]:+.4f}] shuffle sd {v['shuffle_sd']:.4f} p {v['shuffle_p']:.3f} | plant {v['plant']} -> {v['planted_effect']:+.4f} seen={v['planted_seen']} ({v['unit']})")
    else:
        print("  ", {a: b for a, b in v.items() if a != "name"})
print("\n#### EXTRA")
# I1107: is there a zone-only trait? the difference zone minus man, season to season; and overall rate
dz=(j["zr"]-j["mr"]).to_numpy()
mr1=zz.select("gsis_id",season=c("season")-1,mr1="mr"); jj=j.join(mr1,on=["gsis_id","season"]).sort("season","gsis_id")
a=(jj["zr"]-jj["mr"]).to_numpy(); b=(jj["zr1"]-jj["mr1"]).to_numpy()
print("zone minus man, repeat:",check(a,b,jj["gsis_id"].to_numpy(),jj["season"].to_numpy(),0.3))
print("man -> next zone, man -> next man r:",np.corrcoef(jj["mr"],jj["zr1"])[0,1],np.corrcoef(jj["mr"],jj["mr1"])[0,1],"zone->zone",np.corrcoef(jj["zr"],jj["zr1"])[0,1],"zone->next man",np.corrcoef(jj["zr"],jj["mr1"])[0,1])
# H298: beyond arithmetic
g2=g_qb.with_columns(cpa=c("comp")/c("targets"))
sk=q.group_by("gsis_id","season").agg(sr=c("sacks").sum()/c("dropbacks").sum())
k=qs.with_columns(season=c("season")+1).join(g2,on=["gsis_id","season"]).join(sk,on=["gsis_id","season"]).sort("season","gsis_id")
X=np.column_stack([k["rate"].to_numpy()*-100,k["cpoe"].to_numpy()])
print("sack rate avoided -> next season sack rate avoided:",check(X,k["sr"].to_numpy()*-100,k["gsis_id"].to_numpy(),k["season"].to_numpy(),.2))
print("sack rate avoided -> completions per target:",check(X,k["cpa"].to_numpy(),k["gsis_id"].to_numpy(),k["season"].to_numpy(),.01))
# yards receivers get per dropback
