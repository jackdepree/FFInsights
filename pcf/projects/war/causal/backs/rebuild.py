"""A second build of every deciding number, in pandas with its own loading and fitting (nothing
from common.py): the gap's slope beside the whole run, the fall with the lead back out, the back's
share, and the whole-run ranking."""

from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse"
YEARS = range(2016, 2025)


def load(kind, y, cols):
    return pd.concat([pd.read_parquet(f, columns=cols) for f in glob.glob(f"{D}/{kind}/season={y}/*.parquet")])


def the_runs():
    out = []
    for y in YEARS:
        r = load("rosters", y, ["gsis_id", "position"]).dropna()
        pos = r.groupby("gsis_id").position.agg(lambda s: s.mode().sort_values().iloc[0])
        rb = set(pos[pos.isin(["RB", "FB", "HB"])].index)
        p = load("pbp", y, ["game_id", "play_id", "week", "season_type", "posteam", "defteam", "play_type", "epa",
                            "two_point_attempt", "qb_scramble", "aborted_play", "down", "ydstogo", "yardline_100", "rusher_player_id"])
        p = p[(p.season_type == "REG") & (p.play_type == "run") & p.epa.notna() & (p.two_point_attempt.fillna(0) == 0)
              & (p.aborted_play.fillna(0) == 0) & (p.qb_scramble.fillna(0) == 0) & p.rusher_player_id.isin(rb)]
        b = load("participation", y, ["nflverse_game_id", "play_id", "defenders_in_box"]).drop_duplicates(["nflverse_game_id", "play_id"])
        b.columns = ["game_id", "play_id", "box"]
        p = p.astype({"play_id": float}).merge(b.astype({"play_id": float}), on=["game_id", "play_id"], how="left")
        out.append(p.assign(season=y))
    x = pd.concat(out, ignore_index=True).rename(columns={"rusher_player_id": "pid", "posteam": "team"})
    cells = pd.DataFrame({
        "d": x.down.fillna(1).astype(int).astype(str),
        "tg": pd.cut(x.ydstogo, [-np.inf, 1, 2, 3, 6, 9, 10, np.inf]).astype(str),
        "yl": pd.cut(x.yardline_100, [-np.inf, 1, 2, 5, 10, 20, 50, 80, np.inf]).astype(str),
        "bx": np.where(x.box.isna() | (x.box == 0), "na", x.box.clip(6, 9).fillna(0).astype(int).astype(str)),
    })
    X = np.column_stack([np.ones(len(x)), pd.get_dummies(cells).to_numpy(float)])
    pen = 5.0 * np.eye(X.shape[1])
    pen[0, 0] = 0
    res = np.empty(len(x))

    def fit(m):
        return np.linalg.solve(X[m].T @ X[m] + pen, X[m].T @ x.epa.to_numpy()[m])

    season, team = x.season.to_numpy(), x.team.to_numpy()
    for y in YEARS:
        if y > 2016:
            m = season == y
            res[m] = x.epa.to_numpy()[m] - X[m] @ fit(season < y)
        else:
            for t in np.unique(team[season == y]):
                m = (season == y) & (team == t)
                res[m] = x.epa.to_numpy()[m] - X[m] @ fit((season == y) & (team != t))
    return x.assign(res=res)


def stint_table(x):
    st = x.groupby(["season", "team", "pid"]).agg(n=("epa", "size"), epa=("epa", "sum"), res=("res", "sum")).reset_index()
    tot = st.groupby(["season", "team"])[["n", "res"]].transform("sum")
    m = tot.n - st.n
    st["gap"] = np.where(m > 0, st.res / st.n - (tot.res - st.res) / m.where(m > 0), 0.0)
    st["neff"] = np.where(m > 0, 1 / (1 / st.n + 1 / m.where(m > 0)), 0.0)
    return st


def season_table(st):
    avg = st.groupby("season").epa.sum() / st.groupby("season").n.sum()
    st = st.assign(gn=st.gap * st.n)
    sv = st.groupby(["pid", "season"]).agg(runs=("n", "sum"), epa=("epa", "sum"), gn=("gn", "sum"), neff=("neff", "sum")).reset_index()
    main_team = st.sort_values("n", ascending=False).drop_duplicates(["pid", "season"]).set_index(["pid", "season"]).team
    sv["team"] = main_team.loc[list(zip(sv.pid, sv.season))].to_numpy()
    sv["e"], sv["gap"] = sv.epa / sv.runs, sv.gn / sv.runs
    sv["avg"] = avg.loc[sv.season].to_numpy()
    sv["whole"] = sv.e - sv.avg
    return sv


