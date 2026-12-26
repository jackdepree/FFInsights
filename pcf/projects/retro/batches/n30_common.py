# ruff: noqa: E501
"""N30: shared loads (N30_METHOD.md, "Shared"). Every read is filtered to 2016-2024 at the read.

Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR set.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

from pcf.config import get_config  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
FIRST, LAST = 2016, 2024
SEED = 20261224
MOVE = {"OAK": "LV", "SD": "LAC", "STL": "LA", "WSH": "WAS", "LAR": "LA"}
BROAD = {"C": "OL", "G": "OL", "T": "OL", "CB": "DB", "FS": "DB", "SS": "DB", "S": "DB", "DE": "DL", "DT": "DL", "NT": "DL", "ILB": "LB", "MLB": "LB", "OLB": "LB", "FB": "RB"}
DEF = ("DL", "LB", "DB")
NOT_INJURY = ("Illness", "Not injury related")


def zone(name: str) -> Path:
    return get_config().zone(name)


def part(table: str, name: str, cols: list[str] | None = None, first: int = FIRST) -> pl.DataFrame:
    root = zone("tables") / table / name
    frames = [pl.read_parquet(f, columns=cols) for s in range(first, LAST + 1) for f in sorted((root / f"season={s}").glob("*.parquet"))]
    return pl.concat(frames, how="diagonal_relaxed")


def team(e: pl.Expr) -> pl.Expr:
    return e.replace(MOVE)


def schedule() -> pl.DataFrame:
    """One row per team and game (all game types), with k = order in the team's season."""
    s = part("team_game", "schedule")
    p = part("team_game", "pregame", ["game_id", "team", "qb_id", "coach"])
    g = s.join(p, on=["game_id", "team"], how="left")
    g = g.with_columns(team=team(c("team")), opponent=team(c("opponent"))).sort("team", "season", "kickoff", "game_id")
    g = g.with_columns(k=pl.int_range(pl.len()).over("team", "season"))
    return g.select("game_id", "season", "week", "game_type", "team", "opponent", "k", "qb_id", "coach")


