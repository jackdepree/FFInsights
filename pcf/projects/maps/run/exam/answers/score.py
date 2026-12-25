"""Decides the 30 run-exam claims by the rules in ../RULES.md. Writes results.json and ANSWERS.md beside itself."""

import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

pa.set_cpu_count(4)
pa.set_io_thread_count(4)

HERE = Path(__file__).resolve().parent
RAW = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse"
SEASONS = list(range(2016, 2025))
TEAM = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
TS = ["season", "team"]


def load(name, cols=None, seasons=SEASONS):
    return pd.concat(
        [pd.read_parquet(RAW / name / f"season={y}", columns=cols).assign(season=y) for y in seasons],
        ignore_index=True,
    )


def mapteam(df, *cols):
    for c in cols:
        df[c] = df[c].replace(TEAM)
    return df


def bins(y):
    return pd.cut(y, [0, 1, 2, 3, 6, 9, 10, 999], labels=["1", "2", "3", "4-6", "7-9", "10", "11+"]).astype(str)


def stratum(df, cols):
    return df[cols].astype(str).agg("|".join, axis=1) if len(cols) > 1 else df[cols[0]].astype(str)


# ---------- data ----------
p = load("pbp", [
    "game_id", "play_id", "season_type", "week", "posteam", "defteam", "play_type", "rush_attempt", "qb_scramble",
    "qb_kneel", "qb_spike", "two_point_attempt", "down", "ydstogo", "yardline_100", "qtr", "shotgun",
    "run_location", "run_gap", "rusher_player_id", "receiver_player_id", "pass_attempt", "sack", "yards_gained",
    "success", "first_down_rush", "rush_touchdown", "xpass", "fixed_drive"])
p = mapteam(p[p.season_type == "REG"].copy(), "posteam", "defteam")
p["team"] = p.posteam
p["dr"] = ((p.rush_attempt == 1) & (p.qb_scramble != 1) & (p.qb_kneel != 1) & (p.two_point_attempt != 1)
           & p.rusher_player_id.notna())

ro = load("weekly_rosters", ["week", "game_type", "team", "gsis_id", "pfr_id", "position",
                             "depth_chart_position", "weight", "rookie_year"])
ro = ro[ro.game_type == "REG"].copy()


def modal(df, keys, col):
    c = df.dropna(subset=[col]).groupby(keys + [col]).size().reset_index(name="n")
    c = c.sort_values(keys + ["n", col], ascending=[True] * len(keys) + [False, True])
    return c.drop_duplicates(keys).set_index(keys)[col]


POS = modal(ro.dropna(subset=["gsis_id"]), ["season", "gsis_id"], "position")
P2G = ro.dropna(subset=["gsis_id", "pfr_id"]).groupby(["season", "pfr_id"]).gsis_id.first()
BACKS = set(POS[POS.isin(["RB", "FB"])].index)
WRS = set(POS[POS == "WR"].index)

dr = p[p.dr].copy()
dr["rpos"] = POS.reindex(pd.MultiIndex.from_frame(dr[["season", "rusher_player_id"]])).values
dr["back"] = dr.rpos.isin(["RB", "FB"])
dr["inside"] = (dr.run_location == "middle") | (dr.run_gap == "guard")
dr["outside"] = dr.run_gap.isin(["tackle", "end"])
dr["yds"] = dr.yards_gained.astype(float)
dr["stuff"] = (dr.yds <= 0).astype(float)
dr["succ"] = (dr.success == 1).astype(float)
dr["conv"] = ((dr.first_down_rush == 1) | (dr.rush_touchdown == 1)).astype(float)
dr["ten"] = (dr.yds >= 10).astype(float)
br = dr[dr.back].copy()

snap = p[p.play_type.isin(["run", "pass"]) & (p.two_point_attempt != 1) & (p.qb_kneel != 1)
         & (p.qb_spike != 1) & p.down.notna()].copy()
snap["ind"] = snap.dr.astype(float)
snap["roe"] = snap.ind - (1 - snap.xpass)

part = load("participation", ["nflverse_game_id", "play_id", "offense_personnel", "defense_personnel",
                              "defenders_in_box", "offense_players"]).rename(columns={"nflverse_game_id": "game_id"})
part = part.drop(columns="season").drop_duplicates(["game_id", "play_id"])

sc = load("snap_counts", ["game_type", "week", "team", "pfr_player_id", "position", "offense_snaps",
                          "offense_pct", "defense_snaps", "defense_pct"])
sc = mapteam(sc[(sc.game_type == "REG") & sc.pfr_player_id.notna()].copy(), "team")

games = pd.read_parquet(RAW / "schedules" / "games.parquet")
games = games[(games.game_type == "REG") & games.season.isin(SEASONS)].copy()
mapteam(games, "home_team", "away_team")
tg = pd.concat([games[["season", "week", f"{s}_team", f"{s}_qb_id", f"{s}_coach"]]
                .set_axis(["season", "week", "team", "qb", "coach"], axis=1) for s in ("home", "away")])
