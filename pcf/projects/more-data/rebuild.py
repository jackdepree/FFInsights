# ruff: noqa: E501, E731, B007, B023, B026, B905, SIM905  (exploration scripts)
"""Second rebuild of part A's opened items, in pandas from the raw files. Shares no code with the rest.

Run from pcf/ with PCF_DATA_DIR set: python projects/more-data/rebuild.py
"""

import glob
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

RAW = os.environ["PCF_DATA_DIR"] + "/raw/nflverse"
YEARS = range(1999, 2025)
MOVED = {
    "OAK": "LV",
    "SD": "LAC",
    "STL": "LA",
    "ARZ": "ARI",
    "BLT": "BAL",
    "CLV": "CLE",
    "HST": "HOU",
    "SL": "LA",
}
NOTGT = set(range(2003, 2009))
COLS = [
    "season_type", "game_id", "season", "week", "posteam", "defteam", "play_type", "down", "yardline_100",
    "yards_gained", "epa", "wp", "success", "series", "fixed_drive", "complete_pass", "sack", "pass_attempt",
    "qb_scramble", "tackled_for_loss", "passer_player_id", "receiver_player_id", "rusher_player_id",
    "passing_yards", "receiving_yards", "rushing_yards", "pass_touchdown", "rush_touchdown", "interception",
    "solo_tackle_1_player_id", "assist_tackle_1_player_id", "sack_player_id", "total_home_score",
    "total_away_score", "game_half",
]  # fmt: skip
rng = np.random.default_rng(20261228)


def one(path):
    return glob.glob(path, recursive=True)[0]


def read_plays():
    out = []
    for y in YEARS:
        d = pd.read_parquet(one(f"{RAW}/pbp/season={y}/*.parquet"), columns=COLS)
        out.append(d[d.season_type == "REG"])
    d = pd.concat(out, ignore_index=True)
    d[["posteam", "defteam"]] = d[["posteam", "defteam"]].replace(MOVED)
    return d


def read_rosters():
    r = pd.concat(
        [
            pd.read_parquet(
                one(f"{RAW}/rosters/season={y}/*.parquet"),
                columns=["season", "position", "gsis_id", "birth_date"],
            )
            for y in YEARS
        ]
    )
    r = r.dropna(subset=["gsis_id"]).drop_duplicates(["season", "gsis_id"])
    grp = {
        k: g
        for g, ks in {
            "DL": "DE DT NT",
            "LB": "OLB ILB MLB",
            "DB": "CB S FS SS SAF",
            "OL": "T G C OT OG",
            "RB": "FB HB",
        }.items()
        for k in ks.split()
    }
    r["pos"] = r.position.replace(grp)
    r["born"] = pd.to_datetime(r.birth_date.astype(str), errors="coerce").dt.year
    return r.rename(columns={"gsis_id": "pid"})[["season", "pid", "pos", "born"]]


def read_sched():
    s = pd.read_parquet(one(f"{RAW}/schedules/**/*.parquet"))
    s = s[(s.game_type == "REG") & s.season.between(1999, 2024)].copy()
    s[["home_team", "away_team"]] = s[["home_team", "away_team"]].replace(MOVED)
    return s


P = read_plays()
R = read_rosters()
S = read_sched()
LIVE = P[P.down.notna() & P.play_type.isin(["pass", "run"])]


