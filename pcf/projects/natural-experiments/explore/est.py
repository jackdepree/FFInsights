# ruff: noqa: E501
"""The one estimator (METHOD.md §1) and its grade (§5). Every row order and seed is fixed."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
import polars as pl

from common import HERE, SEED, c, outcomes, team_games

BOOT, DRAWS, NEAR = 2000, 500, 5


@dataclass(frozen=True)
class Shape:
    """Window rules: per game (the default) or per season (F)."""

    pre: int = 4
    min_pre: int = 3
    last: int = 2  # direction: mean of the last `last` pre games less the earlier ones
    form: int = 16
    min_form: int = 8


GAMES, SEASONS = Shape(), Shape(pre=2, min_pre=2, last=1, form=1, min_form=1)


class Panel:
    """Per team: every game in order, with its season (`group`), week and outcome values."""

    def __init__(self, df: pl.DataFrame, outs: list[str], shape: Shape):
        self.shape = shape
        self.group, self.week, self.v, self.at = {}, {}, defaultdict(dict), {}
        df = df.sort("team", "season", "week")
        for (t,), d in df.partition_by("team", as_dict=True, maintain_order=True).items():
            self.group[t] = d["group"].to_list()
            self.week[t] = d["week"].to_list()
            for o in outs:
                self.v[o][t] = d[o].cast(pl.Float64).fill_nan(None).to_numpy().copy()
            for i, (s, k) in enumerate(zip(d["season"].to_list(), d["k"].to_list())):
                self.at[(t, s, k)] = i
        self.teams = sorted(self.group)
        self.by_week = defaultdict(dict)  # group -> team -> {week: gi}
        for t in self.teams:
            for i, (g, w) in enumerate(zip(self.group[t], self.week[t])):
                self.by_week[g].setdefault(t, {})[w] = i

    def mean(self, o: str, t: str, ix: list[int]) -> float:
        x = self.v[o][t][ix]
        x = x[~np.isnan(x)]
        return float(x.mean()) if x.size else np.nan

    def form(self, o: str, t: str, first: int) -> float:
        x = self.v[o][t][max(0, first - self.shape.form) : first]
        x = x[~np.isnan(x)]
        return float(x.mean()) if x.size >= self.shape.min_form else np.nan

    def direction(self, o: str, t: str, pre: list[int]) -> float:
        h = self.shape.last
        return self.mean(o, t, pre[-h:]) - self.mean(o, t, pre[:-h])


def estimate(p: Panel, o: str, t: str, pre: list[int], post: list[int], eligible, want_post: bool = True):
    """(level gap, direction gap, difference-in-differences) for one change, or None.

    `eligible(team, pre_ix, post_ix)` says whether a team can be a comparison. With want_post=False
    the outcomes after the change are never read (the alike check on real changes)."""
    s = p.shape
    if len(pre) < s.min_pre or not post:
        return None
    form = p.form(o, t, pre[0])
    level, direc = p.mean(o, t, pre), p.direction(o, t, pre)
    if np.isnan(form) or np.isnan(level) or np.isnan(direc):
        return None
    group = p.group[t][post[0]]
    pre_w, post_w = [p.week[t][i] for i in pre], [p.week[t][i] for i in post]
    cands = []
    for u, weeks in p.by_week[group].items():
        if u == t:
            continue
        a = [weeks[w] for w in pre_w if w in weeks]
        b = [weeks[w] for w in post_w if w in weeks]
        if len(a) < s.min_pre or not b or not eligible(u, a, b):
            continue
        f = p.form(o, u, a[0])
        lv, dr = p.mean(o, u, a), p.direction(o, u, a)
        if np.isnan(f) or np.isnan(lv) or np.isnan(dr):
            continue
        after = p.mean(o, u, b) if want_post else 0.0
        if np.isnan(after):
            continue
        cands.append((abs(f - form), u, lv, dr, after - lv if want_post else 0.0))
    if not cands:
        return None
    cands.sort(key=lambda x: (x[0], x[1]))
    near = cands[:NEAR]
    lv = level - float(np.mean([x[2] for x in near]))
    dr = direc - float(np.mean([x[3] for x in near]))
    if not want_post:
        return lv, dr, np.nan
    after = p.mean(o, t, post)
    if np.isnan(after):
        return None
    return lv, dr, (after - level) - float(np.mean([x[4] for x in near]))


_W: dict[int, np.ndarray] = {}


def interval(x: np.ndarray, clusters: list) -> tuple[float, float, float]:
    """Mean with a 90% interval from resampled clusters (team-seasons)."""
    if len(x) == 0:
        return (np.nan, np.nan, np.nan)
    u = {k: i for i, k in enumerate(sorted(set(clusters)))}
    inv = np.array([u[k] for k in clusters])
    a, b = np.bincount(inv, x), np.bincount(inv).astype(float)
    n = len(u)
    if n < 2:
        return (float(x.mean()), np.nan, np.nan)
    if n not in _W:
        _W[n] = np.random.default_rng([SEED, n]).multinomial(n, np.full(n, 1 / n), size=BOOT).astype(float)
    d = (_W[n] @ a) / (_W[n] @ b)
    return (float(x.mean()), float(np.quantile(d, 0.05)), float(np.quantile(d, 0.95)))


# ---------------------------------------------------------------- the changes, as estimator inputs
@dataclass
class Change:
    team: str
    season: int
    k: int  # onset (season index for F)
    pre: list[int]  # panel indexes
    post: list[int]
    outcome: str
    sign: float  # +1: higher is better for the team


class World:
    """The panel of games plus what counts as a change, for choosing comparison teams."""

    def __init__(self, churn: bool = True):
        self.churn = churn  # False = version 2: starter churn is not a major change
        tg = outcomes(team_games(2006))
        tg = tg.with_columns(group=c("season"))
        self.panel = Panel(tg, ["off_epa", "def_epa", "pass_oe", "ttt"], GAMES)
        self.rows = pl.read_csv(HERE / "changes.csv", infer_schema_length=None)
        maj = pl.read_csv(HERE / "major.csv", infer_schema_length=None)
        self.hard = defaultdict(set)  # (team, season, side) -> game numbers with a hard major change
        self.starters = defaultdict(list)  # (team, season, side) -> (k, who)
        for t, s, k, typ, side, who in maj.select("team", "season", "k", "type", "side", "who_id").iter_rows():
            sides = ("offense", "defense") if typ in ("qb", "hc") else (side,)
            for sd in sides:
                if typ == "starter":
                    self.starters[(t, s, sd)].append((k, who))
                else:
                    self.hard[(t, s, sd)].add(k)
        self.same = defaultdict(set)  # (kind, role, team, season, side) -> onsets
        for r in self.rows.filter(c("k").is_not_null()).iter_rows(named=True):
            self.same[(r["kind"], r["role"], r["team"], r["season"], r["side"])].add(r["k"])
        self.season_of = {}
        for (t, s, k), i in self.panel.at.items():
            self.season_of[(t, i)] = (s, k)

    def major(self, t: str, s: int, k: int, side: str) -> bool:
        if any(k - 2 <= j <= k + 2 for j in self.hard.get((t, s, side), ())):
            return True
        return self.churn and len({w for j, w in self.starters.get((t, s, side), []) if k - 2 <= j <= k + 2}) >= 2

    def eligible(self, keys: list[tuple], side: str):
        """A team-window with no major change and no change of these kinds in it."""

        def ok(u: str, a: list[int], b: list[int]) -> bool:
            s, k = self.season_of[(u, b[0])]
            lo, hi = self.season_of[(u, a[0])][1], self.season_of[(u, b[-1])][1]
            if self.major(u, s, k, side):
                return False
            return not any(lo <= j <= hi for kind, role in keys for j in self.same.get((kind, role, u, s, side), ()))

        return ok

    def change(self, r: dict, outcome: str, sign: float) -> Change | None:
        t, s, k = r["team"], r["season"], r["k"]
        pre = [self.panel.at[(t, s, int(j))] for j in str(r["pre_k"] or "").split() if (t, s, int(j)) in self.panel.at]
        post = [self.panel.at[(t, s, j)] for j in range(k, k + int(r["post_len"])) if (t, s, j) in self.panel.at]
        return Change(t, s, k, pre, post, outcome, sign) if (t, s, k) in self.panel.at else None

    def pseudo(self, t: str, s: int, k: int, length: int, like: Change) -> Change | None:
        pre = [self.panel.at[(t, s, j)] for j in range(max(0, k - self.panel.shape.pre), k) if (t, s, j) in self.panel.at]
        post = [self.panel.at[(t, s, j)] for j in range(k, k + length) if (t, s, j) in self.panel.at]
        if len(pre) < self.panel.shape.min_pre or not post:
            return None
        return Change(t, s, k, pre, post, like.outcome, like.sign)


class Row:
    """One graded row: its changes (with their outcome and side) and comparison rule."""

    def __init__(self, world, changes: list[Change], sides: list[str], keys: list[tuple], worth: float):
        self.w, self.changes, self.sides, self.keys, self.worth = world, changes, sides, keys, worth
        self.cache: dict = {}

    def est(self, ch: Change, side: str, want_post: bool = True):
        key = (ch.team, ch.season, ch.k, tuple(ch.pre), tuple(ch.post), ch.outcome, side, want_post)
        if key not in self.cache:
            e = estimate(self.w.panel, ch.outcome, ch.team, ch.pre, ch.post, self.w.eligible(self.keys, side), want_post)
            self.cache[key] = None if e is None else tuple(ch.sign * v for v in e)
        return self.cache[key]

    def _summary(self, got: list[tuple]) -> dict:
        cl = [f"{t}_{s}" for t, s, _ in got]
        return interval(np.array([v for _, _, v in got]), cl)

    def alike(self) -> dict:
        """Level and direction before the change, changed less comparison teams. No outcome after it."""
        got = [(ch, e) for ch, sd in zip(self.changes, self.sides) if (e := self.est(ch, sd, False)) is not None]
        cl = [f"{ch.team}_{ch.season}" for ch, _ in got]
        out = {"n": len(got), "clusters": len(set(cl))}
        for i, name in enumerate(("level", "direction")):
            m, lo, hi = interval(np.array([e[i] for _, e in got]), cl)
            bad = (lo > 0 or hi < 0) and abs(m) >= 0.25 * self.worth
            out |= {name: m, f"{name}_lo": lo, f"{name}_hi": hi, f"{name}_fails": bool(bad)}
        out["alike"] = None if out["clusters"] < 2 else not (out["level_fails"] or out["direction_fails"])
        return out

    def effect(self) -> dict:
        """The real difference-in-differences. Only known.py calls this."""
        got = [(ch.team, ch.season, e[2]) for ch, sd in zip(self.changes, self.sides) if (e := self.est(ch, sd)) is not None]
        m, lo, hi = self._summary(got)
        return {"n": len(got), "clusters": len({(t, s) for t, s, _ in got}), "effect": m, "lo": lo, "hi": hi}

    # ------------------------------------------------ fake dates
    def pools(self) -> list[list[Change]]:
        """For each real change, every team-game of its season and week that could stand in for it."""
        w, p, cache, out = self.w, self.w.panel, {}, []
        real = [(ch, sd) for ch, sd in zip(self.changes, self.sides) if self.est(ch, sd, False) is not None]
        for ch, sd in real:
            at = p.at[(ch.team, ch.season, ch.k)]
            group, week = p.group[ch.team][at], p.week[ch.team][at]
            key = (group, week, len(ch.post), ch.outcome, ch.sign, sd)
            if key not in cache:
                pool = []
                for t in p.teams:
                    i = p.by_week[group].get(t, {}).get(week)
                    if i is None:
                        continue
                    s, k = w.season_of[(t, i)]
                    ps = w.pseudo(t, s, k, len(ch.post), ch)
                    if ps and w.eligible(self.keys, sd)(t, ps.pre, ps.post) and self.est(ps, sd) is not None:
                        pool.append(ps)
                cache[key] = pool
            out.append((cache[key], sd))
        return [(pool, sd) for pool, sd in out if pool]

    def fake(self) -> dict:
        pools = self.pools()
        if not pools:
            return {"fake_n": 0}
        rng = np.random.default_rng(SEED)
        res, first, sds = [], None, []
        for d in range(DRAWS):
            picks = [(pool[rng.integers(len(pool))], sd) for pool, sd in pools]
            first = first or picks
            got = [(ps.team, ps.season, self.est(ps, sd)[2]) for ps, sd in picks]
            sds.append(np.std([v for _, _, v in got]))
            res.append(self._summary(got))
        m, lo, hi = np.array(res).T
        ok = np.isfinite(lo)
        if not ok.any():
            return {"fake_n": len(pools)}
        excl = float(np.mean((lo[ok] > 0) | (hi[ok] < 0)))
        mde = float(max(np.quantile(hi[ok], 0.8), np.quantile(-lo[ok], 0.8)))
        power = float(min(np.mean(hi[ok] - self.worth < 0), np.mean(lo[ok] + self.worth > 0)))
        out = {"fake_n": len(pools), "fake_mean": float(m.mean()), "fake_sd": float(np.mean(sds)), "fake_excl": excl, "fake_ok": bool(excl <= 0.15 and abs(m.mean()) < 0.25 * self.worth),
               "mde": mde, "power": power, "seen": bool(mde <= self.worth), "pool": float(np.mean([len(p) for p, _ in pools]))}
        out["plant_shift"] = self.plant(first)
        return out

    def plant(self, picks: list) -> float:
        """Plant -worth into the game table at one fake change's post games, rerun the whole estimator,
        put the table back; the mean shift over the changes (METHOD.md, changes 2)."""
        p, shifts = self.w.panel, []
        for ps, sd in picks:
            table = p.v[ps.outcome][ps.team]
            saved = table.copy()
            before = self.est(ps, sd)
            table[ps.post] -= ps.sign * self.worth
            kept, self.cache = self.cache, {}
            after = self.est(ps, sd)
            self.cache = kept
            p.v[ps.outcome][ps.team] = saved
            if before is not None and after is not None:
                shifts.append(after[2] - before[2])
        return float(np.mean(shifts))

    def earlier(self, shift: int = 4) -> dict:
        """Same team, `shift` games earlier, the whole fake post window before the real change."""
        got = []
        for ch, sd in zip(self.changes, self.sides):
            k = ch.k - shift
            if self.est(ch, sd, False) is None or k < 0:
                continue
            ps = self.w.pseudo(ch.team, ch.season, k, min(len(ch.post), ch.k - k), ch)
            if ps is None:
                continue
            s_keys = self.w.eligible(self.keys, sd)
            if not s_keys(ps.team, ps.pre, ps.post):
                continue
            e = self.est(ps, sd)
            if e is not None:
                got.append((ps.team, ps.season, e[2]))
        if len(got) < 20:
            return {"earlier_n": len(got), "earlier_ok": None}
        m, lo, hi = self._summary(got)
        return {"earlier_n": len(got), "earlier": m, "earlier_lo": lo, "earlier_hi": hi, "earlier_ok": bool(lo <= 0 <= hi)}