tg = tg.sort_values(["season", "team", "week"]).reset_index(drop=True)


# ---------- missing regulars ----------
def regulars(side, threshold):
    """Every (team-game from the 5th on, regular going into it): whether he is out, and his position then."""
    col = f"{side}_pct"
    out = []
    for (s, t), x in sc.groupby(TS):
        weeks = sorted(x.week.unique())
        x = x.sort_values("week")
        share = x.pivot_table(index="pfr_player_id", columns="week", values=col, aggfunc="max").reindex(columns=weeks).fillna(0)
        hist = {pid: list(zip(g.week, g.position)) for pid, g in x.groupby("pfr_player_id")}
        for i in range(4, len(weeks)):
            prev = weeks[i - 4:i]
            reg = share[(share[prev] >= threshold).sum(axis=1) >= 3]
            for pid in reg.index:
                pos = [q for w, q in hist[pid] if w in prev]
                counts = {q: pos.count(q) for q in pos}
                best = max(counts.values())
                chosen = [q for q in pos if counts[q] == best][-1]
                out.append((s, t, weeks[i], pid, chosen, share.at[pid, weeks[i]] == 0, tuple(prev)))
    return pd.DataFrame(out, columns=["season", "team", "week", "pfr", "pos", "out", "prev"])


def eligible_games():
    g = sc[["season", "team", "week"]].drop_duplicates().sort_values(["season", "team", "week"])
    return g[g.groupby(TS).cumcount() >= 4]


GAMES5 = eligible_games()


def out_counts(reg):
    n = reg[reg.out].groupby(["season", "team", "week"]).size()
    g = GAMES5.copy()
    g["nout"] = n.reindex(pd.MultiIndex.from_frame(g[["season", "team", "week"]])).fillna(0).values
    return g


OFF = {t: regulars("offense", t) for t in (0.5, 0.6, 0.75)}
DEF = {t: regulars("defense", t) for t in (0.5, 0.7)}


def flag(g, without, full):
    g = g.copy()
    g["grp"] = np.where(without, "A", np.where(full, "B", ""))
    return g[g.grp != ""][["season", "team", "week", "grp"]]


# ---------- statistics ----------
rng_seed = 1
NBOOT = 2000


def draws(n):
    rng = np.random.default_rng(rng_seed)
    return rng.multinomial(n, np.full(n, 1 / n), size=NBOOT).astype(float)


def interval(x):
    x = x[np.isfinite(x)]
    return [float(np.quantile(x, 0.05)), float(np.quantile(x, 0.95))]


def pair(rows, unit, value="v", denom=None):
    """rows: unit columns (incl. season, team), grp in {A,B}, value (and denom for a ratio of sums)."""
    r = rows.copy()
    r["_d"] = 1.0 if denom is None else r[denom].astype(float)
    a = r.groupby(unit + ["grp"])[[value, "_d"]].sum().unstack("grp").dropna()
    w = a[("_d", "A")]
    diff = a[(value, "A")] / w - a[(value, "B")] / a[("_d", "B")]
    u = pd.DataFrame({"num": w * diff, "den": w}).groupby(level=["season", "team"]).sum()
    W = draws(len(u))
    boot = (W @ u.num.values) / (W @ u.den.values)
    d = float(u.num.sum() / u.den.sum())
    return d, interval(boot), {"units": int(len(a)), "rows_A": int(w.sum()), "rows_B": int(a[("_d", "B")].sum())}


def strat(rows, strata, value="v", ts=("season", "team")):
    r = rows.copy()
    r["_s"] = stratum(r, strata)
    r["_t"] = stratum(r, list(ts))
    agg = r.groupby(["_t", "_s", "grp"])[value].agg(["sum", "count"])
    tid = {t: i for i, t in enumerate(sorted(r._t.unique()))}
    sid = {s: i for i, s in enumerate(sorted(r._s.unique()))}
    mats = {}
    for g in "AB":
        S, N = np.zeros((len(tid), len(sid))), np.zeros((len(tid), len(sid)))
        x = agg.xs(g, level="grp")
        i = [tid[t] for t, _ in x.index]
        j = [sid[s] for _, s in x.index]
        S[i, j], N[i, j] = x["sum"].values, x["count"].values
        mats[g] = (S, N)

    def stat(W):
        SA, NA = W @ mats["A"][0], W @ mats["A"][1]
        SB, NB = W @ mats["B"][0], W @ mats["B"][1]
        ok = (NA >= 5) & (NB >= 5)
        diff = np.where(ok, SA / np.maximum(NA, 1) - SB / np.maximum(NB, 1), 0.0)
        wt = np.where(ok, NA, 0.0)
        return (diff * wt).sum(axis=1) / wt.sum(axis=1), wt

    d, wt = stat(np.ones((1, len(tid))))
    boot, _ = stat(draws(len(tid)))
    NB = mats["B"][1].sum(axis=0)
    return float(d[0]), interval(boot), {"rows_A": int((r.grp == "A").sum()), "rows_B": int((r.grp == "B").sum()),
                                         "rows_A_used": int(wt.sum()), "rows_B_used": int(NB[wt[0] > 0].sum())}