def player_games():
    key = ["season", "week", "game_id", "posteam"]
    rec = LIVE[(LIVE.pass_attempt == 1) & LIVE.receiver_player_id.notna() & (LIVE.sack == 0)]
    run = LIVE[(LIVE.play_type == "run") & LIVE.rusher_player_id.notna()]
    thr = LIVE[(LIVE.pass_attempt == 1) & LIVE.passer_player_id.notna()]
    a = (
        rec.assign(one=1)
        .groupby([*key, "receiver_player_id"])
        .agg(tgt=("one", "sum"), rec=("complete_pass", "sum"), recyd=("receiving_yards", "sum"))
    )
    b = (
        run.assign(one=1, rz=(run.yardline_100 <= 20).astype(int))
        .groupby([*key, "rusher_player_id"])
        .agg(
            car=("one", "sum"),
            rushyd=("rushing_yards", "sum"),
            rushtd=("rush_touchdown", "sum"),
            scr=("qb_scramble", "sum"),
            rzcar=("rz", "sum"),
        )
    )
    c = (
        thr.assign(one=1)
        .groupby([*key, "passer_player_id"])
        .agg(
            att=("one", "sum"),
            passyd=("passing_yards", "sum"),
            passepa=("epa", "sum"),
            passtd=("pass_touchdown", "sum"),
            ints=("interception", "sum"),
            sacks=("sack", "sum"),
        )
    )
    for t in (a, b, c):
        t.index.names = ["season", "week", "game_id", "team", "pid"]
    d = pd.concat([a, b, c], axis=1).fillna(0.0).reset_index()
    return d.merge(R[["season", "pid", "pos"]], on=["season", "pid"], how="left")


G = player_games()


def team_table():
    d = LIVE[LIVE.epa.notna()]
    key = ["game_id", "posteam"]
    t = d.groupby([*key, "season", "week", "defteam"]).agg(plays=("epa", "size")).reset_index()
    run = (
        d[d.play_type == "run"]
        .groupby(key)
        .agg(runn=("epa", "size"), runyd=("yards_gained", "sum"))
    )
    series = (
        d.drop_duplicates([*key, "fixed_drive", "series"]).groupby(key).size().rename("nseries")
    )
    t = t.merge(run, on=key, how="left").merge(series, on=key, how="left")
    return t.rename(columns={"posteam": "team", "defteam": "opp"})


T = team_table()


def before(d, col, by, n, need):
    """Mean of up to n earlier rows in the group (rows already in order)."""
    return d.groupby(by, sort=False)[col].transform(
        lambda x: x.shift(1).rolling(n, min_periods=need).mean()
    )


def walk_errors(d, cols):
    X = np.column_stack([np.ones(len(d)), d[cols].to_numpy(float)])
    y, season = d.y.to_numpy(float), d.season.to_numpy()
    err = np.full(len(d), np.nan)
    for s in np.unique(season)[2:]:
        tr, te = season < s, season == s
        beta = np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
        err[te] = (y[te] - X[te] @ beta) ** 2
    return err


def cluster_weights(keys, draws=4000):
    ids, inv = np.unique(np.asarray(keys).astype(str), return_inverse=True)
    n = len(ids)
    return inv, rng.multinomial(n, np.full(n, 1 / n), size=draws)


def summarise(season, value):
    """value(mask) for old, new and pooled."""
    return {
        "old": value(season <= 2015),
        "new": value(season > 2015),
        "pooled": value(np.full(len(season), True)),
    }


def gain(d, base, alt, cl):
    d = (
        d.dropna(subset=list(dict.fromkeys([*base, *alt, "y"])))
        .sort_values("season", kind="stable")
        .reset_index(drop=True)
    )
    e0, e1 = walk_errors(d, base), walk_errors(d, alt)
    ok = np.isfinite(e0)
    season = d.season.to_numpy()
    out = summarise(season, lambda m: 100 * (1 - e1[m & ok].sum() / e0[m & ok].sum()))
    inv, W = cluster_weights(d[cl].to_numpy()[ok])
    a, b = np.bincount(inv, e0[ok]), np.bincount(inv, e1[ok])
    out["range"] = list(np.quantile(100 * (1 - (W @ b) / (W @ a)), [0.05, 0.95]))
    out["n"] = int(ok.sum())
    return out


