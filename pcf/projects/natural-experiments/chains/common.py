"""Loaders and estimators for the two chain tests (RULES.md). Regular season 2016-2024 only."""

from itertools import combinations, permutations
from math import factorial

import numpy as np
import pandas as pd
from scipy import sparse

from pcf.config import load_config

RAW = load_config().zone("raw") / "nflverse"
Z90 = 1.645


def read(source: str, stem: str, seasons, columns=None) -> pd.DataFrame:
    """One raw nflverse source over several seasons."""
    frames = [
        pd.read_parquet(RAW / source / f"season={y}" / f"{stem}_{y}.parquet", columns=columns)
        for y in seasons
    ]
    return pd.concat(frames, ignore_index=True)


def pbp(seasons, columns) -> pd.DataFrame:
    cols = sorted({*columns, "game_id", "play_id", "season", "season_type"})
    d = read("pbp", "play_by_play", seasons, cols)
    d = d[d.season_type == "REG"].copy()
    d["play_id"] = d.play_id.astype("int64")
    return d


def charting(seasons) -> pd.DataFrame:
    cols = [
        "nflverse_game_id",
        "nflverse_play_id",
        "is_interception_worthy",
        "is_catchable_ball",
        "is_throw_away",
        "is_play_action",
        "n_blitzers",
    ]
    d = read("ftn_charting", "ftn_charting", seasons, cols)
    d = d.rename(columns={"nflverse_game_id": "game_id", "nflverse_play_id": "play_id"})
    d["play_id"] = d.play_id.astype("int64")
    return d


def participation(seasons, columns) -> pd.DataFrame:
    cols = ["nflverse_game_id", "play_id", *columns]
    d = read("participation", "pbp_participation", seasons, cols)
    d = d.rename(columns={"nflverse_game_id": "game_id"})
    d["play_id"] = d.play_id.astype("int64")
    return d


# ---------------------------------------------------------------- throws (test 1)

# state 0 is a throwaway; then depth (4) x decision (interceptable) x throw (uncatchable)
STATES = [("away", 0, 0)] + [(a, d, c) for a in range(4) for d in (0, 1) for c in (0, 1)]


def throws() -> pd.DataFrame:
    """Every 2022-2024 throw with its charting and situation. All dropbacks are read for order."""
    years = (2022, 2023, 2024)
    d = pbp(
        years,
        [
            "play_type", "pass_attempt", "sack", "qb_spike", "two_point_attempt", "qb_hit",
            "qb_dropback", "passer_player_id", "rusher_player_id", "posteam", "defteam", "down",
            "ydstogo", "yardline_100", "qtr", "score_differential", "shotgun", "epa", "air_yards",
            "penalty", "half_seconds_remaining",
        ],
    )
    d = d.sort_values(["game_id", "play_id"]).reset_index(drop=True)
    qb = d.passer_player_id.fillna(d.rusher_player_id)
    drop = d[(d.qb_dropback == 1) & qb.notna()]
    d["hit_next"] = drop.groupby([drop.game_id, qb[drop.index]]).qb_hit.shift(-1).reindex(d.index)
    d = d[
        (d.play_type == "pass") & (d.pass_attempt == 1) & (d.sack == 0) & (d.qb_spike == 0)
        & (d.two_point_attempt == 0) & d.down.notna() & d.epa.notna()
        & d.passer_player_id.notna()
    ]
    d = d.merge(charting(years), on=["game_id", "play_id"], how="inner")
    part = participation(
        years, ["time_to_throw", "number_of_pass_rushers", "defenders_in_box", "defense_players"]
    )
    d = d.merge(part, on=["game_id", "play_id"], how="left").reset_index(drop=True)
    away = d.is_throw_away.astype(bool)
    depth = np.select([d.air_yards < 0, d.air_yards < 10, d.air_yards < 20], [0, 1, 2], 3)
    dec = d.is_interception_worthy.astype(int)
    bad = 1 - d.is_catchable_ball.astype(int)
    d["state"] = np.where(away, 0, 1 + depth * 4 + dec * 2 + bad)
    d["ttt_bin"] = np.digitize(d.time_to_throw.fillna(-1), [0, 2, 2.5, 3, 3.5, 4])
    return d