RES = {}


def decide(k, kind, d, ci, info, thr, op, minimum_ok, fail=0.0, limit=0.05):
    """op: 'ge' D>=thr, 'gt' D>thr, 'le' D<=thr."""
    res = {"type": kind, "D": d, "rule": {"ge": ">=", "gt": ">", "le": "<="}[op] + f" {thr}", "interval90": ci,
           "rows": info, "join_fail": round(float(fail), 4)}
    if not minimum_ok:
        res["verdict"], res["why"] = "DROPPED", "a minimum count in the rule is not met"
    elif fail > limit:
        res["verdict"], res["why"] = "DROPPED", f"more than {limit:.0%} of the rows needing a join or parsed field fail it"
    else:
        yes = {"ge": d >= thr, "gt": d > thr, "le": d <= thr}[op]
        res["verdict"] = "TRUE" if yes else "FALSE"
        res["close"] = bool(ci[0] <= thr <= ci[1])
    RES[k] = res


def on_games(rows, grp, teamcol="team"):
    g = grp.rename(columns={"team": teamcol})
    out = rows.merge(g, on=["season", teamcol, "week"])
    if teamcol != "team":
        out["team"] = out[teamcol]
    return out


# ---------- claim 1 ----------
dc = load("depth_charts", ["club_code", "week", "game_type", "gsis_id", "depth_position", "depth_team"])
dc = dc[(dc.game_type == "REG") & (dc.depth_team.astype(str) == "1") & dc.depth_position.isin(["LT", "RT"])]
DCH = {k: list(zip(g.week.astype(int), g.depth_position)) for k, g in dc.groupby(["season", "gsis_id"])}


def side_before(season, pfr, week):
    gid = P2G.get((season, pfr))
    pos = [q for w, q in DCH.get((season, gid), []) if w < week]
    if not pos:
        return None
    n = {q: pos.count(q) for q in sorted(set(pos))}
    return max(n, key=n.get)[0]


t = OFF[0.6]
tout = t[(t.pos == "T") & t.out].copy()
tout["side"] = [side_before(r.season, r.pfr, r.week) for r in tout.itertuples()]
fail1 = tout.side.isna().mean()
g1 = tout.groupby(["season", "team", "week"]).side.agg(lambda s: "drop" if s.isna().any() or s.nunique() != 1 else s.iloc[0])
g1 = g1.reset_index()
g1 = g1[g1.side != "drop"]
full = out_counts(t[t.pos == "T"])
full = full[full.nout == 0]
rows = dr[dr.run_location.notna()]
parts = []
for s, name in (("L", "left"), ("R", "right")):
    grp = pd.concat([g1[g1.side == s][["season", "team", "week"]].assign(grp="A"),
                     full[["season", "team", "week"]].assign(grp="B")])
    x = on_games(rows, grp)
    x["v"] = ((x.run_location == name) & x.outside).astype(float)
    parts.append(x[["season", "team", "week", "grp", "v"]].assign(side=s))
x = pd.concat(parts)
d, ci, info = pair(x, ["season", "team", "side"])
info["without_games"] = int(len(x[x.grp == "A"][["season", "team", "week"]].drop_duplicates()))
decide(1, "cause", d, ci, info, -0.02, "le", info["units"] >= 50 and info["without_games"] >= 200, fail1, 0.20)

# ---------- claim 2 ----------
x = br[br.down.isin([1, 2, 3]) & br.shotgun.notna()].copy()
x["grp"] = np.where(x.shotgun == 1, "A", "B")
x["bin"] = bins(x.ydstogo)
d, ci, info = strat(x, ["season", "down", "bin"], "yds")
decide(2, "size", d, ci, info, 0.4, "gt", min(info["rows_A"], info["rows_B"]) >= 5000)

# ---------- claim 3 ----------
qbdr = dr.groupby(["season", "team", "week", "rusher_player_id"]).size()
st = tg.dropna(subset=["qb"]).copy()
st["n"] = qbdr.reindex(pd.MultiIndex.from_frame(st[["season", "team", "week", "qb"]])).fillna(0).values
q = st.groupby(["season", "team", "qb"]).n.agg(["mean", "count"]).reset_index()
q["cls"] = np.where((q["count"] >= 2) & (q["mean"] >= 3.0), "A", np.where((q["count"] >= 2) & (q["mean"] <= 2.0), "B", ""))
q = q[q.cls != ""]
both = q.groupby(TS).cls.nunique()
both = both[both == 2].index
grp = st.merge(q[["season", "team", "qb", "cls"]], on=["season", "team", "qb"]).rename(columns={"cls": "grp"})
grp = grp.set_index(TS).loc[lambda z: z.index.isin(both)].reset_index()
x = on_games(br, grp[["season", "team", "week", "grp"]])
d, ci, info = pair(x.assign(v=x.yds), TS)
info["starts_A"], info["starts_B"] = int((grp.grp == "A").sum()), int((grp.grp == "B").sum())
decide(3, "cause", d, ci, info, 0.3, "ge", info["units"] >= 15)