def coefficient(d, x, controls, cl):
    d = d.dropna(subset=[x, *controls, "y"]).reset_index(drop=True)
    cols = [x, *controls]
    season = d.season.to_numpy()

    def resid(m):
        z = d.loc[m, [*cols, "y"]].astype(float)
        z = z - z.groupby(d.season[m]).transform("mean")
        return z[cols].to_numpy(), z.y.to_numpy()

    out = summarise(season, lambda m: float(np.linalg.lstsq(*resid(m), rcond=None)[0][0]))
    X, y = resid(np.full(len(d), True))
    inv, W = cluster_weights(d[cl].to_numpy(), 2000)
    n, k = W.shape[1], X.shape[1]
    xx, xy = np.zeros((n, k, k)), np.zeros((n, k))
    np.add.at(xx, inv, X[:, :, None] * X[:, None, :])
    np.add.at(xy, inv, X * y[:, None])
    beta = np.linalg.solve(
        np.einsum("bn,nij->bij", W, xx) + 1e-12 * np.eye(k), (W @ xy)[..., None]
    )[:, 0, 0]
    out["range"] = list(np.quantile(beta, [0.05, 0.95]))
    out["n"] = len(d)
    return out


def average(d):
    season, y = d.season.to_numpy(), d.y.to_numpy(float)
    out = summarise(season, lambda m: float(y[m].mean()))
    inv, W = cluster_weights(d.cl.to_numpy())
    out["range"] = list(
        np.quantile((W @ np.bincount(inv, y)) / (W @ np.bincount(inv)), [0.05, 0.95])
    )
    out["n"] = len(d)
    return out


def next_season(d, cols):
    later = d[["pid", "season", *cols]].assign(season=d.season - 1)
    return d.merge(later, on=["pid", "season"], suffixes=("", "_n"))


def f64():
    c = LIVE[(LIVE.play_type == "run") & LIVE.rusher_player_id.notna()]
    c = c[["season", "rusher_player_id", "yardline_100", "rush_touchdown"]].rename(
        columns={"rusher_player_id": "pid"}
    )
    y = c.yardline_100
    c["b"] = np.select([y <= 10, y <= 20, y <= 50], [y, 15, 35], 75)
    out = []
    for season in range(2000, 2025):
        rate = c[c.season < season].groupby("b").rush_touchdown.mean()
        now = c[c.season == season]
        out.append(now.assign(over=now.rush_touchdown - now.b.map(rate)))
    d = (
        pd.concat(out)
        .groupby(["season", "pid"])
        .agg(n=("over", "size"), over=("over", "sum"))
        .reset_index()
    )
    d = d[d.n >= 30].assign(rate=lambda x: x.over / x.n)
    d = next_season(d, ["rate"]).assign(y=lambda x: x.rate_n)
    return coefficient(d, "rate", [], "pid")


def f124():
    tot = (
        G.groupby(["season", "pid"])[
            [
                "att",
                "scr",
                "recyd",
                "tgt",
                "rec",
                "rushyd",
                "car",
                "passepa",
                "passtd",
                "ints",
                "sacks",
            ]
        ]
        .sum()
        .reset_index()
    )
    tot["plays"] = tot.att + tot.scr
    spec = [
        ("ypt", "recyd", "tgt", 30, True), ("catch", "rec", "tgt", 30, True), ("ypc", "rushyd", "car", 50, False),
        ("epa", "passepa", "att", 150, False), ("td", "passtd", "att", 150, False), ("int", "ints", "att", 150, False),
        ("sack", "sacks", "att", 150, False), ("scr", "scr", "plays", 150, False),
    ]  # fmt: skip
    parts = []
    for name, num, den, floor, targets in spec:
        d = tot[tot[den] >= floor]
        if targets:
            d = d[~d.season.isin(NOTGT)]
        r = d[num] / d[den]
        g = r.groupby(d.season)
        z = d[["season", "pid"]].assign(z=(r - g.transform("mean")) / g.transform("std"))
        j = next_season(z, ["z"]).merge(
            z.assign(season=z.season + 1).rename(columns={"z": "prev"}), on=["pid", "season"]
        )
        parts.append(j.assign(rate=name))
    d = pd.concat(parts, ignore_index=True).assign(y=lambda x: x.z_n)
    base, extra = [], []
    for name, *_ in spec:
        d[f"z_{name}"] = (d.rate == name) * d.z
        d[f"t_{name}"] = (d.rate == name) * (d.z - d.prev)
        base.append(f"z_{name}")
        extra.append(f"t_{name}")
    return gain(d, base, base + extra, "pid")


