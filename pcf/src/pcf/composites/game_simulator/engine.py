"""The simulator (projects/game-simulator/explore/MEASURES.md, "How a play is drawn" and "Version B:
the tilt"; MEASURES2.md, fix 1; BRIEF.md), many games at once as arrays. A `Pool` is the real plays
one season may draw from; `simulate` plays games forward and returns the event table that `measures`
reads (the same columns as the real records). Nothing here reads a file."""

# ruff: noqa: E501
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import polars as pl

from pcf.composites.game_simulator.measures import epa_home
from pcf.composites.game_simulator.records import FG, KICKOFF, PASS, PEN, PUNT, RUN, TWO, XP

MIN_N = 25
MAX_STEPS = 450


def lut(edges_codes: list[tuple[int, int]], size: int) -> np.ndarray:
    """[(upper bound inclusive, code), ...] as a lookup over 0..size-1."""
    out = np.zeros(size, np.int64)
    lo = 0
    for hi, code in edges_codes:
        out[lo : hi + 1] = code
        lo = hi + 1
    return out


def bins(uppers: list[int], size: int) -> np.ndarray:
    return lut([(u, i) for i, u in enumerate(uppers)], size)


def sbins(uppers: list[int]) -> np.ndarray:
    """Score margin bins over -60..60 (indexed by margin + 60), by upper bound."""
    return bins([u + 60 for u in uppers], 121)


ONE100, ONE121, ONE13 = np.zeros(100, np.int64), np.zeros(121, np.int64), np.zeros(13, np.int64)
# distance (yards to go), field (yards to the goal), score, time (fine code 0..12), timeouts (0..3)
DIST = [bins([1, 2, 3, 6, 9, 10, 15, 99], 100), bins([2, 6, 10, 99], 100)]
FIELD = [
    bins([2, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 99], 100),
    bins([2, 5, 10, 20, 40, 60, 80, 99], 100),
    bins([10, 20, 50, 90, 99], 100),
    ONE100,
]
SCORE = [
    sbins([-17, -12, -9, -8, -4, -3, -1, 0, 2, 3, 7, 8, 11, 16, 60]),
    sbins([-9, -4, -1, 0, 3, 8, 60]),
    sbins([-9, -1, 0, 8, 60]),
    ONE121,
]
TIME = [
    np.arange(13),
    np.array([0, 0, 0, 1, 1, 1, 2, 3, 3, 4, 5, 5, 5]),  # H1 before 2:00, last 2:00, Q3, Q4 >5, 5-2, last 2
    np.array([0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1]),  # last 2:00 of a half or not
    ONE13,
]  # fmt: skip
T5 = np.array([0] * 9 + [1] * 4)  # last 5:00 of the fourth or not
TO = [np.arange(4), np.zeros(4, np.int64)]
CONV_SCORE = [lut([(60 - 16, 0), *[(60 + v, v + 16) for v in range(-15, 16)], (120, 32)], 121), SCORE[1], ONE121]  # fmt: skip
CONV_TIME = [np.array([0] * 7 + [1] * 2 + [2] * 4), ONE13]
SAFETY = [np.arange(2)]


def _levels_early():
    d, f, s, t, o = 0, 0, 0, 0, 0
    lv = [(d, f, s, t, o)]
    for step in ((0, 1), (1, 1), "s1", "to", "t1", "s2", (0, 0), "s3", "t2", "f3"):
        if step == (0, 1):
            f = 1
        elif step == (1, 1):
            d = 1
        elif step == "s1":
            s = 1
        elif step == "to":
            o = 1
        elif step == "t1":
            t = 1
        elif step == "s2":
            s = 2
        elif step == (0, 0):
            f = 2
        elif step == "s3":
            s = 3
        elif step == "t2":
            t = 2
        elif step == "f3":
            f = 3
        lv.append((d, f, s, t, o))
    return [[("togo", DIST[d]), ("yl", FIELD[f]), ("sd", SCORE[s]), ("t", TIME[t]), ("to", TO[o]), ("down", np.arange(5))] for d, f, s, t, o in lv]  # fmt: skip