# ---------- claim 4 ----------
x = br.assign(X=np.minimum(br.yds, 10), Y=np.maximum(br.yds - 10, 0)).groupby(TS)[["X", "Y"]].mean().reset_index()
sid = pd.factorize(x.season)[0]
M = np.eye(sid.max() + 1)[sid]


def vdiff(W):
    res = []
    for w in W:
        out = []
        for col in ("Y", "X"):
            v = x[col].values
            mean = (M.T @ (w * v)) / np.maximum(M.T @ w, 1)
            r = v - mean[sid]
            r = r - (w * r).sum() / w.sum()
            out.append((w * r * r).sum() / (w.sum() - 1))
        res.append(out)
    return np.array(res)


vy, vx = vdiff(np.ones((1, len(x))))[0]
b = vdiff(draws(len(x)))
decide(4, "neither", float(vy - vx), interval(b[:, 0] - b[:, 1]),
       {"team_seasons": int(len(x)), "back_runs": int(len(br)), "var_Y": float(vy), "var_X": float(vx)},
       0, "gt", len(x) >= 250)

# ---------- claims 5, 17, 27 (defense) ----------
for k, positions, thr, rows, col, cut, minu, ming in (
        (5, ["DT", "NT"], 0.5, br[br.inside], "yds", 0.3, 50, 120),
        (17, ["LB", "ILB", "MLB"], 0.7, dr, "succ", 0.02, 50, 150),
        (27, ["FS", "SS", "S"], 0.7, br, "ten", 0.015, 50, 150)):
    reg = DEF[thr]
    g = out_counts(reg[reg.pos.isin(positions)])
    x = on_games(rows.drop(columns="team"), flag(g, g.nout >= 1, g.nout == 0), "defteam")
    d, ci, info = pair(x.assign(v=x[col]), TS)
    info["without_games"] = int(len(x[x.grp == "A"][["season", "team", "week"]].drop_duplicates()))
    decide(k, "cause", d, ci, info, cut, "ge", info["units"] >= minu and info["without_games"] >= ming)

# ---------- claim 6 ----------
x = snap.sort_values(["game_id", "play_id"]).copy()
x["long"] = (x.dr & x.rusher_player_id.notna()
             & pd.Series(list(zip(x.season, x.rusher_player_id)), index=x.index).isin(BACKS)
             & (x.yards_gained >= 10)).astype(float)
prev = x.groupby(["game_id", "posteam"])[["long", "fixed_drive"]].shift()
x["grp"] = np.where((prev.long == 1) & (prev.fixed_drive == x.fixed_drive), "A", "B")
x = x[(x.down == 1) & (x.ydstogo == 10) & x.xpass.notna()]
d, ci, info = strat(x, ["season"], "roe")
decide(6, "size", d, ci, info, 0.03, "gt", info["rows_A"] >= 2000)

# ---------- claim 7 ----------
n = br.groupby(["season", "team", "rusher_player_id", "week"]).size().rename("n").reset_index()
order = tg[["season", "team", "week"]].copy()
order["i"] = order.groupby(TS).cumcount()
n = n.merge(order, on=["season", "team", "week"])
heavy = n[n.n >= 22][["season", "team", "rusher_player_id", "i"]].assign(i=lambda z: z.i + 1, after=True)
n = n.merge(heavy, on=["season", "team", "rusher_player_id", "i"], how="left")
n["after"] = n.after.eq(True)
n["grp"] = np.where(n.after, "A", np.where(n.n < 22, "B", ""))
x = br.merge(n[n.grp != ""][["season", "team", "rusher_player_id", "week", "grp"]],
             on=["season", "team", "rusher_player_id", "week"])
d, ci, info = pair(x.assign(v=x.yds), ["season", "team", "rusher_player_id"])
used = x.groupby(["season", "team", "rusher_player_id"]).grp.nunique()
used = used[used == 2].index
info["after_games"] = int(n[n.after & n.set_index(["season", "team", "rusher_player_id"]).index.isin(used)].shape[0])
decide(7, "cause", d, ci, info, -0.2, "le", info["units"] >= 60 and info["after_games"] >= 200)

# ---------- participation joins ----------
brp = br.merge(part, on=["game_id", "play_id"], how="left")


def count(s, labels):
    if not isinstance(s, str):
        return np.nan
    return sum(int(n) for n, lab in re.findall(r"(\d+) ([A-Z]+)", s) if lab in labels)


