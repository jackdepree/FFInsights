"""The charted columns scorekeeper reads (brief, "The columns in play"), each as a rate on the plays
it applies to. `side` is the team whose scheme the column describes; `role` is what the brief
does with it: `strong` (cleaned), `weak` (cleaned only if that beats raw) or `other` (reported)."""

from __future__ import annotations

from dataclasses import dataclass

import polars as pl

c = pl.col


@dataclass(frozen=True)
class Column:
    name: str
    value: pl.Expr
    mask: pl.Expr
    first: int  # first season the column is filled
    recorder: str
    side: str = "posteam"
    role: str = "other"


_ATT = (c("pass_attempt") == 1) & (c("sack").fill_null(0) == 0)
_INC = _ATT & (c("complete_pass") == 0)
_COMP = c("complete_pass") == 1
_DB = c("qb_dropback") == 1
_RUN = (c("play_type") == "run") & (c("qb_scramble").fill_null(0) == 0)
_TACKLED = (c("solo_tackle") == 1) | (c("assist_tackle") == 1)
_F = pl.Float64
_PRESS = c("was_pressure").cast(pl.Utf8).str.to_lowercase()
_MZ = c("defense_man_zone_type").cast(pl.Utf8).fill_null("")


def _col(name, value, mask, first=2006, recorder="crew", side="posteam", role="other") -> Column:
    return Column(name, value.cast(_F), mask.fill_null(False), first, recorder, side, role)


COLUMNS: dict[str, Column] = {
    x.name: x
    for x in [
        _col("run_middle", c("run_location") == "middle",
             _RUN & c("run_location").is_not_null(), role="strong"),
        _col("run_end", c("run_gap") == "end",
             _RUN & c("run_location").is_in(["left", "right"]) & c("run_gap").is_not_null(),
             role="strong"),
        _col("assisted", c("assist_tackle") == 1, _TACKLED, side="defteam", role="strong"),
        _col("pass_middle", c("pass_location") == "middle",
             _ATT & c("pass_location").is_not_null(), role="strong"),
        _col("qb_hit", c("qb_hit").fill_null(0), _DB, side="defteam", role="weak"),
        _col("pd_inc", c("pass_defense_1_player_id").is_not_null(), _INC,
             side="defteam", role="weak"),
        _col("rec_named_inc", c("receiver_player_id").is_not_null(), _INC, first=2009,
             role="weak"),
        _col("air_yards", c("air_yards"), _ATT & c("air_yards").is_not_null()),
        _col("pass_deep", c("pass_length") == "deep", _ATT & c("pass_length").is_not_null()),
        _col("yac", c("yards_after_catch"), _COMP & c("yards_after_catch").is_not_null()),
        _col("tfl_run", c("tackled_for_loss").fill_null(0), _RUN, side="defteam"),
        _col("ttt", c("time_to_throw"), _DB & c("time_to_throw").is_not_null(), 2016, "tracking"),
        _col("pressure", _PRESS.is_in(["true", "1"]), _DB & c("was_pressure").is_not_null(), 2016,
             "tracking", "defteam"),
        _col("man", _MZ == "MAN_COVERAGE",
             _DB & _MZ.is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]), 2018, "charting", "defteam"),
        _col("box", c("defenders_in_box"), c("defenders_in_box").is_not_null(), 2016,
             "charting", "defteam"),
        # second readers for the break table: outcomes and FTN's film charting
        _col("o_success", c("epa") > 0, _DB & c("epa").is_not_null(), recorder="outcome"),
        _col("o_ypc", c("yards_gained"), _RUN, recorder="outcome"),
        _col("o_neg_run", c("yards_gained") < 0, _RUN, recorder="outcome"),
        _col("o_sack", c("sack").fill_null(0), _DB, recorder="outcome"),
        _col("o_incomplete", c("incomplete_pass").fill_null(0), _ATT, recorder="outcome"),
        _col("ngs_air_yards", c("ngs_air_yards"),
             _ATT & c("ngs_air_yards").is_not_null(), 2016, "NGS"),
        _col("ftn_drop", c("is_drop"), _ATT & c("is_drop").is_not_null(), 2022, "FTN"),
    ]
}  # fmt: skip

STRONG = [n for n, x in COLUMNS.items() if x.role == "strong"]
WEAK = [n for n, x in COLUMNS.items() if x.role == "weak"]
LINKED = STRONG + WEAK
