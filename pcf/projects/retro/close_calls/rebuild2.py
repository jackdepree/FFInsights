# ruff: noqa: E501
"""The 23 later rows' 2025 numbers again, in separate pandas code.

CC_NEW=2025 python .../rebuild2.py [ids]

Written from each row's definition; nothing is imported from measure.py, rows_a/b/c.py or the originals.
Shared on purpose: reader.py (the only way to 2025), PCF's Elo walk (I604) and scikit-learn (I745).
I1247 uses fixed pulls in a plain ridge instead of the fitted mixed model, so its value differs a little.
"""

from __future__ import annotations

import sys
from functools import cache

import numpy as np
import pandas as pd
import polars as pl
import reader as R

N = R.NEW
P = N - 1
FIX = {"OAK": "LV", "SD": "LAC", "STL": "LA", "JAC": "JAX"}
TEAMS = ["posteam", "defteam", "home_team", "away_team", "team"]


def pdf(frame: pl.DataFrame) -> pd.DataFrame:
    d = frame.to_pandas()
    for k in TEAMS:
        if k in d:
            d[k] = d[k].replace(FIX)
    if "play_id" in d:
        d["play_id"] = d.play_id.astype("int64")
    if "season" in d:
        d["season"] = d.season.astype("int64")
    return d


def raw(src, cols, first, rename=None):
    return pdf(R.raw(src, cols, first=first, rename=rename))


def tab(name, cols, first):
    return pdf(R.table(name, cols, first=first))


def part(cols, first):
    return raw("participation", ["game_id", "play_id", *cols], first, {"nflverse_game_id": "game_id"}).drop_duplicates(["game_id", "play_id"])


def pbp(cols, first, built=False):
    want = sorted({*cols, "game_id", "play_id", "season", "week", "season_type"})
    d = (tab("play/pbp", want, first) if built else raw("pbp", want, first))
    return d[d.season_type == "REG"].copy()


def ls(y, *cols, w=None):
    X = np.column_stack([np.ones(len(y)), *[np.asarray(x, float) for x in cols]])
    y = np.asarray(y, float)
    s = np.ones(len(y)) if w is None else np.sqrt(np.asarray(w, float))
    return np.linalg.lstsq(X * s[:, None], y * s, rcond=None)[0]


def slope(y, x):
    return float(np.polyfit(np.asarray(x, float), np.asarray(y, float), 1)[0])


def mode1(s):
    m = s.dropna().mode()
    return sorted(m)[0] if len(m) else None


@cache
def sched():
    s = pdf(R.schedule(["game_id", "season", "week", "game_type", "location", "home_team", "away_team", "home_score", "away_score", "spread_line", "home_coach", "away_coach"]))
    s = s[(s.game_type == "REG") & s.home_score.notna()].copy()
    s["margin"] = s.home_score - s.away_score
    return s.sort_values(["season", "week", "game_id"]).reset_index(drop=True)


def teamside():
    s = sched()
    return pd.concat([s.assign(team=s[f"{h}_team"], coach=s[f"{h}_coach"], sign=g) for h, g in (("home", 1.0), ("away", -1.0))]).sort_values(["team", "season", "week"])


@cache
def roster(first=2016):
    r = tab("player_game/roster", ["gsis_id", "game_id", "season", "week", "team", "position", "on_roster", "depth_chart_position"], first)
    return r


# ------------------------------------------------------------------ rows
def H299():
    n = tab("player_game/ngs", ["gsis_id", "game_id", "ngs_rec_targets", "ngs_rec_avg_separation", "ngs_rec_avg_intended_air_yards"], 2016)
    r = roster().drop_duplicates(["gsis_id", "game_id"])[["gsis_id", "game_id", "season", "week", "team", "position"]]
    n = n.dropna(subset=["ngs_rec_targets"]).merge(r, on=["gsis_id", "game_id"])
    n = n[n.week <= 18]
    n["a"] = n.ngs_rec_avg_separation * n.ngs_rec_targets
    n["b"] = n.ngs_rec_avg_intended_air_yards * n.ngs_rec_targets
    s = n.groupby(["gsis_id", "season", "position"]).agg(a=("a", "sum"), b=("b", "sum"), t=("ngs_rec_targets", "sum"), games=("a", "size"), team=("team", mode1)).reset_index()
    s["sep"], s["dep"] = s.a / s.t, s.b / s.t
    s = s[(s.games >= 6) & s.position.isin(["WR", "TE"])].dropna(subset=["sep", "dep"]).copy()
    for _, g in s.groupby(["season", "position"]):
        k = ls(g.sep, g.dep)
        s.loc[g.index, "res"] = g.sep - k[0] - k[1] * g.dep
    last = s[s.season == P].set_index("gsis_id")
    out = []
    for row in s[s.season == N].itertuples():
        if row.gsis_id not in last.index or last.loc[row.gsis_id, "team"] == row.team:
            continue
        mates = last[(last.team == row.team) & (last.index != row.gsis_id)].res
        if len(mates):
            out.append((row.res, mates.mean(), last.loc[row.gsis_id, "res"]))
    o = np.array(out)
    return ls(o[:, 0], o[:, 1], o[:, 2])[1], len(o)


def H306():
    p = pbp(["qb_dropback", "qb_spike", "two_point_attempt", "posteam", "epa", "receiver_player_id"], N, built=True)
    p = p[(p.qb_dropback == 1) & (p.qb_spike.fillna(0) != 1) & (p.two_point_attempt == 0) & p.posteam.notna() & p.epa.notna()]
    d = p.merge(part(["offense_players", "defense_man_zone_type"], N), on=["game_id", "play_id"])
    d = d[d.defense_man_zone_type.isin(["MAN_COVERAGE", "ZONE_COVERAGE"])]
    d = d.assign(who=d.offense_players.fillna("").str.split(";")).explode("who")
    r = roster()
    wr = r[(r.position == "WR") & (r.season == N)][["game_id", "gsis_id"]].drop_duplicates()
    d = d.merge(wr, left_on=["game_id", "who"], right_on=["game_id", "gsis_id"])
    d["tg"] = (d.receiver_player_id == d.who).astype(float)
    t = d.groupby(["who", "defense_man_zone_type"]).tg.agg(["mean", "size"]).unstack().dropna()
    t = t[(t[("size", "MAN_COVERAGE")] >= 50) & (t[("size", "ZONE_COVERAGE")] >= 100)]
    y = t[("mean", "MAN_COVERAGE")] - t[("mean", "ZONE_COVERAGE")]
    w = 1 / (1 / t[("size", "MAN_COVERAGE")] + 1 / t[("size", "ZONE_COVERAGE")])
    y = y - (y * w).sum() / w.sum()
    who = R.facts("raw/nflverse/players/players.parquet", ["gsis_id", "position", "height", "weight"]).to_pandas()
    allwr = roster()
    ids = set(allwr[(allwr.position == "WR") & (allwr.season == N)].gsis_id)
    who = who[(who.position == "WR") & who.gsis_id.isin(ids)].dropna(subset=["height", "weight"]).drop_duplicates("gsis_id").set_index("gsis_id")
    k = np.polyfit(who.height.astype(float), who.weight.astype(float), 1)
    heavy = who.weight - np.polyval(k, who.height.astype(float))
    slim = (heavy < heavy.median()).reindex(y.index).dropna()
    y, w, g = y[slim.index], w[slim.index], slim.astype(bool)
    return (y[g] * w[g]).sum() / w[g].sum() - (y[~g] * w[~g]).sum() / w[~g].sum(), len(y)


