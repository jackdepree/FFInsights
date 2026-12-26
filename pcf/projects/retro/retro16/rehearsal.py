# ruff: noqa: E501
"""Retro 16's rehearsal: three findings much else leans on, rebuilt from raw play-by-play in new code."""
import glob, os
import numpy as np, polars as pl
c = pl.col; B = os.environ["PCF_DATA_DIR"]
fs = [f for f in sorted(glob.glob(B + "/raw/**/pbp/season=*/*.parquet", recursive=True)) if 2009 <= int(f.replace("\\", "/").split("season=")[1][:4]) <= 2024]
x = pl.concat([pl.read_parquet(f, columns=["game_id", "season", "week", "season_type", "posteam", "home_team", "away_team", "home_score", "away_score", "receiver_player_id", "rusher_player_id", "passer_player_id", "qb_dropback", "yards_gained", "pass_attempt", "rush_attempt", "qb_scramble", "sack"]) for f in fs], how="vertical_relaxed").filter(c("season_type") == "REG")
rng = np.random.default_rng(16)
def r(a, b, lab):
    a, b = np.asarray(a, float), np.asarray(b, float); n = len(a); j = rng.integers(0, n, (2000, n)); z = [np.corrcoef(a[i], b[i])[0, 1] for i in j]
    print(f"  {lab}: r {np.corrcoef(a, b)[0, 1]:+.2f} (90% {np.percentile(z, 5):+.2f} to {np.percentile(z, 95):+.2f}), {n} pairs")
t = x.filter(c("receiver_player_id").is_not_null() & (c("pass_attempt") == 1))
tm = t.group_by("game_id", "season", "posteam").agg(T=pl.len())
p = t.group_by("season", "posteam", "game_id", id="receiver_player_id").agg(t=pl.len(), y=c("yards_gained").sum()).join(tm, on=["game_id", "season", "posteam"])
s = p.group_by("season", "posteam", "id").agg(t=c("t").sum(), y=c("y").sum(), T=c("T").sum()).with_columns(sh=c("t") / c("T"), ypt=c("y") / c("t")).filter(c("t") >= 40).sort("t", descending=True).unique(["season", "id"], keep="first", maintain_order=True)
j = s.join(s.with_columns(season=c("season") - 1), on=["season", "id"], suffix="2")
print("F1. Does target share travel, and yards a target?")
for lab, m in (("stayed", c("posteam") == c("posteam2")), ("moved", c("posteam") != c("posteam2"))):
    q = j.filter(m); r(q["sh"], q["sh2"], lab + ", target share"); r(q["ypt"], q["ypt2"], lab + ", yards a target")
print("F15. Does yards a carry repeat?")
k = x.filter((c("rush_attempt") == 1) & c("rusher_player_id").is_not_null() & (c("qb_scramble") == 0)).group_by("season", id="rusher_player_id").agg(n=pl.len(), ypc=c("yards_gained").mean()).filter(c("n") >= 100)
j = k.join(k.with_columns(season=c("season") - 1), on=["season", "id"], suffix="2"); r(j["ypc"], j["ypc2"], "yards a carry"); r(j["n"], j["n2"], "carries")
print("F633 and axiom 9. A team's points with its usual quarterback out, same team and season, opponent's average allowed taken off")
g = x.group_by("game_id", "season").agg(h=c("home_team").first(), a=c("away_team").first(), hs=c("home_score").first(), as_=c("away_score").first())
long = pl.concat([g.select("game_id", "season", team="h", opp="a", pts="hs"), g.select("game_id", "season", team="a", opp="h", pts="as_")])
st = x.filter((c("qb_dropback") == 1) & c("passer_player_id").is_not_null()).group_by("game_id", "season", "posteam", id="passer_player_id").agg(n=pl.len()).sort("n", descending=True).unique(["game_id", "posteam"], keep="first", maintain_order=True)
use = st.group_by("season", "posteam", "id").agg(gm=pl.len()).sort("gm", descending=True).unique(["season", "posteam"], keep="first", maintain_order=True)
d = long.join(st.select("game_id", team="posteam", id="id"), on=["game_id", "team"]).join(use.select("season", "gm", team="posteam", main="id"), on=["season", "team"]).filter(c("gm") >= 9)
al = long.group_by("opp", "season").agg(P=c("pts").sum(), N=pl.len()); d = d.join(al, on=["opp", "season"]).with_columns(adj=c("pts") - (c("P") - c("pts")) / (c("N") - 1), out=c("id") != c("main"))
w = d.group_by("team", "season").agg(o=c("adj").filter(c("out")).mean(), i=c("adj").filter(~c("out")).mean(), n=c("out").sum()).drop_nulls("o")
v = (w["o"] - w["i"]).to_numpy(); n = w["n"].to_numpy(); z = [np.average(v[i], weights=n[i]) for i in rng.integers(0, len(v), (3000, len(v)))]
print(f"  {np.average(v, weights=n):+.1f} points a game (90% {np.percentile(z, 5):+.1f} to {np.percentile(z, 95):+.1f}), {n.sum()} games, {len(v)} team-seasons")
print("Axiom 1 attacked: does efficiency travel once depth of target is out of it? (wideouts and tight ends by depth, 6+ air yards)")
ay = pl.concat([pl.read_parquet(f, columns=["season", "season_type", "receiver_player_id", "posteam", "air_yards", "yards_gained", "pass_attempt"]) for f in fs], how="vertical_relaxed").filter((c("season_type") == "REG") & c("receiver_player_id").is_not_null() & c("air_yards").is_not_null() & (c("pass_attempt") == 1))
bins = ay.with_columns(b=c("air_yards").clip(-5, 40)).group_by("season", "b").agg(e=c("yards_gained").mean())
q = ay.with_columns(b=c("air_yards").clip(-5, 40)).join(bins, on=["season", "b"]).group_by("season", "posteam", id="receiver_player_id").agg(n=pl.len(), d=c("air_yards").mean(), oe=(c("yards_gained") - c("e")).mean()).filter((c("n") >= 40) & (c("d") >= 6)).sort("n", descending=True).unique(["season", "id"], keep="first", maintain_order=True)
j = q.join(q.with_columns(season=c("season") - 1), on=["season", "id"], suffix="2")
for lab, m in (("stayed", c("posteam") == c("posteam2")), ("moved", c("posteam") != c("posteam2"))):
    w = j.filter(m); r(w["d"], w["d2"], lab + ", depth"); r(w["oe"], w["oe2"], lab + ", yards a target beyond his depth")
