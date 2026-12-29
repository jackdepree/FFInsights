"""One data set per test: readings, held covariates, labels, strata and planted sizes.

Each builder returns {reading: dict(y, x, t, strata, size, game)}. Nothing here compares the
real labels with an outcome.
"""

import common as c
import numpy as np
import pandas as pd

SIZES_1 = {"D": -0.5, "C": -3.0, "R": 0.10, "I": -1.0}


def item(y, x, t, strata, size, game):
    return dict(
        y=np.asarray(y, "float64"),
        x=np.asarray(x, "float64"),
        t=np.asarray(t, "float64"),
        strata=np.asarray(strata),
        size=size,
        game=np.asarray(game),
    )


# ---------- test 1 ----------


def bounce(which, after=True, q=None):
    """which = 'int' or 'fumble'."""
    p = c.with_charting(c.plays())
    v = c.window_values(p)
    if which == "int":
        ev = c.events_interception(p)
        x = c.event_x(ev, "depth")
        strata = ev.season.astype(str)
        w = c.windows(p, v, ev, "Rf", True, after)
    else:
        ev = c.fumbles(p)
        x = c.event_x(ev, "kind")
        strata = ev.season.astype(str) + ev.kind
        w = c.windows(p, v, ev, "Rp", False, after)
    return {n: item(w[n], x, ev["T"], strata, SIZES_1[n], ev.game_id) for n in w.columns}, ev


# ---------- test 2 ----------


def goal_line():
    p = c.plays()
    off = p.play_type.isin(["run", "pass"]) & (p.aborted_play != 1)
    # how the ball got there: the row before, same drive, that was a play
    real = p[p.play_type.notna() & p.posteam.notna()]
    prev = real.groupby(["game_id", "fixed_drive", "posteam"])[
        ["play_type", "penalty", "yardline_100", "qb_dropback"]
    ].shift()
    for col in prev:
        p["prev_" + col] = prev[col]
    other = p[off & ~p.yardline_100.isin([1, 2])]
    g = other.groupby(["season", "posteam"])
    gg = other.groupby(["season", "posteam", "game_id"])
    rates = gg[["qb_dropback", "epa"]].agg(["sum", "count"])
    for col, name in [("qb_dropback", "team_pass"), ("epa", "team_epa")]:
        s = g[col].sum().reindex(rates.index.droplevel(2)).to_numpy()
        n = g[col].count().reindex(rates.index.droplevel(2)).to_numpy()
        rates[name] = (s - rates[(col, "sum")].to_numpy()) / (n - rates[(col, "count")].to_numpy())
    r = rates[["team_pass", "team_epa"]]
    r.columns = ["team_pass", "team_epa"]
    ev = p[off & p.down.isin([1, 2]) & p.yardline_100.isin([1, 2])]
    ev = ev.join(r, on=["season", "posteam", "game_id"]).copy()
    ev["at1"] = (ev.yardline_100 == 1).astype(float)
    ev["call_pass"] = (ev.qb_dropback == 1).astype(float)
    ev["td"] = ((ev.touchdown == 1) & (ev.epa > 0)).astype(float)
    ev["got"] = np.select(
        [ev.prev_penalty == 1, ev.prev_qb_dropback == 1, ev.prev_play_type == "run"],
        ["penalty", "pass", "run"],
        "drive start or other",
    )
    return ev.reset_index(drop=True)


def goal_x(ev, extra=()):
    cols = [
        np.ones(len(ev)),
        ev.down == 2,
        ev.score_differential,
        ev.game_seconds_remaining / 3600,
        *(ev.qtr == k for k in (2, 3, 4)),
        ev.team_spread,
        ev.team_pass,
        ev.team_epa,
        *(ev.got == k for k in ("penalty", "pass", "run")),
        *(ev.season == s for s in range(2017, 2025)),
        *extra,
    ]
    return np.column_stack([np.asarray(col, "float64") for col in cols])


def spot_items(ev):
    st = ev.down.astype(int).astype(str) + "-" + ev.season.astype(str)
    out = {
        "call": item(ev.call_pass * 100, goal_x(ev), ev.at1, st, -8.0, ev.game_id),
        "touchdown": item(ev.td * 100, goal_x(ev), ev.at1, st, 8.0, ev.game_id),
    }
    for s, name in [(1, "runpass1"), (2, "runpass2")]:
        e = ev[ev.yardline_100 == s]
        out[name] = item(
            e.td * 100,
            goal_x(e),
            1 - e.call_pass,
            e.down.astype(int).astype(str) + "-" + e.season.astype(str),
            8.0,
            e.game_id,
        )
    return out


# ---------- test 3 ----------