# ---------- claim 8 ----------
x = brp.copy()
x["box"] = x.defenders_in_box.where(x.defenders_in_box > 0)
x["dp"] = x.defense_personnel.where(x.defense_personnel.fillna("") != "")
fail = (x.box.isna() | (x.box.between(5, 9) & x.dp.isna())).mean()
x = x[x.box.between(5, 9) & x.dp.notna()].copy()
x["db"] = [count(s, {"DB", "CB", "FS", "SS", "S"}) for s in x.dp]
x["grp"] = np.where(x.db >= 5, "A", "B")
d, ci, info = strat(x, ["season", "box"], "yds")
decide(8, "size", d, ci, info, 0.3, "gt", min(info["rows_A"], info["rows_B"]) >= 5000, fail)

# ---------- claims 9 and 29: regulars with target averages ----------
tgt = p[(p.pass_attempt == 1) & (p.sack != 1) & p.receiver_player_id.notna()].groupby(
    ["season", "week", "receiver_player_id"]).size().to_dict()


def with_targets(reg):
    reg = reg.copy()
    gid = [P2G.get((s, f)) for s, f in zip(reg.season, reg.pfr)]
    reg["avg"] = [np.nan if g is None else sum(tgt.get((s, w, g), 0) for w in prev) / 4
                  for s, g, prev in zip(reg.season, gid, reg.prev)]
    return reg


te = with_targets(OFF[0.5][OFF[0.5].pos == "TE"])
fail9 = te.avg.isna().mean()
anyte = out_counts(te)
block = out_counts(te[te.avg <= 4])
block["full"] = anyte.nout.values == 0
x = on_games(br[br.outside], flag(block, block.nout >= 1, block.full))
d, ci, info = pair(x.assign(v=x.yds), TS)
info["without_games"] = int(len(x[x.grp == "A"][["season", "team", "week"]].drop_duplicates()))
decide(9, "cause", d, ci, info, -0.5, "le", info["units"] >= 40 and info["without_games"] >= 80, fail9)

# ---------- claim 10 ----------
x = dr[dr.rpos.isin(["WR", "RB", "FB"]) & dr.down.notna()].copy()
x["grp"] = np.where(x.rpos == "WR", "A", "B")
x["bin"] = bins(x.ydstogo)
d, ci, info = strat(x, ["season", "down", "bin"], "succ")
decide(10, "neither", d, ci, info, 0, "gt", info["rows_A_used"] >= 1000)

# ---------- claim 11 ----------
reg = OFF[0.6]
g = out_counts(reg[reg.pos.isin(["G", "C"])])
x = on_games(br, flag(g, g.nout >= 1, g.nout == 0))
d, ci, info = pair(x.assign(v=x.stuff), TS)
info["without_games"] = int(len(x[x.grp == "A"][["season", "team", "week"]].drop_duplicates()))
decide(11, "cause", d, ci, info, 0.015, "ge", info["units"] >= 50 and info["without_games"] >= 300)

# ---------- claims 12 and 18 (FTN) ----------
ftn = load("ftn_charting", ["nflverse_game_id", "nflverse_play_id", "is_qb_sneak", "is_motion"], range(2022, 2025))
ftn = ftn.rename(columns={"nflverse_game_id": "game_id", "nflverse_play_id": "play_id"}).drop(columns="season")
ftn = ftn.drop_duplicates(["game_id", "play_id"])
f = dr[dr.season >= 2022].merge(ftn, on=["game_id", "play_id"], how="left")

x = f[f.down.isin([3, 4]) & (f.ydstogo == 1)]
fail = x.is_qb_sneak.isna().mean()
x = x[x.is_qb_sneak.notna()].copy()
sneak = x.is_qb_sneak.astype(bool)
x["grp"] = np.where(sneak, "A", np.where(x.back, "B", ""))
x = x[x.grp != ""].assign(one="all")
d, ci, info = strat(x, ["one"], "conv")
decide(12, "size", d, ci, info, 0.15, "gt", min(info["rows_A"], info["rows_B"]) >= 200, fail)

x = f[f.back & f.down.isin([1, 2, 3, 4])]
fail = x.is_motion.isna().mean()
x = x[x.is_motion.notna()].copy()
x["grp"] = np.where(x.is_motion.astype(bool), "A", "B")
x["bin"] = bins(x.ydstogo)
d, ci, info = strat(x, ["season", "down", "bin"], "succ")
decide(18, "size", d, ci, info, 0.03, "gt", min(info["rows_A"], info["rows_B"]) >= 3000, fail)

# ---------- claim 13 ----------
x = br[br.run_location.notna() & ((br.run_location == "middle") | br.run_gap.notna())].copy()
x["spot"] = np.where(x.run_location == "middle", "middle", x.run_location + "-" + x.run_gap.fillna(""))
share = x.groupby(TS)["spot"].value_counts(normalize=True).unstack(fill_value=0)
rec = []
for team, g in tg.groupby("team"):
    for y in range(2017, 2025):
        a, b_ = g[g.season == y - 1], g[g.season == y]
        if a.empty or b_.empty:
            continue
        if b_.coach.iloc[0] != a.coach.iloc[-1]:
            cls = "new"
        elif pd.concat([a.coach, b_.coach]).nunique() == 1:
            cls = "kept"
        else:
            continue
        rec.append((y, team, cls, 0.5 * np.abs(share.loc[(y, team)] - share.loc[(y - 1, team)]).sum()))
