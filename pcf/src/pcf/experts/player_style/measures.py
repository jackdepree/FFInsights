"""The candidate measures, their position groups and floors (brief: "The measures"; decision 0093).

A **cell** is one measure in one position group. Each measure is a rate: a numerator column over a
denominator column of the player-season sums (`data.season_sums`), kept when its floor column
reaches its floor. Tackle-based measures are read on road games only (the `rd_` columns), so the
home scorer drops out (H194, P35). The RB personnel cells stay out until a finer role table exists
(brief, "Already tried").
"""

from __future__ import annotations

GROUP = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE",
         "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL", "OL": "OL",
         "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL",
         "LB": "LB", "ILB": "LB", "OLB": "LB", "MLB": "LB",
         "CB": "DB", "S": "DB", "FS": "DB", "SS": "DB", "DB": "DB", "SAF": "DB"}  # fmt: skip
OFF, DEF = ["QB", "RB", "WR", "TE", "OL"], ["DL", "LB", "DB"]
DEEP = ["GO", "POST", "CORNER", "WHEEL"]
ONF = OFF + DEF
PASSCATCH = ["WR", "TE", "RB"]
FIRST_PBP, FIRST_PART, LAST = 2009, 2016, 2024  # play-by-play measures from 2009; participation's from 2016

# name -> (numerator, denominator, groups, floor column, floor, needs participation)
MEASURES: dict[str, tuple[str, str, list[str], str, float, bool]] = {
    "air_target": ("r_air", "r_air_n", PASSCATCH, "targets", 30, False),
    "yac_catch": ("r_yac", "r_yac_n", PASSCATCH, "targets", 30, False),
    "yacoe_catch": ("r_yacoe", "r_yacoe_n", PASSCATCH, "targets", 30, False),
    "catch_oe": ("r_coe", "r_coe_n", PASSCATCH, "targets", 30, False),
    "screen_share": ("r_screen", "r_rt_n", PASSCATCH, "targets", 30, True),
    "deep_share": ("r_deep", "r_rt_n", PASSCATCH, "targets", 30, True),
    "qb_air": ("q_air", "q_air_n", ["QB"], "dropbacks", 150, False),
    "qb_yac": ("q_yac", "q_yac_n", ["QB"], "dropbacks", 150, False),
    "qb_yacoe": ("q_yacoe", "q_yacoe_n", ["QB"], "dropbacks", 150, False),
    "qb_cpoe": ("q_coe", "q_coe_n", ["QB"], "dropbacks", 150, False),
    "qb_scramble": ("scrambles", "dropbacks", ["QB"], "dropbacks", 150, False),
    "qb_ttt": ("q_ttt", "q_ttt_n", ["QB"], "dropbacks", 150, True),
    "qb_pressure": ("q_press", "q_press_n", ["QB"], "dropbacks", 150, True),
    "qb_screen": ("q_screen", "q_rt_n", ["QB"], "dropbacks", 150, True),
    "qb_deep": ("q_deep", "q_rt_n", ["QB"], "dropbacks", 150, True),
    "run_outside": ("u_out", "u_gap_n", ["RB", "QB"], "carries", 50, False),
    "run_middle": ("u_mid", "u_gap_n", ["RB", "QB"], "carries", 50, False),
    "assisted_road": ("rd_assisted", "rd_tackles", DEF, "rd_tackles", 12, False),
    "tackle_out_road": ("rd_t_out", "rd_t_gap_n", DEF, "rd_t_gap_n", 12, False),
    "tackle_mid_road": ("rd_t_mid", "rd_t_gap_n", DEF, "rd_t_gap_n", 12, False),
    "shotgun": ("gun", "form_n", OFF, "snaps", 200, True),
    "pers_11": ("p11", "pers_n", OFF, "snaps", 200, True),
    "pers_heavy": ("heavy", "pers_n", OFF, "snaps", 200, True),
    "nickel_share": ("nickel", "dpers_n", DEF, "snaps", 200, True),
    "dime_share": ("dime", "dpers_n", DEF, "snaps", 200, True),
    "field_ttt": ("ttt", "ttt_n", ONF, "db", 100, True),
    "field_pressure": ("press", "press_n", ONF, "db", 100, True),
    "field_man": ("man_db", "mz_db", ONF, "mz_db", 100, True),
}  # fmt: skip
RB_OUT = {"shotgun", "pers_11", "pers_heavy"}  # the brief: RB personnel cells stay out
CELLS = [(m, g) for m, v in MEASURES.items() for g in v[2] if not (g == "RB" and m in RB_OUT)]
START = {  # the brief's starting table
    ("air_target", "WR"), ("screen_share", "WR"), ("deep_share", "WR"), ("yac_catch", "WR"),
    ("yacoe_catch", "WR"), ("yac_catch", "TE"), ("air_target", "RB"), ("qb_scramble", "QB"),
    ("qb_air", "QB"), ("assisted_road", "DB"), ("assisted_road", "DL"),
}  # fmt: skip

# the target (crude yardstick units): numerator, denominator, base volume column, floor
TARGET = {"WR": ("rec_yds", "db", "targets", 30), "TE": ("rec_yds", "db", "targets", 30),
          "RB": ("scrim", "snaps", "touch", 50), "QB": ("q_epa", "dropbacks", "dropbacks", 150)}  # fmt: skip
