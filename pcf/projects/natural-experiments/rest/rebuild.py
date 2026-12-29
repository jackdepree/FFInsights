# ruff: noqa: E501
"""The deciding numbers again, in code that shares nothing with habits.py, est.py, t1.py, t2.py or t3.py.
Run from pcf/: python projects/natural-experiments/rest/rebuild.py"""
import glob
import os

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"]
OUT = f"{D}/interim/planned_rest"
RNG = np.random.default_rng(5)
FRONT = ["DT", "NT", "DE", "OLB", "EDGE"]


def chain_check(n_games=60):
    """The stint habit (s2) rebuilt one man and one snap at a time, each game from strictly earlier games only."""
    snaps = pl.read_parquet(f"{OUT}/snaps.parquet").sort("season", "week", "game_id", "defteam", "snap")
    h = pl.read_parquet(f"{OUT}/habit.parquet", columns=["game_id", "play_id", "p", "s2"])
    games = snaps.select("season", "week", "game_id", "defteam").unique(maintain_order=True).filter(pl.col("season") >= 2017)
    pick = games[sorted(RNG.choice(games.height, n_games, replace=False))]
    seqs = {}
    for g in snaps.partition_by(["game_id", "defteam"], maintain_order=True):
        seqs[g["game_id"][0], g["defteam"][0]] = (g["season"][0], g["week"][0], g["nd"].to_numpy().astype(int), [set(x.split(";")) for x in g["defense_players"].to_list()], g["play_id"].to_list())
    ros = {(int(s), p) for y in range(2016, 2025) for s, p, pos in pl.read_parquet(glob.glob(f"{D}/raw/nflverse/rosters/season={y}/*.parquet")[0], columns=["season", "gsis_id", "depth_chart_position"]).drop_nulls("gsis_id").iter_rows() if pos in FRONT}
    order = sorted(seqs, key=lambda k: (seqs[k][0], seqs[k][1], k[0]))

    def walk(flags, nd):
        """(state before the snap, new drive, on) for one man in one game."""
        on_run = off_run = 0
        for k, o in enumerate(flags):
            if k:
                yield (("on", min(on_run, 6)) if on_run else ("off", min(off_run, 4))), nd[k], o
            on_run, off_run = (on_run + 1, 0) if o else (0, off_run + 1)

    def tally(keys, p):
        cells, first_on, first_n, tot_on, tot_n = {}, 0.0, 0.0, 0.0, 0.0
        for key, w in keys:
            _, _, nd, on, _ = seqs[key]
            flags = [p in f for f in on]
            first_on, first_n = first_on + w * flags[0], first_n + w
            tot_on, tot_n = tot_on + w * sum(flags), tot_n + w * len(flags)
            for s, new, o in walk(flags, nd):
                c = cells.setdefault((s, new), [0.0, 0.0])
                c[0] += w * o
                c[1] += w
        return cells, first_on, first_n, tot_on, tot_n

    # a game enters a man's history only if he was on the team's roster, fit to play, or on the field
    names = {"OAK": "LV", "SD": "LAC", "STL": "LA", "SL": "LA", "ARZ": "ARI", "BLT": "BAL", "CLV": "CLE", "HST": "HOU"}
    away = ["INA", "RES", "SUS", "PUP", "CUT", "DEV", "RET", "EXE", "TRD", "TRC", "TRT", "UFA", "RFA", "NWT"]
    fit = {}
    for y in range(2016, 2025):
        w = pl.read_parquet(glob.glob(f"{D}/raw/nflverse/weekly_rosters/season={y}/*.parquet")[0], columns=["week", "team", "gsis_id", "status"]).drop_nulls("gsis_id")
        i = pl.read_parquet(glob.glob(f"{D}/raw/nflverse/injuries/season={y}/*.parquet")[0], columns=["week", "team", "gsis_id", "report_status"]).filter(pl.col("report_status").is_in(["Out", "Doubtful"]))
        hurt = {(int(wk), names.get(t, t), p) for wk, t, p, _ in i.iter_rows()}
        for wk, t, p, st in w.iter_rows():
            key = (y, int(wk), names.get(t, t))
            if st not in away and (key[1], key[2], p) not in hurt and (y, p) in ros:
                fit.setdefault(key, set()).add(p)

    def had(key, p):
        season, week, _, on, _ = seqs[key]
        return (season, p) in ros and (p in fit.get((season, week, key[1]), ()) or any(p in f for f in on))  # front that season

    worst, diffs, league, done, bad = 0.0, [], {}, set(), []
    want = {(r["game_id"], r["defteam"]) for r in pick.iter_rows(named=True)}
    for key in order:
        season, week, nd, on, plays = seqs[key]
        team = key[1]
        if key in want:
            now = [(k, 1.0) for k in done if k[1] == team and seqs[k][0] == season]
            prev = [(k, 0.3) for k in done if k[1] == team and seqs[k][0] == season - 1]
            mine = h.filter((pl.col("game_id") == key[0]) & pl.col("play_id").is_in(plays))
            pool = [p for p in mine["p"].unique().to_list()]
            # the team's pooled front: every front man who played in those games
            team_c, t_on, t_n = {}, 0.0, 0.0
            for k, w in now + prev:
                _, _, knd, kon, _ = seqs[k]
                for p in {q for f in kon for q in f if (seqs[k][0], q) in ros}:
                    flags = [p in f for f in kon]
                    t_on, t_n = t_on + w * sum(flags), t_n + w * len(flags)
                    for s, new, o in walk(flags, knd):
                        c = team_c.setdefault((s, new), [0.0, 0.0])
                        c[0] += w * o
                        c[1] += w
            tm_q = t_on / t_n if t_n else None
            for p in pool:
                if (season, p) not in ros:
                    continue
                cells, fon, fn, ton, tn = tally([(k, w) for k, w in now + prev if had(k, p)], p)
                q = (ton + 4) / (tn + 20)

                def hazard(s, new, cells=cells, q=q, team_c=team_c, tm_q=tm_q):
                    lg = league.get((s, new), [0.0, 0.0])
                    tc = team_c.get((s, new), [0.0, 0.0])
                    tm = (tc[0] + 30 * (lg[0] + 1) / (lg[1] + 2)) / (tc[1] + 30)
                    c = cells.get((s, new), [0.0, 0.0])
                    return (c[0] + 10 * min(max(q + tm - tm_q, 0.01), 0.99)) / (c[1] + 10)

                p0 = (fon + 2 * q) / (fn + 2)
                dist = {("on", 1): p0, ("off", 4): 1 - p0}
                mine_p = dict(mine.filter(pl.col("p") == p).select("play_id", "s2").iter_rows())
                got = [p0]
                for k in range(1, len(on)):
                    new_dist, total = {}, 0.0
                    for (kind, n), mass in dist.items():
                        pr = hazard((kind, n), nd[k])
                        total += mass * pr
                        up = ("on", min(n + 1, 6) if kind == "on" else 1)
                        down = ("off", min(n + 1, 4) if kind == "off" else 1)
                        new_dist[up] = new_dist.get(up, 0) + mass * pr
                        new_dist[down] = new_dist.get(down, 0) + mass * (1 - pr)
                    dist = new_dist
                    got.append(total)
                gap = max(abs(got[i] - mine_p[pl_id]) for i, pl_id in enumerate(plays) if pl_id in mine_p)
                diffs.append(gap)
                if gap > 0.02 and len(bad) < 12:
                    bad.append((key, p, round(gap, 3), len(prev), len(now), sum(had(k, p) for k, _ in now + prev), len(pool), round(p0, 3), round(mine_p[plays[0]], 3) if plays[0] in mine_p else None, p in fit.get((season, week, team), ())))
                worst = max(worst, gap)
        for p in {q for f in on for q in f if (season, q) in ros}:
            flags = [p in f for f in on]
            for s, new, o in walk(flags, nd):
                c = league.setdefault((s, new), [0.0, 0.0])
                c[0] += o
                c[1] += 1
        done.add(key)
    print(f"man-games off by more than 0.001: {np.mean(np.array(diffs) > 0.001):.3f}")
    for b in bad:
        print(b)
    print(f"habit s2 rebuilt on {n_games} games, {len(diffs)} man-games: median largest gap {np.median(diffs):.5f}, 99th {np.quantile(diffs, 0.99):.5f}, worst {worst:.5f}")