class World:
    """Player-games and who was out for health or suspension."""

    def __init__(self):
        self.sched = schedule()
        self.games: dict[tuple[str, int], list[dict]] = defaultdict(list)
        for r in self.sched.iter_rows(named=True):
            self.games[(r["team"], r["season"])].append(r)

        ro = part("player_game", "roster", ["gsis_id", "game_id", "team", "position", "depth_chart_position", "full_name", "birth_date"])
        ro = ro.drop_nulls("gsis_id").with_columns(team=team(c("team")), position=c("position").replace(BROAD)).sort("game_id", "gsis_id", "team")
        ro = ro.unique(["gsis_id", "game_id"], keep="first", maintain_order=True)
        sn = part("player_game", "snaps", ["gsis_id", "game_id", "offense_snaps", "offense_pct", "defense_snaps", "defense_pct"])
        sn = sn.drop_nulls("gsis_id").unique(["gsis_id", "game_id"], keep="first", maintain_order=True)
        st = part("player_game", "stats", ["gsis_id", "game_id", "carries", "targets"]).unique(["gsis_id", "game_id"], keep="first", maintain_order=True)
        self.roster = ro
        rows = sn.join(ro, on=["gsis_id", "game_id"], how="inner").join(st, on=["gsis_id", "game_id"], how="left").sort("game_id", "gsis_id")
        self.box: dict[tuple[str, str], dict[str, dict]] = defaultdict(dict)  # (game, team) -> gsis -> row
        self.name, self.birth = {}, {}
        for r in rows.iter_rows(named=True):
            self.box[(r["game_id"], r["team"])][r["gsis_id"]] = r
        for r in ro.iter_rows(named=True):
            self.name[r["gsis_id"]] = r["full_name"]
            if r["birth_date"] is not None:
                self.birth[r["gsis_id"]] = r["birth_date"]
        # position per player-season (most common)
        p = ro.with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32)).drop_nulls("position").group_by("gsis_id", "season", "position", "depth_chart_position").len()
        p = p.sort(["gsis_id", "season", "len", "position", "depth_chart_position"], descending=[False, False, True, False, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
        self.pos = {(r["gsis_id"], r["season"]): (r["position"], r["depth_chart_position"]) for r in p.iter_rows(named=True)}
        self._health()

    def _health(self):
        inj = part("player_game", "injury", ["gsis_id", "game_id", "report_status", "report_primary_injury", "practice_primary_injury"])
        real = lambda col: c(col).is_not_null() & ~c(col).str.starts_with(NOT_INJURY[0]) & ~c(col).str.starts_with(NOT_INJURY[1])  # noqa: E731
        named = (real("report_primary_injury") | real("practice_primary_injury")).fill_null(False)
        inj = inj.with_columns(named=named, status=c("report_status"))
        # a status with an illness-only reason is not an injury listing
        ill = (c("report_primary_injury").is_not_null() | c("practice_primary_injury").is_not_null()).fill_null(False) & ~c("named")
        inj = inj.with_columns(listed=(c("named") | (c("status").is_not_null() & ~ill)).fill_null(False), out=(c("status").is_in(["Out", "Doubtful"])).fill_null(False), illness=ill)
        keys = lambda f: set(f.select("gsis_id", "game_id").iter_rows())  # noqa: E731
        self.listed = keys(inj.filter(c("listed")))
        self.report_out = keys(inj.filter(c("out")))
        self.report_out_injury = keys(inj.filter(c("out") & ~c("illness")))
        st = part("roster_week", "status", ["gsis_id", "game_id", "status"])
        self.reserve = keys(st.filter(c("status").is_in(["RES", "PUP", "RSN"])))
        self.inactive = keys(st.filter(c("status") == "INA"))
        gs = part("player_game", "game_status", ["gsis_id", "game_id", "status"])
        self.inactive |= keys(gs.filter(c("status") == "INA"))
        self.hurt = keys(part("player_game", "injured", ["gsis_id", "game_id"]))
        root = zone("raw") / "nflverse" / "weekly_rosters"
        sus = pl.concat([pl.read_parquet(f, columns=["season", "week", "team", "gsis_id", "status"]) for s in range(FIRST, LAST + 1) for f in sorted((root / f"season={s}").glob("*.parquet"))])
        sus = sus.filter((c("status") == "SUS") & c("gsis_id").is_not_null()).with_columns(team=team(c("team")))
        self.sus = set(sus.select("gsis_id", "team", "season", "week").iter_rows())

    def played(self, t: str, gm: dict, g: str, side: str) -> bool:
        r = self.box[(gm["game_id"], t)].get(g)
        return r is not None and (r[f"{side}_snaps"] or 0) > 0

    def out_why(self, g: str, t: str, season: int, i: int) -> bool:
        """Would a missed game i be for health or suspension? (METHOD, Shared.)"""
        gs = self.games[(t, season)]
        gm = gs[i]
        key = (g, gm["game_id"])
        if (g, t, season, gm["week"]) in self.sus:
            return True
        if key in self.report_out or key in self.reserve or (key in self.inactive and key in self.listed):
            return True
        return i > 0 and (g, gs[i - 1]["game_id"]) in self.hurt

    def usual(self, t: str, season: int, i: int, side: str) -> dict[str, tuple[float, int]]:
        """gsis -> (mean snap share, carries) over the team's previous 4 games this season (2+ played)."""
        acc: dict[str, list] = defaultdict(lambda: [0.0, 0, 0])
        for gm in self.games[(t, season)][max(0, i - 4) : i]:
            for g, r in self.box[(gm["game_id"], t)].items():
                if (r[f"{side}_snaps"] or 0) > 0:
                    a = acc[g]
                    a[0] += r[f"{side}_pct"] or 0.0
                    a[1] += 1
                    a[2] += r["carries"] or 0
        return {g: (a[0] / a[1], a[2]) for g, a in sorted(acc.items()) if a[1] >= 2}


def saved_values() -> dict[tuple[str, int], tuple[str, float]]:
    """(gsis, season) -> (source, value): WAR forward_points, else VOE job values (walk-forward saved)."""
    war = pl.scan_parquet(zone("outputs") / "war" / "a8774897749247efa568f2b4e8a69108" / "history.parquet").select("gsis_id", "season", "group", "plays", "forward_points").filter(c("season") < LAST).collect()
    war = war.sort(["gsis_id", "season", "plays", "group"], descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
    voe = pl.scan_parquet(zone("outputs") / "voe" / "1ac8bb36ae324e7fb24a2ab84b54a9e6" / "history.parquet").select("gsis_id", "season", "job", "chances", "points").filter(c("season").is_between(FIRST, LAST - 1)).collect()
    voe = voe.sort("gsis_id", "season", "job").group_by("gsis_id", "season", maintain_order=True).agg(v=(c("points") * c("chances")).sum())
    out = {(g, s): ("voe", v) for g, s, v in voe.iter_rows() if v is not None}
    for r in war.filter(c("season") >= FIRST).iter_rows(named=True):
        if r["forward_points"] is not None:
            out[(r["gsis_id"], r["season"])] = ("war", r["forward_points"])
    return out


def pct_rank(values: dict) -> dict:
    """key -> share of the population at or below (ties averaged)."""
    s = np.sort(np.array(list(values.values()), dtype=float))
    return {k: float((np.searchsorted(s, v, "left") + np.searchsorted(s, v, "right") + 1) / 2 / len(s)) for k, v in values.items()}