def H309():
    p = pbp(["posteam", "passer_player_id", "receiver_player_id", "air_yards", "pass_attempt", "sack"], P)
    p = p[(p.pass_attempt == 1) & (p.sack.fillna(0) == 0) & p.receiver_player_id.notna() & p.air_yards.notna()]
    f = tab("play/ftn", ["game_id", "play_id", "is_catchable_ball", "is_contested_ball"], P).drop_duplicates(["game_id", "play_id"])
    t = p.merge(f, on=["game_id", "play_id"]).dropna(subset=["is_catchable_ball", "is_contested_ball"])
    t["u"] = (~t.is_catchable_ball.astype(bool)).astype(float)
    t["ab"] = np.floor((t.air_yards + 0.5) / 5).clip(-1, 4)
    t["u"] -= t.groupby(["season", "ab"]).u.transform("mean")
    r = t.groupby(["passer_player_id", "season"]).agg(v=("u", "mean"), n=("u", "size"), team=("posteam", mode1)).reset_index()
    r = r[r.n >= 100]
    out = []
    for a in r[r.season == P].itertuples():
        b = r[(r.season == N) & (r.passer_player_id == a.passer_player_id)]
        if not len(b) or b.team.iloc[0] == a.team:
            continue
        others = t[(t.season == P) & (t.posteam == b.team.iloc[0]) & (t.passer_player_id != a.passer_player_id)]
        if len(others) >= 50:
            out.append((b.v.iloc[0], a.v, others.u.mean(), 1 / (1 / a.n + 1 / b.n.iloc[0])))
    o = np.array(out)
    return ls(o[:, 0], o[:, 1], o[:, 2], w=o[:, 3])[1], len(o)


def H296():
    st = tab("player_game/stats", ["gsis_id", "game_id", "targets", "attempts"], 2016).fillna({"targets": 0, "attempts": 0})
    sn = tab("player_game/snaps", ["gsis_id", "game_id", "offense_snaps"], 2016)
    r = roster().drop_duplicates(["gsis_id", "game_id"])[["gsis_id", "game_id", "season", "week", "team", "position"]]
    qb = st.merge(r, on=["gsis_id", "game_id"])
    qb = qb[qb.attempts > 0].sort_values(["attempts", "gsis_id"], ascending=False).drop_duplicates(["game_id", "team"])[["game_id", "team", "gsis_id"]].rename(columns={"gsis_id": "qb"})
    h = sn[sn.offense_snaps > 0].merge(r, on=["gsis_id", "game_id"])
    h = h[h.position.isin(["WR", "TE", "RB"])].merge(st[["gsis_id", "game_id", "targets"]], on=["gsis_id", "game_id"], how="left").fillna({"targets": 0})
    h = h.sort_values(["gsis_id", "season", "week"])
    h["r8"] = h.groupby("gsis_id").targets.transform(lambda x: x.shift(1).rolling(8, min_periods=1).mean())
    h = h.merge(qb, on=["game_id", "team"])
    h = h[h.r8 >= 3]
    star = h.sort_values(["r8", "gsis_id"], ascending=False).drop_duplicates(["game_id", "team"])
    star = star[star.targets < 0.5 * star.r8][["game_id", "team", "gsis_id"]].rename(columns={"gsis_id": "star"})
    e = h.merge(star, on=["game_id", "team"])
    e = e[e.gsis_id != e.star]
    e = e.assign(up=e.targets - e.r8, o=e.season * 100 + e.week).groupby(["game_id", "team", "qb", "position"]).agg(up=("up", "mean"), o=("o", "first"), season=("season", "first")).reset_index()
    e["dev"] = e.up - e.groupby("position").up.transform("mean")
    e = e.sort_values(["qb", "position", "o"])
    g = e.groupby(["qb", "position"])
    k = g.cumcount()
    e["prior"] = (g.dev.cumsum() - e.dev) / (k + 2)
    e = e[(k >= 1) & (e.season == N)]
    return np.corrcoef(e.prior, e.dev)[0, 1], len(e)


def H215():
    group = {"QB": "QB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE", "DT": "IDL", "NT": "IDL", "DL": "IDL", "DE": "EDGE", "OLB": "EDGE", "LB": "LB", "ILB": "LB", "MLB": "LB"}
    group.update(dict.fromkeys(["T", "OT", "G", "OG", "C", "OL"], "OL") | dict.fromkeys(["DB", "CB", "S", "SS", "FS", "SAF"], "DB") | dict.fromkeys(["K", "P", "LS"], "ST"))
    starters = {"QB": 1, "RB": 1, "WR": 3, "TE": 1, "OL": 5, "IDL": 2, "EDGE": 2, "LB": 2, "DB": 5, "ST": 3}
    col = {g: ("defense_pct" if g in ("IDL", "EDGE", "LB", "DB") else "st_pct" if g == "ST" else "offense_pct") for g in starters}
    sn = tab("player_game/snaps", ["gsis_id", "game_id", "season", "offense_pct", "defense_pct", "st_pct"], 2013)
    r = tab("player_game/roster", ["gsis_id", "game_id", "team"], 2013).drop_duplicates(["gsis_id", "game_id"])
    sn = sn.merge(r, on=["gsis_id", "game_id"], how="left")
    sn = sn[sn.game_id.str[5:7].astype(int) <= np.where(sn.season >= 2021, 18, 17)]
    per = sn.groupby(["gsis_id", "season"]).agg(offense_pct=("offense_pct", "sum"), defense_pct=("defense_pct", "sum"), st_pct=("st_pct", "sum"), team=("team", mode1)).reset_index()
    games = lambda s: np.where(s == N, 15, np.where(s >= 2021, 17, 16))  # noqa: E731
    d = R.facts("raw/nflverse/draft_picks/draft_picks.parquet", ["season", "round", "pick", "gsis_id", "position"], year="season").to_pandas()
    d = d[d.season >= 2000]
    line = d[(d.season == N) & (d["round"] == 1)].pick.max() + 0.5
    dp = d.dropna(subset=["gsis_id"]).assign(group=d.position.map(group)).dropna(subset=["group"])
    use = lambda x: np.array([row[col[row["group"]]] for _, row in x.iterrows()]) / games(x.season.to_numpy())  # noqa: E731
    old = per[per.season <= P].merge(dp[["gsis_id", "group"]].drop_duplicates("gsis_id"), on="gsis_id")
    old["u"] = use(old)
    old["rk"] = old.groupby(["team", "season", "group"]).u.rank(method="first", ascending=False)
    bench = old[old.rk <= old.group.map(starters)].groupby("group").u.median()
    new = dp[dp.season == N].merge(per, on=["gsis_id", "season"], how="left").fillna({"offense_pct": 0, "defense_pct": 0, "st_pct": 0})
    new["rel"] = np.clip(use(new) / new.group.map(bench), 0, 1.5)
    new = new[(new.pick - line).abs() <= 12]
    x = (new.pick - line).to_numpy(float)
    a = (x > 0).astype(float)
    groups = [(new.group == g).to_numpy(float) for g in list(starters)[1:]]
    return ls(new.rel, a, x, x * a, *groups)[1], len(new)


