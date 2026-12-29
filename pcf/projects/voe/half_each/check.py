# ruff: noqa: E501
"""The books, the carry numbers and the roster-change stop, rebuilt with separate code: its own
credit, shrinking, roster sums, least squares and team resampling, from VOE's two caches. Imports
nothing from `pcf.experts`.

    python projects/voe/half_each/check.py
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import polars as pl

from pcf.config import get_config

c = pl.col
K = {"qb": 200, "back": 100, "receiver": 60}
FLOOR = {"qb": 200, "receiver": 50}
WHO = {"qb": "passer_player_id", "back": "rusher_player_id", "receiver": "receiver_player_id"}

interim = get_config().zone("interim") / "voe"
p = pl.read_parquet(interim / "outcomes.parquet")
on = pl.read_parquet(interim / "on_field.parquet")
rows = list(p.select("game_id", "play_id", "season", "week", "posteam", "pass", "sack", "sresid", "resid", *WHO.values()).iter_rows(named=True))


def shared(r: dict) -> bool:
    return r["pass"] == 1 and not r["sack"] and r["passer_player_id"] is not None and r["receiver_player_id"] is not None


# credit per (job, player, season) and per game, both versions
tot = {v: defaultdict(lambda: [0.0, 0]) for v in (3, 4)}
game = {v: defaultdict(lambda: [0.0, 0]) for v in (3, 4)}
gap, n_two, today, once = 0.0, 0, 0.0, 0.0
for r in rows:
    two = shared(r)
    if two:
        n_two += 1
        gap = max(gap, abs(0.5 * r["sresid"] + 0.5 * r["sresid"] - r["sresid"]))
        once += r["sresid"]
        today += 2 * r["sresid"]
    for job, who in WHO.items():
        pid = r[who]
        if pid is None or (job == "back") != (r["pass"] == 0):
            continue
        for v in (3, 4):
            y = r["sresid"] * (0.5 if v == 4 and two else 1.0)
            for d, key in ((tot[v], (job, pid, r["season"])), (game[v], (job, pid, r["season"], r["week"]))):
                d[key][0] += y
                d[key][1] += 1
print(f"books: {n_two:,} targeted passes, largest gap {gap:.1e}; once {once:+.1f}, today {today:+.1f}")

# main team: most plays on the field, ties to the first team id
side = p.select("game_id", "play_id", "season", "posteam", "defteam")
j = on.join(side, on=["game_id", "play_id"]).filter(c("group").is_not_null())
j = j.with_columns(team=pl.when(c("side") == "offense").then(c("posteam")).otherwise(c("defteam")))
count: dict = defaultdict(int)
for pid, s, team, n in j.group_by("gsis_id", "season", "team").len().iter_rows():
    count[pid, s, team] += n
main: dict = {}
for (pid, s, team), n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0][2])):
    main.setdefault((pid, s), team)


def corr(pairs: list) -> float:
    a = np.array(pairs)
    return float(np.corrcoef(a[:, 0], a[:, 1])[0, 1])


for job in ("qb", "receiver"):
    res = {}
    for v in (3, 4):
        rate = {(pid, s): x / n for (jb, pid, s), (x, n) in tot[v].items() if jb == job and n >= FLOOR[job] and (pid, s) in main}
        t2t = [(a, rate[pid, s + 1]) for (pid, s), a in rate.items() if (pid, s + 1) in rate and main[pid, s] != main[pid, s + 1]]
        weeks = defaultdict(list)
        for (jb, pid, s, w), (x, n) in game[v].items():
            if jb == job:
                weeks[pid, s].append((w, x, n))
        g2g = []
        for games in weeks.values():
            halves = [[0.0, 0], [0.0, 0]]
            for i, (_, x, n) in enumerate(sorted(games)):
                halves[i % 2][0] += x
                halves[i % 2][1] += n
            if all(n >= FLOOR[job] / 2 for _, n in halves):
                g2g.append((halves[0][0] / halves[0][1], halves[1][0] / halves[1][1]))
        res[v] = (len(t2t), corr(t2t), len(g2g), corr(g2g))
    for v in (3, 4):
        print(f"carry, {job}, version {v}: team to team {res[v][1]:.3f} ({res[v][0]} pairs); game to game {res[v][3]:.3f} ({res[v][2]} pairs)")

# ---------------------------------------------------------------- the roster-change test, offense
off = defaultdict(set)  # (team, season) -> plays
used: dict = defaultdict(int)
for pid, s, team, sd in j.select("gsis_id", "season", "team", "side").iter_rows():
    if sd == "offense":
        used[team, s, pid] += 1
for r in j.filter(c("side") == "offense").select("team", "season", "game_id", "play_id").unique().iter_rows():
    off[r[0], r[1]].add((r[2], r[3]))
sums: dict = defaultdict(float)
cnt: dict = defaultdict(int)
for r in rows:
    sums[r["posteam"], r["season"]] += r["resid"]
    cnt[r["posteam"], r["season"]] += 1
rate = {k: sums[k] / cnt[k] for k in sums}


def values(v: int) -> dict:
    """(job, pid, season) -> shrunk value pooled over the season and the two before (1, .5, .25)."""
    pool = defaultdict(lambda: [0.0, 0.0])
    for (job, pid, s), (x, n) in tot[v].items():
        for back, w in ((0, 1.0), (1, 0.5), (2, 0.25)):
            pool[job, pid, s + back][0] += w * x
            pool[job, pid, s + back][1] += w * n
    return {k: x / (n + K[k[0]]) for k, (x, n) in pool.items()}


errs = {}
teams_of = None
for v in (3, 4):
    val = values(v)
    X = defaultdict(lambda: np.zeros(3))
    for (team, s, pid), n in used.items():
        for i, job in enumerate(("qb", "back", "receiver")):
            X[team, s][i] += n / len(off[team, s]) * val.get((job, pid, s - 1), 0.0)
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
    _, a4, _ = errs[4, label]
    u = np.unique(tm)
    idx = [np.flatnonzero(tm == k) for k in u]
    rng = np.random.default_rng(1)
    d = []
    for _ in range(4000):
        pick = np.concatenate([idx[k] for k in rng.integers(0, len(u), len(u))])
        d.append((a3[pick].sum() - a4[pick].sum()) / e0[pick].sum())
    lo, hi = np.percentile(d, [5, 95])
    print(f"roster test, offense {label}: version 3 {100 * (1 - a3.sum() / e0.sum()):+.2f}%, version 4 {100 * (1 - a4.sum() / e0.sum()):+.2f}%, "
          f"4 less 3 {100 * (a3.sum() - a4.sum()) / e0.sum():+.3f} (90% {100 * lo:+.3f} to {100 * hi:+.3f})")  # fmt: skip