def _levels_fourth():
    lv = []
    d, f, s, t, o = DIST[0], FIELD[0], SCORE[0], TIME[0], TO[0]
    lv.append((d, f, s, t, o))
    o = TO[1]
    lv.append((d, f, s, t, o))  # noqa: E702
    s = SCORE[1]
    lv.append((d, f, s, t, o))  # noqa: E702
    t = TIME[1]
    lv.append((d, f, s, t, o))  # noqa: E702
    s = SCORE[2]
    lv.append((d, f, s, t, o))  # noqa: E702
    d = DIST[1]
    lv.append((d, f, s, t, o))  # noqa: E702
    f = FIELD[1]
    lv.append((d, f, s, t, o))  # noqa: E702
    t = T5
    lv.append((d, f, s, t, o))  # noqa: E702
    f = FIELD[2]
    lv.append((d, f, s, t, o))  # noqa: E702
    s = SCORE[3]
    lv.append((d, f, s, t, o))  # noqa: E702
    t = TIME[3]
    lv.append((d, f, s, t, o))  # noqa: E702
    return [[("togo", d), ("yl", f), ("sd", s), ("t", t), ("to", o)] for d, f, s, t, o in lv]


def _levels_kick():
    seq = [(SCORE[0], TIME[0]), (SCORE[0], TIME[1]), (SCORE[1], TIME[1]), (SCORE[2], TIME[1]), (SCORE[2], T5), (SCORE[2], TIME[3]), (SCORE[3], TIME[3])]  # fmt: skip
    return [[("sd", s), ("t", t), ("safety", SAFETY[0])] for s, t in seq]


def _levels_conv():
    seq = [(CONV_SCORE[0], CONV_TIME[0]), (CONV_SCORE[0], CONV_TIME[1]), (CONV_SCORE[1], CONV_TIME[1]), (CONV_SCORE[2], CONV_TIME[1])]  # fmt: skip
    return [[("sd", s), ("t", t)] for s, t in seq]


LEVELS = [_levels_early(), _levels_fourth(), _levels_kick(), _levels_conv()]


def _levels_late():
    """Round two, fix 1 (MEASURES2.md): the last 2:00 of the first half, the last 5:00 of the game."""
    dist = [bins([2, 6, 10, 99], 100), bins([6, 99], 100), ONE100]
    field = [
        bins([2, 10, 20, 35, 45, 60, 80, 90, 99], 100),
        bins([10, 35, 60, 99], 100),
        bins([35, 99], 100),
        ONE100,
    ]
    score = [
        sbins([-17, -9, -4, -3, -1, 0, 2, 3, 8, 16, 60]),
        sbins([-9, -4, -1, 0, 3, 8, 60]),
        sbins([-9, -1, 0, 8, 60]),
    ]
    secs = [
        bins([10, 20, 30, 45, 60, 90, 120, 180, 240, 300], 301),
        bins([30, 60, 120, 180, 300], 301),
        bins([30, 120, 300], 301),
    ]
    to = [np.arange(4), np.array([0, 1, 1, 1]), np.zeros(4, np.int64)]
    at = {"d": 0, "f": 0, "s": 0, "c": 0, "o": 0, "e": 0}
    steps = [
        {},
        {"d": 1},
        {"f": 1},
        {"o": 1, "e": 1},
        {"c": 1},
        {"s": 1},
        {"d": 2},
        {"e": 2},
        {"f": 2},
        {"s": 2},
        {"o": 2},
        {"c": 2},
        {"f": 3},
    ]
    out = []
    for step in steps:
        at |= step
        out.append([("togo", dist[at["d"]]), ("yl", field[at["f"]]), ("sd", score[at["s"]]), ("secs", secs[at["c"]]), ("oto", to[at["o"]]),
                    ("dto", to[at["e"]]), ("down", np.arange(5)), ("kneel", np.arange(2)), ("h2", np.arange(2))])  # fmt: skip
    return out


