# ruff: noqa: E501
"""qb-talent's exploration data (2026-11-27): one row per dropback, then QB games and QB seasons.

The calls are in EXPLORATION.md ("The window and the data"). Discovery only, 2016-2024; the 2025
vault is never read. Cached under data/interim/qb_talent/ (gitignored).

    python projects/qb-talent/explore/data.py      # builds the cache
"""

from __future__ import annotations

import polars as pl

from pcf.config import get_config
from pcf.data.tables.store import read_part

c = pl.col
FIRST, LAST = 2016, 2024
SEASONS = list(range(FIRST, LAST + 1))
CACHE = get_config().data_dir / "interim" / "qb_talent"

# name: (group, numerator column, denominator column, first season)
STATS: dict[str, tuple[str, str, str, int]] = {
    # choices
    "sack": ("choice", "sack", "db", 2016),
    "scramble": ("choice", "qb_scramble", "db", 2016),
    "time_to_throw": ("choice", "ttt", "has_ttt", 2016),
    "depth": ("choice", "air", "att_air", 2016),
    "past_sticks": ("choice", "past_sticks", "att_air", 2016),
    "deep": ("choice", "deep", "att_air", 2016),
    "ngs_aggressive": ("choice", "ngs_aggr_n", "ngs_att", 2016),
    "ngs_to_sticks": ("choice", "ngs_sticks_n", "ngs_att", 2016),
    "throwaway": ("choice", "f_throwaway", "f_db", 2022),
    "out_of_pocket": ("choice", "f_oop", "f_db", 2022),
    "first_read": ("choice", "f_read1", "f_read", 2022),
    "checkdown": ("choice", "f_chk", "f_read", 2022),
    "qb_fault_sack": ("choice", "f_fault", "f_db", 2022),
    # the throw
    "cpoe": ("throw", "cpoe_n", "has_cpoe", 2016),
    "ngs_cpoe": ("throw", "ngs_cpoe_n", "ngs_att", 2016),
    "completion": ("throw", "complete_pass", "att", 2016),
    "interception": ("throw", "interception", "att", 2016),
    "bad_throw": ("throw", "pfr_bad", "att", 2018),
    "catchable": ("throw", "f_catchable", "f_att", 2022),
    "int_worthy": ("throw", "f_intw", "f_att", 2022),
    # teammates
    "yac_over_exp": ("teammates", "yacoe_n", "has_xyac", 2016),
    "drop_pfr": ("teammates", "pfr_drops", "att", 2018),
    "drop_ftn": ("teammates", "f_drop", "f_att", 2022),
    "separation": ("teammates", "sep_n", "sep_d", 2016),
    "contested": ("teammates", "f_contested", "f_att", 2022),
    "created": ("teammates", "f_created", "f_att", 2022),
    "pressure": ("teammates", "pressure", "has_pressure", 2016),
    "pressure_pfr": ("teammates", "pfr_pressured", "db", 2018),
    # defense and scheme
    "man_coverage": ("defense", "man", "has_cov", 2018),
    "blitz": ("defense", "f_blitz", "f_db", 2022),
    "box": ("defense", "box", "has_box", 2016),
    "play_action": ("defense", "f_pa", "f_db", 2022),
    "shotgun": ("defense", "shotgun", "db", 2016),
    # results and luck
    "epa": ("results", "epa_x", "db", 2016),
    "success": ("results", "success", "db", 2016),
    "first_down": ("results", "first_down", "db", 2016),
    "td_rate": ("results", "pass_touchdown", "att", 2016),
    "fumble_lost": ("results", "fumble_lost", "db", 2016),
    "int_not_worthy": ("results", "f_int_lucky", "f_att", 2022),
}


def _cells(d: pl.DataFrame) -> pl.DataFrame:
    """The situation's cell (call 3) and the dropback's EPA over its season-cell mean."""
    d = d.with_columns(
        cell=pl.concat_str(
            c("down").cast(pl.Int8).cast(pl.Utf8),
            pl.when(c("ydstogo") <= 2).then(pl.lit("a")).when(c("ydstogo") <= 6).then(pl.lit("b"))
            .when(c("ydstogo") <= 10).then(pl.lit("c")).otherwise(pl.lit("d")),
            pl.when(c("yardline_100") >= 81).then(pl.lit("o")).when(c("yardline_100") >= 51).then(pl.lit("m"))
            .when(c("yardline_100") >= 21).then(pl.lit("p")).otherwise(pl.lit("r")),
            pl.when(c("score_differential") <= -9).then(pl.lit("t")).when(c("score_differential") >= 9)
            .then(pl.lit("l")).otherwise(pl.lit("e")),
        )
    )  # fmt: skip
    return d.with_columns(epa_x=c("epa") - c("epa").mean().over("season", "cell"))