def H112():
    group = {"WR": "WR", "TE": "TE", "RB": "RB", "FB": "RB", "OL": "OL", "T": "OL", "G": "OL", "C": "OL", "DL": "DL"}
    topk = {"WR": 2, "TE": 1, "RB": 1, "OL": 5, "DL": 3}
    off = ["WR", "TE", "RB", "OL"]
    sc = tab("team_game/schedule", ["game_id", "team", "season", "week", "game_type"], P)
    reg = sc[sc.game_type == "REG"][["game_id", "team", "season"]].drop_duplicates()
    ro = tab("player_game/roster", ["gsis_id", "game_id", "season", "team", "position"], P)
    ro = ro.assign(group=ro.position.map(group)).dropna(subset=["group"]).merge(reg[["game_id", "team"]], on=["game_id", "team"])
    main = ro.groupby(["gsis_id", "team", "season"]).group.agg(mode1).reset_index()
    g = ro[["gsis_id", "game_id", "season", "team"]].drop_duplicates(["gsis_id", "game_id"]).merge(main, on=["gsis_id", "team", "season"])
    g = g.merge(tab("player_game/snaps", ["gsis_id", "game_id", "offense_snaps", "defense_snaps"], P), on=["gsis_id", "game_id"])
    g["snaps"] = np.where(g.group.isin(off), g.offense_snaps, g.defense_snaps)
    g = g[g.snaps.fillna(0) > 0]
    ps = g.groupby(["gsis_id", "team", "season", "group"]).snaps.sum().reset_index()
    ps["rk"] = ps.groupby(["team", "season", "group"]).snaps.rank(method="first", ascending=False)
    ps["top"] = ps.rk <= ps.group.map(topk)
    a, b = ps[ps.season == P], ps[ps.season == N]
    here_next = set(zip(b.gsis_id, b.team))
    here_last = set(zip(a.gsis_id, a.team))
    left = {(t, gr) for i, t, gr, top in zip(a.gsis_id, a.team, a["group"], a.top) if top and (i, t) not in here_next}
    brought = {(t, gr) for i, t, gr, top in zip(b.gsis_id, b.team, b["group"], b.top) if top and (i, t) not in here_last}
    have = set(zip(b.team, b["group"]))
    pace = tab("team_game/pace", ["game_id", "team", "epa_per_play", "def_epa_per_play"], P)
    tg = reg.merge(pace, on=["game_id", "team"], how="left").groupby(["team", "season"])[["epa_per_play", "def_epa_per_play"]].mean()
    d = {True: [], False: []}
    for t, gr in sorted(left):
        if (t, gr) not in have or (t, N) not in tg.index:
            continue
        col, sign = ("epa_per_play", 1) if gr in off else ("def_epa_per_play", -1)
        d[(t, gr) in brought].append(sign * (tg.loc[(t, N), col] - tg.loc[(t, P), col]))
    return np.mean(d[True]) - np.mean(d[False]), len(d[True]) + len(d[False])


def H165():
    cols = ["posteam", "down", "ydstogo", "yardline_100", "score_differential", "qtr", "pass", "rush", "shotgun", "epa", "air_yards", "pass_attempt", "qb_kneel", "qb_spike", "qb_scramble"]
    d = pbp(cols, 2006, built=True)
    d = d[d.posteam.notna() & d.down.notna() & d.epa.notna() & (d.qb_spike.fillna(0) != 1)]
    d = d[d.season <= N]
    air = d.air_yards
    throw = (d.pass_attempt == 1) & air.notna()
    conds = [d.qb_kneel == 1, (d.rush == 1) & (d.qb_scramble.fillna(0) != 1), throw & (air < 0), throw & (air < 10), throw & (air < 20), throw,
             (d["pass"] == 1) | (d.qb_scramble == 1)]  # fmt: skip
    call = np.select([c.to_numpy(bool) for c in conds], ["kneel", "run", "behind", "short", "mid", "deep", "noair"], default="")
    d = d.assign(call=call)
    d = d[d.call != ""].copy()
    d["callx"] = np.where(d.call == "kneel", "kneel", d.call + "_" + d.shotgun.fillna(0).astype(int).astype(str))
    db = np.select([d.ydstogo <= 3, d.ydstogo <= 7], [0, 1], 2)
    fz = np.select([d.yardline_100 > 80, d.yardline_100 <= 20], [0, 2], 1)
    d["cell"] = d.down.astype(int).astype(str) + "_" + db.astype(str) + "_" + fz.astype(str)
    d["sq"] = d.epa**2

    def outside(keys, least):
        a = d.groupby([*keys, "season"]).agg(n=("epa", "size"), s=("epa", "sum"), q=("sq", "sum"))
        tot = a.groupby(level=list(range(len(keys)))).transform("sum")
        o = tot - a
        sd = np.sqrt((o.q - o.s**2 / o.n) / (o.n - 1))
        return sd.where(o.n >= least)

    d = d.join(outside(["callx", "cell"], 30).rename("risk"), on=["callx", "cell", "season"]).join(outside(["callx"], 2).rename("risk0"), on=["callx", "season"])
    d["risk"] = d.risk.fillna(d.risk0)
    sd_ = d.score_differential
    d["sbin"] = np.select([sd_ >= 9, sd_ >= 1, sd_ == 0, sd_ >= -8], [2, 1, 0, -1], -2)
    q = d[(d.qtr > 2) & (d.sbin.abs() == 2)].copy()
    q["rel"] = q.risk - q.groupby(["season", "sbin"]).risk.transform("mean")
    a = q.groupby(["posteam", "season", "sbin"]).rel.agg(["mean", "size"])
    a = a[a["size"] >= 20]["mean"].unstack().dropna()
    tilt = a[2] - a[-2]
    tilt -= tilt.groupby(level="season").transform("mean")
    ends = teamside().groupby(["team", "season"]).coach.agg(["first", "last"])
    pairs = [(tilt[(t, P)], tilt[(t, N)]) for t, s in tilt.index if s == P and (t, N) in tilt.index and ends.loc[(t, P), "last"] == ends.loc[(t, N), "first"]]
    o = np.array(pairs)
    return np.corrcoef(o[:, 0], o[:, 1])[0, 1], len(o)


def H382():
    cols = ["posteam", "play_type", "qb_scramble", "qb_kneel", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "yards_gained", "complete_pass", "air_yards", "receiver_player_id"]
    p = raw("pbp", ["game_id", "play_id", "season", *cols], P)
    par = part(["offense_formation", "offense_personnel", "offense_players", "defenders_in_box"], P)
    ro = pd.concat([raw("weekly_rosters", ["season", "gsis_id", "position"], P)]).dropna().drop_duplicates(["season", "gsis_id"])
    pl_ = p.merge(par, on=["game_id", "play_id"])
    pl_ = pl_[pl_.offense_players.fillna("").str.len() > 0]
    long = pl_[["season", "game_id", "play_id", "posteam"]].assign(who=pl_.offense_players.str.split(";")).explode("who")
    wr = ro[ro.position == "WR"]
    yd = p[(p.season == P) & (p.air_yards >= 20) & (p.complete_pass == 1)].groupby("receiver_player_id").yards_gained.sum()
    snaps = long[long.season == P].groupby("who").size()
    prev = pd.DataFrame({"who": sorted(wr[wr.season == P].gsis_id)})
    prev["yd"], prev["snaps"] = prev.who.map(yd).fillna(0), prev.who.map(snaps).fillna(0)
    prev["r"] = prev.yd.rank(method="first", ascending=False)
    deep = set(prev[prev.r <= 32].who)
    ordinary = set(prev[(prev.r > 48) & (prev.snaps >= 300)].who)
    men = (deep | ordinary) & set(wr[wr.season == N].gsis_id)
    cur = pl_[(pl_.season == N) & pl_.play_type.isin(["run", "pass"]) & (pl_.qb_kneel == 0) & pl_.down.notna() & pl_.defenders_in_box.notna()]
    run = cur[(cur.play_type == "run") & (cur.qb_scramble == 0)].copy()
    pers = run.offense_personnel.fillna("")
    run["grp"] = ""
    for k in ("RB", "FB", "TE", "WR"):
        run["grp"] += pers.str.extract(rf"(\d+) {k}\b")[0].fillna("0")
    run["form"] = run.offense_formation.fillna("?")
    on = long[(long.season == N) & long.who.isin(men)]
    span = on.groupby(["game_id", "who"]).agg(a=("play_id", "min"), b=("play_id", "max"), posteam=("posteam", "first")).reset_index()
    d = span.merge(run, on=["game_id", "posteam"])
    d = d[(d.play_id >= d.a) & (d.play_id <= d.b)]
    d = d.merge(on[["game_id", "play_id", "who"]].assign(t=1.0), on=["game_id", "play_id", "who"], how="left").fillna({"t": 0.0})
    keys = ["who", "game_id", "grp", "form"]
    mean_t = d.groupby(keys).t.transform("mean")
    d = d[(mean_t > 0) & (mean_t < 1)].copy()
    dd = d.who.isin(deep).astype(float)
    X = pd.DataFrame({"on_deep": d.t * dd, "on_ord": d.t * (1 - dd), "d2": (d.down == 2) * 1.0, "d3": (d.down == 3) * 1.0, "d4": (d.down == 4) * 1.0,
                      "togo": d.ydstogo.clip(0, 20), "yl": d.yardline_100 / 50, "score": d.score_differential.fillna(0) / 10, "time": d.game_seconds_remaining.fillna(0) / 900})  # fmt: skip
    cell = [d[k] for k in keys]
    X = X - X.groupby(cell).transform("mean")
    y = d.defenders_in_box - d.defenders_in_box.groupby(cell).transform("mean")
    b = np.linalg.lstsq(X.to_numpy(float), y.to_numpy(float), rcond=None)[0]
    return b[0] - b[1], len(d)