def within_ols(y, X, groups):
    """Least squares after taking out group means; standard error of the first column, clustered on the group's game."""
    f = pl.DataFrame(X, schema=[f"x{i}" for i in range(X.shape[1])]).with_columns(y=pl.Series(y), g=pl.Series(groups))
    f = f.with_columns(pl.exclude("g") - pl.exclude("g").mean().over("g"))
    A, b = f.drop("g", "y").to_numpy(), f["y"].to_numpy()
    beta = np.linalg.lstsq(A, b, rcond=None)[0]
    return beta, b - A @ beta, A


def test1_numbers():
    d = pl.read_parquet(f"{D}/interim/rush_secondary/dropbacks.parquet").with_columns(pl.col("season", "play_id").cast(pl.Int64))
    s = pl.read_parquet(f"{OUT}/snaps.parquet", columns=["game_id", "play_id", "defteam", "def_drive", "snap", "defense_players"])
    h = pl.read_parquet(f"{OUT}/habit.parquet", columns=["game_id", "play_id", "p", "s2"])
    ros = pl.concat([pl.read_parquet(glob.glob(f"{D}/raw/nflverse/rosters/season={y}/*.parquet")[0], columns=["season", "gsis_id", "depth_chart_position"]).with_columns(pl.col("season").cast(pl.Int64)) for y in range(2016, 2025)]).drop_nulls("gsis_id")
    ros = ros.sort("season", "gsis_id", "depth_chart_position").unique(["season", "gsis_id"], keep="first", maintain_order=True).filter(pl.col("depth_chart_position").is_in(FRONT)).select("season", p="gsis_id")
    v = pl.read_parquet(f"{D}/outputs/voe/1ac8bb36ae324e7fb24a2ab84b54a9e6/history.parquet").filter(pl.col("job") == "rush").select(p="gsis_id", season=pl.col("season").cast(pl.Int64) + 1, value="value")
    r = v.join(ros.select("p").unique(), on="p").group_by("season").agg(r=pl.col("value").quantile(0.25))
    val = ros.join(v, on=["season", "p"], how="left").join(r, on="season").select("season", "p", val=pl.col("value").fill_null(pl.col("r")))
    sv = s.with_columns(season=pl.col("game_id").str.slice(0, 4).cast(pl.Int64))
    act = sv.with_columns(p=pl.col("defense_players").str.split(";")).explode("p").join(val, on=["season", "p"]).group_by("game_id", "play_id").agg(actual=-pl.col("val").mean() / 0.00535)
    plan = h.join(sv.select("game_id", "play_id", "season"), on=["game_id", "play_id"]).join(val, on=["season", "p"]).group_by("game_id", "play_id").agg(planned=-(pl.col("s2") * pl.col("val")).sum() / pl.col("s2").sum() / 0.00535)
    sv = sv.join(act, on=["game_id", "play_id"], how="left").join(plan, on=["game_id", "play_id"], how="left").sort("game_id", "defteam", "snap")
    sv = sv.with_columns(place=pl.int_range(pl.len()).over("game_id", "defteam", "def_drive"))
    d = d.join(sv.select("game_id", "play_id", "actual", "planned", "def_drive", "snap", "place"), on=["game_id", "play_id"]).sort("game_id", "play_id")
    cell = d.select(pl.concat_str("game_id", "defteam", "dbset", separator="|").rank("dense")).to_series().to_numpy()

    def design(q, first, steps):
        gs = q["game_seconds_remaining"].fill_null(0).to_numpy()
        cols = [q[first].to_numpy(), q["down"].to_numpy() == 2, q["down"].to_numpy() == 3, q["down"].to_numpy() == 4, np.minimum(q["ydstogo"].to_numpy(), 20),
                (q["down"].to_numpy() == 3) & (q["ydstogo"].to_numpy() >= 6), q["yardline_100"].to_numpy() / 50, (q["yardline_100"].to_numpy() / 50) ** 2,
                q["score_differential"].fill_null(0).to_numpy() / 10, gs / 900, q["snap"].to_numpy() / 60, (q["snap"].to_numpy() / 60) ** 2]
        cols += [(q["def_drive"].to_numpy() == k) if k < 10 else (q["def_drive"].to_numpy() >= 10) for k in range(2, 11)]
        cols += [(gs <= hi) & (gs > hi - 900) for hi in (2700, 1800, 900)]
        place = np.minimum(q["drive_n"].to_numpy(), 15)
        cols += [place == k for k in range(1, 16)] if steps else [place]
        for c, k in (("offense_personnel", 8), ("defense_personnel", 15)):
            top = q[c].value_counts(sort=True).head(k)[c].to_list()
            cols += [(q[c] == t).to_numpy() for t in top]
        return np.column_stack([np.asarray(c, float) for c in cols])

    beta, _, _ = within_ols(d["actual"].to_numpy(), design(d, "planned", False), cell)
    print(f"first stage, actual on planned rush (steps): {beta[0]:.4f} (t1.py: 0.4725)")
    # the play before, within the drive, with its own state and its own actual rush
    keys = ["epa", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "drive_n", "snap", "offense_personnel", "defense_personnel", "actual"]
    pbp = pl.concat([pl.read_parquet(glob.glob(f"{D}/raw/nflverse/pbp/season={y}/*.parquet")[0], columns=["game_id", "play_id", "epa", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining"]).with_columns(pl.col("play_id").cast(pl.Int64)) for y in range(2017, 2025)], how="vertical_relaxed")
    par = pl.concat([pl.read_parquet(glob.glob(f"{D}/raw/nflverse/participation/season={y}/*.parquet")[0], columns=["nflverse_game_id", "play_id", "offense_personnel", "defense_personnel"]).with_columns(pl.col("play_id").cast(pl.Int64)) for y in range(2017, 2025)], how="vertical_relaxed").rename({"nflverse_game_id": "game_id"})
    a = sv.join(pbp, on=["game_id", "play_id"]).join(par, on=["game_id", "play_id"], how="left").sort("game_id", "defteam", "snap")
    a = a.with_columns(drive_n=pl.int_range(pl.len()).over("game_id", "defteam", "def_drive"))
    a = a.with_columns(pl.col(k).shift(1).over("game_id", "defteam", "def_drive").alias(k + "_q") for k in keys)
    q = d.select("game_id", "play_id", "def_drive", "planned").with_columns(cell=pl.Series(cell)).join(a.select("game_id", "play_id", *[k + "_q" for k in keys]), on=["game_id", "play_id"], how="left")
    q = q.drop_nulls(["epa_q", "down_q", "offense_personnel_q", "defense_personnel_q"]).rename({k + "_q": k for k in keys})
    for steps in (False, True):
        X = design(q, "planned", steps)
        X = np.column_stack([X, q["actual"].fill_null(0).to_numpy()])
        beta, e, A = within_ols(q["epa"].to_numpy(), X, q["cell"].to_numpy())
        r = A[:, 0] - A[:, 1:] @ np.linalg.lstsq(A[:, 1:], A[:, 0], rcond=None)[0]
        game = q["game_id"].rank("dense").to_numpy().astype(int)
        se = np.sqrt((np.bincount(game, r * e) ** 2).sum()) / (r @ r)
        print(f"play before on planned rush, place in drive {'as steps' if steps else 'as a line'}: {beta[0]:+.4f} (se by game {se:.4f}; t1.py and second.py: -0.157, +0.012)")


def test2_power():
    """Test 2's simple form again, from game totals: defense-season effects, the out flag dealt within them."""
    d = pl.read_parquet(f"{D}/interim/rush_secondary/dropbacks.parquet", columns=["season", "game_id", "defteam", "posteam", "pass_attempt", "sack", "epa"]).filter((pl.col("pass_attempt") == 1) & (pl.col("sack") == 0))
    g = d.group_by("season", "game_id", "defteam", "posteam").agg(s=pl.col("epa").sum(), n=pl.len())
    g = g.with_columns(opp=(pl.col("s").sum().over("season", "posteam") - pl.col("s")) / (pl.col("n").sum().over("season", "posteam") - pl.col("n")))
    import t2  # only its list of who was out; the estimate below is its own

    g = g.join(t2.games().select("game_id", "defteam", "out"), on=["game_id", "defteam"]).sort("season", "defteam", "game_id")
    g = g.with_columns(y=pl.col("s") / pl.col("n"), home=(pl.col("game_id").str.split("_").list.get(3) == pl.col("defteam")).cast(pl.Float64))
    key = g.select(pl.format("{}-{}", "season", "defteam").rank("dense")).to_series().to_numpy().astype(int)
    w = g["n"].to_numpy().astype(float)
    tot = np.bincount(key, w)

    def dm(a):
        return a - (np.bincount(key, w * a) / np.maximum(tot, 1e-9))[key]

    C = np.column_stack([dm(g["opp"].fill_null(0).to_numpy()), dm(g["home"].to_numpy())]) * np.sqrt(w)[:, None]
    proj = C @ np.linalg.pinv(C)

    def res(a):
        t = dm(a) * np.sqrt(w)
        return t - proj @ t

    flag, y = g["out"].cast(pl.Float64).to_numpy(), res(g["y"].fill_null(0).to_numpy())
    groups = [np.flatnonzero(key == k) for k in np.unique(key)]
    null = []
    for _ in range(200):
        v = flag.copy()
        for i in groups:
            v[i] = v[RNG.permutation(i)]
        x = res(v)
        null.append(x @ y / (x @ x))
    sd = np.std(null)
    found = np.mean(np.array(null) + 0.02 - 1.645 * sd > 0)
    print(f"test 2 simple form from game totals: shuffled spread {sd:.4f} (t2.py 0.0143), found {found:.2f} (t2.py 0.375), {int(flag.sum())} out games")


def paper_power():
    """Found share implied by each shuffled spread alone: Phi(effect / spread - 1.645)."""
    from math import erf, sqrt

    def phi(x):
        return 0.5 * (1 + erf(x / sqrt(2)))

    fs1 = pl.read_csv(f"{OUT}/t1_first.csv").filter(pl.col("habit") == "s2")["first_stage"][0]
    for name, file, col, eff in (("test 1", "t1_planted.csv", "points a throw", 0.015 * fs1), ("test 2", "t2_planted.csv", "points a throw", 0.02),
                                 ("test 3", "t3_planted.csv", "points a throw", 0.015 * pl.read_csv(f"{OUT}/t3_first.csv").filter(pl.col("form") == "sized")["first_stage"][0])):
        for r in pl.read_csv(f"{OUT}/{file}").filter(pl.col("reading") == col).iter_rows(named=True):
            print(name, r.get("form", ""), f"paper {phi(eff / r['dealt_sd'] - 1.645):.3f} against planted {r['found']:.3f}")


if __name__ == "__main__":
    import sys

    sys.path.insert(0, os.path.dirname(__file__))
    paper_power()
    test2_power()
    test1_numbers()
    chain_check()