def dropbacks() -> pl.DataFrame:
    cols = ["season", "week", "game_id", "play_id", "season_type", "posteam", "defteam", "id",
            "qb_dropback", "qb_kneel", "qb_spike", "down", "ydstogo", "yardline_100",
            "score_differential", "epa", "cpoe", "cp", "complete_pass", "pass_attempt", "sack",
            "qb_scramble", "interception", "air_yards", "yards_after_catch", "xyac_mean_yardage",
            "receiver_player_id", "success", "first_down", "fumble_lost", "pass_touchdown",
            "shotgun", "yac_epa", "xyac_epa"]  # fmt: skip
    p = (
        read_part("play", "pbp", SEASONS, None)
        .filter(c("season_type") == "REG", c("qb_dropback") == 1, c("qb_spike") != 1,
                c("qb_kneel") != 1, c("id").is_not_null(), c("down").is_not_null(), c("epa").is_not_null())  # fmt: skip
        .select(cols)
        .collect()
    )
    part = (
        read_part("play", "participation", SEASONS, None)
        .select("game_id", "play_id", "was_pressure", "time_to_throw", "defense_man_zone_type", "defenders_in_box")
        .collect()
    )  # fmt: skip
    ftn = (
        read_part("play", "ftn", SEASONS, None)
        .select("game_id", "play_id", "is_interception_worthy", "is_throw_away", "read_thrown",
                "is_catchable_ball", "is_contested_ball", "is_created_reception", "is_drop",
                "is_qb_out_of_pocket", "is_qb_fault_sack", "n_blitzers", "is_play_action")  # fmt: skip
        .unique(["game_id", "play_id"])
        .collect()
    )
    d = p.join(part.unique(["game_id", "play_id"]), on=["game_id", "play_id"], how="left").join(
        ftn, on=["game_id", "play_id"], how="left"
    )
    d = _cells(d)
    att = (c("pass_attempt") == 1) & (c("sack") == 0) & (c("qb_scramble") == 0)
    has_f = c("is_drop").is_not_null()
    mz = c("defense_man_zone_type")
    d = d.with_columns(
        db=pl.lit(1.0),
        att=att.cast(pl.Float64),
        att_air=(att & c("air_yards").is_not_null()).cast(pl.Float64),
        air=pl.when(att).then(c("air_yards")).otherwise(0.0).fill_null(0.0),
        past_sticks=(att & (c("air_yards") >= c("ydstogo"))).cast(pl.Float64).fill_null(0.0),
        deep=(att & (c("air_yards") >= 20)).cast(pl.Float64).fill_null(0.0),
        has_cpoe=c("cpoe").is_not_null().cast(pl.Float64),
        cpoe_n=c("cpoe").fill_null(0.0),
        has_xyac=(att & (c("complete_pass") == 1) & c("xyac_mean_yardage").is_not_null() & c("yards_after_catch").is_not_null()).cast(pl.Float64),
        has_ttt=(c("time_to_throw").is_not_null() & (c("time_to_throw") > 0)).cast(pl.Float64),
        ttt=pl.when(c("time_to_throw") > 0).then(c("time_to_throw")).otherwise(0.0).fill_null(0.0),
        has_pressure=c("was_pressure").is_not_null().cast(pl.Float64),
        pressure=c("was_pressure").cast(pl.Float64).fill_null(0.0),
        has_cov=mz.is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]).fill_null(False).cast(pl.Float64),
        man=(mz == "MAN_COVERAGE").fill_null(False).cast(pl.Float64),
        has_box=c("defenders_in_box").is_not_null().cast(pl.Float64),
        box=c("defenders_in_box").cast(pl.Float64).fill_null(0.0),
        shotgun=c("shotgun").cast(pl.Float64),
        f_db=has_f.cast(pl.Float64),
        f_att=(has_f & att).cast(pl.Float64),
        f_read=(has_f & att & c("read_thrown").is_in(["1", "2", "CHK"])).cast(pl.Float64),
        f_read1=(has_f & att & (c("read_thrown") == "1")).cast(pl.Float64),
        f_chk=(has_f & att & (c("read_thrown") == "CHK")).cast(pl.Float64),
        f_throwaway=(has_f & (c("is_throw_away") == 1)).cast(pl.Float64),
        f_oop=(has_f & (c("is_qb_out_of_pocket") == 1)).cast(pl.Float64),
        f_fault=(has_f & (c("is_qb_fault_sack") == 1)).cast(pl.Float64),
        f_catchable=(has_f & att & (c("is_catchable_ball") == 1)).cast(pl.Float64),
        f_intw=(has_f & att & (c("is_interception_worthy") == 1)).cast(pl.Float64),
        f_drop=(has_f & att & (c("is_drop") == 1)).cast(pl.Float64),
        f_contested=(has_f & att & (c("is_contested_ball") == 1)).cast(pl.Float64),
        f_created=(has_f & att & (c("is_created_reception") == 1)).cast(pl.Float64),
        f_blitz=(has_f & (c("n_blitzers") > 0)).cast(pl.Float64),
        f_pa=(has_f & (c("is_play_action") == 1)).cast(pl.Float64),
        f_int_lucky=(has_f & att & (c("interception") == 1) & (c("is_interception_worthy") == 0)).cast(pl.Float64),
    ).with_columns(
        yacoe_n=pl.when(c("has_xyac") == 1).then(c("yards_after_catch") - c("xyac_mean_yardage")).otherwise(0.0),
        cp_resid=pl.when(att & c("cp").is_not_null()).then(c("complete_pass") - c("cp")),
        # the YAC cleaning (method 1): nflverse's expected YAC EPA in place of the real one
        epa_noyac_x=pl.when((c("complete_pass") == 1) & c("yac_epa").is_not_null() & c("xyac_epa").is_not_null())
        .then(c("epa_x") - c("yac_epa") + c("xyac_epa")).otherwise(c("epa_x")),
    )  # fmt: skip
    for k in ("complete_pass", "interception", "pass_touchdown", "success", "first_down", "fumble_lost", "sack", "qb_scramble"):  # fmt: skip
        d = d.with_columns(c(k).cast(pl.Float64).fill_null(0.0))
    return d


