"""The measuring code against numbers already logged in CONSISTENCY.md, train and tune stats
only. Writes checks.csv."""
from __future__ import annotations

from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
MODERN = "2016-2024"

# stat, position, question, logged value, where it was logged
LOGGED = [
    ("targets per route", "WR", "within", 0.70, "stabilization `tprr`"),
    ("targets per route", "WR", "next", 0.62, "stabilization `tprr`"),
    ("depth of target", "WR", "within", 0.69, "stabilization `adot`"),
    ("depth of target", "WR", "next", 0.62, "stabilization `adot`"),
    ("deep-target rate", "WR", "within", 0.42, "opportunity-quality deep-target share"),
    ("deep-target rate", "WR", "next", 0.45, "opportunity-quality deep-target share"),
    ("catch rate", "WR", "within", 0.34, "skill-over-expected build"),
    ("catch rate", "WR", "next", 0.35, "skill-over-expected build"),
    ("sack rate (QB)", "QB", "within", 0.50, "stabilization `sack`"),
    ("sack rate (QB)", "QB", "next", 0.42, "stabilization `sack`"),
    ("completion over expected", "QB", "within", 0.50, "stabilization `cpoe`"),
    ("completion over expected", "QB", "next", 0.46, "stabilization `cpoe`"),
    ("scramble rate", "QB", "within", 0.79, "stabilization `scramble`"),
    ("scramble rate", "QB", "next", 0.78, "stabilization `scramble`"),
    ("QB depth of throw", "QB", "within", 0.54, "stabilization `qb_adot`"),
    ("QB depth of throw", "QB", "next", 0.38, "stabilization `qb_adot`"),
    ("yards after contact per carry", "RB", "within", 0.33, "stabilization `yaco`"),
    ("yards after contact per carry", "RB", "next", 0.27, "stabilization `yaco`"),
    ("YAC over expected per catch", "WR", "within", 0.25, "stabilization `yac_oe`"),
    ("YAC over expected per catch", "WR", "next", 0.24, "stabilization `yac_oe`"),
    ("no-huddle rate", "TEAM_O", "within", 0.89, "pace, every snap"),
    ("no-huddle rate", "TEAM_O", "next", 0.56, "pace, every snap"),
    ("pass rate over expected", "TEAM_O", "within", 0.77, "pace, PROE every play"),
    ("pass rate over expected", "TEAM_O", "next", 0.46, "pace, PROE every play"),
    ("plays per game", "TEAM_O", "within", 0.35, "pace"),
    ("plays per game", "TEAM_O", "next", 0.38, "pace"),
]


def main() -> None:
    o = pl.read_csv(HERE / "cells_open.csv")
    rows = []
    for stat, pos, q, logged, where in LOGGED:
        f = o.filter((pl.col("stat") == stat) & (pl.col("position") == pos)
                     & (pl.col("question") == q) & (pl.col("era") == MODERN))
        ours = f["r"][0] if f.height else None
        rows.append({"stat": stat, "position": pos, "question": q, "logged": logged,
                     "ours": None if ours is None else round(ours, 2),
                     "gap": None if ours is None else round(ours - logged, 2),
                     "part": f["part"][0] if f.height else None, "logged_in": where})
    out = pl.DataFrame(rows)
    out.write_csv(HERE / "checks.csv")
    pl.Config.set_tbl_rows(40)
    pl.Config.set_fmt_str_lengths(40)
    print(out)
    print("compared", out["gap"].drop_nulls().len(), "within 0.10:",
          int((out["gap"].abs() <= 0.10).sum()),
          "median |gap|", out["gap"].abs().median())


if __name__ == "__main__":
    main()