def I432():
    p = pbp(["play_type", "epa", "posteam", "home_team"], 2006)
    p = p[p.play_type.isin(["run", "pass"]) & p.epa.notna()]
    e = p.assign(e=np.where(p.posteam == p.home_team, p.epa, -p.epa)).groupby("game_id").e.sum()
    s = sched()
    s = s[(s.season >= 2006) & s.game_id.isin(e.index)].reset_index(drop=True)
    epa = e.reindex(s.game_id).to_numpy()
    k = np.polyfit(epa[s.season < N], s.margin[s.season < N], 1)
    second = k[0] * epa + k[1]
    ix = {t: i for i, t in enumerate(sorted(set(s.home_team) | set(s.away_team)))}
    m = len(ix) + 1
    H = np.zeros((len(s), m))
    H[np.arange(len(s)), s.home_team.map(ix)] = 1
    H[np.arange(len(s)), s.away_team.map(ix)] = -1
    H[:, -1] = (s.location != "Neutral").astype(float)
    y, season = s.margin.to_numpy(float), s.season.to_numpy()
    weeks = list(s.groupby(["season", "week"], sort=True).indices.values())

    def walk(R0, Q, rho, Qoff, Re=None):
        x = np.zeros(m)
        x[-1] = 2.5
        V = np.diag([36.0] * (m - 1) + [1.0])
        keep = np.ones(m)
        out, last = np.empty(len(y)), None
        for rows in weeks:
            yr = season[rows[0]]
            if last is not None and yr != last:
                keep[:-1] = rho
                x = x * keep
                V = V * np.outer(keep, keep)
                V[np.arange(m - 1), np.arange(m - 1)] += Qoff
            last = yr
            V[np.arange(m - 1), np.arange(m - 1)] += Q
            V[-1, -1] += 0.01
            out[rows] = H[rows] @ x
            for i in rows:
                for obs, var in ((y[i], R0), (second[i], Re)):
                    if var is None:
                        continue
                    h = V @ H[i]
                    gain = h / (H[i] @ h + var)
                    x = x + gain * (obs - H[i] @ x)
                    V = V - np.outer(gain, h)
        return out

    tune = (season >= 2010) & (season <= 2015)
    err = lambda pr: ((y - pr)[tune] ** 2).mean()  # noqa: E731
    grid = [(a, b, c, d) for a in [170, 200, 250, 300] for b in [0.5, 1.0, 1.5, 2.25] for c in [0.35, 0.5, 0.65] for d in [4, 9, 16]]
    best = min(grid, key=lambda g: err(walk(*g)))
    plain = walk(*best)
    both = min((walk(*best, Re=v) for v in [400, 800, 1600, 3200, 6400]), key=err)
    t = season == N
    return 100 * (1 - ((y - both)[t] ** 2).sum() / ((y - plain)[t] ** 2).sum()), int(t.sum())