LATE = _levels_late()


def is_late(half: np.ndarray, clock: np.ndarray, h1_window: int = 120) -> np.ndarray:
    """The plays drawn by the exact clock: the end of the first half (`h1_window` seconds) and the
    last 5:00 of the second half and overtime."""
    return clock <= np.where(half == 1, h1_window, 300)


def late_feats(half, clock, down, togo, yl, sd, to_off, to_def) -> dict:
    down = np.clip(down, 0, 4)
    kneel = (sd > 0) & (half >= 2) & (clock <= 40 * (4 - down) - 40 * to_def)
    return {"togo": np.clip(togo, 0, 99), "yl": np.clip(yl, 0, 99), "sd": np.clip(sd, -60, 60) + 60, "secs": np.clip(clock, 0, 300),
            "oto": np.clip(to_off, 0, 3), "dto": np.clip(to_def, 0, 3), "down": down, "kneel": kneel.astype(np.int64),
            "h2": (half >= 2).astype(np.int64)}  # fmt: skip


def fine_time(half: np.ndarray, clock: np.ndarray) -> np.ndarray:
    first = np.select(
        [clock > 900, clock > 300, clock > 120, clock > 60, clock > 30], [0, 1, 2, 3, 4], 5
    )
    second = np.select([clock > 900, clock > 600, clock > 300, clock > 120, clock > 60, clock > 30], [6, 7, 8, 9, 10, 11], 12)  # fmt: skip
    return np.where(half == 1, first, second)


def to_code(t: np.ndarray, to_off: np.ndarray, to_def: np.ndarray) -> np.ndarray:
    late = ((t >= 2) & (t <= 5)) | (t >= 9)
    return np.where(late, (to_off > 0) * 2 + (to_def > 0), 3)


def _key(level, feats, rows=None):
    key = 0
    for name, table in level:
        v = feats[name] if rows is None else feats[name][rows]
        key = key * (int(table.max()) + 1) + table[v]
    return key


def _size(level) -> int:
    return int(np.prod([int(t.max()) + 1 for _, t in level]))


@dataclass
class Index:
    order: np.ndarray
    start: np.ndarray
    count: np.ndarray
    start_c: np.ndarray
    count_c: np.ndarray
    t_order: np.ndarray
    t_start: np.ndarray
    t_count: np.ndarray
    cw: np.ndarray  # running weight over `order`, starting at 0
    t_cw: np.ndarray


def _pick(cw: np.ndarray, start: np.ndarray, count: np.ndarray, u: np.ndarray) -> np.ndarray:
    """A position in start..start+count-1, in proportion to the weights."""
    lo, hi = cw[start], cw[start + count]
    return np.clip(
        np.searchsorted(cw, lo + u * (hi - lo), side="right") - 1, start, start + count - 1
    )


def _group(keys: np.ndarray, size: int):
    count = np.bincount(keys, minlength=size)
    return np.concatenate([[0], count.cumsum()[:-1]]), count


def uncut_dt(col: dict, season: int) -> np.ndarray:
    """A real play that ran into the two-minute warning was cut short by it, and `simulate` applies the
    warning itself. Give each such play the time of a random play of its kind from 3:00 to 5:00."""
    half, clock, kind, dt = col["half"], col["clock"], col["kind"], col["dt"].copy()
    cut = (half <= 2) & (clock > 120) & (clock - dt <= 120)
    donor = (half <= 2) & (clock > 180) & (clock <= 300) & (clock - dt > 120)
    rng = np.random.default_rng(season)
    for k in np.unique(kind[cut]):
        rows, pool = np.flatnonzero(cut & (kind == k)), dt[donor & (kind == k)]
        if pool.size:
            dt[rows] = rng.choice(pool, rows.size)
    return dt


