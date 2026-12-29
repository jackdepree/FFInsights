# ruff: noqa: E501
"""Test 1 (I1675), RULES.md. Run from pcf/: python projects/natural-experiments/rest/t1.py first | plant | open"""
import sys

import numpy as np
import polars as pl
from est import DRAWS, OUT, Sample, U, Values, Z, controls, frame, personnel

# reading: column, throws only, planted size
READ = {"points a throw": ("epa", True, 0.015), "points a dropback": ("epa", False, 0.02), "completion over expected": ("cpoe", True, 1.0)}
ZERO = {"shotgun": -0.017, "play before": 0.020}


def load():
    d = frame()
    return d, Values(d)


def sample(d, C, col, throws):
    m = d[col].is_not_null().to_numpy().copy()
    if throws:
        m &= d["throw"].to_numpy()
    S = Sample(d, C, m)
    return S, S.resid(d[col].cast(pl.Float64).to_numpy()[S.idx])


def before(d):
    """Each dropback's snap before, same drive: its points, its actual rating and its own pre-snap state."""
    s = pl.read_parquet(f"{OUT}/snaps.parquet", columns=["game_id", "play_id", "defteam", "def_drive", "snap", "defense_players"]).with_columns(pl.col("play_id").cast(pl.Int64))
    pbp = pl.concat([pl.read_parquet(f"{OUT}/../../raw/nflverse/pbp/season={y}/play_by_play_{y}.parquet", columns=["game_id", "play_id", "epa", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "shotgun"]).with_columns(pl.col("play_id").cast(pl.Int64)) for y in range(2017, 2025)], how="vertical_relaxed")
    par = pl.concat([pl.read_parquet(f"{OUT}/../../raw/nflverse/participation/season={y}/pbp_participation_{y}.parquet", columns=["nflverse_game_id", "play_id", "offense_personnel", "defense_personnel"]).with_columns(pl.col("play_id").cast(pl.Int64)) for y in range(2017, 2025)], how="vertical_relaxed").rename({"nflverse_game_id": "game_id"})
    s = s.join(pbp, on=["game_id", "play_id"], how="inner").join(par, on=["game_id", "play_id"], how="left").sort("game_id", "defteam", "snap")
    s = s.with_columns(drive_n=pl.int_range(pl.len()).over("game_id", "defteam", "def_drive"))
    keys = ["epa", "play_id", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "offense_personnel", "defense_personnel", "defense_players", "drive_n", "snap"]
    prev = s.with_columns(pl.col(k).shift(1).over("game_id", "defteam", "def_drive").alias(f"q_{k}") for k in keys)
    prev = prev.select("game_id", "play_id", *[f"q_{k}" for k in keys])
    j = d.join(prev, on=["game_id", "play_id"], how="left", maintain_order="left")
    have = (j["q_epa"].is_not_null() & j["q_down"].is_not_null() & j["q_offense_personnel"].is_not_null() & j["q_defense_personnel"].is_not_null()).to_numpy()
    # the earlier play as a frame of its own, row for row with d
    p = j.select("row", "season", "game_id", "cell", "dseason", "def_drive", *[pl.col(f"q_{k}").alias(k) for k in keys])
    p = personnel(p.with_columns(pl.col("down").fill_null(1), pl.col("ydstogo").fill_null(10), pl.col("yardline_100").fill_null(50), pl.col("drive_n").fill_null(0), pl.col("snap").fill_null(0),
                                  pl.col("offense_personnel").fill_null(""), pl.col("defense_personnel").fill_null(""), pl.col("defense_players").fill_null("")))
    return p, have


def before_rating(p, V):
    long = p.select("row", "season", pl.col("defense_players").str.split(";").alias("p")).explode("p").join(V.men.select("season", "p", "m"), on=["season", "p"])
    row, man = long["row"].to_numpy(), long["m"].to_numpy()
    n = np.bincount(row, minlength=V.n_rows)
    return lambda val: np.where(n > 0, np.bincount(row, val[man], minlength=V.n_rows) / np.maximum(n, 1), 0.0), n > 0


