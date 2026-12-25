"""The strategy chat's own recount of 13 of the 30 answers, written from RULES.md, without score.py's code."""
import glob, sys
import numpy as np, pandas as pd
R = sys.argv[1] + "/raw/nflverse/"
def load(t, cols):
    out = []
    for y in range(2016, 2025):
        fs = glob.glob(f"{R}{t}/season={y}/*.parquet")
        if fs: out.append(pd.concat([pd.read_parquet(f, columns=cols) for f in fs]).assign(season=y))
    return pd.concat(out, ignore_index=True)
FIX = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
p = load("pbp", ["game_id", "play_id", "season_type", "week", "posteam", "defteam", "down", "ydstogo", "yards_gained", "success", "first_down_rush", "rush_touchdown", "run_location", "run_gap", "rush_attempt", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt", "rusher_player_id", "shotgun", "play_type", "xpass", "fixed_drive"])
p = p[p.season_type == "REG"].copy()
for c in ("posteam", "defteam"): p[c] = p[c].replace(FIX)
ro = load("weekly_rosters", ["gsis_id", "pfr_id", "position", "depth_chart_position", "weight", "week", "team"])
pos = ro.dropna(subset=["gsis_id", "position"]).groupby(["season", "gsis_id", "position"]).size().reset_index(name="n").sort_values(["n", "position"], ascending=[False, True]).drop_duplicates(["season", "gsis_id"])
p = p.merge(pos[["season", "gsis_id", "position"]].rename(columns={"gsis_id": "rusher_player_id"}), "left", on=["season", "rusher_player_id"])
nt = p.two_point_attempt != 1
p["dr"] = (p.rush_attempt == 1) & (p.qb_scramble != 1) & (p.qb_kneel != 1) & nt & p.rusher_player_id.notna()
p["back"] = p.dr & p.position.isin(["RB", "FB"])
p["stuff"] = (p.yards_gained <= 0).astype(float); p["ten"] = (p.yards_gained >= 10).astype(float)
p["conv"] = ((p.first_down_rush == 1) | (p.rush_touchdown == 1)).astype(float)
p["inside"] = (p.run_location == "middle") | (p.run_gap == "guard")
p["db"] = pd.cut(p.ydstogo, [0, 1, 2, 3, 6, 9, 10, 99], labels=False)
def strat(d, a, m, by):
    g = d.assign(a=a).groupby(by + ["a"])[m].agg(["mean", "size"]).unstack("a").dropna()
    w = g[("size", True)]; return float(((g[("mean", True)] - g[("mean", False)]) * w).sum() / w.sum())
b = p[p.back]; S = ["season", "down", "db"]; out = {}
d = b[b.down <= 3]; out[2] = strat(d, d.shotgun == 1, "yards_gained", S)
g = b.assign(X=b.yards_gained.clip(upper=10), Y=(b.yards_gained - 10).clip(lower=0)).groupby(["season", "posteam"])[["X", "Y"]].mean()
g = g - g.groupby("season").transform("mean"); out[4] = float(g.Y.var() - g.X.var())
s = p[p.play_type.isin(["run", "pass"]) & nt & (p.qb_kneel != 1) & (p.qb_spike != 1) & p.down.notna()].sort_values(["game_id", "play_id"])
prev = s.groupby(["game_id", "posteam", "fixed_drive"])[["back", "yards_gained"]].shift()
s = s.assign(A=(prev.back == True) & (prev.yards_gained >= 10), v=s.dr.astype(float) - 1 + s.xpass)
d = s[(s.down == 1) & (s.ydstogo == 10) & s.xpass.notna()]; out[6] = strat(d, d.A, "v", ["season"])
d = p[(p.back | (p.dr & (p.position == "WR"))) & p.down.notna()]; out[10] = strat(d, d.position == "WR", "success", S)
f = load("ftn_charting", ["nflverse_game_id", "nflverse_play_id", "is_qb_sneak", "is_motion"]).drop(columns="season").rename(columns={"nflverse_game_id": "game_id", "nflverse_play_id": "play_id"})
q = p[p.season >= 2022].merge(f, on=["game_id", "play_id"]); t = q[q.down.isin([3, 4]) & (q.ydstogo == 1)]
out[12] = float(t[t.dr & (t.is_qb_sneak == True)].conv.mean() - t[t.back & (t.is_qb_sneak == False)].conv.mean())
d = q[q.back & q.down.notna()]; out[18] = strat(d, d.is_motion == True, "success", S)
sc = load("snap_counts", ["game_id", "game_type", "week", "team", "position", "pfr_player_id", "offense_snaps", "defense_snaps"])
sc = sc[sc.game_type == "REG"].copy(); sc["team"] = sc.team.replace(FIX); ro["team"] = ro.team.replace(FIX)
rw = ro.dropna(subset=["pfr_id", "weight"])
wk = rw.drop_duplicates(["season", "week", "pfr_id"])[["season", "week", "pfr_id", "weight"]]
yr = rw.groupby(["season", "pfr_id"]).weight.agg(lambda x: x.mode().iloc[0]).reset_index(name="wy")
sc = sc.rename(columns={"pfr_player_id": "pfr_id"}).merge(wk, "left", on=["season", "week", "pfr_id"]).merge(yr, "left", on=["season", "pfr_id"])
sc["w"] = sc.weight.fillna(sc.wy)
def weight(ps, col, n, side, m):
    x = sc[sc.position.isin(ps) & (sc[col] > 0)].sort_values(["game_id", "team", col, "pfr_id"], ascending=[True, True, False, True]).groupby(["season", "game_id", "team"]).head(n)
    k = x.groupby(["season", "game_id", "team"]).w.agg(["size", "count", "mean"]).reset_index(); k = k[(k["size"] == n) & (k["count"] == n)]
    k["third"] = k.groupby("season")["mean"].transform(lambda v: pd.qcut(v.rank(method="first"), 3, labels=False))
    d = b[b.inside].merge(k[["game_id", "team", "third"]], left_on=["game_id", side], right_on=["game_id", "team"]); d = d[d.third != 1]
    return strat(d, d.third == 0, m, ["season"])
out[14] = weight(["DT", "NT"], "defense_snaps", 2, "defteam", "yards_gained")
out[24] = weight(["T", "G", "C"], "offense_snaps", 5, "posteam", "stuff")
gm = pd.read_parquet(R + "schedules/games.parquet"); gm = gm[gm.season.between(2016, 2024) & (gm.game_type == "REG")]
st = pd.concat([gm[["game_id", "season", f"{h}_team", f"{h}_qb_id"]].set_axis(["game_id", "season", "posteam", "qb"], axis=1) for h in ("home", "away")]); st["posteam"] = st.posteam.replace(FIX)
c = st.groupby(["season", "posteam", "qb"]).size().reset_index(name="n"); c["mx"] = c.groupby(["season", "posteam"]).n.transform("max")
c = c[(c.n == c.mx) & (c.n >= 8)]; c = c[~c.duplicated(["season", "posteam"], keep=False)]
d = b.merge(st.drop(columns="season"), on=["game_id", "posteam"]).merge(c[["season", "posteam", "qb"]].rename(columns={"qb": "usual"}), on=["season", "posteam"])
u = d.assign(bk=d.qb != d.usual).groupby(["season", "posteam", "bk"]).stuff.agg(["mean", "size"]).unstack().dropna()
na, nb = u[("size", True)], u[("size", False)]
for nm, w in (("19 (backup carries as weight)", na), ("19 (harmonic weight)", na * nb / (na + nb))): out[nm] = float(((u[("mean", True)] - u[("mean", False)]) * w).sum() / w.sum())
d = p[p.back].sort_values(["game_id", "rusher_player_id", "play_id"]); gk = d.groupby(["game_id", "rusher_player_id"]); d = d.assign(k=gk.cumcount() + 1, n=gk.play_id.transform("size")); d = d[d.n >= 16]
out[25] = float(d[d.k >= 16].yards_gained.mean() - d[d.k <= 10].yards_gained.mean())
d = b[(b.run_gap == "end") | b.inside]; out[26] = strat(d, d.run_gap == "end", "ten", ["season"])
d = b[b.down.isin([3, 4]) & (b.ydstogo == 1)]; out[30] = strat(d, d.shotgun == 0, "conv", ["season"])
import json, subprocess
res = json.loads(subprocess.run(["git", "show", "claude/run-exam-1d35da:pcf/projects/maps/run/exam/answers/results.json"], capture_output=True, text=True, encoding="utf-8").stdout)
for k, v in out.items(): print(k, f"mine {v:+.4f}  theirs {res[str(k).split()[0]]['D']:+.4f}  {res[str(k).split()[0]]['verdict']}")