c = pd.DataFrame(rec, columns=["season", "team", "cls", "chg"])
new, kept = (c.cls == "new").values, (c.cls == "kept").values
W = draws(len(c))
boot = (W[:, new] @ c.chg[new].values) / W[:, new].sum(1) - (W[:, kept] @ c.chg[kept].values) / W[:, kept].sum(1)
decide(13, "cause", float(c.chg[new].mean() - c.chg[kept].mean()), interval(boot),
       {"new": int(new.sum()), "kept": int(kept.sum())}, 0.015, "ge", new.sum() >= 30 and kept.sum() >= 100)

# ---------- claims 14 and 24 (weight) ----------
w = ro.dropna(subset=["pfr_id", "weight"])
wk = w.groupby(["season", "week", "pfr_id"]).weight.first()
sm = modal(w, ["season", "pfr_id"], "weight")


def weights(df):
    a = wk.reindex(pd.MultiIndex.from_frame(df[["season", "week", "pfr_player_id"]])).values
    b_ = sm.reindex(pd.MultiIndex.from_frame(df[["season", "pfr_player_id"]])).values
    return np.where(pd.isna(a), b_, a).astype(float)


def thirds(positions, col, n):
    s = sc[sc.position.isin(positions) & (sc[col] > 0)]
    s = s.sort_values(["season", "week", "team", col, "pfr_player_id"], ascending=[True, True, True, False, True])
    s = s.groupby(["season", "week", "team"]).head(n).copy()
    s["wt"] = weights(s)
    g = s.groupby(["season", "week", "team"]).wt.agg(["mean", "count", "size"]).reset_index()
    total = len(sc[["season", "week", "team"]].drop_duplicates())
    complete = g[(g["count"] == n)].copy()
    # share of team-games with enough players but a weight missing
    fail = ((g["size"] == n) & (g["count"] < n)).sum() / max((g["size"] == n).sum(), 1)
    r = complete.groupby("season")["mean"].rank(method="first")
    size = complete.groupby("season")["mean"].transform("size")
    complete["third"] = np.ceil(3 * r / size).astype(int)
    return complete, float(fail), total


g, fail, _ = thirds(["DT", "NT"], "defense_snaps", 2)
g = g[g.third != 2].assign(grp=lambda z: np.where(z.third == 1, "A", "B"))
x = on_games(br[br.inside].drop(columns="team"), g[["season", "team", "week", "grp"]], "defteam")
d, ci, info = strat(x, ["season"], "yds")
decide(14, "size", d, ci, info, 0.3, "gt", min(info["rows_A"], info["rows_B"]) >= 5000, fail)

g, fail, _ = thirds(["T", "G", "C"], "offense_snaps", 5)
g = g[g.third != 2].assign(grp=lambda z: np.where(z.third == 1, "A", "B"))
x = on_games(br[br.inside], g[["season", "team", "week", "grp"]])
d, ci, info = strat(x, ["season"], "stuff")
decide(24, "size", d, ci, info, 0.015, "gt", min(info["rows_A"], info["rows_B"]) >= 5000, fail)

# ---------- claim 15 ----------
reg = OFF[0.5]
gsis = [P2G.get((s, f_)) for s, f_ in zip(reg.season, reg.pfr)]
isback = np.array([(s, g_) in BACKS for s, g_ in zip(reg.season, gsis)])
rbpos = reg.pos.isin(["RB", "FB", "HB"]).values
unmatched = np.array([g_ is None for g_ in gsis])
fail = (unmatched & rbpos).sum() / max(rbpos.sum(), 1)
g = out_counts(reg[isback])
x = on_games(snap[snap.xpass.notna()], flag(g, g.nout >= 1, g.nout == 0))
d, ci, info = pair(x.assign(v=x.roe), TS)
info["without_games"] = int(len(x[x.grp == "A"][["season", "team", "week"]].drop_duplicates()))
decide(15, "cause", d, ci, info, -0.02, "le", info["units"] >= 50 and info["without_games"] >= 100, fail)

# ---------- claim 16 ----------
ngs = pd.read_parquet(RAW / "ngs_rushing" / "ngs_rushing.parquet",
                      columns=["season", "season_type", "week", "player_gsis_id", "avg_time_to_los"])