def first():
    d, V = load()
    C = controls(d)
    S = Sample(d, C, np.ones(d.height, bool))
    x = S.resid(-V.actual(V.val) / U)
    print("actual rating matches first try:", np.allclose(V.actual(V.val), d["rating"].to_numpy(), atol=1e-9) or float(np.corrcoef(V.actual(V.val), d["rating"].to_numpy())[0, 1]))
    rows = []
    for c in ("s1", "s2", "s3"):
        z = S.resid(-V.planned(V.val, c) / U)
        b, s1, s2 = S.fit(z, x)
        rows.append({"habit": c, "first_stage": b, "se_game": s1, "se_dseason": s2, "F": (b / max(s1, s2)) ** 2, "sd_planned_steps": z.std(), "sd_actual_steps": x.std()})
    C0 = controls(d, time=False)
    S0 = Sample(d, C0, np.ones(d.height, bool))
    for c in ("s1", "s2"):
        b, s1, s2 = S0.fit(S0.resid(-V.planned(V.val, c) / U), S0.resid(-V.actual(V.val) / U))
        rows.append({"habit": f"{c}, time not held", "first_stage": b, "se_game": s1, "se_dseason": s2, "F": (b / max(s1, s2)) ** 2, "sd_planned_steps": None, "sd_actual_steps": None})
    # how well each habit says who is on (no outcome)
    h = pl.read_parquet(f"{OUT}/habit.parquet")
    on = pl.read_parquet(f"{OUT}/snaps.parquet", columns=["game_id", "play_id", "defense_players"]).with_columns(pl.col("defense_players").str.split(";").alias("p")).explode("p").select("game_id", "play_id", "p", on=pl.lit(1.0))
    h = h.join(on.with_columns(pl.col("play_id").cast(h["play_id"].dtype)), on=["game_id", "play_id", "p"], how="left").with_columns(pl.col("on").fill_null(0))
    for c in ("s1", "s2", "s3"):
        print(c, "Brier", round(float(((h[c] - h["on"]) ** 2).mean()), 4), "of a flat guess", round(float(((h["on"].mean() - h["on"]) ** 2).mean()), 4))
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/t1_first.csv")
    with pl.Config(tbl_cols=-1, tbl_rows=20, float_precision=4):
        print(t)


def deciding():
    t = pl.read_csv(f"{OUT}/t1_first.csv").filter(pl.col("habit").is_in(["s1", "s2"]))
    return t.sort("F", descending=True)["habit"][0]


def plant(time=True, habit=None):
    d, V = load()
    C = controls(d, time)
    col = habit or deciding()
    SS = {n: sample(d, C, c, t) for n, (c, t, _) in READ.items()}
    SS["shotgun"] = sample(d, C, "shotgun", False)
    # the play before: its own state held, plus its actual rush
    p, have = before(d)
    rate, _ = before_rating(p, V)
    Cq = controls(p, time)
    yq = p["epa"].fill_null(0).to_numpy().astype(float)
    Sq = Sample(d, Cq, have)
    all_db = Sample(d, C, np.ones(d.height, bool))
    rng = np.random.default_rng(21)
    res = {n: [] for n in [*READ, *ZERO]}
    for _ in range(DRAWS):
        v = V.deal(rng)
        x_all = -V.actual(v) / U
        z_all = -V.planned(v, col) / U
        for n in [*READ, "shotgun"]:
            S, y = SS[n]
            size = READ[n][2] if n in READ else ZERO[n]
            z, x = S.resid(z_all[S.idx]), S.resid(x_all[S.idx])
            res[n].append((*S.fit(z, y), *S.fit(z, y + size * x)))
        xq = -rate(v)[Sq.idx] / U
        A = Sq.resid(xq)
        z = Sq.resid(z_all[Sq.idx])
        y = Sq.resid(yq[Sq.idx])
        za = z - A * (A @ z) / (A @ A)
        ya = y - A * (A @ y) / (A @ A)
        xt = Sq.resid(x_all[Sq.idx])
        xta = xt - A * (A @ xt) / (A @ A)
        res["play before"].append((*Sq.fit(za, ya), *Sq.fit(za, ya + ZERO["play before"] * xta)))
    del all_db
    rows = []
    for n, r in res.items():
        a = np.array(r)
        sd = a[:, 0].std()
        size = READ[n][2] if n in READ else ZERO[n]
        se0, se1 = np.maximum(a[:, 1:3].max(1), sd), np.maximum(a[:, 4:6].max(1), sd)
        found = np.mean((a[:, 3] * np.sign(size) - Z * se1) > 0)
        rows.append({"reading": n, "habit": col, "time_held": time, "planted": size, "found": found, "false_alarms": np.mean(np.abs(a[:, 0]) > Z * se0), "dealt_sd": sd, "mean_dealt": a[:, 0].mean()})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/t1_planted{'' if time else '_notime'}{'_' + habit if habit else ''}.csv")
    with pl.Config(tbl_cols=-1, tbl_rows=20, float_precision=5):
        print(t)