class Pool:
    def __init__(
        self,
        records: pl.DataFrame,
        season: int,
        ep: np.ndarray,
        decay: float = 1.0,
        late: bool = False,
        deep: bool = False,
        h1_window: int = 120,
        src=None,
        late_src: bool = True,
    ):
        """`src`: for each record of the pool's seasons (in the order of `records`), the strength the
        play already carries in tilt units, from the offense's side; the tilt takes it out (I1136), in
        the late cells too unless `late_src` is off."""
        r = records.filter(pl.col("season").is_between(season - 6, season - 1))
        self.season = season
        self.col = {
            n: r[n].to_numpy().astype(np.int64)
            for n in ("kind", "half", "clock", "off", "down", "togo", "yl", "sd", "to_off", "to_def", "yards", "tov", "no_huddle",
                      "dt", "pts_off", "pts_def", "flip", "y1", "d1", "new", "used_off", "used_def", "touchback", "safety_kick", "ko_line", "season", "end")
        }  # fmt: skip
        col = self.col
        col["dt"] = uncut_dt(col, season)
        self.src = None if src is None else np.asarray(src, dtype=np.float64)
        assert self.src is None or self.src.size == col["kind"].size
        self.h1_window = h1_window
        self.late_src = late_src
        self.epa = (epa_home(r, ep) * (1 - 2 * col["off"])).astype(
            np.float64
        )  # from the offense's side
        t = fine_time(col["half"], col["clock"])
        self.feats = {
            "togo": np.clip(col["togo"], 0, 99), "yl": np.clip(col["yl"], 0, 99), "sd": np.clip(col["sd"], -60, 60) + 60,
            "t": t, "to": to_code(t, col["to_off"], col["to_def"]), "down": np.clip(col["down"], 0, 4), "safety": col["safety_kick"], "deep": (col["yl"] >= 95).astype(np.int64),
        }  # fmt: skip
        # I1131: inside the own 5 is a cell of its own, never widened away
        extra = [("deep", np.arange(2))] if deep else []
        self.levels = [
            [lv + extra for lv in LEVELS[0]],
            [lv + extra for lv in LEVELS[1]],
            LEVELS[2],
            LEVELS[3],
        ]
        late_levels = [lv + extra for lv in LATE]
        kind, down = col["kind"], col["down"]
        scrim = (kind <= 6) & (down >= 1)
        line = 30 if season < 2011 else 35
        kicks = (kind == KICKOFF) & (col["ko_line"] == line)
        if not kicks.any():  # 2011: no earlier season kicked off from the 35
            kicks = kind == KICKOFF
        fams = [scrim & (down <= 3), scrim & (down == 4), kicks, (kind == XP) | (kind == TWO)]
        weight = decay ** (season - 1 - col["season"]).astype(np.float64)

        def build(rows: np.ndarray, levels: list, feats: dict) -> list[Index]:
            out = []
            for level in levels:
                size = _size(level)
                keys = _key(level, feats, rows)
                srt = np.lexsort((kind[rows], keys))
                order = rows[srt]
                start, count = _group(keys, size)
                start_c, count_c = _group(keys * 10 + kind[rows], size * 10)
                tm = col["tov"][order] == 1
                t_start, t_count = _group(keys[srt][tm], size)
                cw = np.concatenate([[0.0], np.cumsum(weight[order])])
                t_cw = np.concatenate([[0.0], np.cumsum(weight[order[tm]])])
                out.append(
                    Index(
                        order, start, count, start_c, count_c, order[tm], t_start, t_count, cw, t_cw
                    )
                )
            return out

        self.index: list[list[Index]] = [
            build(np.flatnonzero(mask), self.levels[fam], self.feats)
            for fam, mask in enumerate(fams)
        ]
        self.late, self.late_levels = None, late_levels
        if late:
            deep_late = (col["yl"] >= 95).astype(np.int64)
            lf = late_feats(
                col["half"],
                col["clock"],
                col["down"],
                col["togo"],
                col["yl"],
                col["sd"],
                col["to_off"],
                col["to_def"],
            )
            lf["deep"] = deep_late
            self.late = build(
                np.flatnonzero(scrim & is_late(col["half"], col["clock"], h1_window)),
                late_levels,
                lf,
            )
        # the extra point, at the simulated season's distance
        window = col["season"]
        xp = kind == XP
        if season >= 2016:
            xp &= window >= 2015
        if season == 2015:  # no 33-yard extra points yet: field goals from the same spot
            fg = (kind == FG) & (col["yl"] >= 14) & (col["yl"] <= 16)
            self.p_xp = float((col["pts_off"][fg] == 3).mean())
        else:
            self.p_xp = float((col["pts_off"][xp] == 1).mean())
        self.touchback_yl = 80 if season <= 2015 else (75 if season <= 2023 else 70)
        self.ot_len = 900 if season <= 2016 else 600
        self.ot_any_score = season <= 2011  # sudden death: any score ends it


