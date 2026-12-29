# ruff: noqa: E501
"""The second version's deciding numbers rebuilt with separate code (its own quarterback list,
credit, shrinking, roster sums, least squares and resampling), from VOE's two caches. Imports nothing
from `pcf.experts`.

    python projects/voe/half_each/check_2.py
"""

from __future__ import annotations

from collections import Counter, defaultdict

import numpy as np
import polars as pl

from pcf.config import get_config

K = {"qb": 200, "back": 100, "receiver": 60}
FLOOR = {"qb": 200, "receiver": 50}
WHO = {"qb": "passer_player_id", "back": "rusher_player_id", "receiver": "receiver_player_id"}
c = pl.col

interim = get_config().zone("interim") / "voe"
p = pl.read_parquet(interim / "outcomes.parquet")
assert p["season"].max() == 2024
on = pl.read_parquet(interim / "on_field.parquet")
rows = list(p.select("game_id", "play_id", "season", "week", "posteam", "defteam", "pass", "sack", "sresid", "resid", "epa", *WHO.values()).iter_rows(named=True))
season_of = {(r["game_id"], r["play_id"]): (r["season"], r["posteam"], r["defteam"]) for r in rows}

groups: dict = defaultdict(Counter)
team_count: dict = defaultdict(int)
used: dict = defaultdict(int)
off_plays: dict = defaultdict(set)
for game, play, side, pid, group in on.select("game_id", "play_id", "side", "gsis_id", "group").iter_rows():
    if group is None or (game, play) not in season_of:
        continue
    s, posteam, defteam = season_of[game, play]
    team = posteam if side == "offense" else defteam
    groups[pid, s][group] += 1
    team_count[pid, s, team] += 1
    if side == "offense":
        used[team, s, pid] += 1
        off_plays[team, s].add((game, play))
position = {k: min(g for g, n in v.items() if n == max(v.values())) for k, v in groups.items()}
is_qb = {k for k, g in position.items() if g == "QB"}
main: dict = {}
for (pid, s, team), n in sorted(team_count.items(), key=lambda kv: (-kv[1], kv[0][2])):
    main.setdefault((pid, s), team)


def shared(r: dict) -> bool:
    return r["pass"] == 1 and not r["sack"] and r["passer_player_id"] is not None and r["receiver_player_id"] is not None


# the season's average half-each passer credit a chance, quarterbacks only
acc: dict = defaultdict(lambda: [0.0, 0])
for r in rows:
    if r["pass"] == 1 and (r["passer_player_id"], r["season"]) in is_qb:
        a = acc[r["season"]]
        a[0] += r["sresid"] * (0.5 if shared(r) else 1.0)
        a[1] += 1
m = {s: x / n for s, (x, n) in acc.items()}
print("m by season: " + ", ".join(f"{s} {v:+.4f}" for s, v in sorted(m.items())))

# credit per (job, player, season) and per game: version 3, the first try (1), this version (2)
VERSIONS = (3, 1, 2)
tot = {v: defaultdict(lambda: [0.0, 0]) for v in VERSIONS}
game = {v: defaultdict(lambda: [0.0, 0]) for v in VERSIONS}
gap = 0.0
for r in rows:
    two = shared(r)
    if two:
        gap = max(gap, abs((0.5 * r["sresid"] - m[r["season"]] + m[r["season"]]) + 0.5 * r["sresid"] - r["sresid"]))
    for job, who in WHO.items():
        pid = r[who]
        if pid is None or (job == "back") != (r["pass"] == 0):
            continue
        for v in VERSIONS:
            y = r["sresid"] * (0.5 if v != 3 and two else 1.0)
            if v == 2 and job == "qb":
                y -= m[r["season"]]
            for d, key in ((tot[v], (job, pid, r["season"])), (game[v], (job, pid, r["season"], r["week"]))):
                d[key][0] += y
                d[key][1] += 1
print(f"books: largest gap between the two halves and the play {gap:.1e}")


def corr(pairs: list) -> float:
    a = np.array(pairs)
    return float(np.corrcoef(a[:, 0], a[:, 1])[0, 1])


