"""The play-by-play rating (I224): an Elo-like rating with Kalman's variance, like Glicko
(decision 0061, calls 9-11).

Each QB game's EPA per dropback over the situation is his talent plus the defense's allowed level
plus noise (variance `sig2 / dropbacks`). Both drift as random walks: `qg` between a QB's games
within a season, `qs` across a season break, `dg` and `ds` for defenses. A new QB starts at 0
with variance `tau2` (stabilization's spread), a new defense at 0 with `tau2d`.

**No leak inside a game:** a game's rows all take their pre-game values before any row of that
game updates (two QBs of one offense, or one defense facing two QBs).

**The drifts are chosen walk-forward:** for season T, the grid point with the best one-step
predictive log likelihood over every QB game before T (from 2006). The fifth look chose them once,
on 2016-2017.
"""

from __future__ import annotations

import itertools
import math

import numpy as np
import polars as pl

c = pl.col
GRID = list(itertools.product([0.0, 2e-5, 1e-4, 5e-4], [5e-4, 2e-3, 5e-3, 1e-2],
                              [0.0, 2e-5, 1e-4, 5e-4], [5e-4, 2e-3, 5e-3]))  # fmt: skip
TAU2D = 0.004  # the defenses' starting variance (the fifth look's call, kept)


def arrays(games: pl.DataFrame) -> dict:
    g = games.sort("kickoff", "game_id", "id")
    return {
        "season": g["season"].to_numpy(),
        "game": g["game_id"].to_list(),
        "id": g["id"].to_list(),
        "dfn": g["defteam"].to_list(),
        "n": g["db"].to_numpy().astype(float),
        "e": g["epa_x"].to_numpy().astype(float),
        "frame": g.select("season", "week", "game_id", "id", "posteam", "defteam", "kickoff"),
    }


def run(a: dict, params, tau2: float, sig2: float, record: bool = False):
    """One pass over every QB game in time. Returns the log likelihood by season and, with
    `record`, the pre-game values (mean and variance of his talent and the defense's) and each
    QB's value at each season's end."""
    qg, qs, dg, ds = params
    season, game, qid, dfn, n, e = a["season"], a["game"], a["id"], a["dfn"], a["n"], a["e"]
    N = len(n)
    th: dict = {}
    P: dict = {}
    ls: dict = {}
    ph: dict = {}
    Pd: dict = {}
    lsd: dict = {}
    ll: dict[int, float] = {}
    if record:
        pre = np.zeros((N, 4))
        end: dict = {}
    i = 0
    while i < N:
        j = i
        while j < N and game[j] == game[i]:
            j += 1
        # every row of the game takes its pre-game values (with this game's drift) first
        seen_d = set()
        for r in range(i, j):
            q, d, s = qid[r], dfn[r], season[r]
            if q not in th:
                th[q], P[q] = 0.0, tau2
            else:
                P[q] += qs if ls[q] != s else qg
            ls[q] = s
            if d not in ph:
                ph[d], Pd[d] = 0.0, TAU2D
                seen_d.add(d)
            elif d not in seen_d:
                Pd[d] += ds if lsd[d] != s else dg
                seen_d.add(d)
            lsd[d] = s
            if record:
                pre[r] = (th[q], P[q], ph[d], Pd[d])
        for r in range(i, j):
            if n[r] <= 0:
                continue
            q, d, s = qid[r], dfn[r], season[r]
            S = P[q] + Pd[d] + sig2 / n[r]
            v = e[r] / n[r] - th[q] - ph[d]
            ll[int(s)] = ll.get(int(s), 0.0) - 0.5 * (math.log(S) + v * v / S)
            kq, kd = P[q] / S, Pd[d] / S
            th[q] += kq * v
            ph[d] += kd * v
            P[q] *= 1 - kq
            Pd[d] *= 1 - kd
            if record:
                end[(int(s), q)] = (th[q], P[q])
        i = j
    if not record:
        return ll
    out = a["frame"].with_columns(
        pre_q=pre[:, 0], var_q=pre[:, 1], pre_d=pre[:, 2], var_d=pre[:, 3]
    )
    return ll, out, end


def choose(a: dict, tau2: float, sig2: float, seasons, first: int = 2006) -> tuple[dict, dict]:
    """Per season T in `seasons`: the grid point with the best log likelihood over the games of
    seasons `first` to T-1. Returns ({T: params}, {params: ll by season})."""
    lls = {gp: run(a, gp, tau2, sig2) for gp in GRID}
    pick = {}
    for T in seasons:
        best = max(GRID, key=lambda gp: sum(v for s, v in lls[gp].items() if first <= s < T))
        pick[int(T)] = best
    return pick, lls


def walk_forward(a: dict, tau2: float, sig2: float, seasons) -> tuple[pl.DataFrame, dict, dict]:
    """Each season's pre-game values from a run with that season's chosen drifts, and each
    season's end values from the run chosen for the season after it (known by then)."""
    pick, lls = choose(a, tau2, sig2, seasons)
    runs = {}
    for gp in set(pick.values()):
        runs[gp] = run(a, gp, tau2, sig2, record=True)
    pre = []
    ends: dict = {}
    for T, gp in pick.items():
        _, out, end = runs[gp]
        pre.append(out.filter(c("season") == T).with_columns(drifts=pl.lit(str(gp))))
        for (s, q), v in end.items():
            if s == T - 1:
                ends[(s, q)] = v
    return pl.concat(pre), ends, pick