def close_events(p, quarters):
    m = (
        p.play_type.isin(["run", "pass"])
        & p.down.isin([3, 4])
        & p.ydstogo.between(1, 3)
        & p.qtr.isin(quarters)
        & (p.goal_to_go == 0)
        & (p.interception != 1)
        & (p.fumble_lost != 1)
        & ((p.yards_gained == p.ydstogo) | (p.yards_gained == p.ydstogo - 1))
    )
    e = p[m].copy()
    e["made"] = (e.yards_gained == e.ydstogo).astype(float)
    return e


def defense_games(p):
    """One row per defense per game: fourth- and first-quarter pressure, runs and backups."""
    a = c.load("participation", ["game_id", "play_id", "was_pressure", "defense_players"])
    d = p[p.play_type.isin(["run", "pass"]) & p.defteam.notna()].merge(
        a, on=["game_id", "play_id"], how="left"
    )
    key = ["season", "defteam", "game_id"]
    ids = d[key + ["play_id", "qtr"]].assign(player=d.defense_players.str.split(";"))
    ids = ids.explode("player")
    ids = ids[ids.player.fillna("").str.len() > 0]
    game_n = ids.groupby(key + ["player"]).size().rename("g").reset_index()
    game_n["season_n"] = game_n.groupby(["season", "defteam", "player"]).g.transform("sum")
    # every season player against every game, so a starter who missed the game still counts
    total = game_n.groupby(["season", "defteam", "player"]).g.sum().rename("s").reset_index()
    games = game_n[key].drop_duplicates()
    cross = games.merge(total, on=["season", "defteam"]).merge(
        game_n[key + ["player", "g"]], on=key + ["player"], how="left"
    )
    cross["other"] = cross.s - cross.g.fillna(0)
    top = cross.sort_values(key + ["other", "player"], ascending=[True, True, True, False, True])
    top = top.groupby(key).head(11)[key + ["player"]].assign(starter=1.0)
    ids = ids.merge(top, on=key + ["player"], how="left")
    ids["backup"] = (1 - ids.starter.fillna(0)) * 100
    drop = d.qb_dropback == 1
    d["pressure"] = np.where(drop, ((d.was_pressure == True) | (d.sack == 1)) * 100.0, np.nan)  # noqa: E712
    run = (
        (d.play_type == "run")
        & (d.qb_dropback != 1)
        & (d.rush_attempt == 1)
        & (d.aborted_play != 1)
    )
    d["ypc"] = np.where(run, d.yards_gained, np.nan)
    out = {}
    for qtr in (1, 4):
        g = d[d.qtr == qtr].groupby(key)[["pressure", "ypc"]].mean()
        g["backup"] = ids[ids.qtr == qtr].groupby(key).backup.mean()
        out[qtr] = g
    start4 = d[d.qtr == 4].groupby(key).score_differential.first()
    out["margin4"] = -start4  # the defense's lead
    return out


def inches(after=True):
    p = c.plays()
    g = defense_games(p)
    ev = close_events(p, [1, 2, 3] if after else [2, 3]).sort_values(
        ["season", "defteam", "game_id"], kind="stable"
    )
    key = ["season", "defteam", "game_id"]
    units = ev.groupby(key).agg(
        n=("made", "size"),
        made=("made", "sum"),
        one=("ydstogo", lambda s: (s == 1).mean()),
        three=("ydstogo", lambda s: (s == 3).mean()),
        field=("yardline_100", "mean"),
    )
    y = g[4 if after else 1]
    season = y.groupby(["season", "defteam"]).transform("sum")
    count = y.groupby(["season", "defteam"]).transform("count")
    base = (season - y.fillna(0)) / (count - y.notna())
    units = units.join(g["margin4"].rename("margin"))
    starts = np.r_[0, np.cumsum(units.n.to_numpy())[:-1]]
    strata = (
        ev.season.astype(str) + "-" + ev.down.astype(int).astype(str) + "-" + ev.ydstogo.astype(str)
    )
    u = units.reset_index()
    games = u.game_id
    held = [
        np.ones(len(u)),
        *(u.n == k for k in (2, 3, 4)),
        u.n,
        u.one,
        u.three,
        u.field,
        *(u.season == s for s in range(2017, 2025)),
    ]
    out = {}
    for name, size in [("pressure", -1.0), ("ypc", 0.10), ("backup", 0.5)]:
        own = base[name].reindex(units.index).to_numpy()
        margin = u.margin.fillna(0) if after else u.margin * 0
        x = np.column_stack([np.asarray(col, "float64") for col in [*held, margin, own]])
        yy = y[name].reindex(units.index).to_numpy("float64")
        yy = np.where(np.isfinite(x).all(axis=1), yy, np.nan)
        it = item(yy, np.nan_to_num(x), u.made, strata, size, games)
        it["events"] = ev.made.to_numpy()
        it["starts"] = starts
        out[name] = it
    return out, ev