def qb_games(d: pl.DataFrame) -> pl.DataFrame:
    """One row per QB game: every stat's numerator and denominator, plus NGS, PFR and separation."""
    nums = sorted({v[1] for v in STATS.values()} | {v[2] for v in STATS.values()})
    own = [n for n in nums if n in d.columns]
    g = d.group_by("season", "week", "game_id", "id", "posteam", "defteam").agg(
        *[c(n).sum() for n in own], epa_raw=c("epa").sum(), epa_noyac_x=c("epa_noyac_x").sum()
    )
    ngs = (
        read_part("player_game", "ngs", SEASONS, None)
        .filter(c("ngs_pass_attempts") > 0)
        .select("game_id", c("gsis_id").alias("id"),
                ngs_att=c("ngs_pass_attempts").cast(pl.Float64),
                ngs_aggr_n=c("ngs_pass_aggressiveness") * c("ngs_pass_attempts"),
                ngs_sticks_n=c("ngs_pass_avg_air_yards_to_sticks") * c("ngs_pass_attempts"),
                ngs_cpoe_n=c("ngs_pass_completion_percentage_above_expectation") * c("ngs_pass_attempts"))  # fmt: skip
        .collect()
        .unique(["game_id", "id"])
    )
    pfr = (
        read_part("player_game", "pfr", SEASONS, None)
        .filter(c("pfr_pass_passing_bad_throws").is_not_null())
        .select("game_id", c("gsis_id").alias("id"),
                pfr_bad=c("pfr_pass_passing_bad_throws").cast(pl.Float64),
                pfr_drops=c("pfr_pass_passing_drops").cast(pl.Float64),
                pfr_pressured=c("pfr_pass_times_pressured").cast(pl.Float64))  # fmt: skip
        .collect()
        .unique(["game_id", "id"])
    )
    rec = (
        read_part("player_game", "ngs", SEASONS, None)
        .filter(c("ngs_rec_avg_separation").is_not_null())
        .select("game_id", c("gsis_id").alias("receiver_player_id"), sep=c("ngs_rec_avg_separation"))
        .collect()
        .unique(["game_id", "receiver_player_id"])
    )
    tg = (
        d.filter(c("att") == 1, c("receiver_player_id").is_not_null())
        .group_by("game_id", "id", "receiver_player_id")
        .agg(t=pl.len())
        .join(rec, on=["game_id", "receiver_player_id"], how="inner")
        .group_by("game_id", "id")
        .agg(sep_n=(c("t") * c("sep")).sum(), sep_d=c("t").sum().cast(pl.Float64))
    )
    g = g.join(ngs, on=["game_id", "id"], how="left").join(pfr, on=["game_id", "id"], how="left")
    g = g.join(tg, on=["game_id", "id"], how="left")
    for k in ("ngs_att", "ngs_aggr_n", "ngs_sticks_n", "ngs_cpoe_n", "sep_n", "sep_d"):
        g = g.with_columns(c(k).fill_null(0.0))
    # PFR's counts need a PFR row: its denominators are zeroed where PFR is missing
    has_pfr = c("pfr_bad").is_not_null()
    g = g.with_columns(
        pfr_att=pl.when(has_pfr).then(c("att")).otherwise(0.0),
        pfr_db=pl.when(has_pfr).then(c("db")).otherwise(0.0),
        pfr_bad=c("pfr_bad").fill_null(0.0),
        pfr_drops=c("pfr_drops").fill_null(0.0),
        pfr_pressured=c("pfr_pressured").fill_null(0.0),
    )
    return g


def den_of(name: str) -> str:
    """The denominator as stored at the game level (PFR's own where PFR is the source)."""
    grp, num, den, first = STATS[name]
    if num.startswith("pfr_"):
        return "pfr_db" if den == "db" else "pfr_att"
    return den


def build() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    d = dropbacks()
    d.write_parquet(CACHE / "dropbacks.parquet")
    g = qb_games(d)
    g.write_parquet(CACHE / "qb_games.parquet")
    print("dropbacks", d.height, "qb games", g.height)


def load() -> tuple[pl.DataFrame, pl.DataFrame]:
    return pl.read_parquet(CACHE / "dropbacks.parquet"), pl.read_parquet(CACHE / "qb_games.parquet")


if __name__ == "__main__":
    build()
