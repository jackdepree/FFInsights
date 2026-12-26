# ruff: noqa: E501
"""The team's part beside each WAR value: a label, never an adjustment.

How much of what separates players on one stat is shared by their team, by position, as measured
in the findings named on each row. None of these was measured on WAR itself: a share names its
stat, and no WAR value is multiplied by it. A share below 0 means teammates at the position trade
credit off; above 1 is the estimate running past all of it.

Board version 2 is the version 1 board with the headline row of its position beside each player.
The headline is the stat closest to what WAR rates for that position: touches for QB, RB, WR and TE,
lineup value (plus-minus) for the line and the defense."""

from __future__ import annotations

from pathlib import Path

import polars as pl

NOT_MEASURED = "not measured"
# grp, stat, share, lo, hi (90%), finding, years, headline, note
_ROWS = [
    ("QB", "points added a play (dropbacks and runs)", 0.39, 0.21, 0.60, "F1142", "2009-2024", True, "0.41 (0.17 to 0.67) on 1999-2008"),
    ("QB", "lineup value, one season", -0.39, -0.74, -0.10, "F753", "2016-2024", False, "below 0: teammates at the position trade credit off"),
    ("RB", "points a carry", 0.43, 0.18, 0.72, "F1143", "2009-2024", True, ""),
    ("RB", "points a target", 0.92, 0.34, 3.09, "F1143", "2009-2024", False, "too wide to read"),
    ("RB", "lineup value, one season", -0.21, -0.36, -0.04, "F753", "2016-2024", False, "below 0: teammates at the position trade credit off"),
    ("WR", "points a target (quarterback included)", 0.91, 0.71, 1.22, "F1143", "2009-2024", True, ""),
    ("WR", "lineup value, one season", 0.42, 0.35, 0.48, "F753", "2016-2024", False, ""),
    ("TE", "points a target (quarterback included)", 0.55, 0.25, 0.99, "F1143", "2009-2024", True, ""),
    ("TE", "lineup value, one season", 0.05, -0.07, 0.16, "F753", "2016-2024", False, ""),
    ("OL", "lineup value, one season", 0.60, 0.56, 0.64, "F753", "2016-2024", True, ""),
    ("OL", "spread of one-season plus-minus lying between teams", 0.73, None, None, "F745", "2016-2024", False, "no range; teams shuffled reach 0.20"),
    ("DL", "lineup value, one season", 0.15, 0.11, 0.20, "F753", "2016-2024", True, ""),
    ("DL", "spread of one-season plus-minus lying between teams", 0.14, None, None, "F745", "2016-2024", False, "no range"),
    ("DL", "hits and sacks a pass snap", -0.01, -0.06, 0.03, "F1144", "2016-2024", False, ""),
    ("DL", "stops a run snap", 0.14, 0.08, 0.20, "F1144", "2016-2024", False, ""),
    ("LB", "lineup value, one season", 0.23, 0.17, 0.28, "F753", "2016-2024", True, "WAR pools seasons for linebackers; the share is one season's"),
    ("LB", "hits and sacks a pass snap", 0.03, -0.01, 0.07, "F1144", "2016-2024", False, ""),
    ("LB", "stops a run snap", -0.12, -0.18, -0.06, "F1144", "2016-2024", False, ""),
    ("DB", "lineup value, one season", 0.38, 0.34, 0.43, "F753", "2016-2024", True, "WAR pools seasons for defensive backs; the share is one season's"),
    ("DB", "passes broken up a pass snap", -0.10, -0.15, -0.06, "F1144", "2016-2024", False, ""),
]  # fmt: skip
GROUPS = ("QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB")


def table() -> pl.DataFrame:
    """The companion table: every measured share by position and stat, and a "not measured" row
    for WAR's own value at each position."""
    cols = ["grp", "stat", "share", "lo", "hi", "finding", "years", "headline", "note"]
    rows = [dict(zip(cols, r, strict=True)) for r in _ROWS]
    rows += [
        dict(zip(cols, (g, "WAR itself", None, None, None, "", "", False, NOT_MEASURED), strict=True))
        for g in GROUPS
    ]
    schema = {k: pl.Float64 if k in ("share", "lo", "hi") else pl.String for k in cols}
    schema["headline"] = pl.Boolean
    out = pl.DataFrame(rows, schema=schema)
    order = pl.col("grp").replace_strict(dict(zip(GROUPS, range(8), strict=True)), return_dtype=pl.Int32)
    return out.sort(order, maintain_order=True)


def label(board: pl.DataFrame) -> pl.DataFrame:
    """`board` (a `grp` column) with its position's headline share beside each row. Rows and
    existing columns are unchanged."""
    head = table().filter("headline").select(
        "grp",
        team_part_stat="stat",
        team_part_share="share",
        team_part_lo="lo",
        team_part_hi="hi",
        team_part_finding="finding",
    )
    out = board.join(head, on="grp", how="left", maintain_order="left")
    return out.with_columns(pl.col("team_part_stat").fill_null(NOT_MEASURED))


def write(board_csv: Path, folder: Path, name: str = "board_2024_v2.csv") -> tuple[Path, Path]:
    """`board_csv` with the labels, written as `name`, and the companion table."""
    board = pl.read_csv(board_csv, infer_schema_length=None)
    board = label(board.drop([k for k in board.columns if k.startswith("team_part_")]))
    out, companion = folder / name, folder / "team_part_2024.csv"
    board.write_csv(out, float_precision=3)
    table().write_csv(companion, float_precision=2)
    return out, companion


if __name__ == "__main__":
    from pcf.experts.war.run import BOARD

    build = Path(__file__).resolve().parents[4] / "projects" / "war" / "build"
    print(*write(build / BOARD, build, BOARD))