def qb_games():
    d = G.assign(team_car=G.groupby(["game_id", "team"]).car.transform("sum"))
    return (
        d[(d.pos == "QB") & (d.att >= 15)]
        .sort_values(["pid", "season", "week"])
        .reset_index(drop=True)
    )


def f933():
    d = qb_games()
    d["f"] = before(d, "passyd", "pid", 8, 8)
    d = d[d.f.notna()].copy()
    d["miss"] = (d.passyd - d.f).abs()
    d["last4"] = before(d, "miss", "pid", 4, 4)
    d["career"] = d.groupby("pid").miss.transform(lambda x: x.shift(1).expanding().mean())
    d = d[d.groupby("pid").cumcount() >= 8].assign(y=lambda x: x.miss)
    return gain(d, ["last4"], ["last4", "career"], "pid")


def f953():
    d = qb_games()
    d["share"] = d.car / d.team_car.clip(lower=1)
    d["f"] = before(d, "rushyd", "pid", 8, 4)
    d["sh"] = before(d, "share", "pid", 8, 4)
    return gain(d.assign(y=d.rushyd), ["f"], ["f", "sh"], "pid")


def f991():
    a = T.sort_values(["opp", "season", "week"]).reset_index(drop=True)
    a["ypc"] = a.runyd / a.runn
    a["weak"] = before(a, "ypc", "opp", 8, 4)
    g = G[~G.season.isin(NOTGT)]
    g = g.assign(rbt=g.tgt * (g.pos == "RB"))
    d = g.groupby(["season", "week", "game_id", "team"])[["rbt", "tgt"]].sum().reset_index()
    d["y"] = 100 * d.rbt / d.tgt
    d = d.sort_values(["team", "season", "week"]).reset_index(drop=True)
    d["own"] = before(d, "y", "team", 8, 4)
    d = d.merge(a[["game_id", "team", "weak"]], on=["game_id", "team"]).dropna(
        subset=["weak", "own", "y"]
    )
    by = d.groupby("season").weak
    d["weak"] = (d.weak - by.transform("mean")) / by.transform("std")
    return coefficient(d, "weak", ["own"], "team")


def team_side():
    cols = [
        "game_id",
        "home_score",
        "away_score",
        "home_team",
        "away_team",
        "home_rest",
        "away_rest",
        "div_game",
        "spread_line",
        "total_line",
    ]
    out = []
    for me, them, sign in (("home", "away", 1), ("away", "home", -1)):
        s = S[cols]
        out.append(
            pd.DataFrame(
                {
                    "game_id": s.game_id, "team": s[f"{me}_team"], "opp": s[f"{them}_team"], "home": sign == 1,
                    "margin": s[f"{me}_score"] - s[f"{them}_score"], "rest": s[f"{me}_rest"], "div": s.div_game,
                    "spread": sign * s.spread_line, "implied": s.total_line / 2 + sign * s.spread_line / 2,
                }
            )
        )  # fmt: skip
    return pd.concat(out, ignore_index=True)


SIDE = team_side()


def skill_games():
    d = G[G.pos.isin(["WR", "TE", "RB"]) & ~G.season.isin(NOTGT) & ((G.tgt + G.car) > 0)]
    return d.sort_values(["pid", "season", "week"]).reset_index(drop=True)


def dummies(d, names):
    for p in names:
        d[f"is_{p}"] = (d.pos == p).astype(float)
    return [f"is_{p}" for p in names]


def f1002():
    d = skill_games()
    a = d.groupby(["season", "week", "game_id", "team", "pos"]).recyd.sum().reset_index()
    a = (
        a.merge(SIDE[["game_id", "team", "opp"]], on=["game_id", "team"])
        .sort_values(["opp", "pos", "season", "week"])
        .reset_index(drop=True)
    )
    a["allow"] = before(a, "recyd", ["opp", "pos"], 8, 4)
    d["f"] = before(d, "recyd", "pid", 8, 4)
    d["ft"] = before(d, "tgt", "pid", 8, 4)
    last = d.groupby("pid").team.shift(1)
    d["new"] = np.where(last.isna(), np.nan, (d.team != last).astype(float))
    d = d.merge(
        SIDE[["game_id", "team", "rest", "div", "spread", "implied"]], on=["game_id", "team"]
    )
    d = d.merge(R[["season", "pid", "born"]], on=["season", "pid"], how="left")
    d = d.merge(a[["game_id", "team", "pos", "allow"]], on=["game_id", "team", "pos"], how="left")
    d = d.assign(age=d.season - d.born, y=d.recyd)
    base = [*dummies(d, ["WR", "TE", "RB"]), "f", "ft"]
    return gain(d, base, [*base, "rest", "div", "age", "implied", "spread", "new", "allow"], "pid")