for v in (3, 2):
    rate = {(pid, s): x / n for (job, pid, s), (x, n) in tot[v].items() if job == "qb" and n >= FLOOR["qb"] and (pid, s) in main}
    t2t = [(a, rate[pid, s + 1]) for (pid, s), a in rate.items() if (pid, s + 1) in rate and main[pid, s] != main[pid, s + 1]]
    weeks = defaultdict(list)
    for (job, pid, s, w), (x, n) in game[v].items():
        if job == "qb":
            weeks[pid, s].append((w, x, n))
    g2g = []
    for games in weeks.values():
        halves = [[0.0, 0], [0.0, 0]]
        for i, (_, x, n) in enumerate(sorted(games)):
            halves[i % 2][0] += x
            halves[i % 2][1] += n
        if all(n >= FLOOR["qb"] / 2 for _, n in halves):
            g2g.append((halves[0][0] / halves[0][1], halves[1][0] / halves[1][1]))
    print(f"carry, passers, version {v}: team to team {corr(t2t):.3f} ({len(t2t)} pairs); game to game {corr(g2g):.3f} ({len(g2g)} pairs)")


def values(v: int) -> tuple[dict, dict]:
    pool = defaultdict(lambda: [0.0, 0.0])
    for (job, pid, s), (x, n) in tot[v].items():
        for back, w in ((0, 1.0), (1, 0.5), (2, 0.25)):
            pool[job, pid, s + back][0] += w * x
            pool[job, pid, s + back][1] += w * n
    return {k: x / (n + K[k[0]]) for k, (x, n) in pool.items()}, {k: n for k, (_, n) in pool.items()}


VAL = {v: values(v) for v in VERSIONS}

# ---------------------------------------------------------------- the roster-change test, offense
sums: dict = defaultdict(float)
cnt: dict = defaultdict(int)
for r in rows:
    sums[r["posteam"], r["season"]] += r["resid"]
    cnt[r["posteam"], r["season"]] += 1
rate = {k: sums[k] / cnt[k] for k in sums}
errs = {}
for v in VERSIONS:
    val = VAL[v][0]
    X = defaultdict(lambda: np.zeros(3))
    for (team, s, pid), n in used.items():
        for i, job in enumerate(("qb", "back", "receiver")):
            X[team, s][i] += n / len(off_plays[team, s]) * val.get((job, pid, s - 1), 0.0)
    keys = sorted((s, t) for t, s in rate if (t, s - 1) in rate)
    for label, tests, others in (("2019-2024", range(2019, 2025), False), ("2017-2018", (2017, 2018), True)):
        e0, e1, tm = [], [], []
        for t in tests:
            train = [(s, tt) for s, tt in keys if (s != t if others else s < t)]
            test = [(s, tt) for s, tt in keys if s == t]
            for cols, out in ((False, e0), (True, e1)):
                A = np.array([[1.0, rate[tt, s - 1], *(X[tt, s] if cols else [])] for s, tt in train])
                B = np.array([[1.0, rate[tt, s - 1], *(X[tt, s] if cols else [])] for s, tt in test])
                coef = np.linalg.lstsq(A, np.array([rate[tt, s] for s, tt in train]), rcond=None)[0]
                out.extend((np.array([rate[tt, s] for s, tt in test]) - B @ coef) ** 2)
            tm.extend(tt for _, tt in test)
        errs[v, label] = (np.array(e0), np.array(e1), np.array(tm))
for label in ("2019-2024", "2017-2018"):
    e0, a3, tm = errs[3, label]
    _, a2, _ = errs[2, label]
    u = np.unique(tm)
    idx = [np.flatnonzero(tm == k) for k in u]
    rng = np.random.default_rng(1)
    d = []
    for _ in range(4000):
        pick = np.concatenate([idx[k] for k in rng.integers(0, len(u), len(u))])
        d.append((a3[pick].sum() - a2[pick].sum()) / e0[pick].sum())
    lo, hi = np.percentile(d, [5, 95])
    print(f"roster test, offense {label}: version 3 {100 * (1 - a3.sum() / e0.sum()):+.2f}%, this version {100 * (1 - a2.sum() / e0.sum()):+.2f}%, "
          f"difference {100 * (a3.sum() - a2.sum()) / e0.sum():+.3f} (90% {100 * lo:+.3f} to {100 * hi:+.3f})")  # fmt: skip

