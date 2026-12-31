"""Second half of the separate rebuild: the H402, I1597 and H399 gates, in pandas.

Uses only rebuild.py's own loaders. No closed answer is opened: H402 runs on a made-up next season,
I1597 only measures how often a planted gain would show, H399 only deals the two kinds at random.
Run from pcf/: python -u projects/war/coverage/rebuild_gates.py > .../rebuild_gates.txt
"""

import numpy as np
import pandas as pd
from rebuild import D, pbp, plant_forecasts, raw, walk
from scipy.stats import norm

rng = np.random.default_rng(77)
TEST = (2020, 2021, 2022, 2023)


def on_field(years):
    out = []
    for y in years:
        o = pd.read_parquet(f"{D}/tables/player_play/on_field/season={y}/data.parquet")
        o = o[o.side == "defense"][["game_id", "play_id", "team", "gsis_id", "position"]]
        out.append(o.assign(season=y))
    o = pd.concat(out, ignore_index=True).rename(columns={"gsis_id": "pid", "position": "pos"})
    return o.astype({"play_id": "int64"})


def plays(years, cols):
    p = pbp(years, cols).astype({"play_id": "int64"})
    part = pd.concat(
        [
            pd.read_parquet(f"{D}/tables/play/participation/season={y}/data.parquet")[
                ["game_id", "play_id", "number_of_pass_rushers", "time_to_throw", "was_pressure"]
            ]
            for y in years
        ]
    ).astype({"play_id": "int64"})
    p = p.drop(columns="number_of_pass_rushers", errors="ignore")
    return p.merge(part, on=["game_id", "play_id"], how="left")


def mode(s):
    m = s.dropna().mode()
    return m.sort_values().iloc[0] if len(m) else None


def positions(on):
    k = ["pid", "season"]
    out = []
    for col in ("pos", "team"):
        n = on.dropna(subset=[col]).groupby([*k, col]).size().rename("n").reset_index()
        n = n.sort_values([*k, "n", col], ascending=[True, True, False, True])
        out.append(n.drop_duplicates(k)[[*k, col]])
    return out[0].merge(out[1], on=k)


def pfr(years):
    ids = pd.concat([raw("weekly_rosters", y, ["gsis_id", "pfr_id"]) for y in range(2016, 2025)])
    ids = ids.dropna().drop_duplicates().sort_values(["pfr_id", "gsis_id"])
    ids = ids.drop_duplicates("pfr_id")
    w = pd.concat([raw("pfr_week_def", y) for y in years])
    w = w[w.game_type == "REG"].merge(ids, left_on="pfr_player_id", right_on="pfr_id")
    cols = ["def_yards_allowed", "def_pressures"]
    return w.groupby(["game_id", "gsis_id"])[cols].sum().reset_index()


def centre(s, cols, by):
    s[cols] = s[cols] - s.groupby(by)[cols].transform("mean")
    return s


def nxt(s, col):
    n = s[["pid", "season", "team", col]].assign(season=s.season - 1)
    n = n.rename(columns={"team": "team1", col: "next"})
    return s.merge(n, on=["pid", "season"]).sort_values(["pid", "season"])


def corr(v, y, season, i):
    d = pd.DataFrame({"s": season[i], "a": v[i], "b": y[i]})
    d[["a", "b"]] -= d.groupby("s")[["a", "b"]].transform("mean")
    a, b = d.a.to_numpy(), d.b.to_numpy()
    return a @ b / np.sqrt(a @ a * (b @ b))