def unit_deals(it, n, seed):
    """Deal made and missed among events, then count made per defense-game."""
    d = c.deals(it["events"], it["strata"], n, seed)
    return np.add.reduceat(d, it["starts"], axis=0)


# ---------- I1710: does the coach punish the bounce ----------


def coach():
    p = c.plays()
    off = p[p.play_type.isin(["run", "pass"]) & (p.aborted_play != 1)]
    run = off.rusher_player_id.where(off.rush_attempt == 1)
    rec = off.receiver_player_id.where(off.pass_attempt == 1)
    off = off.assign(who=run.fillna(rec))
    off = off[off.who.notna()]
    team = off.groupby(["season", "posteam", "game_id"]).size()
    mine = off.groupby(["season", "posteam", "who", "game_id"]).size()
    games = {k: g for k, g in off.groupby(["game_id", "posteam"], sort=False)}
    order = off[["season", "posteam", "week", "game_id"]].drop_duplicates()
    order = order.sort_values(["season", "posteam", "week"])
    order["next"] = order.groupby(["season", "posteam"]).game_id.shift(-1)
    nxt = order.set_index(["game_id", "posteam"])["next"]
    ev = c.fumbles(p)
    ev = ev[ev.kind.isin(["run", "catch"]) & ev.fumbled_1_player_id.notna()].copy()
    rows = []
    for e in ev.itertuples():
        who = e.fumbled_1_player_id
        m = mine.get((e.season, e.posteam, who))
        if m is None:
            rows.append((np.nan,) * 4)
            continue
        t = team[(e.season, e.posteam)]
        follow = nxt.get((e.game_id, e.posteam))

        def usual(out, m=m, t=t):
            keep = m[~m.index.isin(out)]
            n = t.reindex(keep.index).sum()
            return keep.sum() / n * 100 if n else np.nan

        g = games[(e.game_id, e.posteam)]
        shares = []
        for part in (g[g.fixed_drive > e.fixed_drive], g[g.fixed_drive < e.fixed_drive]):
            shares.append((part.who == who).mean() * 100 if len(part) >= 3 else np.nan)
        base = usual([e.game_id])
        after = (
            m.get(follow, 0) / t[follow] * 100 - usual([e.game_id, follow])
            if isinstance(follow, str)
            else np.nan
        )
        rows.append((shares[0] - base, after, shares[1] - base, base))
    w = np.array(rows, "float64")
    x = np.column_stack([c.event_x(ev, "kind"), np.nan_to_num(w[:, 3])])
    st = ev.season.astype(str) + ev.kind
    out = {
        "later": item(w[:, 0], x, ev["T"], st, -3.0, ev.game_id),
        "next": item(w[:, 1], x, ev["T"], st, -2.0, ev.game_id),
    }
    before = {"before": item(w[:, 2], x, ev["T"], st, -3.0, ev.game_id)}
    return out, before


# ---------- I1711: does the line get fooled ----------


def market():
    p = c.plays()
    f = c.fumbles(p)
    keep = 1 - f.groupby("kind")["T"].mean()
    f["own"] = (1 - f["T"]) - f.kind.map(keep)  # recoveries above the type's rate
    luck = f.groupby(["game_id", "posteam"]).own.sum()
    g = p.drop_duplicates("game_id")[
        ["game_id", "season", "week", "home_team", "away_team", "result", "spread_line"]
    ]
    rows = []
    for side, other, sign in [("home_team", "away_team", 1), ("away_team", "home_team", -1)]:
        rows.append(
            pd.DataFrame(
                dict(
                    game_id=g.game_id,
                    season=g.season,
                    week=g.week,
                    team=g[side],
                    opp=g[other],
                    ats=sign * (g.result - g.spread_line),
                    line=sign * g.spread_line,
                )  # fmt: skip
            )
        )
    t = pd.concat(rows).sort_values(["season", "team", "week"]).reset_index(drop=True)
    own = luck.reindex(pd.MultiIndex.from_frame(t[["game_id", "team"]])).fillna(0).to_numpy()
    theirs = luck.reindex(pd.MultiIndex.from_frame(t[["game_id", "opp"]])).fillna(0).to_numpy()
    t["luck"] = own - theirs
    by = t.groupby(["season", "team"])
    t["next"] = by.ats.shift(-1)
    t["prev"] = by.ats.shift(1)
    t["next_game"] = by.game_id.shift(-1)
    x = np.column_stack(
        [np.ones(len(t))] + [(t.season == s).to_numpy("float64") for s in range(2017, 2025)]
    )
    out = {"next": item(t["next"], x, t.luck, t.season, -0.5, t.game_id)}
    checks = {
        "before": item(t.prev, x, t.luck, t.season, -0.5, t.game_id),
        "same": item(t.ats, x, t.luck, t.season, 3.0, t.game_id),
    }
    return out, checks, t