def deciding(sv):
    nxt = sv[["pid", "season", "e", "runs"]].assign(season=sv.season - 1).rename(columns={"e": "e1", "runs": "n1"})
    p = sv[sv.runs >= 20].merge(nxt[nxt.n1 >= 50], on=["pid", "season"])
    y = (p.e1 - p.avg).to_numpy()
    w = p.n1.to_numpy(float)
    X = np.column_stack([pd.get_dummies(p.season).to_numpy(float), p.whole * p.runs / (p.runs + 200), p.gap * p.neff / (p.neff + 200)])
    sw = np.sqrt(w)
    beta = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]
    teams = sorted(p.team.unique())
    idx = {t: np.flatnonzero(p.team.to_numpy() == t) for t in teams}
    rng = np.random.default_rng(11)
    boot = []
    for _ in range(4000):
        r = np.concatenate([idx[t] for t in rng.choice(teams, len(teams))])
        boot.append(np.linalg.lstsq(X[r] * sw[r, None], y[r] * sw[r], rcond=None)[0][-2:])
    q = np.quantile(boot, [0.025, 0.975], axis=0)
    print(f"season pairs {len(p)}: whole {beta[-2]:+.3f} ({q[0, 0]:+.3f} to {q[1, 0]:+.3f}), gap {beta[-1]:+.3f} ({q[0, 1]:+.3f} to {q[1, 1]:+.3f})")


def fall(x):
    listed, snaps, hurt = {}, set(), set()
    for y in YEARS:
        r = load("rosters", y, ["gsis_id", "pfr_id"]).dropna().drop_duplicates("pfr_id")
        w = load("weekly_rosters", y, ["week", "team", "gsis_id", "status"]).dropna(subset=["gsis_id"])
        listed.update({(y, int(a), b, c): d for a, b, c, d in w.itertuples(index=False)})
        s = load("snap_counts", y, ["week", "team", "pfr_player_id", "offense_snaps"])
        s = s[s.offense_snaps > 0].merge(r, left_on="pfr_player_id", right_on="pfr_id")
        snaps.update((y, int(a), b, c) for a, b, c in s[["week", "team", "gsis_id"]].itertuples(index=False))
        i = load("injuries", y, ["week", "gsis_id", "report_primary_injury", "practice_primary_injury"]).dropna(subset=["gsis_id"])
        why = (i.report_primary_injury.fillna("") + " " + i.practice_primary_injury.fillna("")).str.lower()
        i = i[~why.str.contains("not injury|rest|personal|coach")]
        hurt.update((y, int(a), b) for a, b in i[["week", "gsis_id"]].itertuples(index=False))
    allow = x.groupby(["season", "defteam"]).res.agg(["sum", "size"])
    car = x.groupby(["season", "team", "week", "pid"]).size()
    car = {k: g.droplevel([0, 1, 2]).to_dict() for k, g in car.groupby(level=[0, 1, 2])}
    tg = x.groupby(["season", "team", "week", "defteam"]).res.agg(["sum", "size"]).reset_index()
    a = allow.loc[list(zip(tg.season, tg.defteam))]
    tg["adj"] = tg["sum"] / tg["size"] - (a["sum"].to_numpy() - tg["sum"]) / (a["size"].to_numpy() - tg["size"])
    rows = []
    for (season, team), g in tg.sort_values("week").groupby(["season", "team"]):
        gm = list(zip(g.week.astype(int), g.adj, g["size"]))
        stretch = 0
        for i in range(4, len(gm)):
            week, adj, n = gm[i]
            tot = {}
            for w, _, _ in gm[i - 4 : i]:
                for p, k in car[(season, team, w)].items():
                    tot[p] = tot.get(p, 0) + k
            lead = max(sorted(tot), key=tot.get)
            if tot[lead] < 0.4 * sum(tot.values()):
                stretch = 0
                continue
            played = (season, week, team, lead) in snaps or lead in car[(season, team, week)]
            st = listed.get((season, week, team, lead))
            if not played and st not in ("ACT", "INA", "RES", "SUS", "EXE"):
                continue
            stretch = 0 if played else stretch + 1
            if stretch > 4:
                continue
            base = [r for r in gm[:i] if (season, r[0], team, lead) in snaps or lead in car[(season, team, r[0])]][-4:]
            if len(base) < 3:
                continue
            f = sum(r[1] * r[2] for r in base) / sum(r[2] for r in base) - adj
            rows.append((team, not played, not played and (st == "RES" or (season, week, lead) in hurt), f, n))
    t = pd.DataFrame(rows, columns=["team", "out", "hurt", "fall", "n"])
    teams = sorted(t.team.unique())
    rng = np.random.default_rng(11)
    counts = np.stack([np.bincount(rng.integers(0, len(teams), len(teams)), minlength=len(teams)) for _ in range(4000)])

    def mean(d):
        s = d.assign(fn=d.fall * d.n).groupby("team")[["fn", "n"]].sum().reindex(teams).fillna(0)
        return s.fn.sum() / s.n.sum(), (counts @ s.fn.to_numpy()) / (counts @ s.n.to_numpy())

    fake = mean(t[~t.out])
    for label, d in (("all", t[t.out]), ("hurt", t[t.hurt])):
        real = mean(d)
        lo, hi = np.quantile(real[1] - fake[1], [0.05, 0.95])
        print(f"{label}: {len(d)} games, real {real[0]:+.4f}, fake {fake[0]:+.4f}, real less fake {real[0] - fake[0]:+.4f} ({lo:+.4f} to {hi:+.4f})")


