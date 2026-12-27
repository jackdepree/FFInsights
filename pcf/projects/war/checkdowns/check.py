# ruff: noqa: E501
"""A second build of the deciding numbers, sharing no code with common.py or charge.py.
1. H388: ratings, charges and carry again, in plain pandas.
2. H386/H387: the split estimator against a brute-force regression over every pair, on made-up outcomes only."""
import glob
import os
import sys

import numpy as np
import pandas as pd

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse"
FR = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
CS = [0, 0.1, 0.25, 0.5, 1, 2, 4]
DS = [0, 0.25, 0.5, 0.75, 1]


def read(kind, y, cols):
    assert y <= 2024
    return pd.read_parquet(glob.glob(f"{D}/{kind}/season={y}/*.parquet")[0], columns=cols)


rows = []
for y in range(2016, 2025):
    pos = read("rosters", y, ["gsis_id", "position"]).dropna().sort_values(["gsis_id", "position"]).drop_duplicates("gsis_id").set_index("gsis_id")["position"].to_dict()
    p = read("pbp", y, ["season_type", "game_id", "play_id", "posteam", "play_type", "epa", "two_point_attempt", "qb_dropback", "receiver_player_id", "air_yards"])
    p = p[(p.season_type == "REG") & (p.qb_dropback.eq(1) | p.play_type.isin(["pass", "run"])) & (p.two_point_attempt.fillna(0) == 0) & p.epa.notna()].copy()
    p["posteam"] = p.posteam.replace(FR)
    pa = read("participation", y, ["nflverse_game_id", "play_id", "offense_players", "time_to_throw", "was_pressure"]).drop_duplicates(["nflverse_game_id", "play_id"])
    screens = set()
    if y >= 2022:
        ftn = read("ftn_charting", y, ["nflverse_game_id", "nflverse_play_id", "is_screen_pass"])
        screens = set(zip(ftn[ftn.is_screen_pass.fillna(False).astype(bool)].nflverse_game_id, ftn[ftn.is_screen_pass.fillna(False).astype(bool)].nflverse_play_id.astype(int)))
    j = p.merge(pa, how="left", left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "play_id"])
    team_plays, onf, ch_a, ch_b, teams = {}, {}, {}, {}, {}
    for r in j.itertuples():
        if not isinstance(r.offense_players, str):
            continue
        men = [g for g in r.offense_players.split(";") if pos.get(g) in ("WR", "TE")]
        if r.play_type in ("pass", "run"):
            for g in men:
                onf[g] = onf.get(g, 0) + 1
                teams.setdefault(g, {}).setdefault(r.posteam, 0)
                teams[g][r.posteam] += 1
        checkdown = (r.qb_dropback == 1 and pos.get(r.receiver_player_id) in ("RB", "FB") and 0 <= r.air_yards <= 5 and (r.game_id, int(r.play_id)) not in screens)
        if checkdown and men:
            fast = r.was_pressure == 1 and r.time_to_throw <= 2.5
            for g in men:
                box = ch_b if fast else ch_a
                box[g] = box.get(g, 0) + 1 / len(men)
    t = p[(p.qb_dropback == 1) & p.receiver_player_id.notna() & p.play_type.isin(["pass", "run"])].groupby("receiver_player_id").epa.agg(["size", "mean"])
    m = pd.DataFrame({"g": list(onf), "n": list(onf.values())})
    m["grp"] = m.g.map(pos)
    m["team"] = [min(k for k, v in teams[g].items() if v == max(teams[g].values())) for g in m.g]
    m["k"] = m.g.map(t["size"]).fillna(0)
    m["e"] = m.g.map(t["mean"]).fillna(0)
    repl = m[m.k >= 50].groupby("grp").e.apply(lambda v: np.sort(v.to_numpy())[int((len(v) - 1) * 0.25 + 0.5)])  # WAR (polars) takes the nearest, halves up
    m["today"] = np.where(m.k > 0, (m.e - m.grp.map(repl)) * m.k / m.n, 0)
    m["a"] = m.g.map(ch_a).fillna(0) / m.n
    m["b"] = m.g.map(ch_b).fillna(0) / m.n
    m["season"] = y
    rows.append(m)
m = pd.concat(rows)
q = m[m.n >= 200].copy()
for k in ("a", "b"):
    tot = q[k] * q.n
    g = [q.season, q.team]
    q["w" + k] = q[k] - tot.groupby(g).transform("sum") / q.n.groupby(g).transform("sum")
for k in ("today", "a", "b", "wa", "wb"):
    q[k] = q[k] - q.groupby(["season", "grp"])[k].transform("mean")
nx = q.assign(season=q.season - 1)
j = q.merge(nx, on=["g", "season", "grp"], suffixes=("", "_n"))
print(f"pairs {len(j)}, movers {(j.team != j.team_n).sum()}")


def carry(d, x, y):
    out, tot = 0, 0
    for g in ("WR", "TE"):
        k = (d.grp == g).to_numpy()
        out += k.sum() * np.corrcoef(x[k], y[k])[0, 1]
        tot += k.sum()
    return out / tot


def ch(d, c, disc, a, b, suf=""):
    return (d["today" + suf] - c * (d[a + suf] + (1 - disc) * d[b + suf])).to_numpy()


for a, b, label in (("wa", "wb", "team rate off (deciding)"), ("a", "b", "raw")):
    x, y = j.today.to_numpy().copy(), j.today_n.to_numpy().copy()
    chosen = {}
    for s in range(2018, 2024):
        past = j[j.season < s]
        best = max(((carry(past, ch(past, c, d, a, b), ch(past, c, d, a, b, "_n")), -c, -d) for c in CS for d in (DS if c else [0])))
        chosen[s] = (-best[1], -best[2])
        r = (j.season == s).to_numpy()
        x[r] = ch(j, *chosen[s], a, b)[r]
        y[r] = ch(j, *chosen[s], a, b, "_n")[r]
    k = j.season.between(2018, 2023).to_numpy()
    base = carry(j[k], j.today.to_numpy()[k], j.today_n.to_numpy()[k])
    print(f"{label}: chosen {chosen}\n  today {base:.4f}, charged {carry(j[k], x[k], y[k]):.4f}, gain {carry(j[k], x[k], y[k]) - base:+.4f}")

# 2. the split estimator, every pair written out
sys.path.insert(0, os.path.dirname(__file__))
import common as C  # noqa: E402

x, _, F = C.setup(C.dropbacks(), "screen")
rng = np.random.default_rng(5)
fake = rng.standard_normal(len(x))
team, back, qb, game, season = (x[k].to_numpy() for k in ("posteam", "receiver_player_id", "passer_player_id", "game_id", "season"))
for k in (team, back, qb):
    u, i = np.unique(k, return_inverse=True)
    fake = fake + rng.normal(0, 0.4, len(u))[i]
XX, Xy = np.zeros((4, 4)), np.zeros(4)
for i in range(len(x)):
    use = (game != game[i]) & (np.abs(season - season[i]) <= 1)
    X = np.column_stack([np.ones(use.sum()), team[use] == team[i], back[use] == back[i], qb[use] == qb[i]]).astype(float)
    XX += X.T @ X
    Xy += X.T @ (fake[i] * fake[use])
brute = np.linalg.solve(XX, Xy)[1:]
fast = F.solve(*F.sums(fake))
print(f"\nsplit estimator on made-up outcomes, {len(x)} plays: every pair {np.round(brute, 6)}, grouped sums {np.round(fast, 6)}, largest gap {np.abs(brute - fast).max():.2e}")