@dataclass
class Options:
    turnover_extra: float = (
        0.0  # planted: a drawn play swapped for a turnover at this x the cell's share
    )
    late_clock: float = 1.0  # planted: leading sides' clock use in the last ten minutes, times this
    min_n: int = MIN_N
    late_min: int = MIN_N  # plays needed in a late cell
    halftime: tuple[float, float] = (
        0.0,
        0.0,
    )  # tilt per point of first-half surprise: (off the leader, onto the other)


def draw(levels_spec: list, indexes: list[Index], pool: Pool, feats: dict, rng, t: np.ndarray, opts: Options,
         scrim: bool, min_n: int, take_out: bool = True):  # fmt: skip
    """A record for each state in `feats`, with the tilt `t` of the side snapping. -1 where even the last
    cell is empty (late cells only: the caller then draws as usual)."""
    n = t.size
    chosen = np.full(n, -1)
    keys = np.zeros(n, np.int64)
    for li, level in enumerate(levels_spec):
        open_ = np.flatnonzero(chosen < 0)
        if open_.size == 0:
            break
        k = _key(level, feats, open_)
        cnt = indexes[li].count[k]
        ok = (cnt >= min_n) | ((li == len(levels_spec) - 1) & (cnt > 0))
        chosen[open_[ok]] = li
        keys[open_[ok]] = k[ok]
    out = np.full(n, -1)
    for li, ix in enumerate(indexes):
        m = np.flatnonzero(chosen == li)
        if m.size == 0:
            continue
        k = keys[m]
        cnt = ix.count[k]
        rec = ix.order[_pick(ix.cw, ix.start[k], cnt, rng.random(m.size))]
        if scrim:
            tm = t[m]
            if pool.src is not None and take_out:
                tm = np.clip(tm - pool.src[rec], -1, 1)
            second = np.flatnonzero(rng.random(m.size) < np.abs(tm))
            if second.size:
                ck = k[second] * 10 + pool.col["kind"][rec[second]]
                alt = ix.order[
                    _pick(ix.cw, ix.start_c[ck], ix.count_c[ck], rng.random(second.size))
                ]
                a, b = pool.epa[alt], pool.epa[rec[second]]
                better = np.where(tm[second] > 0, a > b, a < b)
                rec[second[better]] = alt[better]
            if opts.turnover_extra:
                tc = ix.t_count[k]
                swap = np.flatnonzero(rng.random(m.size) < opts.turnover_extra * tc / cnt)
                if swap.size:
                    ks = k[swap]
                    rec[swap] = ix.t_order[
                        _pick(ix.t_cw, ix.t_start[ks], ix.t_count[ks], rng.random(swap.size))
                    ]
        out[m] = rec
    return out, chosen


LOG = ("sim", "half", "clock", "off", "down", "togo", "yl", "sd", "kind", "yards", "tov", "no_huddle", "dt",
       "pts_off", "pts_def", "flip", "new", "level")  # fmt: skip