def h402():
    years = range(2018, 2025)
    cols = ["passer_player_id", "receiver_player_id", "posteam", "sack", "air_yards"]
    p = plays(years, cols)
    ro = pd.concat([raw("rosters", y, ["gsis_id", "position", "season"]) for y in years]).dropna()
    ro = ro.sort_values(["gsis_id", "season", "position"]).drop_duplicates(["gsis_id", "season"])
    backs = set(map(tuple, ro[ro.position.isin(["RB", "FB"])][["gsis_id", "season"]].to_numpy()))
    ftn = pd.concat(
        [
            raw("ftn_charting", y, ["nflverse_game_id", "nflverse_play_id", "is_screen_pass"])
            for y in range(2022, 2025)
        ]
    )
    ftn.columns = ["game_id", "play_id", "screen"]
    p = p.merge(ftn.astype({"play_id": "int64"}), on=["game_id", "play_id"], how="left")
    back = [(r, s) in backs for r, s in zip(p.receiver_player_id, p.season, strict=True)]
    p["cd"] = (
        np.array(back) & p.air_yards.between(0, 5) & (p.sack == 0) & (p.screen.fillna(False) != 1)
    ).astype(float)
    p["fast"] = ((p.was_pressure.astype(float) == 1) & (p.time_to_throw <= 2.5)).astype(float)
    league = p.groupby("season").cd.mean()
    k = ["season", "passer_player_id"]
    game = p.groupby([*k, "game_id"]).cd.agg(["sum", "size"]).reset_index()
    other = game.groupby(k)[["sum", "size"]].transform("sum") - game[["sum", "size"]]
    game["habit"] = (other["sum"] + 100 * game.season.map(league)) / (other["size"] + 100)
    p = p.merge(game[[*k, "game_id", "habit"]], on=[*k, "game_id"], how="left")
    p["habit"] = p.habit.fillna(p.season.map(league))
    on = on_field(years)
    man = positions(on)
    dbs = on.merge(
        man[["pid", "season", "pos"]].rename(columns={"pos": "main"}), on=["pid", "season"]
    )
    dbs = dbs[dbs.main.isin(["CB", "FS", "SS"])].copy()
    dbs["grp"] = np.where(dbs.main == "CB", "CB", "S")
    dbs["ndb"] = dbs.groupby(["game_id", "play_id"]).pid.transform("size")
    j = dbs.merge(p[["game_id", "play_id", "cd", "fast", "habit"]], on=["game_id", "play_id"])
    j["credit"] = (j.cd * (1 - 0.5 * j.fast) - j.habit) / j.ndb
    s = j.groupby(["pid", "season"]).agg(
        snaps=("credit", "size"), credit=("credit", "sum"), grp=("grp", "first")
    )
    w = pfr(years).rename(columns={"gsis_id": "pid"})
    played = on[["pid", "season", "game_id"]].drop_duplicates()
    yards = played.merge(w, on=["game_id", "pid"], how="left").groupby(["pid", "season"])
    s = s.join(yards.def_yards_allowed.sum()).reset_index()
    s = s.merge(man[["pid", "season", "team"]], on=["pid", "season"])
    s = s[s.snaps >= 200].copy()
    s["rt"] = -s.def_yards_allowed.fillna(0) / s.snaps
    s["credit"] = s.credit / s.snaps
    s = centre(s, ["rt", "credit"], ["season", "grp"])
    pr = nxt(s, "rt")
    x, cr, season = pr.rt.to_numpy(), pr.credit.to_numpy(), pr.season.to_numpy()
    y_real, u = pr.next.to_numpy(), pd.factorize(pr.pid)[0]
    one = np.ones(len(x))
    base = np.column_stack([one, x])
    fitted = base @ np.linalg.lstsq(base, y_real, rcond=None)[0]
    e = y_real - fitted
    z = cr - base @ np.linalg.lstsq(base, cr, rcond=None)[0]
    z = z / z.std() * e.std()
    idx = np.flatnonzero(np.isin(season, TEST))
    grid = (0, 1, 2, 5, 10, 20, 50)

    def dealt():
        d = e.copy()
        for t in np.unique(season):
            i = np.flatnonzero(season == t)
            d[i] = e[rng.permutation(i)]
        return d

    def chosen(yy):
        new = x.copy()
        for t in TEST:
            best = max(
                grid,
                key=lambda g: np.mean(
                    [
                        np.corrcoef((x + g * cr)[season == q], yy[season == q])[0, 1]
                        for q in range(2018, t)
                    ]
                ),
            )
            new[season == t] = (x + best * cr)[season == t]
        return new

    deals = [dealt() for _ in range(100)]

    def true_gain(beta):
        out = []
        for d in deals[:40]:
            yy = fitted + d + beta * z
            out.append(corr(chosen(yy), yy, season, idx) - corr(x, yy, season, idx))
        return np.mean(out)

    lo, hi = 0.0, 1.0
    for _ in range(12):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if true_gain(mid) < 0.01 else (lo, mid)
    groups = [idx[u[idx] == g] for g in np.unique(u[idx])]
    found = null = 0
    for d in deals:
        for beta, planted in ((hi, True), (0.0, False)):
            yy = fitted + d + beta * z
            new = chosen(yy)
            out = []
            for _ in range(200):
                i = np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
                out.append(corr(new, yy, season, i) - corr(x, yy, season, i))
            hit = np.quantile(out, 0.025) > 0
            found += hit and planted
            null += hit and not planted
    print(
        f"H402 plant +0.01: found {found / len(deals):.0%}, nothing {null / len(deals):.0%} "
        f"({len(idx)} test pairs, {len(groups)} men)"
    )