def controls(d: pd.DataFrame, ttt: bool = True) -> np.ndarray:
    """Situation dummies (the quarterback-game is absorbed separately)."""

    def cut(col, edges):
        return pd.Series(np.digitize(col, edges), d.index)

    box = d.defenders_in_box.fillna(-1)
    box = box.where(box < 0, box.clip(lower=5, upper=8))
    parts = [
        d.down.astype(int).astype(str) + "_" + cut(d.ydstogo, [4, 7, 11]).astype(str),
        cut(d.yardline_100, [11, 21, 51, 81]),
        d.qtr.astype(int),
        cut(d.score_differential.fillna(0), [-16, -8, -3, 0, 1, 4, 9, 17]),
        d.shotgun.astype(int),
        d.number_of_pass_rushers.fillna(-1).clip(lower=-1, upper=6).astype(int),
        d.n_blitzers.fillna(0).clip(upper=2).astype(int),
        box.astype(int),
        (d.half_seconds_remaining <= 120).astype(int),
    ]
    if ttt:
        parts.append(d.ttt_bin)
    return np.hstack([pd.get_dummies(s, drop_first=True).to_numpy(float) for s in parts])


def demean(x: np.ndarray, codes: np.ndarray) -> np.ndarray:
    """Subtract each group's mean from every column."""
    n = len(codes)
    m = sparse.csr_matrix((np.ones(n), (np.arange(n), codes)), shape=(n, codes.max() + 1))
    means = (m.T @ x) / np.asarray(m.sum(axis=0)).ravel()[:, None]
    return x - m @ means


class Chain:
    """Per-game cross-products, so a resample of games is one weighted sum."""

    def __init__(self, d, treat, ctrl, state, y):
        group = pd.factorize(d.game_id + "|" + d.passer_player_id)[0]
        game = pd.factorize(d.game_id)[0]
        s = np.eye(len(STATES))[state]
        z = demean(np.column_stack([treat, ctrl, s, y]), group)
        ng = game.max() + 1
        k = z.shape[1]
        self.gram = np.empty((ng, k, k))
        order = np.argsort(game, kind="stable")
        ends = np.searchsorted(game[order], np.arange(ng + 1))
        for g in range(ng):
            zz = z[order[ends[g] : ends[g + 1]]]
            self.gram[g] = zz.T @ zz
        self.nx = 1 + ctrl.shape[1]
        # treated throws' own state counts, by game
        self.hits = np.zeros((ng, len(STATES)))
        np.add.at(self.hits, (game[treat > 0.5], state[treat > 0.5]), 1)
        self.ng = ng

    def fit(self, w=None) -> dict:
        w = np.ones(self.ng) if w is None else w
        g = np.tensordot(w, self.gram, 1)
        nx, ns = self.nx, len(STATES)
        xs = slice(0, nx)
        ss = slice(nx, nx + ns)
        yi = nx + ns
        dp = np.linalg.lstsq(g[xs, xs], g[xs, ss], rcond=None)[0][0]
        total = np.linalg.lstsq(g[xs, xs], g[xs, yi], rcond=None)[0][0]
        idx = [*range(nx), *range(nx + 1, nx + ns)]  # state 0 is the reference
        beta = np.linalg.lstsq(g[np.ix_(idx, idx)], g[idx, yi], rcond=None)[0]
        v = np.concatenate([[0.0], beta[nx:]])
        p1 = w @ self.hits
        p1 = p1 / p1.sum()
        out = split(p1, p1 - dp, v)
        out["total"] = total
        out["rest"] = total - dp @ v
        out.update(plain(g, nx, ns, yi))
        return out


def joint(p: np.ndarray) -> np.ndarray:
    """(5 depth-or-away, 2 decision, 2 throw); away sits at depth 4, decision 0, throw 0."""
    t = np.zeros((5, 2, 2))
    t[4, 0, 0] = p[0]
    t[:4] = p[1:].reshape(4, 2, 2)
    return t


ORDERS = list(permutations((0, 1, 2)))  # depth, decision, throw; the first is the stated one
NAMES = ["away", "depth", "decision", "throw"]