def h268():
    d = skill_games()
    tot = (
        G.groupby(["game_id", "team"])[["tgt", "car", "att"]]
        .sum()
        .add_prefix("team_")
        .reset_index()
    )
    d = d.merge(tot, on=["game_id", "team"]).merge(
        T[["game_id", "team", "plays", "nseries"]], on=["game_id", "team"]
    )
    d = d.sort_values(["pid", "season", "week"]).reset_index(drop=True)
    d["y"] = d.recyd + d.rushyd
    d["ts"] = d.tgt / d.team_tgt.clip(lower=1)
    d["cs"] = d.car / d.team_car.clip(lower=1)
    d["tpd"] = d.tgt / d.team_att.clip(lower=1)
    d["cpp"] = d.car / d.plays
    d["ypd"] = d.y / d.nseries
    base, more = ["y", "tgt", "car"], ["ts", "cs", "tpd", "cpp", "ypd"]
    for k in base + more:
        d[f"t_{k}"] = before(d, k, "pid", 8, 4)
    b = [*dummies(d, ["RB", "WR", "TE"]), *[f"t_{k}" for k in base]]
    return gain(d, b, [*b, *[f"t_{k}" for k in more]], "pid")


def h355():
    parts = []
    for col in ("solo_tackle_1_player_id", "assist_tackle_1_player_id", "sack_player_id"):
        x = LIVE[LIVE[col].notna()]
        tfl = (
            (x.play_type == "run") & (x.tackled_for_loss == 1) & (col == "solo_tackle_1_player_id")
        ).astype(int)
        parts.append(
            x[["season", "game_id", "defteam", col]]
            .rename(columns={col: "pid", "defteam": "team"})
            .assign(tfl=tfl)
        )
    d = pd.concat(parts).groupby(["season", "game_id", "team", "pid"]).tfl.sum().reset_index()
    d = d.merge(R[["season", "pid", "pos"]], on=["season", "pid"])
    d = d[d.pos.isin(["DL", "LB", "DB"])]
    y = (
        d.groupby(["season", "pid"])
        .agg(
            g=("tfl", "size"),
            tfl=("tfl", "sum"),
            team=("team", lambda t: t.mode().iloc[0]),
            pos=("pos", "first"),
        )
        .reset_index()
    )
    y = y[y.g >= 8].assign(r=lambda x: x.tfl / x.g)
    d = next_season(y, ["r", "team"])
    d["mover"] = (d.team != d.team_n).astype(float)
    d = d.assign(y=d.r_n, x=d.r * d.mover)
    dummies(d, ["DL", "LB"])
    return coefficient(d, "x", ["r", "mover", "is_DL", "is_LB"], "pid")


def h3():
    w = P[P.wp.notna() & P.posteam.notna() & P.play_type.isin(["pass", "run"])]
    w = pd.concat(
        [
            w[["game_id", "posteam", "wp"]].rename(columns={"posteam": "team"}),
            w[["game_id", "defteam"]].assign(wp=1 - w.wp).rename(columns={"defteam": "team"}),
        ]
    )
    w = w.groupby(["game_id", "team"]).wp.mean().reset_index()
    d = T[["game_id", "team", "opp", "season", "week"]]
    d = d[(d.game_id + d.opp).isin(d.game_id + d.team)]
    d = d.merge(SIDE[["game_id", "team", "margin", "home"]], on=["game_id", "team"]).merge(
        w, on=["game_id", "team"]
    )
    d = d.sort_values(["team", "season", "week"]).reset_index(drop=True)
    d["m"] = before(d, "margin", "team", 8, 4)
    d["w"] = before(d, "wp", "team", 8, 4)
    j = d[d.home].merge(d[~d.home][["game_id", "m", "w"]], on="game_id", suffixes=("", "_a"))
    j = j.assign(y=j.margin, m=j.m - j.m_a, w=j.w - j.w_a, cl=j.season)
    return gain(j, ["m"], ["m", "w"], "cl")


