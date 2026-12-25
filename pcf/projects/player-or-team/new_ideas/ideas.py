# ruff: noqa: E501
"""The fifteen ideas (NEW_IDEAS.md): ingredient, job, positions, direction and Claude's odds."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Idea:
    id: str
    name: str
    jobs: tuple[str, ...]
    positions: tuple[str, ...]
    ingredient: str  # key in INGREDIENTS, or "rush_value" (the published pass-rush value)
    sign: int  # +1 more is better
    odds: float
    overlap: bool = False  # made partly from the same plays as the job value


# num, den, ingredient floor, first season (columns of the player-week table)
INGREDIENTS = {
    "pressures": ("pfr_dpress", "def_db", 150, 2018),
    "missed": ("pfr_mtkl", "pfr_tkl_att", 30, 2018),
    "run_stops": ("run_stop", "run_snap", 150, 2016),
    "st_share": ("st_snap", "tm_st_snap", 100, 2016),
    "targets": ("tgt_rt", "routes", 100, 2016),
    "first_downs": ("rec_fd", "tgt", 30, 2016),
    "separation": ("ngs_sep", "tgt_ngs", 30, 2016),
    "drops": ("pfr_drop", "tgt", 30, 2018),
    "broken": ("pfr_brk", "car_pfr", 40, 2018),
    "stuffed": ("car_stuff", "car", 30, 2016),
    "qb_drops": ("pfr_qbdrop", "att", 100, 2018),
    "success": ("db_suc", "db", 100, 2016),
    "sack_rate": ("sk", "db", 100, 2016),
    "penalties": ("pen", "any_snap", 200, 2016),
}

IDEAS = (
    Idea("I1222", "Pressures in the pass-rush value", ("rush",), ("DL", "LB"), "pressures", 1, 0.80, True),
    Idea("I1223", "Missed tackles and run defense", ("run_d",), ("DL", "LB", "DB"), "missed", -1, 0.25),
    Idea("I1224", "Run stops steady the run value", ("run_d",), ("DL", "LB", "DB"), "run_stops", 1, 0.45, True),
    Idea("I1225", "Pass rush speaks for run defense", ("run_d",), ("DL", "LB"), "rush_value", 1, 0.40),
    Idea("I1226", "Special-teams share marks the lesser", ("rush", "run_d"), ("LB", "DB"), "st_share", -1, 0.35),
    Idea("I1227", "Earning throws", ("receiver",), ("WR", "TE"), "targets", 1, 0.40),
    Idea("I1228", "First downs a target", ("receiver",), ("WR", "TE", "RB"), "first_downs", 1, 0.30, True),
    Idea("I1229", "Separation", ("receiver",), ("WR", "TE"), "separation", 1, 0.25),
    Idea("I1230", "Drops", ("receiver",), ("WR", "TE", "RB"), "drops", -1, 0.20),
    Idea("I1231", "Broken tackles in the back's value", ("back",), ("RB",), "broken", 1, 0.35),
    Idea("I1232", "Getting stuffed", ("back",), ("RB",), "stuffed", -1, 0.25, True),
    Idea("I1233", "Receivers' drops help the QB", ("qb",), ("QB",), "qb_drops", 1, 0.20),
    Idea("I1234", "Success a dropback", ("qb",), ("QB",), "success", 1, 0.40, True),
    Idea("I1235", "Sacks taken", ("qb",), ("QB",), "sack_rate", -1, 0.35, True),
    Idea("I1236", "Lineman flags", ("line",), ("OL",), "penalties", -1, 0.20),
)
BY_ID = {i.id: i for i in IDEAS}