ngs = ngs[ngs.season.isin(SEASONS) & (ngs.week == 0) & (ngs.season_type == "REG")].dropna()
ngs = ngs[[(s, g_) in BACKS for s, g_ in zip(ngs.season, ngs.player_gsis_id)]].copy()
ngs = ngs.sort_values(["season", "avg_time_to_los", "player_gsis_id"])
r = ngs.groupby("season").avg_time_to_los.rank(method="first")
ngs["third"] = np.ceil(3 * r / ngs.groupby("season").avg_time_to_los.transform("size")).astype(int)
s3 = ngs[ngs.third != 2].assign(grp=lambda z: np.where(z.third == 3, "A", "B"))
x = br.merge(s3[["season", "player_gsis_id", "grp"]].rename(columns={"player_gsis_id": "rusher_player_id"}),
             on=["season", "rusher_player_id"])
d, ci, info = strat(x, ["season"], "stuff")
info["player_seasons"] = int(len(ngs))
decide(16, "neither", d, ci, info, 0.015, "ge", len(ngs) >= 300)

# ---------- claims 19 and 23 (backup QB) ----------
c_ = st.groupby(["season", "team", "qb"]).size().rename("n").reset_index()
top = c_[c_.n == c_.groupby(TS).n.transform("max")]
top = top[~top.duplicated(TS, keep=False) & (top.n >= 8)][["season", "team", "qb"]].rename(columns={"qb": "usual"})
m = st.merge(top, on=TS)
m["grp"] = np.where(m.qb == m.usual, "B", "A")
gq = m[["season", "team", "week", "grp"]]
x = on_games(br, gq)
d, ci, info = pair(x.assign(v=x.stuff), TS)
both = m.groupby(TS).grp.nunique()
mb = m.set_index(TS).loc[lambda z: z.index.isin(both[both == 2].index)]
info["backup_games"] = int((mb.grp == "A").sum())
decide(19, "cause", d, ci, info, 0.015, "ge", info["units"] >= 80 and info["backup_games"] >= 300)

x = on_games(snap[(snap.down == 1) & (snap.ydstogo == 10) & (snap.qtr <= 2)], gq)
x = x.merge(part[["game_id", "play_id", "defenders_in_box"]], on=["game_id", "play_id"], how="left")
x["v"] = x.defenders_in_box.where(x.defenders_in_box > 0)
fail = x.v.isna().mean()
x = x.dropna(subset=["v"])
d, ci, info = pair(x, TS)
info["backup_games"] = int(len(x[(x.grp == "A")][["season", "team", "week"]].drop_duplicates()))
decide(23, "cause", d, ci, info, 0.1, "ge", info["units"] >= 80 and info["backup_games"] >= 300, fail)

# ---------- claim 20 ----------
x = brp[brp.yardline_100 <= 3].copy()
x["op"] = x.offense_personnel.where(x.offense_personnel.fillna("") != "")
fail = x.op.isna().mean()
x = x.dropna(subset=["op"])
te_n = np.array([count(s, {"TE"}) for s in x.op])
bk = np.array([count(s, {"RB", "FB"}) for s in x.op])
wr = np.array([count(s, {"WR"}) for s in x.op])
ol = np.array([(count(s, {"OL"}) if " OL" in s else 5) if y <= 2022 else count(s, {"C", "G", "T", "OL"})
               for s, y in zip(x.op, x.season)])
heavy_ = (te_n >= 3) | (ol >= 6)
x["grp"] = np.where(heavy_, "A", np.where((bk == 1) & (te_n == 1) & (wr == 3), "B", ""))
x = x[x.grp != ""].copy()
x["v"] = (x.rush_touchdown == 1).astype(float)
d, ci, info = strat(x, ["season", "yardline_100"])
decide(20, "size", d, ci, info, 0.08, "gt", min(info["rows_A"], info["rows_B"]) >= 150, fail)

# ---------- claim 21 ----------
pfr = load("pfr_week_rush", seasons=range(2018, 2025))
if "game_type" in pfr:
    pfr = pfr[pfr.game_type == "REG"]
pfr = mapteam(pfr.copy(), "team")
gid = [P2G.get((s, f_)) for s, f_ in zip(pfr.season, pfr.pfr_player_id)]
fail = np.mean([g_ is None for g_ in gid])
pfr = pfr[[(s, g_) in BACKS for s, g_ in zip(pfr.season, gid)]]
reg = OFF[0.6]
g = out_counts(reg[reg.pos.isin(["T", "G", "C"])])
x = on_games(pfr, flag(g, g.nout >= 2, g.nout == 0))
x = x.dropna(subset=["rushing_yards_before_contact", "carries"])
d, ci, info = pair(x, TS, "rushing_yards_before_contact", "carries")
info["without_games"] = int(len(x[x.grp == "A"][["season", "team", "week"]].drop_duplicates()))
decide(21, "cause", d, ci, info, -0.3, "le", info["units"] >= 40 and info["without_games"] >= 80, fail)