def share(st):
    d = st.res / st.n
    for s in YEARS:
        m = st.season == s
        d[m] -= np.average((st.res / st.n)[m], weights=st.n[m])
    t = st.assign(d=d, w=st.n / (st.n + 150))[["season", "team", "pid", "d", "w"]]

    def pairs(on, keep):
        j = t.merge(t, on=on, suffixes=("_i", "_j"))
        return j[keep(j)]

    back = pairs("pid", lambda j: (j.season_i < j.season_j) & (j.team_i != j.team_j)).rename(columns={"team_i": "a", "team_j": "b"})
    mate = pairs(["season", "team"], lambda j: j.pid_i < j.pid_j).assign(a=lambda j: j.team, b=lambda j: j.team)
    teams = sorted(st.team.unique())
    rng = np.random.default_rng(11)
    counts = np.stack([np.bincount(rng.integers(0, len(teams), len(teams)), minlength=len(teams)) for _ in range(4000)])
    got = []
    for j in (back, mate):
        w = (j.w_i * j.w_j).to_numpy()
        v = w * (j.d_i * j.d_j).to_numpy()
        ai, bi = pd.Categorical(j.a, teams).codes, pd.Categorical(j.b, teams).codes
        num = (np.bincount(ai, v, len(teams)) + np.bincount(bi, v, len(teams))) / 2
        den = (np.bincount(ai, w, len(teams)) + np.bincount(bi, w, len(teams))) / 2
        got.append((num.sum() / den.sum(), (counts @ num) / (counts @ den)))
    (b, bb), (m, mb) = got
    boot = np.clip(bb, 0, None) / (np.clip(bb, 0, None) + np.clip(mb, 0, None))
    print(f"share {max(b, 0) / (max(b, 0) + max(m, 0)):.2f} ({np.nanquantile(boot, 0.05):.2f} to {np.nanquantile(boot, 0.95):.2f}); back {b:.5f}, team {m:.5f}")


def ranking(sv):
    # WAR takes the nearest back at the 25th percentile, halves rounded up (polars)
    repl = sv[sv.runs >= 50].groupby("season").e.agg(lambda e: np.sort(e)[int((len(e) - 1) * 0.25 + 0.5)])
    s = sv[sv.season.between(2021, 2024)]
    pts = ((s.e - repl.loc[s.season].to_numpy()) * s.runs).groupby(s.pid).sum()
    runs = s.groupby("pid").runs.sum()
    pts = pts[runs >= 200].sort_values(ascending=False)
    names = pd.concat([load("rosters", y, ["gsis_id", "full_name"]) for y in range(2021, 2025)]).drop_duplicates("gsis_id").set_index("gsis_id").full_name
    print("\n".join(f"{i:2d} {names[p]:22s} {v:6.1f}" for i, (p, v) in enumerate(pts.items(), 1)
                    if i <= 12 or names[p] in ("Austin Ekeler", "De'Von Achane", "Devon Achane", "Josh Jacobs", "Alvin Kamara")))


def main():
    x = the_runs()
    st = stint_table(x)
    sv = season_table(st)
    print("## The gap beside the whole run")
    deciding(sv)
    print("## Lead back out")
    fall(x)
    print("## The back's share")
    share(st)
    print("## Ranking, whole runs, 2021-2024")
    ranking(sv)


if __name__ == "__main__":
    main()