def I1242():
    cols = ["posteam", "epa", "pass", "rush", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt", "passer_player_id", "rusher_player_id"]
    p = pbp(cols, 2006)
    for k in ("pass", "rush", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt"):
        p[k] = p[k].fillna(0)
    p = p[p.epa.notna() & ((p["pass"] == 1) | (p.rush == 1)) & (p.qb_kneel != 1) & (p.qb_spike != 1) & (p.two_point_attempt != 1)].copy()
    db = p.qb_dropback == 1
    p["kind"] = np.select([db & (p.qb_scramble == 1), db & p.passer_player_id.notna(), ~db & p.rusher_player_id.notna()], ["s", "d", "r"], "")
    p["q"] = np.where(p.kind == "d", p.passer_player_id, p.rusher_player_id)
    n = p[p.kind == "d"].groupby(["season", "q"]).size()
    x = p[p.kind != ""].join(n[n >= 100].rename("nd"), on=["season", "q"], how="inner")
    t = x.groupby(["season", "q"]).agg(n=("epa", "size"), new=("epa", "mean"))
    t["old"] = x[x.kind == "d"].groupby(["season", "q"]).epa.mean()
    t = t[t.n >= 200].copy()
    for k in ("old", "new"):
        t[k] -= (t[k] * t.n).groupby(level="season").transform("sum") / t.n.groupby(level="season").transform("sum")
    pairs = pd.DataFrame([(s, q, r.old, r.new, t.loc[(s + 1, q), "new"], t.loc[(s + 1, q), "n"]) for (s, q), r in t.iterrows() if (s + 1, q) in t.index], columns=["s", "q", "old", "new", "y", "w"])
    tr, te = pairs[pairs.s + 1 < N], pairs[pairs.s + 1 == N]
    err = {}
    for k in ("old", "new"):
        b = ls(tr.y, tr[k], w=tr.w)
        err[k] = (te.w * (te.y - b[0] - b[1] * te[k]) ** 2).sum()
    return 100 * (err["old"] - err["new"]) / err["old"], len(te)


def I745():
    from sklearn.ensemble import HistGradientBoostingClassifier

    feat = ["qtr", "game_seconds_remaining", "half_seconds_remaining", "score_differential", "down", "ydstogo", "yardline_100", "posteam_timeouts_remaining", "defteam_timeouts_remaining", "wp"]
    cols = sorted({*feat, "season", "week", "game_id", "play_id", "posteam", "home_team", "home_coach", "away_coach", "play_type", "pass", "rush", "qb_kneel", "qb_spike", "two_point_attempt", "epa", "season_type"})
    d = R.raw("pbp", cols, first=P - 4).to_pandas()  # file order kept: the model's early-stopping split depends on it
    d = d[(d.season_type == "REG") & d.wp.notna() & (d.two_point_attempt.fillna(0) == 0)].copy()
    d["down"] = d.down.fillna(0)
    d["coach"] = np.where(d.posteam == d.home_team, d.home_coach, d.away_coach)
    d = d[d.down.between(1, 3) & d.play_type.isin(["pass", "run"]) & ((d["pass"] == 1) | (d.rush == 1)) & (d.qb_kneel.fillna(0) == 0) & (d.qb_spike.fillna(0) == 0)]
    d = d.assign(y=(d["pass"] == 1).astype(float))
    res = {}
    for s in (P, N):
        tr, te = d[d.season.between(s - 4, s - 1)], d[d.season == s]
        m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, max_leaf_nodes=31, min_samples_leaf=100, random_state=0).fit(tr[feat].to_numpy(float), tr.y.to_numpy())
        pr = np.clip(m.predict_proba(te[feat].to_numpy(float))[:, 1], 1e-4, 1 - 1e-4)
        for coach, g in te.assign(z=np.log(pr / (1 - pr))).groupby("coach"):
            if len(g) < 400:
                continue
            z, y = g.z.to_numpy(), g.y.to_numpy()
            lo, hi = -10.0, 10.0
            for _ in range(60):  # bisection for the coach's own shift
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if (1 / (1 + np.exp(-(z + mid)))).sum() < y.sum() else (lo, mid)
            q = np.clip(1 / (1 + np.exp(-(z + lo))), 1e-6, 1 - 1e-6)
            res[(coach, s)] = (float(np.mean(-(y * np.log(q) + (1 - y) * np.log(1 - q)) + q * np.log(q) + (1 - q) * np.log(1 - q))), g.epa.mean())
    both = [c for c, s in res if s == P and (c, N) in res]
    sur = np.array([res[(c, P)][0] for c in both])
    z = (sur - sur.mean()) / sur.std(ddof=1)
    return ls([res[(c, N)][1] for c in both], [res[(c, P)][1] for c in both], z)[2], len(both)


def I1127():
    p = tab("play/pbp", ["game_id", "play_id", "season", "season_type", "posteam", "qtr", "down", "ydstogo", "score_differential", "play_type", "order_sequence", "qb_dropback"], N)
    p = p[(p.season_type == "REG") & (p.season == N)].sort_values(["game_id", "order_sequence"]).reset_index(drop=True)
    p = p.merge(tab("play/participation", ["game_id", "play_id", "was_pressure", "defense_players"], N), on=["game_id", "play_id"], how="left")
    rp = p.play_type.isin(["run", "pass"]).astype(float)
    p["so_far"] = (rp.groupby([p.game_id, p.posteam]).cumsum() - rp) / 10
    r = roster()
    dl = set(r[r.position.isin(["DE", "DT", "NT", "DL"]) & (r.season == N)].gsis_id)
    on = p[(rp == 1) & p.defense_players.notna()][["game_id", "play_id", "qtr"]].assign(who=p.defense_players.str.split(";")).explode("who")
    on["before"] = on.groupby(["game_id", "who"]).cumcount()
    on = on[on.who.isin(dl)]
    on["extra"] = on.before - on.groupby(["who", "qtr"]).before.transform("mean")
    p = p.merge((on.groupby(["game_id", "play_id"]).extra.mean() / 10).rename("front"), on=["game_id", "play_id"], how="left")
    d = p[(p.qtr == 4) & (p.qb_dropback == 1) & p.down.notna() & p.front.notna() & p.was_pressure.notna()].copy()
    d["pr"] = d.was_pressure.astype(float)
    d["dist"] = np.searchsorted([3, 7, 10], d.ydstogo, side="left")
    d["score"] = np.searchsorted([-9, -1, 0, 8], d.score_differential, side="left")
    cell = [d.posteam, d.down, d.dist, d.score]
    X = d[["so_far", "front"]] - d[["so_far", "front"]].groupby(cell).transform("mean")
    y = d.pr - d.pr.groupby(cell).transform("mean")
    return np.linalg.lstsq(X.to_numpy(float), y.to_numpy(float), rcond=None)[0][0], len(d)


def I1720():
    cols = ["play_type", "qb_scramble", "qb_kneel", "qb_spike", "aborted_play", "two_point_attempt", "qb_dropback", "epa", "first_down", "pass_touchdown", "rush_touchdown", "yards_gained", "posteam", "defteam", "home_team", "game_half"]
    d = pbp(cols, N)
    d = d[(d.season == N) & d.play_type.isin(["run", "pass"]) & (d.two_point_attempt == 0) & d.epa.notna() & d.game_half.isin(["Half1", "Half2"])]
    run = d[(d.play_type == "run") & (d.qb_scramble == 0) & (d.qb_kneel == 0) & (d.aborted_play == 0)]
    drop = d[(d.qb_dropback == 1) & (d.qb_spike == 0)]
    keys = ["game_id", "posteam", "defteam", "home_team", "game_half"]
    run = run.assign(big=np.where(run.yards_gained >= 20, run.epa, 0.0))
    drop = drop.assign(moved=((drop.first_down == 1) | (drop.pass_touchdown == 1) | (drop.rush_touchdown == 1)).astype(float))
    a = run.groupby(keys).agg(run=("epa", "mean"), big=("big", "mean"), nr=("epa", "size"))
    b = drop.groupby(keys).agg(fd=("moved", "mean"), nd=("epa", "size"))
    t = a.join(b, how="inner")
    t = t[(t.nr >= 5) & (t.nd >= 5)].unstack("game_half").dropna()
    t.columns = [f"{x}_{y}" for x, y in t.columns]
    t = t.reset_index()
    D = pd.get_dummies(t[["posteam", "defteam"]].astype(str)).to_numpy(float)
    res = lambda v: v - D @ np.linalg.lstsq(D, v, rcond=None)[0]  # noqa: E731
    big = t.big_Half1.to_numpy()
    X = np.column_stack([big / res(big).std(), t.run_Half1 - big, t.fd_Half1, (t.posteam == t.home_team).astype(float)])
    X = np.column_stack([res(X[:, j]) for j in range(X.shape[1])])
    return np.linalg.lstsq(X, res(t.fd_Half2.to_numpy()), rcond=None)[0][0], len(t)


def I942():
    sn = tab("player_game/snaps", ["gsis_id", "game_id", "season", "defense_snaps"], 2015)
    r = roster(2015)
    games = set(sched().game_id)
    g = r[r.position.isin(["DB", "CB", "S", "FS", "SS", "SAF"]) & r.game_id.isin(games)].merge(sn[["gsis_id", "game_id", "defense_snaps"]], on=["gsis_id", "game_id"])
    g = g[g.defense_snaps > 0].copy()
    g["on"] = g.defense_snaps / g.groupby(["game_id", "team"]).defense_snaps.transform("max").clip(lower=1) >= 0.5
    last = g.groupby(["gsis_id", "season"]).agg(tot=("defense_snaps", "sum"), n=("on", "sum")).reset_index()
    last = last[last.n >= 8].assign(season=last.season + 1)
    st = g[["gsis_id", "team", "season"]].drop_duplicates().merge(last[["gsis_id", "season", "tot"]], on=["gsis_id", "season"])
    st = st[(st.season == N) & (st.groupby(["team", "season"]).tot.rank(method="first", ascending=False) <= 3)]
    rw = tab("roster_week/status", ["gsis_id", "team", "season", "week", "status"], N)
    s = sched()
    tw = pd.concat([s[["game_id", "season", "week", f"{h}_team"]].rename(columns={f"{h}_team": "team"}) for h in ("home", "away")])
    wk = rw.merge(tw, on=["team", "season", "week"])[["gsis_id", "team", "season", "game_id"]].drop_duplicates()
    x = st.merge(wk, on=["gsis_id", "team", "season"]).merge(g[["gsis_id", "game_id", "defense_snaps"]], on=["gsis_id", "game_id"], how="left")
    out = (x.defense_snaps.fillna(0) < 5).astype(float).groupby([x.game_id, x.team]).sum().rename("out")
    p = pbp(["qb_dropback", "epa", "defteam"], N)
    p = p[(p.season == N) & (p.qb_dropback == 1) & p.epa.notna()]
    f = p.groupby(["game_id", "defteam"]).epa.agg(["mean", "size"]).reset_index().merge(out.reset_index(), left_on=["game_id", "defteam"], right_on=["game_id", "team"])
    w = f["size"]
    dm = lambda v: v - (v * w).groupby(f.team).transform("sum") / w.groupby(f.team).transform("sum")  # noqa: E731
    xd, yd = dm(f.out), dm(f["mean"])
    return (w * xd * yd).sum() / (w * xd * xd).sum(), len(f)


@cache
def voe():
    h = R.facts("outputs/voe/1ac8bb36ae324e7fb24a2ab84b54a9e6/history.parquet", ["gsis_id", "job", "value", "season"], year="season").to_pandas()
    h["season"] = h.season.astype(int)
    h = h[h.season < N].drop_duplicates(["gsis_id", "season", "job"])
    return h.assign(season=h.season + 1)


@cache
def players_before_kickoff():
    k = tab("game/schedule", ["game_id", "kickoff"], 2015)
    sn = tab("player_game/snaps", ["gsis_id", "game_id", "offense_pct", "defense_pct"], 2015).fillna({"offense_pct": 0, "defense_pct": 0})
    sn = sn.merge(k, on="game_id").sort_values(["gsis_id", "kickoff"])
    for a, b in (("offense_pct", "w_off"), ("defense_pct", "w_def")):
        sn[b] = sn.groupby("gsis_id")[a].transform(lambda x: x.rolling(3, min_periods=1).mean())
    r = roster()
    r = r[r.on_roster.astype(bool)].drop_duplicates(["gsis_id", "game_id"]).merge(k, on="game_id").sort_values("kickoff")
    sn = sn[["gsis_id", "kickoff", "w_off", "w_def"]].sort_values("kickoff")
    r = pd.merge_asof(r, sn, on="kickoff", by="gsis_id", allow_exact_matches=False).fillna({"w_off": 0, "w_def": 0})
    inj = tab("player_game/injury", ["gsis_id", "game_id", "report_status"], 2016)
    inj = inj[inj.report_status.isin(["Out", "Doubtful"])][["gsis_id", "game_id"]].drop_duplicates().assign(out=True)
    r = r.merge(inj, on=["gsis_id", "game_id"], how="left")
    r["out"] = r.out.notna()
    return r


def H202():
    x = players_before_kickoff().merge(voe(), on=["gsis_id", "season"])
    off = x.job.isin(["qb", "back", "receiver", "line"])
    x["c"] = x.value * np.where(off, x.w_off, x.w_def)
    miss = x[x.out & x.job.isin(["qb", "back", "receiver", "rush", "run_d"])].groupby(["game_id", "team"]).c.sum()
    s = sched()
    s = s[(s.season >= 2016) & (s.location != "Neutral") & s.spread_line.notna()].copy()
    get = lambda col: miss.reindex(pd.MultiIndex.from_arrays([s.game_id, s[col]])).fillna(0).to_numpy()  # noqa: E731
    s["x"] = get("away_team") - get("home_team")
    sd = s[s.season <= 2018].x.std()
    s = s[s.season == N]
    return slope(s.margin - s.spread_line, s.x / sd), len(s)


def I604():
    from pcf.experts.elo.ratings import DEFAULT, Walk, season_priors

    s = sched()
    s = s[s.season >= 1999]
    res = pl.from_pandas(s[["game_id", "season", "week", "home_team", "away_team"]]).with_columns(
        neutral=pl.Series((s.location == "Neutral").to_numpy()), home_pts=pl.Series(s.home_score.to_numpy(float)), away_pts=pl.Series(s.away_score.to_numpy(float)),
        margin=pl.Series(s.margin.to_numpy(float)), total=pl.Series((s.home_score + s.away_score).to_numpy(float)))  # fmt: skip
    walk, rows = Walk(season_priors(res, DEFAULT), DEFAULT), []
    for _, wk in res.group_by(["season", "week"], maintain_order=True):
        for r in wk.to_dicts():
            e = walk.edges(r["season"], r["home_team"], r["away_team"], r["neutral"])
            rows.append((r["game_id"], r["season"], r["margin"], e["gap"], e["hfa"]))
        for r in wk.to_dicts():
            walk.add(r)
    e = pd.DataFrame(rows, columns=["game_id", "season", "margin", "gap", "hfa"])
    fit = e[e.season.between(2002, P)]
    b = np.linalg.lstsq(fit[["gap", "hfa"]], fit.margin, rcond=None)[0]
    e["elo"] = e[["gap", "hfa"]] @ b
    res_home = (e.set_index("game_id").margin - e.set_index("game_id").elo)
    x, v = players_before_kickoff(), voe()
    out = []
    for name, pos, n, jobs, side in (("qb", ["QB"], 1, ["qb"], "w_off"), ("back", ["RB"], 1, ["back"], "w_off"), ("rec", ["WR", "TE"], 4, ["receiver"], "w_off"), ("front", ["DL", "LB"], 7, ["rush", "run_d"], "w_def")):
        val = v[v.job.isin(jobs)].groupby(["gsis_id", "season"]).value.sum().rename("v")
        q = x[x.position.isin(pos) & (x.season >= 2017)].join(val, on=["gsis_id", "season"]).fillna({"v": 0})
        q = q.sort_values(["game_id", "team", side, "gsis_id"], ascending=[True, True, False, True])
        q["rank"] = q.groupby(["game_id", "team"]).cumcount()
        hurt = (q.out & (q["rank"] < n) & (q[side] > 0)).groupby([q.game_id, q.team]).any().rename("hurt")
        depth = q[(q["rank"] >= n) & ~q.out].groupby(["game_id", "team"]).head(2).groupby(["game_id", "team"]).v.mean().rename("depth")
        d = hurt.to_frame().join(depth).fillna({"depth": 0}).reset_index()
        d = d[d.game_id.isin(res_home.index)].copy()
        home = s.set_index("game_id").home_team
        d["res"] = np.where(d.team == home.reindex(d.game_id).to_numpy(), 1, -1) * res_home.reindex(d.game_id).to_numpy()
        d["season"] = d.game_id.str[:4].astype(int)
        past = d[d.season < N].depth
        cur = d[d.season == N].assign(z=lambda t: (t.depth - past.mean()) / past.std(), group=name)
        out.append(cur[cur.hurt])
    o = pd.concat(out)
    yc = o.res - o.groupby("group").res.transform("mean")
    xc = o.z - o.groupby("group").z.transform("mean")
    return (xc * yc).sum() / (xc * xc).sum(), len(o)


def I686():
    h = R.read("outputs/team-efficiency/off_next3_change/0d6fc9fb783b4198aafb17dc3f730bf1/history.parquet", ["game_id", "team", "off_rating", "def_rating"]).to_pandas()
    h["team"] = h.team.replace(FIX)
    h = h.drop_duplicates(["game_id", "team"])
    h["season"], h["week"] = h.game_id.str[:4].astype(int), h.game_id.str[5:7].astype(int)
    s = sched()
    s = s[s.season >= 1999]
    g = s[(s.location != "Neutral") & s.spread_line.notna()]
    m = g.merge(h[["game_id", "team", "off_rating", "def_rating"]].rename(columns={"team": "home_team", "off_rating": "ho", "def_rating": "hd"}), on=["game_id", "home_team"])
    m = m.merge(h[["game_id", "team", "off_rating", "def_rating"]].rename(columns={"team": "away_team", "off_rating": "ao", "def_rating": "ad"}), on=["game_id", "away_team"])
    f = m[m.season == 2016]
    co = ls(f.margin, f.ho - f.ao, f.hd - f.ad)
    h["net"] = co[1] * h.off_rating + co[2] * h.def_rating
    first = h.sort_values("week").groupby(["team", "season"]).net.first()
    ts = teamside()
    ts = ts[ts.season >= 1999]
    pts = ts.sign * ts.margin
    ws = ((pts > 0) + 0.5 * (pts == 0)).groupby([ts.team, ts.season]).mean()
    ws.index = ws.index.set_levels(ws.index.levels[1] + 1, level=1)
    j = pd.concat([first, ws.rename("ws")], axis=1, join="inner").reset_index()
    j = j[j.season >= 2017]
    fit = j[j.season < N]
    k = np.polyfit(fit.ws, fit.net, 1)
    j["gap"] = j.net - np.polyval(k, j.ws)
    sd = j[j.season < N].gap.std()
    gap = j.set_index(["team", "season"]).gap
    eh = g[(g.season == N) & (g.week <= 4)]
    x = gap.reindex(pd.MultiIndex.from_arrays([eh.home_team, eh.season])).to_numpy() - gap.reindex(pd.MultiIndex.from_arrays([eh.away_team, eh.season])).to_numpy()
    ok = ~np.isnan(x)
    return slope((eh.margin - eh.spread_line)[ok], x[ok] / sd), int(ok.sum())


def I30():
    p = pbp(["posteam", "defteam", "game_half", "qtr", "down", "ydstogo", "yardline_100", "score_differential", "wp", "epa", "play_type", "qb_dropback"], N, built=True)
    p = p[(p.season == N) & p.play_type.isin(["run", "pass"]) & p.posteam.notna()].copy()

    def without_game(who):
        s, g = p.groupby(who).epa, p.groupby([who, "game_id"]).epa
        return (s.transform("sum") - g.transform("sum")) / (s.transform("count") - g.transform("count"))

    p["def_str"], p["off_str"] = without_game("defteam"), without_game("posteam")
    h1 = p[p.game_half == "Half1"]
    p = p.join(h1.groupby(["game_id", "defteam"]).size().rename("fh"), on=["game_id", "defteam"]).join(h1.groupby(["game_id", "posteam"]).epa.mean().rename("ofh"), on=["game_id", "posteam"])
    d = p[(p.game_half == "Half2") & p.fh.notna() & p.epa.notna() & (p.qb_dropback == 1)]
    cats = pd.DataFrame({"dn": d.down.fillna(1).astype(int), "yl": (d.yardline_100 // 20).clip(0, 4), "q": d.qtr.clip(1, 5),
                         "sd": np.floor(d.score_differential.clip(-21, 21) / 7), "wp": np.floor(d.wp.fillna(0.5) * 5).clip(0, 4)}).astype(str)  # fmt: skip
    X = pd.concat([pd.get_dummies(cats, drop_first=True).astype(float),
                   pd.DataFrame({"fh10": d.fh / 10, "togo": d.ydstogo.clip(1, 20), "def_str": d.def_str, "off_str": d.off_str, "ofh": d.ofh}).fillna(0)], axis=1)  # fmt: skip
    b = ls(d.epa, *[X[k] for k in X.columns])
    return b[1 + list(X.columns).index("fh10")], len(d)


def I441():
    p = pbp(["defteam", "yards_gained", "epa", "rush", "qb_scramble", "qb_kneel", "run_location", "down"], 2016, built=True)
    r = p[(p.rush == 1) & (p.qb_scramble == 0) & (p.qb_kneel == 0) & p.run_location.notna() & p.down.notna() & p.epa.notna()].copy()
    r["succ"] = (r.epa > 0).astype(float)
    g = r.groupby(["defteam", "season", "week", "game_id"]).agg(n=("epa", "size"), sy=("yards_gained", "sum"), succ=("succ", "sum"), y=("epa", "mean")).reset_index()
    g = g.sort_values(["defteam", "season", "week"])
    for k in ("n", "sy", "succ"):
        g[f"c{k}"] = g.groupby(["defteam", "season"])[k].cumsum() - g[k]
    lg = r.groupby(["season", "week"]).yards_gained.agg(["sum", "size"]).sort_index().cumsum().shift(1)
    g = g.join((lg["sum"] / lg["size"]).rename("L"), on=["season", "week"]).dropna(subset=["L"])
    g["ypc"] = (g.csy + 60 * g.L) / (g.cn + 60)
    g["ds"] = (g.csucc + 60 * 0.403) / (g.cn + 60)
    tr, te = g[g.season < N], g[g.season == N]
    err = []
    for cols in (["ypc"], ["ypc", "ds"]):
        A = tr[cols].to_numpy(float)
        mu, sd = A.mean(0), A.std(0) + 1e-9
        Z = (A - mu) / sd
        b = np.linalg.solve(Z.T @ Z + np.eye(len(cols)), Z.T @ (tr.y - tr.y.mean()).to_numpy())
        pred = tr.y.mean() + (te[cols].to_numpy(float) - mu) / sd @ b
        err.append(((te.y.to_numpy() - pred) ** 2).sum())
    return 100 * (1 - err[1] / err[0]), len(te)


def I1522():
    who = ["qb_hit_1_player_id", "qb_hit_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id"]
    p = pbp(["qb_dropback", "play_type", "epa", "two_point_attempt", *who], 2018, built=True)
    db = p[(p.qb_dropback == 1) & p.play_type.isin(["pass", "run"]) & (p.two_point_attempt.fillna(0) == 0) & p.epa.notna()]
    ev = db.melt(id_vars=["game_id", "play_id"], value_vars=who, value_name="pid").dropna(subset=["pid"])[["game_id", "play_id", "pid"]].drop_duplicates().assign(h=1.0)
    on = db[["game_id", "play_id", "season"]].merge(part(["defense_players"], 2018), on=["game_id", "play_id"])
    on = on.assign(pid=on.defense_players.fillna("").str.split(";")).explode("pid")
    on = on[on.pid != ""].merge(ev, on=["game_id", "play_id", "pid"], how="left").fillna({"h": 0})
    x = on.groupby(["pid", "season"]).h.agg(["sum", "size"]).reset_index()
    pg = tab("player_game/pfr", ["gsis_id", "game_id", "season", "pfr_def_def_times_hurried", "pfr_def_def_pressures", "pfr_def_def_targets"], 2018)
    pos = tab("player_game/roster", ["gsis_id", "game_id", "season", "team", "depth_chart_position"], 2018)
    pg = pg[pg.game_id.isin(set(p.game_id))].merge(pos, on=["gsis_id", "game_id", "season"])
    f = pg.groupby(["gsis_id", "season"]).agg(hur=("pfr_def_def_times_hurried", "sum"), rows=("pfr_def_def_times_hurried", "count"), press=("pfr_def_def_pressures", "sum"),
                                             tgt=("pfr_def_def_targets", "sum"), pos=("depth_chart_position", mode1)).reset_index()  # fmt: skip
    x = x.merge(f, left_on=["pid", "season"], right_on=["gsis_id", "season"])
    x = x[(x["size"] >= 150) & (x.rows > 0)].copy()
    share = x.press / (x.press + x.tgt)
    x["group"] = np.select([x.pos.isin(["DE", "DT", "NT", "DL"]), (x.pos == "OLB") & (share > 0.5)], ["line", "edge"], "")
    x = x[x.group != ""].copy()
    x["h"], x["u"] = x["sum"] / x["size"], x.hur / x["size"]
    for k in ("h", "u"):
        x[k] -= x.groupby(["season", "group"])[k].transform("mean")
    last = x[["pid", "season", "group", "pos", "h", "u"]].assign(season=x.season + 1)
    j = x[["pid", "season", "h"]].rename(columns={"h": "y"}).merge(last, on=["pid", "season"])
    err, n = np.zeros(2), 0
    for g in ("line", "edge"):
        tr, te = j[(j.season < N) & (j.group == g)], j[(j.season == N) & (j.group == g)]
        used = [m for m in ("DE", "DL") if (tr.pos == m).any()]
        for i, cols in enumerate((["h"], ["h", "u"])):
            make = lambda t, cols=cols: np.column_stack([np.ones(len(t)), *[(t.pos == m) * 1.0 for m in used], *[t[c] for c in cols]]).astype(float)  # noqa: E731
            err[i] += ((te.y - make(te) @ (np.linalg.pinv(make(tr)) @ tr.y)) ** 2).sum()
        n += len(te)
    return 100 * (1 - err[1] / err[0]), n


def I260():
    p = pbp(["posteam", "defteam", "qb_dropback", "sack", "qb_hit", "down", "ydstogo", "shotgun"], 2016)
    p = p[(p.qb_dropback == 1) & p.posteam.notna() & p.down.notna()]
    p = p.merge(part(["was_pressure"], 2016), on=["game_id", "play_id"], how="left")
    p["sh"] = ((p.sack == 1) | (p.qb_hit == 1)).astype(float)
    p["dist"] = np.select([p.ydstogo <= 3, p.ydstogo <= 7], [1, 2], 3)
    p["sg"] = p.shotgun.fillna(0)
    p["pres"] = np.where(p.sack == 1, 1.0, p.was_pressure.astype(float))
    cell = ["down", "dist", "sg"]
    last = p.groupby(["season", *cell]).sh.mean().rename("last").reset_index()
    last["season"] += 1
    p = p.merge(last, on=["season", *cell], how="left")
    p["pe"] = p.pres - p.groupby(["season", *cell]).pres.transform("mean")
    p["over"] = p.sh - p["last"]
    g = p.groupby(["game_id", "season", "week", "posteam", "defteam"]).agg(n=("sh", "size"), res=("over", "sum"), y=("pe", "mean"), pn=("pres", "count")).reset_index()
    g.loc[g.season == 2016, "res"] = np.nan
    g = g.sort_values(["season", "week", "game_id", "posteam"]).reset_index(drop=True)

    def prior(who, col, window, k):
        out = pd.Series(0.0, index=g.index)
        for _, t in g[g[col].notna()].groupby(who):
            a = t[col].shift(1).rolling(window, min_periods=1).sum().fillna(0)
            b = t.n.shift(1).rolling(window, min_periods=1).sum().fillna(0)
            out[t.index] = a / (b + k)
        return out

    g["da"] = g.res - g.n * prior("posteam", "res", 16, 200.0)
    g["oa"] = g.res - g.n * prior("defteam", "res", 16, 200.0)
    g["d"], g["draw"], g["o"] = prior("defteam", "da", 8, 650.0), prior("defteam", "res", 8, 650.0), prior("posteam", "oa", 8, 200.0)
    g = g[(g.pn > 0) & (g.season >= 2017)]
    tr, te = g[g.season < N], g[g.season == N]
    err = []
    for col in ("draw", "d"):
        b = ls(tr.y, tr.o, tr[col], w=tr.pn)
        err.append((te.pn * (te.y - b[0] - b[1] * te.o - b[2] * te[col]) ** 2).sum())
    return 100 * (1 - err[1] / err[0]), len(te)


def I1247():
    cols = ["posteam", "defteam", "play_type", "epa", "yards_gained", "down", "ydstogo", "yardline_100", "shotgun", "two_point_attempt", "aborted_play", "qb_kneel", "rusher_player_id", "passer_player_id"]
    p = pbp(cols, N)
    p = p[p.season == N]
    ro = raw("weekly_rosters", ["season", "gsis_id", "position"], N).dropna().drop_duplicates("gsis_id")
    db = p[p.passer_player_id.notna()].groupby(["game_id", "posteam", "passer_player_id"]).size().rename("n").reset_index()
    st = db.sort_values(["n", "passer_player_id"]).groupby(["game_id", "posteam"]).tail(1).rename(columns={"passer_player_id": "qb"})
    run = p[(p.play_type == "run") & p.rusher_player_id.notna() & p.epa.notna()]
    qr = run.groupby(["game_id", "rusher_player_id"]).size().rename("qr")
    st = st.join(qr, on=["game_id", "qb"]).fillna({"qr": 0})
    g = st.groupby("qb").qr
    st["oth"] = (g.transform("sum") - st.qr) / (g.transform("size") - 1)
    backs = set(ro[ro.position.isin(["RB", "FB", "HB"])].gsis_id)
    line = set(ro[ro.position.isin(["OL", "T", "G", "C", "OT", "OG"])].gsis_id)
    blockers = line | set(ro[ro.position.isin(["TE", "FB"])].gsis_id)
    r = run[(run.two_point_attempt.fillna(0) == 0) & (run.aborted_play.fillna(0) == 0) & (run.qb_kneel.fillna(0) == 0) & run.down.notna() & run.rusher_player_id.isin(backs)]
    r = r.merge(part(["offense_players"], N), on=["game_id", "play_id"]).merge(st[["game_id", "posteam", "qb", "oth"]], on=["game_id", "posteam"])
    on = [str(v).split(";") for v in r.offense_players.fillna("")]
    keep = np.array([sum(x in line for x in v) >= 5 for v in on]) & r.oth.notna().to_numpy()
    r, on = r[keep].reset_index(drop=True), [v for v, k in zip(on, keep) if k]
    bl = [[x for x in v if x in blockers] for v in on]
    hc = teamside()
    hc = hc[hc.season == N].groupby("team").coach.agg(mode1)

    def rare(s, k):
        s = s.astype(str)
        return s.where(s.map(s.value_counts()) >= k, "rare")

    z = (r.oth - r.oth.mean()) / r.oth.std(ddof=0)
    cell = r.down.astype(int).astype(str) + "|" + pd.Series(np.digitize(r.ydstogo.clip(1, 20), [2, 3, 5, 8, 10, 11])).astype(str)
    X = [pd.get_dummies(cell), pd.get_dummies(np.digitize(r.yardline_100, [3, 6, 11, 21, 50, 80, 95]), drop_first=True), r.shotgun.fillna(0),
         pd.get_dummies(np.minimum([len(v) for v in bl], 8), drop_first=True), z]  # fmt: skip
    X = np.column_stack([np.asarray(a, float) for a in X])
    flat = pd.Series([x for v in bl for x in v])
    u, j = np.unique(rare(flat, 300), return_inverse=True)
    B = np.zeros((len(r), len(u)))
    np.add.at(B, (np.repeat(np.arange(len(r)), [len(v) for v in bl]), j), 1)
    Z = [pd.get_dummies(rare(r.rusher_player_id, 40)), B, pd.get_dummies(rare(r.qb, 60)), pd.get_dummies(r.posteam.map(hc)), pd.get_dummies(r.defteam)]
    Z = [np.asarray(a, float) for a in Z]
    pen = np.concatenate([np.zeros(X.shape[1]) + 1e-6, *[np.full(a.shape[1], 1 / s**2) for a, s in zip(Z, [0.04, 0.012, 0.03, 0.03, 0.05])]])
    W = np.column_stack([X, *Z])
    b = np.linalg.solve(W.T @ W + np.diag(pen), W.T @ r.epa.to_numpy(float))
    return b[X.shape[1] - 1], len(r)


def H321():
    f = raw("ftn_charting", ["game_id", "nflverse_play_id", "season", "week", "read_thrown"], P, {"nflverse_game_id": "game_id"})
    f = f.assign(play_id=f.nflverse_play_id.astype("int64"), read=f.read_thrown.astype(str))[["game_id", "play_id", "read"]]
    p = pbp(["posteam", "qb_dropback", "passer_player_id", "rusher_player_id"], P)
    d = p[p.qb_dropback == 1].merge(f, on=["game_id", "play_id"])
    d = d[d["read"].isin(["1", "2", "CHK", "SD", "DES"])]
    d = d.assign(qb=d.passer_player_id.fillna(d.rusher_player_id), one=(d["read"] == "1").astype(float)).dropna(subset=["qb"])
    q = d.groupby(["season", "posteam", "qb"]).one.agg(["mean", "size"]).reset_index()
    q = q[q["size"] >= 150].sort_values(["size", "qb"], ascending=False).drop_duplicates(["season", "posteam"]).copy()
    by = q.groupby("season")["mean"]
    q["z"] = (q["mean"] - by.transform("mean")) / by.transform("std")
    ts = teamside()
    hc = ts.groupby(["team", "season"]).coach.agg(["first", "nunique"])
    hc = hc[hc["nunique"] == 1]["first"]
    q["hc"] = hc.reindex(pd.MultiIndex.from_arrays([q.posteam, q.season])).to_numpy()
    q = q.dropna(subset=["hc"])
    a, b = q[q.season == P], q[q.season == N]
    qb_kept = a.merge(b, on="qb", suffixes=("", "_n"))
    qb_kept = qb_kept[(qb_kept.posteam != qb_kept.posteam_n) | (qb_kept.hc != qb_kept.hc_n)]
    coach_kept = a.merge(b, on="posteam", suffixes=("", "_n"))
    coach_kept = coach_kept[(coach_kept.hc == coach_kept.hc_n) & (coach_kept.qb != coach_kept.qb_n)]
    corr = lambda t: np.corrcoef(t.z, t.z_n)[0, 1]  # noqa: E731
    return corr(coach_kept) - corr(qb_kept), len(qb_kept) + len(coach_kept)


ROWS = ["H299", "H306", "H309", "H296", "H215", "H112", "H165", "H382", "I432", "I1242", "I745", "I1127", "I1720", "I942", "H202", "I604", "I686", "I30", "I441", "I1522", "I260", "I1247", "H321"]

if __name__ == "__main__":
    for row in sys.argv[1:] or ROWS:
        try:
            v, n = globals()[row]()
            print(f"{row}: {float(v):+.4f} on {n} cases", flush=True)
        except Exception as ex:  # one broken row must not hide the others
            import traceback

            print(f"{row}: FAILED {type(ex).__name__}: {ex}", flush=True)
            traceback.print_exc()