def open_():
    d, V = load()
    col = deciding()
    P = {r["reading"]: r for r in pl.read_csv(f"{OUT}/t1_planted.csv").iter_rows(named=True)}
    rows = []
    x_all = -V.actual(V.val) / U
    z_all = -V.planned(V.val, col) / U
    main_open = P["points a throw"]["found"] >= 0.6
    for time in (True, False) if main_open else (True,):
        C = controls(d, time)
        for n, (c, throws, _) in READ.items():
            if not main_open or P[n]["found"] < 0.6:
                continue
            S, y = sample(d, C, c, throws)
            z, x = S.resid(z_all[S.idx]), S.resid(x_all[S.idx])
            b, s1, s2 = S.fit(z, y)
            se = max(s1, s2, P[n]["dealt_sd"] if time else 0)
            fs = (z @ x) / (z @ z)
            rows.append({"reading": n, "time_held": time, "on_planned": b, "lo": b - Z * se, "hi": b + Z * se, "first_stage": fs, "per_step": b / fs, "plays": len(S.idx)})
        if not time:
            continue
        S, y = sample(d, C, "shotgun", False)
        b, s1, s2 = S.fit(S.resid(z_all[S.idx]), y)
        se = max(s1, s2, P["shotgun"]["dealt_sd"])
        rows.append({"reading": "shotgun (zero)", "time_held": time, "on_planned": b, "lo": b - Z * se, "hi": b + Z * se, "first_stage": None, "per_step": None, "plays": len(S.idx)})
        p, have = before(d)
        rate, _ = before_rating(p, V)
        Sq = Sample(d, controls(p, time), have)
        A = Sq.resid(-rate(V.val)[Sq.idx] / U)
        z = Sq.resid(z_all[Sq.idx])
        y = Sq.resid(p["epa"].fill_null(0).to_numpy().astype(float)[Sq.idx])
        z, y = z - A * (A @ z) / (A @ A), y - A * (A @ y) / (A @ A)
        b, s1, s2 = Sq.fit(z, y)
        se = max(s1, s2, P["play before"]["dealt_sd"])
        rows.append({"reading": "play before (zero)", "time_held": time, "on_planned": b, "lo": b - Z * se, "hi": b + Z * se, "first_stage": None, "per_step": None, "plays": len(Sq.idx)})
    t = pl.DataFrame(rows, infer_schema_length=None)
    t.write_csv(f"{OUT}/t1_open.csv")
    with pl.Config(tbl_cols=-1, tbl_rows=20, float_precision=5, fmt_str_lengths=30):
        print(t)


if __name__ == "__main__":
    if sys.argv[1] == "also":  # information only: would any other version have seen it?
        for habit, time in (("s1", True), ("s3", True), ("s2", False)):
            plant(time, habit)
    else:
        {"first": first, "plant": plant, "open": open_}[sys.argv[1]]()
