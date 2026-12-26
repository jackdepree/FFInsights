# ruff: noqa: E501
"""The graded rows of METHOD.md §4: which changes, which outcome, which comparison rule."""

from __future__ import annotations

import polars as pl

from common import HERE, c, outcomes, team_games
from est import SEASONS, Change, Panel, Row, World

QB_KEYS = [("A", "QB"), ("H", "QB benched"), ("other", "QB change, reason unknown or traded")]
COACH = ["head coach", "offensive coordinator", "defensive coordinator"]
D_ROLES = ["giving team", "receiving team"]

# name, kind, roles, worth, outcome ("epa" = the side's), comparison keys, counts for a pass
SPEC = [
    ("A starting QB", "A", ["QB"], 0.04, "off_epa", QB_KEYS, True),
    ("A lead back", "A", ["lead back"], 0.02, "off_epa", [("A", "lead back")], True),
    ("A top receiver", "A", ["top receiver"], 0.02, "off_epa", [("A", "top receiver")], True),
    ("A tight end", "A", ["tight end"], 0.02, "off_epa", [("A", "tight end")], True),
    ("A lineman", "A", ["lineman"], 0.02, "off_epa", [("A", "lineman")], True),
    ("A hurt in game", "A", ["hurt in game"], 0.02, "epa", [("A", "hurt in game")], True),
    ("A key defender", "A", ["key defender"], 0.02, "def_epa", [("A", "key defender")], True),
    ("B suspension", "B", ["starter"], 0.03, "epa", [("B", "starter")], True),
    ("C head coach", "C", ["head coach"], 0.03, "epa", [("C", r) for r in COACH], True),
    ("C offensive coordinator", "C", ["offensive coordinator"], 0.03, "epa", [("C", r) for r in COACH], True),
    ("C defensive coordinator", "C", ["defensive coordinator"], 0.03, "def_epa", [("C", r) for r in COACH], True),
    ("C pooled", "C", COACH, 0.03, "epa", [("C", r) for r in COACH], True),
    ("D giving team", "D", ["giving team"], 0.02, "epa", [("D", r) for r in D_ROLES], True),
    ("D receiving team", "D", ["receiving team"], 0.02, "epa", [("D", r) for r in D_ROLES], True),
    ("H QB benched", "H", ["QB benched"], 0.04, "off_epa", QB_KEYS, False),
    ("I starter back", "I", ["starter back"], 0.02, "epa", [("I", "starter back")], False),
    # second outcomes: reported, not counted
    ("A lineman (ttt)", "A2", ["lineman"], 0.02, "ttt", [("A", "lineman")], False),
    ("A starting QB (pass_oe)", "A2", ["QB"], 1.5, "pass_oe", QB_KEYS, False),
]
F_SPEC = [("F same back, new line", "same back, new line", 0.02), ("F same line, new back", "same line, new back", 0.02)]


def no_hard() -> pl.Expr:
    """Version 2's clean flag: nothing major beside starter churn."""
    others = c("others").fill_null("")
    return (others == "") | others.str.starts_with("starters:")


def build(world: World, roles: list[str], outcome: str, keys: list[tuple], worth: float, clean: bool) -> Row:
    """Graded changes of these roles; pooled rows mix offense and defense in "better for the team" points."""
    rows = world.rows.filter(c("graded") & c("role").is_in(roles) & c("k").is_not_null())
    if clean:
        rows = rows.filter(c("clean") if world.churn else no_hard())
    changes, sides, seen = [], [], set()
    for r in rows.iter_rows(named=True):
        side, out, sign = r["side"], outcome, 1.0
        if outcome == "epa":
            out, sign = ("off_epa", 1.0) if side == "offense" else ("def_epa", -1.0)
        key = (r["team"], r["season"], r["k"], side)
        if key in seen and len(roles) > 1:
            continue
        seen.add(key)
        ch = world.change(r, out, sign)
        if ch:
            changes.append(ch)
            sides.append(side)
    return Row(world, changes, sides, keys, worth)


class SeasonWorld:
    """F: a "game" is a team-season."""

    def __init__(self):
        tg = outcomes(team_games(2006))
        off = tg.group_by("team", "season").agg(run_epa=c("run_epa").mean()).sort("team", "season")
        off = off.with_columns(week=c("season"), k=c("season"), group=pl.lit(0))
        self.panel = Panel(off, ["run_epa"], SEASONS)
        f = pl.read_csv(HERE / "seasons_changes.csv")
        self.table = f
        self.role = {(r["team"], r["season"]): r for r in f.iter_rows(named=True)}
        self.season_of = {(t, i): (s, k) for (t, s, k), i in self.panel.at.items()}

    def eligible(self, keys, side):
        """Comparison teams have neither change that season."""

        def ok(u: str, a: list[int], b: list[int]) -> bool:
            r = self.role.get((u, self.season_of[(u, b[0])][0]))
            return r is not None and r["role"] == "neither"

        return ok

    def pseudo(self, t: str, s: int, k: int, length: int, like: Change) -> Change | None:
        pre = [self.panel.at[(t, j, j)] for j in range(k - 2, k) if (t, j, j) in self.panel.at]
        post = [self.panel.at[(t, k, k)]] if (t, k, k) in self.panel.at else []
        if len(pre) < 2 or not post:
            return None
        return Change(t, k, k, pre, post, like.outcome, like.sign)

    def row(self, role: str, worth: float, clean: bool) -> Row:
        rows = self.table.filter(c("role") == role)
        if clean:
            rows = rows.filter(c("clean"))
        like = Change("", 0, 0, [], [], "run_epa", 1.0)
        changes = [ch for r in rows.sort("team", "season").iter_rows(named=True) if (ch := self.pseudo(r["team"], r["season"], r["season"], 1, like))]
        return SeasonRow(self, changes, ["offense"] * len(changes), [], worth)


class SeasonRow(Row):
    """Comparison teams have neither change; fake picks must also keep their coach and QB (clean)."""

    def pools(self):
        p, out = self.w.panel, []
        for ch, sd in zip(self.changes, self.sides):
            if self.est(ch, sd, False) is None:
                continue
            pool = []
            for t in p.teams:
                r = self.w.role.get((t, ch.season))
                if r is None or r["role"] != "neither" or not r["clean"]:
                    continue
                ps = self.w.pseudo(t, ch.season, ch.season, 1, ch)
                if ps and self.est(ps, sd) is not None:
                    pool.append(ps)
            if pool:
                out.append((pool, sd))
        return out