# ---------------------------------------------------------------- the 2024 quarterback top 10
for v in VERSIONS:
    val, n = VAL[v]
    total = {pid: sum(val.get((job, pid, 2024), 0.0) * n.get((job, pid, 2024), 0.0) for job in K) for pid, s in is_qb if s == 2024}
    top = sorted(total, key=total.get, reverse=True)[:10]
    plays = [tot[v].get(("qb", pid, 2024), (0, 0))[1] for pid in top]
    print(f"2024 QB top 10, version {v}: {sum(x < 200 for x in plays)} under 200 pass plays; totals {', '.join(f'{total[pid]:+.1f}' for pid in top)}")

# ---------------------------------------------------------------- quarterback changes inside a season
games: dict = defaultdict(lambda: [0.0, 0, None, None])  # (game, offense) -> epa, dropbacks, season, defense
first: dict = {}
for r in sorted(rows, key=lambda r: (r["game_id"], r["play_id"])):
    if r["pass"] != 1 or r["epa"] is None:
        continue
    g = games[r["game_id"], r["posteam"]]
    g[0] += r["epa"]
    g[1] += 1
    g[2], g[3] = r["season"], r["defteam"]
    if (r["passer_player_id"], r["season"]) in is_qb:
        first.setdefault((r["game_id"], r["posteam"]), r["passer_player_id"])
allowed: dict = defaultdict(lambda: [0.0, 0])
against: dict = defaultdict(lambda: [0.0, 0])
for (_, off), (e, n, s, de) in games.items():
    for d, key in ((allowed, (de, s)), (against, (de, s, off))):
        d[key][0] += e
        d[key][1] += n
stint: dict = defaultdict(lambda: [0.0, 0.0])
for (gid, off), (e, n, s, de) in games.items():
    if (gid, off) in first and 2017 <= s <= 2024:
        opp = (allowed[de, s][0] - against[de, s, off][0]) / (allowed[de, s][1] - against[de, s, off][1])
        a = stint[off, s, first[gid, off]]
        a[0] += (e / n - opp) * n
        a[1] += n
by_team: dict = defaultdict(list)
for (team, s, qb), (yw, w) in stint.items():
    by_team[team, s].append((qb, yw / w, w))
clusters = {k: v for k, v in by_team.items() if len(v) >= 2}
print(f"quarterback changes: {len(clusters)} team-seasons, {sum(map(len, clusters.values()))} stints")
for label, keep in (("all", lambda old: True), ("every starter has a past value", lambda old: all(old)), ("a starter has none", lambda old: not all(old))):
    for v in VERSIONS if label != "a starter has none" else ():  # closed by the plant
        val = VAL[v][0]
        parts = []
        for (team, s), men in sorted(clusters.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            if not keep([("qb", q, s - 1) in val for q, _, _ in men]):
                continue
            w = np.array([x[2] for x in men])
            y = np.array([x[1] for x in men])
            x = np.array([val.get(("qb", q, s - 1), 0.0) for q, _, _ in men])
            x, y = x - (w * x).sum() / w.sum(), y - (w * y).sum() / w.sum()
            parts.append(((w * x * y).sum(), (w * x * x).sum()))
        a = np.array(parts)
        rng = np.random.default_rng(2)
        pick = rng.integers(0, len(a), (4000, len(a)))
        boot = a[pick, 0].sum(1) / a[pick, 1].sum(1)
        lo, hi = np.percentile(boot, [5, 95])
        print(f"  {label}, version {v}: slope {a[:, 0].sum() / a[:, 1].sum():+.2f} (90% {lo:+.2f} to {hi:+.2f}), {len(a)} team-seasons")
