# ruff: noqa: E501
"""Separate rebuild (polars, its own loops) of the two deciding numbers in I1251_I1252_RULES.md."""

import math
from collections import defaultdict

import numpy as np
import polars as pl

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
c = pl.col


def pbp(seasons, cols):
    keep = ["season", "season_type", "game_id", "posteam", "defteam", "play_type", "epa", "two_point_attempt", *cols]
    out = []
    for s in seasons:
        p = pl.read_parquet(f"{D}pbp/season={s}/*.parquet", columns=keep).with_columns(c("season").cast(pl.Int32), c("epa").cast(pl.Float64))
        out.append(p.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null() & (c("two_point_attempt").cast(pl.Float64).fill_null(0) == 0)))
    return pl.concat(out, how="vertical_relaxed")


def i1251():
    p = pbp(range(2009, 2025), ["receiver_player_id"])
    r = pl.concat([pl.read_parquet(f"{D}rosters/season={s}/*.parquet", columns=["season", "gsis_id", "position"]).with_columns(c("season").cast(pl.Int32)) for s in range(2009, 2025)])
    r = r.drop_nulls().unique(["season", "gsis_id"], keep="first", maintain_order=True).filter(c("position") == "WR")
    u = p.drop_nulls("receiver_player_id").join(r, left_on=["season", "receiver_player_id"], right_on=["season", "gsis_id"])
    u = u.with_columns(v=c("epa") - c("epa").mean().over("season"))
    g = u.group_by("season", "posteam", "receiver_player_id").agg(s=c("v").sum(), n=pl.len()).rows()
    season, team = defaultdict(lambda: [0.0, 0]), defaultdict(list)
    for s, t, q, v, n in g:
        season[s, q][0] += v
        season[s, q][1] += n
        team[s, t].append((q, v, n))
    main = {}
    for s, t, q, _, n in sorted(g, key=lambda x: (x[4], x[1])):
        main[s, q] = t
    rows = []
    mine = {(s, q): (v, n) for s, t, q, v, n in g if main[s, q] == t}
    for (s, q), t in main.items():
        if main.get((s + 1, q)) != t or mine[s, q][1] < 40 or mine[s + 1, q][1] < 30:
            continue
        sm = nn = 0.0
        for b, w in ((0, 1.0), (1, 0.5), (2, 0.25)):
            if (s - b, q) in season:
                sm += w * season[s - b, q][0]
                nn += w * season[s - b, q][1]
        mates = [(v, n) for y in (s - 1, s) for x, v, n in team.get((y, t), []) if x != q]
        col = sum(v for v, _ in mates) / (sum(n for _, n in mates) + 200)
        nxt = mine[s + 1, q]
        rows.append((s, sm / (nn + 60), math.log(season[s, q][1]), col, nxt[0] / nxt[1], nxt[1]))
    a = np.array(rows)
    s, own, vol, col, y, w = a.T
    err = []
    for X in (np.c_[np.ones(len(a)), own, vol], np.c_[np.ones(len(a)), own, vol, col]):
        total = 0.0
        for target in range(2013, 2025):
            tr, te = s + 1 < target, s + 1 == target
            beta = np.linalg.solve((X[tr].T * w[tr]) @ X[tr], (X[tr].T * w[tr]) @ y[tr])
            total += float((w[te] * (y[te] - X[te] @ beta) ** 2).sum())
        err.append(total)
    scored = int(((s + 1 >= 2013) & (s + 1 <= 2024)).sum())
    print(f"rebuild I1251: {scored} pairs, error removed {100 * (1 - err[1] / err[0]):+.2f}%")


def i1252():
    seasons = (2013, 2014, 2015)
    ids = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id"]
    p = pbp(seasons, ids)
    made = defaultdict(float)
    for col in ids:
        for s, q in p.select("season", col).drop_nulls().rows():
            made[s, q] += 0.5 if col.startswith("half") else 1.0
    epa = p.group_by("season", "game_id", "posteam", "defteam").agg(e=c("epa").sum()).rows()
    by_off = defaultdict(list)
    for s, _, o, _, e in epa:
        by_off[s, o].append(e)
    games = defaultdict(list)
    for s, g, o, d, e in epa:
        others = (sum(by_off[s, o]) - e) / (len(by_off[s, o]) - 1)
        games[s, d].append((int(g[5:7]), g, -(e - others)))
    sn = pl.concat([pl.read_parquet(f"{D}snap_counts/season={s}/*.parquet", columns=["game_id", "season", "team", "game_type", "pfr_player_id", "position", "defense_snaps", "defense_pct"]) for s in seasons])
    sn = sn.filter((c("game_type") == "REG") & c("position").is_in(["DE", "DT", "NT", "DL"]))
    names = dict((a, b) for b, a in pl.read_parquet(f"{D}players/players.parquet", columns=["gsis_id", "pfr_id"]).drop_nulls().unique("pfr_id", keep="first", maintain_order=True).rows())
    moved = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
    snaps, men = defaultdict(float), defaultdict(dict)
    for g, s, t, _, q, _, n, share in sn.rows():
        snaps[int(s), q] += n
        men[int(s), moved.get(t, t), q][g] = share
    rate = {k: (made.get((k[0], names.get(k[1])), 0.0), n) for k, n in snaps.items() if n >= 170}
    top = {}
    for s in seasons:
        here = {q: v for (y, q), v in rate.items() if y == s}
        mean = sum(h for h, _ in here.values()) / sum(n for _, n in here.values())
        order = sorted(here, key=lambda q: (here[q][0] + 350 * mean) / (here[q][1] + 350))
        vals = [(here[q][0] + 350 * mean) / (here[q][1] + 350) for q in order]
        for q, v in zip(order, vals, strict=True):
            ranks = [i + 1 for i, x in enumerate(vals) if x == v]
            top[s, q] = (sum(ranks) / len(ranks)) / len(vals) > 2 / 3
    acc = defaultdict(lambda: [0.0, 0.0])
    for (s, t, q), shares in men.items():
        if sum(x >= 0.6 for x in shares.values()) < 4 or (s, q) not in top:
            continue
        season = sorted(games[s, t])
        sh = [shares.get(g, 0.0) for _, g, _ in season]
        out = [False] * len(sh)
        for i in range(1, len(sh)):
            last = sh[max(0, i - 3) : i]
            out[i] = sh[i] == 0 and (out[i - 1] or (len(last) >= 2 and sum(last) / len(last) >= 0.6))
        before = [i + 1 < len(sh) and out[i + 1] and not out[i] and sh[i] > 0 for i in range(len(sh))]
        base = [season[i][2] for i in range(len(sh)) if sh[i] >= 0.6 and not before[i]]
        for kind, flag in (("out", out), ("before", before)):
            hit = [season[i][2] for i in range(len(sh)) if flag[i]]
            if len(base) >= 3 and hit:
                w = len(hit) * len(base) / (len(hit) + len(base))
                acc[top[s, q], kind][0] += w * (sum(base) / len(base) - sum(hit) / len(hit))
                acc[top[s, q], kind][1] += w
    m = {k: a / b for k, (a, b) in acc.items()}
    print(f"rebuild I1252: {(m[True, 'out'] - m[False, 'out']) - (m[True, 'before'] - m[False, 'before']):+.2f} points a game")


if __name__ == "__main__":
    i1251()
    i1252()