def factors(t: np.ndarray, order) -> list[np.ndarray]:
    """P(away) and the three conditionals of a factorization in the given order."""
    cond = t[:4] / t[:4].sum()
    out = []
    seen: list[int] = []
    for axis in order:
        keep = [*seen, axis]
        num = cond.sum(axis=tuple(i for i in range(3) if i not in keep), keepdims=True)
        den = cond.sum(axis=tuple(i for i in range(3) if i not in seen), keepdims=True)
        size = cond.shape[axis]
        out.append(np.where(den > 1e-12, num / np.maximum(den, 1e-12), 1 / size))
        seen.append(axis)
    return [np.array(t[4].sum()), *out]


def split(p1: np.ndarray, p0: np.ndarray, v: np.ndarray) -> dict:
    """Each step's part of the change in EPA: Shapley over swapping factors, every order."""
    p0 = np.clip(p0, 0, None)
    p0 = p0 / p0.sum()
    values = joint(v)
    res = np.zeros((len(ORDERS), 4))
    for o, order in enumerate(ORDERS):
        f0, f1 = factors(joint(p0), order), factors(joint(p1), order)
        slot = [0, *[1 + order.index(axis) for axis in range(3)]]  # step -> factor
        cache = {}
        for r in range(5):
            for s in combinations(range(4), r):
                new = {slot[j] for j in s}
                fs = [f1[i] if i in new else f0[i] for i in range(4)]
                cond = fs[1] * fs[2] * fs[3]
                thrown = (cond * values[:4]).sum()
                cache[frozenset(s)] = (1 - fs[0]) * thrown + fs[0] * values[4, 0, 0]
        for j in range(4):
            others = [i for i in range(4) if i != j]
            for r in range(4):
                for s in combinations(others, r):
                    weight = factorial(r) * factorial(3 - r) / factorial(4)
                    res[o, j] += weight * (cache[frozenset(s) | {j}] - cache[frozenset(s)])
    out = {NAMES[j]: res[0, j] for j in range(4)}
    for j in range(4):
        out[f"{NAMES[j]}_lo_order"] = res[:, j].min()
        out[f"{NAMES[j]}_hi_order"] = res[:, j].max()
        for o in range(len(ORDERS)):
            out[f"{NAMES[j]}_o{o}"] = res[o, j]
    keys = {
        "away": [s[0] == "away" for s in STATES],
        "decision": [s[1] == 1 for s in STATES],
        "throw": [s[2] == 1 for s in STATES],
    }
    for name, mask in keys.items():
        out[f"p1_{name}"], out[f"p0_{name}"] = p1[np.array(mask)].sum(), p0[np.array(mask)].sum()
    return out


def plain(g, nx, ns, yi) -> dict:
    """The simple version: each step's own change times its coefficient in one regression."""
    cols = {
        "away": [s[0] == "away" for s in STATES],
        "d1": [s[0] == 1 for s in STATES],
        "d2": [s[0] == 2 for s in STATES],
        "d3": [s[0] == 3 for s in STATES],
        "decision": [s[1] == 1 for s in STATES],
        "throw": [s[2] == 1 for s in STATES],
    }
    t = np.array(list(cols.values()), float).T  # states x mediators
    xs = slice(0, nx)
    ss = slice(nx, nx + ns)
    gxm = g[xs, ss] @ t
    a = np.linalg.lstsq(g[xs, xs], gxm, rcond=None)[0][0]
    full = np.block([[g[xs, xs], gxm], [gxm.T, t.T @ g[ss, ss] @ t]])
    rhs = np.concatenate([g[xs, yi], t.T @ g[ss, yi]])
    b = np.linalg.lstsq(full, rhs, rcond=None)[0][nx:]
    path = dict(zip(cols, a * b, strict=True))
    each = dict(zip(cols, b, strict=True))
    return {
        "plain_away": path["away"],
        "plain_depth": path["d1"] + path["d2"] + path["d3"],
        "plain_decision": path["decision"],
        "plain_throw": path["throw"],
        "each_decision": each["decision"],
        "each_throw": each["throw"],
        "each_away": each["away"],
        "each_depth1": each["d1"],
        "each_depth3": each["d3"],
    }


def boot(model: Chain, draws: int = 400, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(draws):
        w = np.bincount(rng.integers(0, model.ng, model.ng), minlength=model.ng).astype(float)
        out.append(model.fit(w))
    return pd.DataFrame(out)