def h9():
    rows = []
    for season, g in S.dropna(subset=["home_score", "away_score"]).groupby("season"):
        teams = pd.Index(sorted(set(g.home_team) | set(g.away_team)))
        h, a = teams.get_indexer(g.home_team), teams.get_indexer(g.away_team)
        m = (g.home_score - g.away_score).to_numpy(float)
        n, k = len(m), len(teams)
        X = np.column_stack([np.eye(k)[h] - np.eye(k)[a], np.ones(n)])
        fit = X @ np.linalg.lstsq(X, m, rcond=None)[0]
        sd = np.sqrt(((m - fit) ** 2).sum() / (n - k))
        sims = np.round(fit + sd * rng.standard_normal((400, n)))
        edge = np.eye(k * k)[h * k + a] - np.eye(k * k)[a * k + h]
        win = ((np.vstack([m, sims]) @ edge).reshape(-1, k, k) > 0).astype(float)
        met = (win + win.transpose(0, 2, 1) > 0).astype(float)
        cyc = np.trace(win @ win @ win, axis1=1, axis2=2) / 3
        full = np.trace(met @ met @ met, axis1=1, axis2=2) / 6
        share = cyc / full
        rows.append({"season": season, "cl": season, "y": share[0] - share[1:].mean()})
    return average(pd.DataFrame(rows))


def i1135():
    half = (
        P[P.game_half == "Half1"].groupby("game_id")[["total_home_score", "total_away_score"]].max()
    )
    g = S.dropna(subset=["home_score", "spread_line", "total_line"]).merge(
        half, left_on="game_id", right_index=True
    )
    dh = g.home_score - g.total_home_score - (g.total_line + g.spread_line) / 4
    da = g.away_score - g.total_away_score - (g.total_line - g.spread_line) / 4
    league = pd.concat([dh, da]).groupby(pd.concat([g.season, g.season])).mean()
    g = g.assign(y=-(dh + da - 2 * g.season.map(league)), cl=g.game_id)
    return average(g[g.total_home_score != g.total_away_score])


def f62():
    d = G[G.pos == "QB"].assign(half=lambda x: np.where(x.week <= 8, 1, 2))
    h = (
        d.groupby(["season", "pid", "half"])
        .agg(
            g=("att", "size"),
            yds=("rushyd", "sum"),
            car=("car", "sum"),
            rz=("rzcar", "sum"),
            td=("rushtd", "sum"),
        )
        .reset_index()
    )
    a = h[(h.half == 1) & (h.g >= 4)].assign(
        yg=lambda x: x.yds / x.g, cg=lambda x: x.car / x.g, rzg=lambda x: x.rz / x.g
    )
    d = a.merge(
        h[h.half == 2][["season", "pid", "td"]].rename(columns={"td": "y"}), on=["season", "pid"]
    )
    return gain(d, ["yg", "cg"], ["yg", "cg", "rzg"], "pid")


if __name__ == "__main__":
    items = {"F64": f64, "F124": f124, "F933": f933, "F953": f953, "F991": f991, "F1002": f1002,
             "F62": f62, "H3": h3, "H9": h9, "H268": h268, "H355": h355, "I1135": i1135}  # fmt: skip
    out = {}
    for name, fn in items.items():
        out[name] = fn()
        r = out[name]
        print(
            f"{name:6} n={r['n']:6} old {r['old']:.4f} new {r['new']:.4f} pooled {r['pooled']:.4f} [{r['range'][0]:.4f}, {r['range'][1]:.4f}]",
            flush=True,
        )
    Path(__file__).parent.joinpath("explore/rebuild.json").write_text(
        json.dumps(out, indent=1, default=float)
    )