# ---------- claim 22 ----------
ry = ro.dropna(subset=["gsis_id", "rookie_year"]).groupby(["season", "gsis_id"]).rookie_year.first()
x = br.copy()
x["ry"] = ry.reindex(pd.MultiIndex.from_frame(x[["season", "rusher_player_id"]])).values
fail = x.ry.isna().mean()
x["grp"] = np.where(x.ry == x.season, "A", np.where(x.season - x.ry >= 2, "B", ""))
x = x[x.grp != ""]
n = x.groupby(TS + ["grp"]).size().unstack(fill_value=0)
x = x.set_index(TS).loc[lambda z: z.index.isin(n[(n.A >= 30) & (n.B >= 30)].index)].reset_index()
d, ci, info = pair(x.assign(v=x.stuff), TS)
decide(22, "neither", d, ci, info, 0.01, "ge", info["units"] >= 60, fail)

# ---------- claim 25 ----------
x = br.sort_values(["game_id", "rusher_player_id", "play_id"]).copy()
key = ["game_id", "rusher_player_id"]
x["k"] = x.groupby(key).cumcount() + 1
x = x[x.groupby(key).k.transform("max") >= 16]
ngames = len(x[key].drop_duplicates())
x = x[(x.k >= 16) | (x.k <= 10)].copy()
x["grp"] = np.where(x.k >= 16, "A", "B")
u = x.groupby(TS + ["grp"]).yds.agg(["sum", "count"]).unstack(fill_value=0)
W = draws(len(u))
boot = (W @ u[("sum", "A")].values) / (W @ u[("count", "A")].values) - (W @ u[("sum", "B")].values) / (W @ u[("count", "B")].values)
d = float(x[x.grp == "A"].yds.mean() - x[x.grp == "B"].yds.mean())
decide(25, "cause", d, interval(boot),
       {"games": int(ngames), "rows_A": int((x.grp == "A").sum()), "rows_B": int((x.grp == "B").sum())},
       -0.3, "le", ngames >= 500)

# ---------- claim 26 ----------
x = br[(br.run_gap == "end") | br.inside].copy()
x["grp"] = np.where(x.run_gap == "end", "A", "B")
d, ci, info = strat(x, ["season"], "ten")
decide(26, "size", d, ci, info, 0.03, "gt", min(info["rows_A"], info["rows_B"]) >= 5000)

# ---------- claim 28 ----------
fbs = set(map(tuple, ro[ro.depth_chart_position == "FB"].dropna(subset=["gsis_id"])[["season", "gsis_id"]].values))
x = brp.copy()
fail = (x.offense_players.fillna("") == "").mean()
x = x[x.offense_players.fillna("") != ""].copy()
nfb, nb = [], []
for s, players in zip(x.season, x.offense_players):
    ids = [i for i in players.split(";") if i]
    nfb.append(sum((s, i) in fbs for i in ids))
    nb.append(sum((s, i) in BACKS for i in ids))
nfb, nb = np.array(nfb), np.array(nb)
x["grp"] = np.where(nfb >= 1, "A", np.where(nb == 1, "B", ""))
x = x[x.grp != ""].copy()
x["bin"] = bins(x.ydstogo)
d, ci, info = strat(x, ["season", "down", "bin"], "stuff")
# the rule is B minus A, weighted by A's rows
decide(28, "neither", -d, [-ci[1], -ci[0]], info, 0.02, "ge", min(info["rows_A"], info["rows_B"]) >= 2000, fail)

# ---------- claim 29 ----------
wrr = with_targets(OFF[0.75][OFF[0.75].pos == "WR"])
fail = wrr.avg.isna().mean()
anyw = out_counts(wrr)
high = out_counts(wrr[wrr.avg >= 6])
high["full"] = anyw.nout.values == 0
x = on_games(snap[snap.down.isin([1, 2]) & (snap.qtr <= 2)], flag(high, high.nout >= 1, high.full))
x = x.merge(part[["game_id", "play_id", "defenders_in_box"]], on=["game_id", "play_id"], how="left")
x["v"] = x.defenders_in_box.where(x.defenders_in_box > 0)
fail = max(fail, x.v.isna().mean())
x = x.dropna(subset=["v"])
d, ci, info = pair(x, TS)
info["without_games"] = int(len(x[x.grp == "A"][["season", "team", "week"]].drop_duplicates()))
decide(29, "cause", d, ci, info, 0.1, "ge", info["units"] >= 50 and info["without_games"] >= 100, fail)

# ---------- claim 30 ----------
x = br[br.down.isin([3, 4]) & (br.ydstogo == 1) & br.shotgun.notna()].copy()
x["grp"] = np.where(x.shotgun == 0, "A", "B")
d, ci, info = strat(x, ["season"], "conv")
decide(30, "size", d, ci, info, 0.05, "gt", min(info["rows_A"], info["rows_B"]) >= 200)

# ---------- write ----------
assert sorted(RES) == list(range(1, 31)), sorted(RES)
out = {str(k): RES[k] for k in sorted(RES)}
(HERE / "results.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
print("done", len(out), "dropped:", [k for k, v in RES.items() if v["verdict"] == "DROPPED"])
