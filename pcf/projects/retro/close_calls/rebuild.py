# ruff: noqa: E501
"""The 2025 numbers again, in separate pandas code (CC_NEW=2025 python .../rebuild.py).

Nothing is imported from measure.py, chains.py or the originals, except where said: H335 and H336 reuse the
original's player-week and team-game frames and only the estimate is written again. All rows come through
reader.py. Where a simpler expectation is used (cell means for a fitted model), the value differs a little;
the direction is what the count needs.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import reader as R

N = R.NEW
FIX = {"OAK": "LV", "SD": "LAC", "STL": "LA", "JAC": "JAX"}
out: dict[str, float] = {}


def fake(name, real, draws):
    d = np.asarray(draws)
    print(f"   {name} fake: mean {d.mean():+.3f}, 90% {np.quantile(d, 0.05):+.3f} to {np.quantile(d, 0.95):+.3f}; at or past the real one in {np.mean(d * np.sign(real) >= abs(real)):.0%}", flush=True)


def say(name, v, extra=""):
    out[name] = v
    print(f"{name}: {v:+.4f} {extra}", flush=True)


def raw(src, cols, first, rename=None):
    d = R.raw(src, cols, first=first, rename=rename).to_pandas()
    for k in ("posteam", "defteam", "home_team", "away_team", "penalty_team", "team"):
        if k in d:
            d[k] = d[k].replace(FIX)
    return d


PBP = raw("pbp", ["game_id", "play_id", "season", "week", "season_type", "home_team", "posteam", "defteam", "play_type", "epa", "down", "ydstogo", "yardline_100",
                  "drive", "two_point_attempt", "qb_dropback", "qb_spike", "qb_scramble", "sack", "air_yards", "passer_player_id", "rusher_player_id", "rush_attempt",
                  "game_half", "wp", "score_differential", "posteam_score", "defteam_score", "run_gap", "penalty_type", "penalty_team", "game_seconds_remaining", "qtr"], 2015)  # fmt: skip
PBP = PBP[PBP.season_type == "REG"].copy()
PBP["play_id"] = PBP.play_id.astype("int64")
PART = raw("participation", ["game_id", "play_id", "time_to_throw", "was_pressure", "defenders_in_box"], 2016, {"nflverse_game_id": "game_id"})
PART["play_id"] = PART.play_id.astype("int64")
PART = PART.drop_duplicates(["game_id", "play_id"])
S = R.schedule(["game_id", "season", "week", "game_type", "location", "home_team", "away_team", "home_score", "away_score", "spread_line", "total_line",
                "home_moneyline", "away_moneyline", "home_qb_id", "away_qb_id", "home_coach", "away_coach"]).to_pandas()  # fmt: skip
S = S[(S.game_type == "REG") & S.home_score.notna()].copy()
S[["home_team", "away_team"]] = S[["home_team", "away_team"]].replace(FIX)


def i87():
    t = pd.concat([S.assign(team=S.home_team, qb=S.home_qb_id), S.assign(team=S.away_team, qb=S.away_qb_id)])
    t = t[t.season == N].sort_values(["team", "week"])
    flagged = set()
    for _, g in t.groupby("team"):
        qbs, ids, since = list(g.qb), list(g.game_id), None
        for i in range(1, len(qbs)):
            since = 1 if qbs[i] != qbs[i - 1] else (since + 1 if since else None)
            if since and since <= 4:
                flagged.add(ids[i])
    g = S[(S.season == N) & S.total_line.notna()].copy()
    g["miss"] = g.home_score + g.away_score - g.total_line
    g["f"] = g.game_id.isin(flagged)
    base = g[~g.f].groupby("week").miss.mean()
    f = g[g.f & g.week.isin(base.index)]
    say("I87", float((f.miss - f.week.map(base)).mean()), f"({len(f)} games)")


def i681():
    from sklearn.linear_model import LogisticRegression

    s = S[(S.location != "Neutral") & (S.season >= 2007)].dropna(subset=["spread_line", "home_moneyline", "away_moneyline"]).copy()
    p = lambda v: np.where(v < 0, -v / (-v + 100), 100 / (v + 100))  # noqa: E731
    h, a = p(s.home_moneyline.to_numpy(float)), p(s.away_moneyline.to_numpy(float))
    margin = s.home_score - s.away_score
    s["win"] = (margin > 0) + 0.5 * (margin == 0)
    fit = s[(s.season <= 2012) & (margin != 0)]
    m = LogisticRegression(C=1e9, max_iter=10000).fit(fit[["spread_line"]], (fit.win == 1).astype(int))
    s["p_sp"] = m.predict_proba(s[["spread_line"]])[:, 1]
    s["gap"] = h / (h + a) - s.p_sp
    t = s[s.season == N]
    say("I681", float(np.polyfit(t.gap, t.win - t.p_sp, 1)[0]), f"({len(t)} games)")


def pairs(t: pd.DataFrame, key: str, cols: list[str]) -> pd.DataFrame:
    nx = t[[key, "season", *cols]].copy()
    nx["season"] -= 1
    j = t.merge(nx, on=[key, "season"], suffixes=("", "_n"))
    return j[j.season == N - 1]


def h161():
    p = PBP[PBP.play_type.isin(["run", "pass"]) & PBP.epa.notna() & PBP.posteam.notna() & (PBP.season >= 2006)]
    q = p[p.wp.between(0.05, 0.95) & p.game_half.isin(["Half1", "Half2"])]
    both = pd.concat([q.assign(team=q.posteam, e=q.epa), q.assign(team=q.defteam, e=-q.epa)])
    h = both.groupby(["game_id", "team", "game_half"]).e.mean().unstack().dropna().reset_index()
    second = PBP[(PBP.game_half == "Half2") & PBP.posteam.notna() & PBP.posteam_score.notna()].sort_values(["game_id", "play_id"]).groupby("game_id").first()
    lead = pd.Series(np.where(second.posteam == second.home_team, 1, -1) * (second.posteam_score - second.defteam_score), index=second.index)
    h = h.merge(S[["game_id", "season", "home_team", "spread_line", "home_coach", "away_coach"]], on="game_id")
    home = h.team == h.home_team
    h["sd"] = lead.reindex(h.game_id).to_numpy() * np.where(home, 1, -1)
    h["spr"] = h.spread_line * np.where(home, 1, -1)
    h["coach"] = np.where(home, h.home_coach, h.away_coach)
    h = h.dropna(subset=["sd", "spr"])
    X = np.column_stack([np.ones(len(h)), h.sd, h.spr, h.Half1])
    d = (h.Half2 - h.Half1).to_numpy()
    h["adj"] = d - X @ np.linalg.lstsq(X, d, rcond=None)[0]
    t = h.groupby(["team", "season"]).agg(v=("adj", "mean"), coach=("coach", lambda c: c.mode().sort_values().iloc[0])).reset_index()
    j = pairs(t, "team", ["v", "coach"])
    j = j[j.coach == j.coach_n]
    say("H161", float(j.v.corr(j.v_n)), f"({len(j)} team pairs)")


def h155():
    p = PBP[(PBP.qb_dropback == 1) & (PBP.qb_spike != 1) & (PBP.season >= N - 1)][["game_id", "play_id", "season", "defteam", "sack"]]
    d = p.merge(PART, on=["game_id", "play_id"])
    d["pres"] = np.where(d.sack == 1, 1.0, d.was_pressure.astype(float))
    d = d.dropna(subset=["pres"])
    q = d[(d.sack == 0) & d.time_to_throw.notna()].groupby("season").time_to_throw.quantile(0.10, interpolation="nearest")
    d["trim"] = np.where((d.sack == 0) & (d.time_to_throw < d.season.map(q)), 0.0, d.pres)
    t = d.groupby(["defteam", "season"])[["pres", "trim"]].mean().reset_index()
    j = pairs(t, "defteam", ["pres", "trim"])
    say("H155", float(j.trim.corr(j.trim_n) - j.pres.corr(j.pres_n)), f"(plain r {j.pres.corr(j.pres_n):+.3f}, trimmed {j.trim.corr(j.trim_n):+.3f}, {len(j)} defenses)")


def h184():
    d = PBP.merge(PART[["game_id", "play_id", "time_to_throw"]], on=["game_id", "play_id"], how="left")
    ok = (d.qb_dropback == 1) & d.time_to_throw.between(0.001, 9.999) & d.down.notna()
    cell = d.down.astype("Int64").astype(str) + "_" + d.ydstogo.clip(upper=15).astype(str) + "_" + d.qtr.astype(str)
    usual = d[ok & (d.season < N) & (d.season >= 2016)].groupby(cell[ok & (d.season < N) & (d.season >= 2016)]).time_to_throw.mean()
    d["r"] = np.where(ok, d.time_to_throw - cell.map(usual), np.nan)
    d = d[(d.season == N) & d.posteam.notna()].sort_values(["game_id", "play_id"]).copy()
    d["flag"] = ((d.penalty_type == "Roughing the Passer") & (d.penalty_team == d.defteam)).astype(int)
    d["after"] = (d.groupby(["game_id", "posteam"]).flag.cumsum() - d.flag) >= 1
    games = {k: g for k, g in d.groupby(["game_id", "posteam"])}
    cut = {k: g[g.after].game_seconds_remaining.max() for k, g in games.items() if g.after.any()}

    def gap(g, after):
        a, b = g.r[after].mean(), g.r[~after].mean()
        return a - b

    treated = np.nanmean([gap(games[k], games[k].after) for k in cut])
    times = np.array(list(cut.values()))
    rng = np.random.default_rng(11)
    control = []
    rest = [g for k, g in games.items() if k not in cut]
    for _ in range(100):
        control.append(np.nanmean([gap(g, g.game_seconds_remaining < T) for g, T in zip(rest, rng.choice(times, len(rest)))]))
    say("H184", float(treated - np.mean(control)), f"({len(cut)} offense-games)")


def i193():
    r = raw("weekly_rosters", ["season", "gsis_id", "position"], 2006).dropna().drop_duplicates(["gsis_id", "season"])
    p = PBP[(PBP.rush_attempt == 1) & (PBP.two_point_attempt == 0) & (PBP.season >= N - 2)]
    p = p.merge(r, left_on=["rusher_player_id", "season"], right_on=["gsis_id", "season"])
    c = p[p.position.isin(["RB", "FB"])].groupby(["posteam", "season", "gsis_id"]).size().rename("car").reset_index()
    c["split"] = c.car / c.groupby(["posteam", "season"]).car.transform("sum")
    lead = c.sort_values(["car", "gsis_id"], ascending=[False, True]).drop_duplicates(["posteam", "season"])
    a = lead[lead.season == N - 1]
    b = lead[lead.season == N]
    prev = lead[lead.season == N - 1].set_index("posteam").split
    j = a.merge(b, on="gsis_id", suffixes=("", "_b"))
    j = j[j.posteam != j.posteam_b]
    j["b_prev"] = j.posteam_b.map(prev)
    X = np.column_stack([np.ones(len(j)), j.split, j.b_prev])
    say("I193", float(np.linalg.lstsq(X, j.split_b, rcond=None)[0][1]), f"({len(j)} moves)")


def i1077():
    d = R.table("play/pbp", ["game_id", "play_id", "season", "season_type", "play_type", "epa", "down", "ydstogo", "yardline_100", "posteam", "drive", "two_point_attempt"], first=1999).to_pandas()
    d = d[(d.season_type == "REG") & d.play_type.isin(["run", "pass"]) & (d.two_point_attempt == 0)].dropna(subset=["epa", "down", "drive", "posteam"]).copy()
    d["posteam"] = d.posteam.replace(FIX)
    d["cell"] = list(zip(d.down.astype(int), d.ydstogo.clip(1, 15).astype(int), (d.yardline_100 // 10).astype(int)))
    total = d.groupby(["cell", "season"]).epa.agg(["sum", "size"]).groupby(level=0).cumsum() - d.groupby(["cell", "season"]).epa.agg(["sum", "size"])
    expect = (total["sum"] / total["size"].where(total["size"] > 0)).rename("x")
    d = d.join(expect, on=["cell", "season"])
    d = d[d.season >= 2000]
    d["res"] = d.epa - d.x.fillna(0)
    d["opening"] = d.groupby(["game_id", "posteam"]).drive.rank(method="dense") <= 2
    m = d.groupby(["posteam", "season", "opening"]).res.mean().unstack()
    e = (m[True] - m[False]).rename("edge").reset_index().rename(columns={"posteam": "team"})
    t = pd.concat([S.assign(team=S.home_team, coach=S.home_coach), S.assign(team=S.away_team, coach=S.away_coach)])
    k = t.groupby(["team", "season", "coach"]).size().rename("n").reset_index().sort_values(["n", "coach"], ascending=[False, True]).drop_duplicates(["team", "season"])
    e = e.merge(k, on=["team", "season"])
    past = e[e.season < N].groupby("coach").edge.agg(["mean", "size"])
    j = e[e.season == N].join(past, on="coach")
    j = j[j["size"] >= 2]
    say("I1077", float(j.edge.corr(j["mean"])), f"({len(j)} coaches)")


def h416():
    p = PBP[PBP.play_type.isin(["run", "pass"]) & (PBP.two_point_attempt == 0) & PBP.epa.notna() & PBP.game_half.isin(["Half1", "Half2"]) & (PBP.season == N)]
    extra = raw("pbp", ["game_id", "play_id", "qb_kneel", "aborted_play", "first_down", "pass_touchdown", "rush_touchdown"], N)
    p = p.merge(extra, on=["game_id", "play_id"])
    runs = p[(p.play_type == "run") & (p.qb_scramble == 0) & (p.qb_kneel == 0) & (p.aborted_play == 0)]
    drops = p[(p.qb_dropback == 1) & (p.qb_spike == 0)].copy()
    drops["moved"] = ((drops.first_down == 1) | (drops.pass_touchdown == 1) | (drops.rush_touchdown == 1)).astype(float)
    key = ["game_id", "posteam", "defteam", "home_team", "game_half"]
    t = runs.groupby(key).epa.agg(run="mean", nr="size").join(drops.groupby(key).moved.agg(fd="mean", nd="size"))
    t = t[(t.nr >= 5) & (t.nd >= 5)][["run", "fd"]].unstack("game_half").dropna().reset_index()
    X = pd.concat([pd.get_dummies(t.posteam), pd.get_dummies(t.defteam, drop_first=True).add_prefix("d_")], axis=1).astype(float)
    X["home"] = (t[("posteam", "")] == t[("home_team", "")]).astype(float)
    X["fd1"] = t[("fd", "Half1")]
    sd = t[("run", "Half1")] - X[list(X.columns[:-2])].to_numpy() @ np.linalg.lstsq(X[list(X.columns[:-2])].to_numpy(), t[("run", "Half1")], rcond=None)[0]
    X["run1"] = t[("run", "Half1")] / sd.std(ddof=0)
    b = np.linalg.lstsq(X.to_numpy(float), t[("fd", "Half2")], rcond=None)[0]
    say("H416", float(b[-1]), f"({len(t)} team-games)")


def health():
    inj = R.table("player_game/injury", ["gsis_id", "game_id", "report_status"], first=N).to_pandas()
    st = R.table("roster_week", ["gsis_id", "game_id", "status"], first=N).to_pandas()
    a = inj[inj.report_status.isin(["Out", "Doubtful"])]
    b = st[st.status.isin(["RES", "PUP", "RSN"])]
    return set(zip(a.gsis_id, a.game_id)) | set(zip(b.gsis_id, b.game_id))


def h407():
    p = PBP[(PBP.season == N) & (PBP.play_type == "pass") & (PBP.two_point_attempt == 0) & PBP.passer_player_id.notna() & PBP.epa.notna()]
    f = R.table("play/ftn", ["game_id", "play_id", "read_thrown", "season"], first=N).to_pandas().drop_duplicates(["game_id", "play_id"])
    d = p.merge(f[["game_id", "play_id", "read_thrown"]], on=["game_id", "play_id"], how="left")
    top = p.groupby(["game_id", "posteam", "passer_player_id"]).size().rename("n").reset_index().sort_values("n", ascending=False).drop_duplicates(["game_id", "posteam"])
    games = top.groupby(["posteam", "passer_player_id"]).size()
    usual = games[games >= 4].sort_values(ascending=False).reset_index().drop_duplicates("posteam")
    d = d[d.air_yards.notna() & (d.sack == 0) & d.read_thrown.notna()].copy()
    d["first"] = (d.read_thrown.astype(str) == "1").astype(float)
    d["r"] = d["first"] - d.groupby([d.down, d.ydstogo.clip(upper=12), d.yardline_100 // 20])["first"].transform("mean")
    hurt, threw = health(), set(zip(p.game_id, p.passer_player_id))
    num = den = n = 0
    for team, q in zip(usual.posteam, usual.passer_player_id):
        g = top[top.posteam == team].game_id
        miss = [x for x in g if (x, q) not in threw and (q, x) in hurt]
        a = d[(d.posteam == team) & d.game_id.isin(miss) & (d.passer_player_id != q)].r
        b = d[(d.posteam == team) & (d.passer_player_id == q)].r
        if len(a) and len(b):
            w = len(a) * len(b) / (len(a) + len(b))
            num, den, n = num + w * (a.mean() - b.mean()), den + w, n + 1
    say("H407", float(100 * num / den), f"points ({n} team-seasons)")
    rng, draws, cells = np.random.default_rng(5), [], []
    for team, q in zip(usual.posteam, usual.passer_player_id):
        mine = d[(d.posteam == team) & (d.passer_player_id == q)].groupby("game_id").r.agg(["sum", "size"])
        k = len([x for x in top[top.posteam == team].game_id if (x, q) not in threw and (q, x) in hurt])
        if k and len(mine) > k:
            cells.append((mine.to_numpy(float), k))
    for _ in range(2000):
        num = den = 0.0
        for m, k in cells:
            pick = np.zeros(len(m), bool)
            pick[rng.choice(len(m), k, replace=False)] = True
            a, b = m[pick].sum(0), m[~pick].sum(0)
            w = a[1] * b[1] / (a[1] + b[1])
            num, den = num + w * (a[0] / a[1] - b[0] / b[1]), den + w
        draws.append(100 * num / den)
    fake("H407 (the usual passer's own games called missed)", out["H407"], draws)


def h357():
    p = PBP[PBP.season.isin([N - 1, N]) & (PBP.play_type == "run") & (PBP.two_point_attempt == 0) & PBP.posteam.notna() & PBP.epa.notna()]
    on = R.table("player_play/on_field", ["game_id", "play_id", "side", "gsis_id", "position", "season"], first=N - 1).to_pandas()
    on = on[on.side == "defense"].drop_duplicates(["game_id", "play_id", "gsis_id"]).drop(columns="season")
    on["play_id"] = on.play_id.astype("int64")
    on = on.merge(p[["game_id", "play_id", "season", "defteam"]], on=["game_id", "play_id"])
    total = on.groupby(["gsis_id", "season"]).size()
    v = R.facts("interim/war_run_value/values_succ.parquet", ["pid", "season", "value", "side", "reader"], year="season").to_pandas()
    v = v[(v.side == "d") & (v.reader == "chosen") & (v.season == N - 1)].drop_duplicates("pid").set_index("pid").value
    cur = on[on.season == N]
    sn = cur.groupby(["gsis_id", "defteam"]).agg(n=("play_id", "size"), pos=("position", lambda s: s.mode().sort_values().iloc[0] if s.notna().any() else None)).reset_index()
    ok = set(total[(total >= 200)].xs(N - 1, level="season").index)
    sn = sn[sn.pos.isin(["DT", "NT"]) & (sn.n >= 150) & sn.gsis_id.isin(ok) & sn.gsis_id.isin(v.index)]
    best = sn.assign(v=sn.gsis_id.map(v)).sort_values("v", ascending=False).drop_duplicates("defteam")
    runs = p[(p.season == N) & (p.qb_scramble != 1)].merge(PART[["game_id", "play_id", "defenders_in_box"]], on=["game_id", "play_id"])
    runs = runs[pd.to_numeric(runs.defenders_in_box, errors="coerce").notna()].copy()
    runs["out"] = (runs.run_gap == "end").astype(float)
    runs["cell"] = list(zip(runs.down, runs.ydstogo.clip(1, 12) // 2, runs.yardline_100 // 20, pd.to_numeric(runs.defenders_in_box).clip(5, 9)))
    present = set(zip(cur.game_id, cur.play_id, cur.gsis_id))
    num = den = 0.0
    used = 0
    cells, rng = [], np.random.default_rng(7)
    for team, star in zip(best.defteam, best.gsis_id):
        r = runs[runs.defteam == team].copy()
        r["on"] = [(g, q, star) in present for g, q in zip(r.game_id, r.play_id)]
        if r.on.sum() < 50 or (~r.on).sum() < 50:
            continue
        used += 1
        for _, g in r.groupby("cell"):
            cells.append((g.out.to_numpy(float), g.on.to_numpy(bool)))
            a, b = g[g.on].out, g[~g.on].out
            if len(a) and len(b):
                w = len(a) * len(b) / (len(a) + len(b))
                num, den = num + w * (a.mean() - b.mean()), den + w
    say("H357", float(100 * num / den), f"points ({used} tackles)")
    draws = []
    for _ in range(1000):
        num = den = 0.0
        for y, lab in cells:
            k = lab.sum()
            if 0 < k < len(y):
                a = y[rng.permutation(len(y))[:k]].sum()
                w = k * (len(y) - k) / len(y)
                num, den = num + w * (a / k - (y.sum() - a) / (len(y) - k)), den + w
        draws.append(100 * num / den)
    fake("H357 (his on-field marks shuffled)", out["H357"], draws)


def h335():
    """The original's player-week frame; the estimate written again (season-position-week cells)."""
    import n30

    n30._common()
    import n30_h335 as H

    d = H.build().to_pandas()
    d = d[d.season == N].copy()
    cell = [d.pos, d.week]
    X = np.column_stack([(d[k] - d.groupby(cell)[k].transform("mean")) for k in ("z", "age", "share", "past")]).astype(float)
    y = (d.y - d.groupby(cell).y.transform("mean")).to_numpy(float)
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    say("H335", float(100 * b[0] / d.y.mean()), f"percent per SD ({len(d)} player-weeks)")


