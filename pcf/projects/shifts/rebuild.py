# ruff: noqa: E501
"""The deciding numbers of first_look.py again, in separate code (pandas, man by man), then three attacks:
the defense's package held (linemen and backs on the field), no goal line, and other cut-offs for an anchor."""
import glob
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

D = os.environ["PCF_DATA_DIR"]
CR = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]


def f1(p):
    return sorted(glob.glob(f"{D}/raw/**/{p}", recursive=True))[0]


def season(y):
    old = pd.read_parquet(f1(f"pbp/season={y - 1}/*.parquet"), columns=CR)
    n = pd.concat([old[c].dropna() for c in CR]).value_counts()
    r = pd.read_parquet(f1(f"*roster*/season={y}/*.parquet")).dropna(subset=["gsis_id"]).sort_values("gsis_id", kind="stable").drop_duplicates("gsis_id").set_index("gsis_id")
    pos = r["depth_chart_position"].map({"DT": "I", "NT": "I", "DE": "E", "OLB": "E", "EDGE": "E"}).dropna()
    snaps = pd.Series(dtype=float)
    if y > 2016:
        q = pd.read_parquet(f1(f"participation/season={y - 1}/*.parquet"), columns=["nflverse_game_id", "play_id", "defense_players"])
        b0 = pd.read_parquet(f1(f"pbp/season={y - 1}/*.parquet"), columns=["game_id", "play_id", "play_type", "down", "qb_kneel", "qb_spike", "xpass"])
        b0 = b0[b0.play_type.isin(["run", "pass"]) & b0.down.notna() & (b0.qb_kneel == 0) & (b0.qb_spike == 0) & b0.xpass.notna()]
        snaps = q.merge(b0, left_on=["nflverse_game_id", "play_id"], right_on=["game_id", "play_id"]).defense_players.dropna().str.split(";").explode().value_counts()
    m = pd.DataFrame({"g": pos})
    m["n"], m["sn"], m["w"] = n.reindex(m.index).fillna(0), snaps.reindex(m.index).fillna(0), pd.to_numeric(r["weight"], errors="coerce").reindex(m.index)
    m["star"] = False
    for k in "EI":
        m.loc[m[m.g == k].sort_values("n", ascending=False, kind="stable").index[:40], "star"] = True
    top = m[(m.g == "I") & (m.sn > 0)].sort_values("sn", ascending=False, kind="stable").index[:64]
    m["busyint"] = m.index.isin(top)
    b = pd.read_parquet(f1(f"pbp/season={y}/*.parquet"), columns=["game_id", "play_id", "defteam", "down", "ydstogo", "score_differential", "game_seconds_remaining", "yardline_100", "play_type", "qb_dropback", "qb_scramble", "no_huddle", "run_location", "run_gap", "yards_gained", "xpass", "qb_kneel", "qb_spike"])
    b = b[b.play_type.isin(["run", "pass"]) & b.down.notna() & (b.qb_kneel == 0) & (b.qb_spike == 0) & b.xpass.notna()]
    p = pd.read_parquet(f1(f"participation/season={y}/*.parquet"), columns=["nflverse_game_id", "play_id", "offense_personnel", "defense_personnel", "defense_players", "number_of_pass_rushers", "time_to_throw", "was_pressure"]).rename(columns={"nflverse_game_id": "game_id"})
    b = b.merge(p, on=["game_id", "play_id"])
    b = b[b.defense_players.fillna("").str.len() > 0].sort_values(["game_id", "defteam", "play_id"])
    op, dp = b.offense_personnel.fillna(""), b.defense_personnel.fillna("")
    C = pd.DataFrame({"x": b.xpass, "x2": b.xpass**2, "d2": b.down == 2, "d3": b.down == 3, "d4": b.down == 4, "tg": b.ydstogo.clip(0, 20), "tl": (b.down == 3) & (b.ydstogo >= 6), "s": b.score_differential.fillna(0) / 10, "c": b.game_seconds_remaining.fillna(0) / 900, "y": b.yardline_100 / 50, "p11": op.str.contains("1 RB, 1 TE"), "p12": op.str.contains("1 RB, 2 TE"), "p2": op.str.contains("2 RB"), "p10": op.str.contains("1 RB, 0 TE")}).astype(float)
    dl = dp.str.extract(r"(\d+) DL")[0].astype(float).fillna(0)
    db = dp.str.extract(r"(\d+) DB")[0].astype(float).fillna(0)
    K = pd.DataFrame({**{f"l{i}": dl == i for i in (1, 2, 3, 5, 6)}, **{f"b{i}": db == i for i in (2, 3, 4, 6, 7)}}).astype(float)
    run = (b.play_type == "run") & (b.qb_scramble == 0)
    Yv = {"run": run.astype(float), "inside": ((b.run_location == "middle") | (b.run_gap == "guard")).astype(float), "nohud": b.no_huddle.astype(float), "press": b.was_pressure.astype(float), "ttt": b.time_to_throw.astype(float).clip(0, 8), "blitz": (b.number_of_pass_rushers >= 5).astype(float), "yds": b.yards_gained.astype(float).clip(-5, 20)}
    Yv = {k: v.to_numpy() for k, v in Yv.items()}
    C, K, run, pas, far = C.to_numpy(), K.to_numpy(), run.to_numpy(), (b.qb_dropback == 1).to_numpy(), (b.yardline_100 > 10).to_numpy()
    sets = [set(s.split(";")) for s in b.defense_players]
    gl = b[["game_id", "defteam"]].reset_index(drop=True)
    acc = {}
    for (gm, _), ix in gl.groupby(["game_id", "defteam"]).indices.items():
        for who in set().union(*[sets[i] for i in ix]) & set(m.index):
            t = np.array([who not in sets[i] for i in ix], float)
            a, z = np.flatnonzero(t == 0)[[0, -1]]
            t, jx = t[a:z + 1], ix[a:z + 1]
            if not 0.10 <= t.mean() <= 0.60:
                continue
            later = ~((t == 1) & (np.r_[0, t[:-1]] == 0))
            mm = m.loc[who]
            for y_, sel in (("run", later), ("inside", later & run[jx]), ("press", pas[jx]), ("nohud", later), ("ttt", pas[jx]), ("blitz", pas[jx]), ("yds", run[jx])):
                for var in ("same", "package", "nogoal"):
                    s2 = sel & far[jx] if var == "nogoal" else sel
                    yy = Yv[y_][jx]
                    s2 = s2 & ~np.isnan(yy)
                    if s2.sum() < 2:
                        continue
                    X = np.column_stack([t, yy, C[jx], *([K[jx]] if var == "package" else [])])[s2]
                    X = X - X.mean(0)
                    labs = [("star", mm.star), ("starE", mm.star if mm.g == "E" else None)] + ([] if mm.g == "E" or y_ != "yds" else [(f"anchor{w}", bool(mm.busyint and mm.w >= w)) for w in (305, 315, 325)])
                    for lab, v in labs:
                        if v is None or (lab == "starE" and y_ != "yds"):
                            continue
                        Z = np.column_stack([X[:, 0] * v, X[:, 0] * (not v), X[:, 2:]])
                        q = acc.setdefault((y_, var, lab), [0, 0, {}])
                        q[0] = q[0] + Z.T @ Z
                        q[1] = q[1] + Z.T @ X[:, 1]
                        h = q[2].setdefault(gm, [0, 0])
                        h[0] = h[0] + Z.T @ Z
                        h[1] = h[1] + Z.T @ X[:, 1]
    # the games' own cross-products are only needed for the by-game error
    return acc


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex:
        parts = list(ex.map(season, range(2016, 2025)))
    print("| Change | Check | Star's (or anchor's) own | Minus the others | 90% interval | Seasons up |\n|---|---|---|---|---|---|")
    for key in parts[0]:
        A, B = sum(q[key][0] for q in parts), sum(q[key][1] for q in parts)
        I = np.linalg.pinv(A)
        c = I @ B
        w = I[0] - I[1]
        s = np.sqrt(sum((w @ (h[1] - h[0] @ c)) ** 2 for q in parts for h in q[key][2].values()))
        up = 0
        for q in parts:
            e = np.linalg.pinv(q[key][0]) @ q[key][1]
            up += e[0] > e[1]
        e = c[0] - c[1]
        print(f"| {key[0]} | {key[2]}, {key[1]} | {c[0]:+.4f} | {e:+.4f} | {e - 1.645 * s:+.4f} to {e + 1.645 * s:+.4f} | {up} of 9 |")