def simulate(pool: Pool, tilt: np.ndarray, seed: int, day: np.ndarray | None = None, opts: Options | None = None,
             gap: np.ndarray | None = None, start: dict | None = None) -> pl.DataFrame:  # fmt: skip
    """Play games. `tilt` is the home side's tilt (the away side's is its negative), or (games, 2) with
    each side's own; `gap` (Elo, home) is needed only for `opts.halftime`. `day`
    (games, 2) is added to each side's own snaps. Side 0 is home. Returns the event table."""
    opts = opts or Options()
    rng = np.random.default_rng(seed)
    n = tilt.shape[0]
    day = np.zeros((n, 2)) if day is None else day
    sides = np.column_stack([tilt, -tilt]) if tilt.ndim == 1 else tilt
    side_t = np.clip(sides + day, -1, 1)
    half = np.ones(n, np.int64)
    clock = np.full(n, 1800)
    opening = (rng.random(n) < 0.5).astype(np.int64)
    off = opening.copy()
    down, togo, yl = np.zeros(n, np.int64), np.zeros(n, np.int64), np.full(n, 65)
    score = np.zeros((n, 2), np.int64)
    tos = np.full((n, 2), 3)
    phase = np.ones(n, np.int64)  # 0 scrimmage, 1 kickoff, 2 conversion
    safety = np.zeros(n, np.int64)
    had = np.zeros((n, 2), bool)
    done = np.zeros(n, bool)
    if start is not None:
        half[:] = start["half"]
        clock[:] = start["clock"]
        off[:] = start["off"]
        if start.get("opening") is not None:
            opening[:] = start["opening"]
        score[:] = start["score"]
        tos[:] = start["timeouts"]
        if start["down"]:
            phase[:] = 0
            down[:], togo[:], yl[:] = start["down"], start["togo"], start["yl"]
    logs = {k: [] for k in LOG}
    for _ in range(MAX_STEPS):
        live = np.flatnonzero(~done)
        if live.size == 0:
            break
        fam_all = np.where(
            phase[live] == 0, np.where(down[live] == 4, 1, 0), np.where(phase[live] == 1, 2, 3)
        )
        for fam in range(4):
            a = live[fam_all == fam]
            if a.size == 0:
                continue
            o = off[a]
            d = 1 - o
            sd = score[a, o] - score[a, d]
            h, cl = half[a].copy(), clock[a].copy()
            t = fine_time(h, cl)
            feats = {
                "togo": np.clip(togo[a], 0, 99), "yl": np.clip(yl[a], 0, 99), "sd": np.clip(sd, -60, 60) + 60, "t": t,
                "to": to_code(t, tos[a, o], tos[a, d]), "down": np.clip(down[a], 0, 4), "safety": safety[a], "deep": (yl[a] >= 95).astype(np.int64),
            }  # fmt: skip
            tt = side_t[a, o]
            rec, level = np.full(a.size, -1), np.full(a.size, -1)
            used_late = np.zeros(a.size, bool)
            if pool.late is not None and fam <= 1:
                m = np.flatnonzero(is_late(h, cl, pool.h1_window))
                if m.size:
                    lf = late_feats(
                        h[m],
                        cl[m],
                        down[a[m]],
                        togo[a[m]],
                        yl[a[m]],
                        sd[m],
                        tos[a[m], o[m]],
                        tos[a[m], d[m]],
                    )
                    lf["deep"] = (yl[a[m]] >= 95).astype(np.int64)
                    rec[m], lv = draw(
                        pool.late_levels,
                        pool.late,
                        pool,
                        lf,
                        rng,
                        tt[m],
                        opts,
                        True,
                        opts.late_min,
                        pool.late_src,
                    )
                    level[m] = 100 + lv
                    used_late[m] = rec[m] >= 0
            m = np.flatnonzero(rec < 0)
            if m.size:
                sub = {k: v[m] for k, v in feats.items()}
                rec[m], level[m] = draw(
                    pool.levels[fam],
                    pool.index[fam],
                    pool,
                    sub,
                    rng,
                    tt[m],
                    opts,
                    fam <= 1,
                    opts.min_n,
                )
            R = {k: v[rec] for k, v in pool.col.items()}
            kind = R["kind"]
            pre_down, pre_togo, pre_yl = down[a].copy(), togo[a].copy(), yl[a].copy()
            po, pd = R["pts_off"].copy(), R["pts_def"].copy()
            flip = np.zeros(a.size, bool)
            new = np.zeros(a.size, bool)
            yards = np.zeros(a.size, np.int64)
            new_off, new_yl, new_down, new_togo = (
                o.copy(),
                pre_yl.copy(),
                pre_down.copy(),
                pre_togo.copy(),
            )
            new_phase = np.zeros(a.size, np.int64)
            new_safety = np.zeros(a.size, np.int64)
            if fam == 3:
                isxp = kind == XP
                po = np.where(isxp, (rng.random(a.size) < pool.p_xp).astype(np.int64), po)
                pd = np.where(isxp, 0, pd)
                new_phase[:] = 1
                new_off = d.copy()
            else:
                score_play = (po == 6) | (pd == 6) | (po == 3) | (pd == 2)
                if fam == 2:
                    rf = R["flip"] == 1
                    ny = np.where((R["touchback"] == 1) & ~rf, pool.touchback_yl, R["y1"])
                    new_off = np.where(rf, d, o)
                    flip = rf & ~score_play
                    new_yl = np.clip(ny, 1, 99)
                    new_down[:] = 1
                    new_togo = np.minimum(10, new_yl)
                    new = ~score_play
                else:
                    y0, y1 = R["yl"], R["y1"]
                    rflip = R["flip"] == 1
                    kick_like = (kind == PUNT) | (kind == FG)
                    change = rflip & ((R["tov"] == 1) | kick_like)
                    yards = np.where(
                        (kind == RUN) | (kind == PASS), np.minimum(R["yards"], pre_yl), 0
                    )
                    # possession changes hands: the net advance of the real play, from the simulated spot
                    net = y0 - (100 - y1)
                    cy = np.clip(100 - (pre_yl - net), 1, 99)
                    cy = np.where((kind == PUNT) & (R["touchback"] == 1), 80, cy)
                    # otherwise: the play's own gain (a failed fourth down counts as a gain here)
                    gain = np.where(rflip, y0 - (100 - y1), y0 - y1)
                    red = (pre_yl <= 20) & (y0 <= 20) & (gain > 0)
                    gain = np.where(red, (gain * pre_yl) // np.maximum(y0, 1), gain)
                    gain = np.minimum(gain, pre_yl - 1)
                    ky = np.clip(pre_yl - gain, 1, 99)
                    real_new = (R["new"] == 1) & ~rflip
                    auto = real_new & ((y0 - y1) < R["togo"])
                    first = auto | (gain >= pre_togo)
                    step = np.where(
                        real_new | rflip,
                        (kind != PEN).astype(np.int64),
                        np.clip(R["d1"] - R["down"], 0, 1),
                    )
                    kd = np.where(first, 1, pre_down + step)
                    kt = np.where(
                        first, np.minimum(10, ky), np.clip(np.minimum(pre_togo - gain, ky), 1, 99)
                    )
                    downs = ~change & (kd > 4)
                    flip = (change | downs) & ~score_play
                    new_off = np.where(change | downs, d, o)
                    new_yl = np.where(change, cy, np.where(downs, 100 - ky, ky))
                    new_down = np.where(change | downs, 1, kd)
                    new_togo = np.where(change | downs, np.minimum(10, new_yl), kt)
                    new = first & ~change & ~downs & ~score_play
                # scores
                td_off, td_def, fg, saf = po == 6, pd == 6, po == 3, pd == 2
                new_phase = np.where(td_off | td_def, 2, np.where(fg | saf, 1, 0))
                new_off = np.where(
                    td_off, o, np.where(td_def, d, np.where(fg, d, np.where(saf, d, new_off)))
                )
                new_safety = saf.astype(np.int64)
            # points
            score[a, o] += po
            score[a, d] += pd
            # clock and timeouts
            used = R["dt"].copy()
            if opts.late_clock != 1.0 and fam <= 1:
                lead = (sd > 0) & (h == 2) & (cl <= 600)
                used = np.where(lead, np.rint(used * opts.late_clock).astype(np.int64), used)
            after = cl - used
            warn = (h <= 2) & (cl > 120) & (after < 120)
            after = np.where(warn, np.minimum(120, np.maximum(cl - 6, after)), after)
            # a late play that ended its half ends this one too
            after = np.where(used_late & (R["end"] == 1) & (h <= 2), 0, np.maximum(after, 0))
            clock[a] = after
            tos[a, o] = np.maximum(tos[a, o] - R["used_off"], 0)
            tos[a, d] = np.maximum(tos[a, d] - R["used_def"], 0)
            for name, val in (("sim", a), ("half", h), ("clock", cl), ("off", o), ("down", pre_down), ("togo", pre_togo), ("yl", pre_yl),
                              ("sd", sd), ("kind", kind), ("yards", yards), ("tov", R["tov"]), ("no_huddle", R["no_huddle"]), ("dt", cl - after),
                              ("pts_off", po), ("pts_def", pd), ("flip", flip), ("new", new), ("level", level)):  # fmt: skip
                logs[name].append(np.asarray(val).astype(np.int32 if name == "sim" else np.int16))
            off[a], yl[a], down[a], togo[a] = new_off, new_yl, new_down, new_togo
            phase[a], safety[a] = new_phase, new_safety
            # overtime's ending rules
            ot = h == 3
            if ot.any():
                if fam <= 1:
                    had[a[ot], o[ot]] = True
                lead_now = score[a, o] != score[a, d]
                if pool.ot_any_score:
                    over = ot & ((po > 0) | (pd > 0))
                else:
                    over = ot & (
                        ((po == 6) | (pd == 6) | (pd == 2))
                        | ((po == 3) & had[a, d] & lead_now)
                        | (flip & lead_now)
                    )
                done[a[over]] = True
        # half ends
        live = np.flatnonzero(~done)
        e = live[(clock[live] <= 0) & (phase[live] != 2)]
        if e.size:
            h = half[e]
            tied = score[e, 0] == score[e, 1]
            done[e[(h == 3) | ((h == 2) & ~tied)]] = True
            g = e[(h == 1) | ((h == 2) & tied)]
            if g.size:
                second = half[g] == 1
                half[g] += 1
                clock[g] = np.where(second, 1800, pool.ot_len)
                tos[g] = np.where(second, 3, 2)[:, None]
                off[g] = np.where(
                    second, 1 - opening[g], (rng.random(g.size) < 0.5).astype(np.int64)
                )
                phase[g], safety[g], down[g], togo[g], yl[g] = 1, 0, 0, 0, 65
                if any(opts.halftime):
                    j = g[half[g] == 2]
                    a1 = score[j, 0] - score[j, 1] - 0.5 * gap[j]
                    lead = np.where(a1 > 0, 0, 1)
                    side_t[j, lead] = np.clip(
                        side_t[j, lead] - opts.halftime[0] * np.abs(a1), -1, 1
                    )
                    side_t[j, 1 - lead] = np.clip(
                        side_t[j, 1 - lead] + opts.halftime[1] * np.abs(a1), -1, 1
                    )
    assert done.all(), f"{(~done).sum()} games never ended"
    ev = pl.DataFrame({k: np.concatenate(v) for k, v in logs.items()})
    return ev.sort("sim", maintain_order=True)