def h336():
    """The original's team-game frame; the estimate written again (one pooled within-segment difference)."""
    import n30

    n30._common()
    import n30_h336 as H

    t = H.game_table().to_pandas()
    t = t[(t.season == N) & t.good_out.notna()].copy()
    t["o"] = t.good_out.astype(float)
    total = 0.0
    for share, sign in (("play_action", 1), ("screens", 1), ("runs", -1), ("deep", -1)):
        y = 100 * t[f"{share}_sum"] / t[f"{share}_n"]
        x = t.o - t.groupby("segment").o.transform("mean")
        total += sign * float((x * (y - y.groupby(t.segment).transform("mean"))).sum() / (x * x).sum())
    say("H336", total, f"points ({int(t.o.sum())} games with one out)")
    rng, draws = np.random.default_rng(6), []
    Y = np.column_stack([sign * 100 * t[f"{k}_sum"] / t[f"{k}_n"] for k, sign in (("play_action", 1), ("screens", 1), ("runs", -1), ("deep", -1))]).sum(1)
    seg = t.segment.factorize()[0]
    y = Y - (np.bincount(seg, Y) / np.bincount(seg))[seg]
    o = t.o.to_numpy()
    home = np.argsort(seg, kind="stable")
    for _ in range(2000):
        lab = np.empty_like(o)
        lab[home] = o[np.lexsort((rng.random(len(o)), seg))]
        x = lab - (np.bincount(seg, lab) / np.bincount(seg))[seg]
        draws.append(float((x * y).sum() / (x * x).sum()))
    fake("H336 (out games moved within the segment)", total, draws)


if __name__ == "__main__":
    for f in (h407, h335, h336, h357, h416, h161, h155, h184, i87, i681, i193, i1077):
        f()