def rushers():
    years = range(2016, 2025)
    cols = [
        "down",
        "ydstogo",
        "xpass",
        "sack_player_id",
        "half_sack_1_player_id",
        "half_sack_2_player_id",
        "qb_hit_1_player_id",
        "qb_hit_2_player_id",
    ]
    p = plays(years, cols)
    n = p.number_of_pass_rushers
    p["blitz"] = np.where(n.isna() | (n == 0), "x", np.where(n >= 5, "a", "b"))
    p["likely"] = np.where(p.xpass.isna(), "x", np.where(p.xpass >= 0.8, "a", "b"))
    p["togo"] = np.select([p.ydstogo <= 3, p.ydstogo <= 7], [0, 1], 2)
    on = on_field(years)
    man = positions(on)
    man = man[man.pos.isin(["DE", "DT", "NT", "OLB"])]
    on = on[["game_id", "play_id", "pid", "season"]].merge(man, on=["pid", "season"])
    on = on.merge(
        p[["game_id", "play_id", "down", "togo", "blitz", "likely"]], on=["game_id", "play_id"]
    )
    key = ["game_id", "play_id", "pid"]
    cred = pd.concat(
        [
            p[["game_id", "play_id", c]].rename(columns={c: "pid"}).assign(w=v)
            for c, v in (
                ("sack_player_id", 1.0),
                ("half_sack_1_player_id", 0.5),
                ("half_sack_2_player_id", 0.5),
            )
        ]
    ).dropna(subset=["pid"])
    hits = pd.concat(
        [
            p[["game_id", "play_id", c]].rename(columns={c: "pid"})
            for c in ("qb_hit_1_player_id", "qb_hit_2_player_id")
        ]
    ).dropna()
    on = on.merge(cred.groupby(key).w.sum().reset_index(), on=key, how="left")
    on = on.merge(hits.drop_duplicates().assign(h=1.0), on=key, how="left")
    on[["w", "h"]] = on[["w", "h"]].fillna(0)
    cell = ["season", "down", "togo", "blitz", "likely"]
    on["res"] = on.w - on.groupby(cell, dropna=False).w.transform("mean")
    return on


def i1597(on):
    s = on.groupby(["pid", "season"]).agg(
        n=("w", "size"), sk=("w", "sum"), hit=("h", "sum"), res=("res", "sum")
    )
    w = pfr(range(2018, 2025)).rename(columns={"gsis_id": "pid"})
    games = on[on.season >= 2018][["pid", "season", "game_id"]].drop_duplicates()
    prs = games.merge(w, on=["game_id", "pid"], how="left").groupby(["pid", "season"])
    s = s.join(prs.def_pressures.sum().rename("prs"), how="inner").reset_index()
    s = s.merge(on[["pid", "season", "pos", "team"]].drop_duplicates(), on=["pid", "season"])
    s = s[s.n >= 200].copy()
    for k in ("sk", "hit", "prs", "res"):
        s[k] = s[k] / s.n
    s = centre(s, ["sk", "hit", "prs", "res"], ["season", "pos"])
    pr = nxt(s, "sk")
    y, season, one = pr.next.to_numpy(), pr.season.to_numpy(), np.ones(len(pr))
    a = walk(np.column_stack([one, pr.sk, pr.hit, pr.prs]), y, season, TEST)
    b = walk(np.column_stack([one, pr.res, pr.hit, pr.prs]), y, season, TEST)
    m = ~np.isnan(a)
    seen = plant_forecasts(y[m], a[m], b[m], pr.pid.to_numpy()[m], 0.004, 200)
    print(f"I1597 plant +0.4%: found {seen:.0%} ({len(pr)} pairs, {m.sum()} tested)")


def h399(on, split):
    d = on[on[split] != "x"]
    q = d.groupby(["pid", "season"])[split].agg(na=lambda v: (v == "a").sum(), n="size")
    q["nb"] = q.n - q.na
    q = q[(q.na >= 60) & (q.nb >= 60)].reset_index()
    q["u"] = np.arange(len(q))
    d = d.merge(q[["pid", "season", "u"]], on=["pid", "season"]).sort_values("u")
    u, res, k = d.u.to_numpy(), d.res.to_numpy(), len(q)
    size = np.minimum(q.na, q.nb).to_numpy()
    j = q[["pid", "season", "u"]].merge(
        q[["pid", "season", "u"]].assign(season=q.season - 1), on=["pid", "season"]
    )
    i0, i1, season = j.u_x.to_numpy(), j.u_y.to_numpy(), j.season.to_numpy()
    who = pd.factorize(j.pid)[0]
    groups = [np.flatnonzero(who == g) for g in range(who.max() + 1)]
    start = np.r_[0, np.cumsum(np.bincount(u, minlength=k))]

    def dealt():
        """Each man's plays dealt into two piles of the same size, whatever their kind."""
        order = np.lexsort((rng.random(len(u)), u))
        rank = np.empty(len(u), int)
        rank[order] = np.arange(len(u)) - start[u[order]]
        out = []
        for low in (0, size):
            lo = low[u] if np.ndim(low) else low
            keep = (rank >= lo) & (rank < lo + size[u])
            out.append(np.bincount(u[keep], res[keep], k) / size)
        return out

    sets = [dealt() for _ in range(40)]
    ses = []
    for t in range(100):
        a, b = sets[t % 40]
        gaps = []
        for _ in range(200):
            i = np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
            gaps.append(corr(a[i0], a[i1], season, i) - corr(b[i0], b[i1], season, i))
        ses.append(np.std(gaps))
    se = np.mean(ses)
    print(
        f"H399 {split}: plant gap 0.05 found {norm.cdf(0.05 / se - 2.24):.0%} (standard error "
        f"{se:.3f}; {len(j)} pairs)"
    )


if __name__ == "__main__":
    h402()
    on = rushers()
    i1597(on)
    for split in ("blitz", "likely"):
        h399(on, split)
