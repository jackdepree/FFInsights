"""Per player-game and per team-game counts, 2006-2024 regular season, for every numerator and
denominator in stats.csv. Writes _cache/players.parquet and _cache/teams.parquet. No cell is
measured here."""
from __future__ import annotations

import os
from pathlib import Path

import polars as pl

c = pl.col
HERE = Path(__file__).resolve().parent
CACHE = HERE / "_cache"
DATA = Path(os.environ["PCF_DATA_DIR"]) / "tables"
SEASONS = range(2006, 2025)  # never 2025 or later
KEYS = ["gsis_id", "game_id"]

POSITION = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE",
            "DL": "DL", "DE": "DL", "DT": "DL", "NT": "DL", "LB": "LB", "ILB": "LB", "OLB": "LB",
            "MLB": "LB", "DB": "DB", "CB": "DB", "S": "DB", "FS": "DB", "SS": "DB", "SAF": "DB",
            "OL": "OL", "C": "OL", "G": "OL", "T": "OL", "OG": "OL", "OT": "OL", "K": "K", "P": "P"}


# Source gaps found in the season totals (facts about the files, not about any cell):
# receiver, depth and direction are blank on most incompletions before 2009 (and ff_opportunity is
# built from them); tackles for loss are blank in 2006-07; participation stops labelling an empty
# backfield in 2023.
BLANK_BEFORE = {
    2009: ["tgt", "rec_air", "tm_tgt", "tm_air", "tm_tgt_rz", "tm_tgt_3d", "tgt_deep",
           "tgt_short", "tgt_mid", "tgt_rz", "tgt_ez", "tgt_3d", "rec_3conv", "rec_epa",
           "rec_suc", "rec_fd", "pa_air", "att_deep", "att_short", "att_sticks", "att_mid",
           "cpoe_sum", "cpoe_n", "x_rec", "ffo_rec_oe", "ffo_ru_oe", "ffo_pa_oe", "ffo_td_oe",
           "ffo_patd_oe", "x_fp", "fp_oe", "chances", "t_air"],
    2008: ["tfl"],
}


def blank_gaps(df: pl.DataFrame) -> pl.DataFrame:
    return df.with_columns([pl.when(c("season") >= y).then(c(x)).alias(x)
                            for y, cols in BLANK_BEFORE.items() for x in cols if x in df.columns])


def load(name: str, columns: list[str] | None = None) -> pl.DataFrame:
    files = [f for s in SEASONS for f in sorted((DATA / name / f"season={s}").glob("*.parquet"))]
    frames = []
    for f in files:
        have = pl.read_parquet_schema(f)
        cols = [x for x in (columns or have) if x in have]
        frames.append(pl.read_parquet(f, columns=cols))
    out = pl.concat(frames, how="diagonal_relaxed")
    assert "season" not in out.columns or out["season"].max() <= max(SEASONS)
    return out


def flag(*exprs) -> pl.Expr:
    e = exprs[0]
    for x in exprs[1:]:
        e = e & x
    return e.fill_null(False).cast(pl.Float64)


def total(col: str, cond: pl.Expr | None = None) -> pl.Expr:
    e = c(col).cast(pl.Float64)
    return (e.filter(cond) if cond is not None else e).sum()


def count(cond: pl.Expr) -> pl.Expr:
    return cond.fill_null(False).sum().cast(pl.Float64)


def by_player(p: pl.DataFrame, pid: str, cond: pl.Expr, aggs: list[pl.Expr]) -> pl.DataFrame:
    return (p.filter(cond & c(pid).is_not_null())
             .group_by(c(pid).alias("gsis_id"), "game_id").agg(aggs))


PBP = """game_id play_id season season_type week posteam defteam home_team away_team home_coach
away_coach play_type two_point_attempt qb_kneel qb_spike qb_dropback qb_scramble pass_attempt sack
complete_pass pass_location air_yards yards_after_catch xyac_mean_yardage yards_gained
passing_yards receiving_yards rushing_yards rush_attempt run_location run_gap down ydstogo
yardline_100 first_down epa qb_epa success interception pass_touchdown rush_touchdown touchdown
td_team cp cpoe shotgun no_huddle qb_hit fumble_lost passer_id passer_player_id
receiver_player_id rusher_player_id fumbled_1_player_id penalty penalty_team penalty_player_id
penalty_yards wp pass_oe game_seconds_remaining fixed_drive fixed_drive_result drive_play_count
field_goal_attempt field_goal_result extra_point_attempt extra_point_result kickoff_attempt
punt_attempt kick_distance return_yards touchback punt_inside_twenty punt_fair_catch
kicker_player_id punter_player_id punt_returner_player_id kickoff_returner_player_id special
solo_tackle_1_player_id solo_tackle_2_player_id assist_tackle_1_player_id
assist_tackle_2_player_id assist_tackle_3_player_id assist_tackle_4_player_id
tackle_with_assist_1_player_id tackle_with_assist_2_player_id tackle_for_loss_1_player_id
tackle_for_loss_2_player_id sack_player_id half_sack_1_player_id half_sack_2_player_id
qb_hit_1_player_id qb_hit_2_player_id interception_player_id pass_defense_1_player_id
pass_defense_2_player_id forced_fumble_player_1_player_id forced_fumble_player_2_player_id""".split()


def plays() -> pl.DataFrame:
    p = load("play/pbp", PBP).filter(c("season_type") == "REG")
    not2 = c("two_point_attempt").fill_null(0) == 0
    scrim = (c("play_type").is_in(["pass", "run"]) & not2 & (c("qb_kneel").fill_null(0) == 0)
             & (c("qb_spike").fill_null(0) == 0))
    p = p.with_columns(scrim=scrim.fill_null(False))
    ftn = load("play/ftn", ["game_id", "play_id", "is_play_action", "is_screen_pass", "is_rpo",
                            "is_motion", "is_qb_out_of_pocket", "is_interception_worthy",
                            "is_throw_away", "is_catchable_ball", "is_contested_ball", "is_drop"])
    ftn = ftn.with_columns(has_ftn=pl.lit(True))
    part = load("play/participation", ["game_id", "play_id", "offense_formation",
                "offense_personnel", "defenders_in_box", "number_of_pass_rushers",
                "was_pressure", "defense_man_zone_type", "defense_coverage_type"])
    pid = c("play_id").cast(pl.Int64)
    p = p.with_columns(pid)
    for t in (ftn, part):
        p = p.join(t.with_columns(pid), on=["game_id", "play_id"], how="left")
    p = p.with_columns(
        db=c("scrim") & (c("qb_dropback") == 1),
        att=c("scrim") & (c("pass_attempt") == 1) & (c("sack") == 0),
        car=c("scrim") & (c("rush_attempt") == 1) & c("rusher_player_id").is_not_null(),
    )
    return p.with_columns(
        tgt=c("att") & c("receiver_player_id").is_not_null(),
        design=c("car") & (c("qb_scramble") == 0),
        d3=c("down") == 3,
        rz=c("yardline_100") <= 20,
    )


def offense_counts(p: pl.DataFrame) -> list[pl.DataFrame]:
    tgt, car, db, att = c("tgt"), c("car"), c("db"), c("att")
    cmp_ = tgt & (c("complete_pass") == 1)
    rec = by_player(p, "receiver_player_id", tgt, [
        pl.len().cast(pl.Float64).alias("tgt"), total("complete_pass").alias("rec"),
        total("receiving_yards").alias("rec_yd"), total("air_yards").alias("rec_air"),
        total("yards_after_catch", cmp_).alias("yac"),
        (c("yards_after_catch") - c("xyac_mean_yardage")).filter(cmp_).sum().alias("yacoe"),
        count(cmp_ & c("xyac_mean_yardage").is_not_null()
              & c("yards_after_catch").is_not_null()).alias("rec_x"),
        total("pass_touchdown").alias("rec_td"), total("first_down").alias("rec_fd"),
        total("epa").alias("rec_epa"), total("success").alias("rec_suc"),
        count(c("air_yards") >= 20).alias("tgt_deep"), count(c("air_yards") <= 0).alias("tgt_short"),
        count(c("pass_location") == "middle").alias("tgt_mid"), count(c("rz")).alias("tgt_rz"),
        count(c("air_yards") >= c("yardline_100")).alias("tgt_ez"),
        count(c("d3")).alias("tgt_3d"), count(c("d3") & (c("first_down") == 1)).alias("rec_3conv"),
        count(cmp_ & (c("receiving_yards") >= 20)).alias("rec_20"),
        count(c("has_ftn")).alias("ftn_tgt"), count(c("is_drop")).alias("ftn_drop"),
        count(c("is_contested_ball")).alias("ftn_contest"),
        count(c("is_catchable_ball")).alias("ftn_catchable_r"),
        count(c("is_screen_pass")).alias("ftn_screen_r"),
    ])
    rush = by_player(p, "rusher_player_id", car, [
        pl.len().cast(pl.Float64).alias("car"), total("rushing_yards").alias("ru_yd"),
        total("rush_touchdown").alias("ru_td"), total("first_down").alias("ru_fd"),
        total("epa").alias("ru_epa"), total("success").alias("ru_suc"),
        count(c("design")).alias("car_design"),
        count(c("rushing_yards") >= 10).alias("car_10"),
        count(c("rushing_yards") >= 20).alias("car_20"),
        count(c("rushing_yards") <= 0).alias("car_stuff"),
        count((c("run_location") == "middle") | (c("run_gap") == "guard")).alias("car_in"),
        count(c("run_gap") == "end").alias("car_end"),
        count(c("run_location") == "left").alias("car_left"),
        count(c("yardline_100") <= 5).alias("car_gl"), count(c("rz")).alias("car_rz"),
        count(c("down").is_in([3.0, 4.0]) & (c("ydstogo") <= 2)).alias("car_short"),
    ])
    atts = att
    qb = by_player(p, "passer_id", db, [
        pl.len().cast(pl.Float64).alias("db"), count(atts).alias("att"),
        total("complete_pass", atts).alias("cmp"), total("passing_yards", atts).alias("pa_yd"),
        total("air_yards", atts).alias("pa_air"),
        total("yards_after_catch", atts & (c("complete_pass") == 1)).alias("pa_yac"),
        total("interception", atts).alias("int"), total("sack").alias("sk"),
        (-c("yards_gained").filter(c("sack") == 1)).sum().cast(pl.Float64).alias("sk_yd"),
        total("qb_scramble").alias("scr"),
        total("yards_gained", c("qb_scramble") == 1).alias("scr_yd"),
        total("pass_touchdown", atts).alias("pa_td"), total("first_down", atts).alias("pa_fd"),
        total("qb_epa").alias("db_epa"), total("success").alias("db_suc"),
        total("cpoe", atts).alias("cpoe_sum"),
        count(atts & c("cpoe").is_not_null()).alias("cpoe_n"),
        count(atts & (c("air_yards") >= 20)).alias("att_deep"),
        count(atts & (c("air_yards") <= 0)).alias("att_short"),
        count(atts & (c("air_yards") >= c("ydstogo"))).alias("att_sticks"),
        count(atts & (c("pass_location") == "middle")).alias("att_mid"),
        count(atts & c("d3")).alias("att_3d"),
        count(atts & c("d3") & (c("first_down") == 1)).alias("conv_3d"),
        count(atts & c("rz")).alias("att_rz"),
        count(atts & c("rz") & (c("pass_touchdown") == 1)).alias("td_rz"),
        count(atts & (c("passing_yards") >= 20)).alias("cmp_20"),
        total("shotgun").alias("db_shot"), total("no_huddle").alias("db_nh"),
        total("qb_hit").alias("qbhit"),
        count(c("fumbled_1_player_id") == c("passer_id")).alias("qb_fum"),
        count(c("has_ftn")).alias("ftn_db"), count(c("has_ftn") & atts).alias("ftn_att"),
        count(c("is_play_action")).alias("ftn_pa"),
        count(c("is_screen_pass") & atts).alias("ftn_screen_q"),
        count(c("is_qb_out_of_pocket")).alias("ftn_oop"),
        count(c("is_interception_worthy") & atts).alias("ftn_intworthy"),
        count(c("is_throw_away") & atts).alias("ftn_throwaway"),
        count(c("is_catchable_ball") & atts).alias("ftn_catchable_q"),
    ])
    fum = by_player(p, "fumbled_1_player_id",
                    c("scrim") & ((c("fumbled_1_player_id") == c("rusher_player_id"))
                                  | (c("fumbled_1_player_id") == c("receiver_player_id"))),
                    [pl.len().cast(pl.Float64).alias("fum")])
    return [rec, rush, qb, fum]


def defense_counts(p: pl.DataFrame) -> list[pl.DataFrame]:
    def melt(cols: list[str], extra: list[str]) -> pl.DataFrame:
        return pl.concat([p.select("game_id", c(x).alias("gsis_id"), *extra) for x in cols]) \
                 .filter(c("gsis_id").is_not_null())

    tk_cols = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id",
               "assist_tackle_2_player_id", "assist_tackle_3_player_id",
               "assist_tackle_4_player_id", "tackle_with_assist_1_player_id",
               "tackle_with_assist_2_player_id"]
    tk = melt(tk_cols, ["play_id", "scrim", "yards_gained", "success", "special"])
    tk = tk.unique(["game_id", "gsis_id", "play_id"], maintain_order=True)
    base = tk.group_by(KEYS).agg(
        count(c("scrim")).alias("tkl"), total("yards_gained", c("scrim")).alias("tkl_depth"),
        count(c("scrim") & (c("success") == 0)).alias("stop"),
        count(~c("scrim") & (c("special") == 1)).alias("st_tkl"))
    out = [base]
    simple = {
        "solo": ["solo_tackle_1_player_id", "solo_tackle_2_player_id"],
        "tfl": ["tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"],
        "qbhit_d": ["qb_hit_1_player_id", "qb_hit_2_player_id"],
        "int_d": ["interception_player_id"],
        "pd": ["pass_defense_1_player_id", "pass_defense_2_player_id"],
        "ff": ["forced_fumble_player_1_player_id", "forced_fumble_player_2_player_id"],
    }
    for name, cols in simple.items():
        m = melt(cols, ["scrim"])
        out.append(m.filter(c("scrim")).group_by(KEYS).agg(pl.len().cast(pl.Float64).alias(name)))
    sk = pl.concat([
        melt(["sack_player_id"], []).with_columns(v=pl.lit(1.0)),
        melt(["half_sack_1_player_id", "half_sack_2_player_id"], []).with_columns(v=pl.lit(0.5))])
    out.append(sk.group_by(KEYS).agg(c("v").sum().alias("sk_d")))
    out.append(by_player(p, "penalty_player_id", c("penalty") == 1,
                         [pl.len().cast(pl.Float64).alias("pen"),
                          total("penalty_yards").alias("pen_yd")]))
    return out


def kick_counts(p: pl.DataFrame) -> list[pl.DataFrame]:
    fg = c("field_goal_attempt") == 1
    made = c("field_goal_result") == "made"
    k = by_player(p, "kicker_player_id",
                  fg | (c("extra_point_attempt") == 1) | (c("kickoff_attempt") == 1), [
        count(fg).alias("fga"), count(fg & made).alias("fgm"),
        count(fg & (c("kick_distance") >= 50)).alias("fga_long"),
        count(fg & made & (c("kick_distance") >= 50)).alias("fgm_long"),
        total("kick_distance", fg).alias("fg_dist"),
        count(c("extra_point_attempt") == 1).alias("xpa"),
        count(c("extra_point_result") == "good").alias("xpm"),
        count(c("kickoff_attempt") == 1).alias("ko"),
        count((c("kickoff_attempt") == 1) & (c("touchback") == 1)).alias("ko_tb"),
        total("kick_distance", c("kickoff_attempt") == 1).alias("ko_dist"),
    ])
    punt = by_player(p, "punter_player_id", c("punt_attempt") == 1, [
        pl.len().cast(pl.Float64).alias("punts"), total("kick_distance").alias("punt_yd"),
        (c("kick_distance") - c("return_yards").fill_null(0) - 20 * c("touchback").fill_null(0))
        .sum().cast(pl.Float64).alias("punt_net"),
        total("punt_inside_twenty").alias("punt_in20"), total("punt_fair_catch").alias("punt_fc")])
    punt_ret = (c("punt_attempt") == 1) & (c("punt_fair_catch") == 0) & (c("touchback") == 0)
    pr = by_player(p, "punt_returner_player_id", c("punt_attempt") == 1, [
        count(punt_ret).alias("pr"), total("return_yards", punt_ret).alias("pr_yd"),
        count(c("punt_fair_catch") == 1).alias("ret_fc")])
    kr = by_player(p, "kickoff_returner_player_id",
                   (c("kickoff_attempt") == 1) & (c("touchback") == 0), [
        pl.len().cast(pl.Float64).alias("kr"), total("return_yards").alias("kr_yd")])
    return [k, punt, pr, kr]


def table_counts() -> list[pl.DataFrame]:
    """NGS, PFR, ff_opportunity and on-field rows, already player-game."""
    out = []
    n = load("player_game/ngs")
    w = lambda v, weight: (c(v) * c(weight)).cast(pl.Float64)
    out.append(n.group_by(KEYS).agg(
        c("ngs_rec_targets").sum().cast(pl.Float64).alias("tgt_ngs"),
        w("ngs_rec_avg_cushion", "ngs_rec_targets").sum().alias("ngs_cush"),
        w("ngs_rec_avg_separation", "ngs_rec_targets").sum().alias("ngs_sep"),
        c("ngs_rec_receptions").sum().cast(pl.Float64).alias("rec_ngs"),
        w("ngs_rec_avg_yac_above_expectation", "ngs_rec_receptions").sum().alias("ngs_yacoe"),
        c("ngs_pass_attempts").sum().cast(pl.Float64).alias("att_ngs"),
        w("ngs_pass_avg_air_yards_to_sticks", "ngs_pass_attempts").sum().alias("ngs_ays"),
        w("ngs_pass_aggressiveness", "ngs_pass_attempts").sum().alias("ngs_aggr"),
        w("ngs_pass_completion_percentage_above_expectation", "ngs_pass_attempts").sum()
        .alias("ngs_cpoe"),
        w("ngs_pass_avg_time_to_throw", "ngs_pass_attempts").sum().alias("ngs_ttt"),
        w("ngs_pass_avg_air_distance", "ngs_pass_attempts").sum().alias("ngs_airdist"),
        c("ngs_rush_rush_attempts").sum().cast(pl.Float64).alias("car_ngs"),
        w("ngs_rush_efficiency", "ngs_rush_rush_attempts").sum().alias("ngs_eff"),
        w("ngs_rush_percent_attempts_gte_eight_defenders", "ngs_rush_rush_attempts").sum()
        .alias("ngs_box8"),
        w("ngs_rush_avg_time_to_los", "ngs_rush_rush_attempts").sum().alias("ngs_tlos"),
        c("ngs_rush_rush_yards_over_expected").sum().cast(pl.Float64).alias("ngs_ryoe")))
    r = load("player_game/pfr")
    ren = {
        "pfr_drop": "pfr_rec_receiving_drop", "pfr_qbdrop": "pfr_pass_passing_drops",
        "pfr_bad": "pfr_pass_passing_bad_throws", "pfr_press": "pfr_pass_times_pressured",
        "pfr_blitz": "pfr_pass_times_blitzed", "pfr_hurry": "pfr_pass_times_hurried",
        "car_pfr": "pfr_rush_carries", "pfr_ybc": "pfr_rush_rushing_yards_before_contact",
        "pfr_yac_c": "pfr_rush_rushing_yards_after_contact",
        "pfr_brk": "pfr_rush_rushing_broken_tackles", "pfr_dtgt": "pfr_def_def_targets",
        "pfr_dcmp": "pfr_def_def_completions_allowed", "pfr_dyd": "pfr_def_def_yards_allowed",
        "pfr_dpress": "pfr_def_def_pressures", "pfr_dblitz": "pfr_def_def_times_blitzed",
        "pfr_mtkl": "pfr_def_def_missed_tackles",
    }
    exprs = [c(v).cast(pl.Float64).alias(k) for k, v in ren.items()]
    exprs += [(c("pfr_def_def_adot") * c("pfr_def_def_targets")).cast(pl.Float64).alias("pfr_dadot"),
              (c("pfr_def_def_tackles_combined") + c("pfr_def_def_missed_tackles"))
              .cast(pl.Float64).alias("pfr_tkl_att")]
    # several source tables share a player-game; sum ignores their blanks
    r = r.filter(c("gsis_id").is_not_null()).select(*KEYS, *exprs)
    out.append(r.group_by(KEYS).agg(pl.all().sum()))
    f = load("player_game/ff_opportunity")
    g = lambda col: c(col).cast(pl.Float64).fill_null(0)
    out.append(f.filter(c("gsis_id").is_not_null()).select(
        *KEYS, x_rec=g("ffo_receptions_exp"), ffo_rec_oe=g("ffo_rec_yards_gained_diff"),
        ffo_ru_oe=g("ffo_rush_yards_gained_diff"), ffo_pa_oe=g("ffo_pass_yards_gained_diff"),
        ffo_td_oe=g("ffo_rec_touchdown_diff") + g("ffo_rush_touchdown_diff"),
        ffo_patd_oe=g("ffo_pass_touchdown_diff"), x_fp=g("ffo_total_fantasy_points_exp"),
        fp_oe=g("ffo_total_fantasy_points_diff"), fp=g("ffo_total_fantasy_points")
    ).group_by(KEYS).agg(pl.all().sum()))
    return out


def on_field_counts(p: pl.DataFrame) -> pl.DataFrame:
    on = load("player_play/on_field", ["game_id", "play_id", "side", "gsis_id"])
    on = on.filter(c("side") == "offense").with_columns(c("play_id").cast(pl.Int64)).drop("side")
    s = p.filter(c("scrim")).select("game_id", "play_id", "posteam", "db", "receiver_player_id",
                                    "receiving_yards", "tgt")
    j = on.join(s, on=["game_id", "play_id"])
    mine = c("db") & c("tgt") & (c("receiver_player_id") == c("gsis_id"))
    out = j.group_by(KEYS).agg(
        pl.len().cast(pl.Float64).alias("onf_plays"), count(c("db")).alias("routes"),
        count(mine).alias("tgt_rt"), total("receiving_yards", mine).alias("rec_yd_rt"),
        c("posteam").first())
    team_db = (s.join(on.select("game_id", "play_id").unique(), on=["game_id", "play_id"])
                .group_by("game_id", "posteam").agg(count(c("db")).alias("tm_db_part")))
    return out.join(team_db, on=["game_id", "posteam"], how="left").drop("posteam")


def build_players(p: pl.DataFrame) -> pl.DataFrame:
    roster = load("player_game/roster", ["gsis_id", "game_id", "season", "week", "team",
                                         "position"]).unique(KEYS, maintain_order=True)
    roster = roster.with_columns(pos=c("position").replace_strict(POSITION, default=None))
    reg = p.select("game_id").unique()
    roster = roster.join(reg, on="game_id").filter(c("pos").is_not_null())

    snaps = load("player_game/snaps").group_by(KEYS).agg(
        c("offense_snaps").sum().cast(pl.Float64).alias("off_snap"),
        c("defense_snaps").sum().cast(pl.Float64).alias("def_snap"),
        c("st_snaps").sum().cast(pl.Float64).alias("st_snap"),
        c("offense_pct").max(), c("defense_pct").max(), c("st_pct").max())
    stats_rows = load("player_game/stats", ["gsis_id", "game_id"]).unique()

    parts = (offense_counts(p) + defense_counts(p) + kick_counts(p) + table_counts()
             + [on_field_counts(p)])
    active = [x.select(KEYS) for x in parts[:-1]] + [stats_rows]
    active.append(snaps.filter((c("off_snap") + c("def_snap") + c("st_snap")) > 0).select(KEYS))
    df = pl.concat(active).unique().join(roster, on=KEYS)
    for x in parts:
        df = df.join(x, on=KEYS, how="left")
    df = df.join(snaps, on=KEYS, how="left")

    # snap counts exist from 2013; team totals are the team's largest count implied by a share
    tm = df.group_by("team", "game_id").agg(
        (c("off_snap") / c("offense_pct")).filter(c("offense_pct") > 0.5).median().round()
        .alias("tm_off_snap"),
        (c("def_snap") / c("defense_pct")).filter(c("defense_pct") > 0.5).median().round()
        .alias("tm_def_snap"),
        (c("st_snap") / c("st_pct")).filter(c("st_pct") > 0.3).median().round()
        .alias("tm_st_snap"))
    df = df.join(tm, on=["team", "game_id"], how="left")

    team_totals = p.filter(c("scrim")).group_by(c("posteam").alias("team"), "game_id").agg(
        count(c("tgt")).alias("tm_tgt"), total("air_yards", c("tgt")).alias("tm_air"),
        count(c("tgt") & c("rz")).alias("tm_tgt_rz"),
        count(c("tgt") & c("d3")).alias("tm_tgt_3d"), count(c("car")).alias("tm_car"),
        count(c("car") & (c("yardline_100") <= 5)).alias("tm_car_gl"),
        count(c("car") & c("rz")).alias("tm_car_rz"),
        count(c("car") & c("down").is_in([3.0, 4.0]) & (c("ydstogo") <= 2)).alias("tm_car_short"),
        total("receiving_yards", c("tgt")).alias("tm_rec_yd"), count(c("db")).alias("tm_db"))
    df = df.join(team_totals, on=["team", "game_id"], how="left")

    count_cols = [x for part in parts for x in part.columns if x not in KEYS and x != "tm_db_part"]
    df = df.with_columns([c(x).fill_null(0.0).fill_nan(0.0) for x in count_cols])
    # a source's columns are blank, not zero, before the source starts
    first = {2016: ["onf_plays", "routes", "tgt_rt", "rec_yd_rt", "tm_db_part", "tgt_ngs",
                    "ngs_cush", "ngs_sep", "rec_ngs", "ngs_yacoe", "att_ngs", "ngs_ays",
                    "ngs_aggr", "ngs_cpoe", "ngs_ttt", "ngs_airdist", "car_ngs", "ngs_eff",
                    "ngs_box8", "ngs_tlos", "ngs_ryoe"],
             2013: ["off_snap", "def_snap", "st_snap"],
             2018: [x for x in df.columns if x.startswith("pfr") or x == "car_pfr"],
             2022: [x for x in df.columns if x.startswith("ftn")]}
    df = df.with_columns([pl.when(c("season") >= y).then(c(x)).alias(x)
                          for y, cols in first.items() for x in cols])
    df = df.with_columns(
        g=pl.lit(1.0),
        chances=c("tgt") + c("car"), touches=c("rec") + c("car"), tot_td=c("rec_td") + c("ru_td"),
        any_snap=c("off_snap") + c("def_snap") + c("st_snap"), rets=c("pr") + c("kr"),
        ret_fc_chance=c("pr") + c("ret_fc"),
        ftn_catchable=c("ftn_catchable_r") + c("ftn_catchable_q"),
        ftn_screen=c("ftn_screen_r") + c("ftn_screen_q"),
    )
    return blank_gaps(df)


def build_teams(p: pl.DataFrame) -> pl.DataFrame:
    """One row per team-game for the offence (`side` O) and one for the defence (D, the
    opponent's offence seen from this team)."""
    s = c("scrim")
    db, att = c("db"), c("att")
    run = c("design") & (c("play_type") == "run")
    ed = s & (c("down") <= 2)
    pers = c("offense_personnel")
    form = c("offense_formation")
    cov = c("defense_man_zone_type").is_in(["MAN_COVERAGE", "ZONE_COVERAGE"])
    fourth = (c("down") == 4) & c("play_type").is_in(["pass", "run", "punt", "field_goal"])
    drive_time = (p.filter(s | c("play_type").is_in(["punt", "field_goal"]))
                   .sort("game_id", "play_id")
                   .with_columns(sec=(c("game_seconds_remaining")
                                      - c("game_seconds_remaining").shift(-1))
                                 .over("game_id", "fixed_drive"))
                   .select("game_id", "play_id", "sec"))
    p = p.join(drive_time, on=["game_id", "play_id"], how="left")
    pen = (c("penalty") == 1) & (c("penalty_team") == c("posteam"))
    pen_d = (c("penalty") == 1) & (c("penalty_team") == c("defteam"))
    g = p.filter(c("posteam").is_not_null()).group_by("game_id", "posteam", "defteam").agg(
        c("season").first(), c("week").first(),
        home=(c("posteam") == c("home_team")).first(), home_coach=c("home_coach").first(),
        away_coach=c("away_coach").first(),
        t_plays=count(s), t_pass=count(db), t_npass=count(db & ed & c("wp").is_between(0.2, 0.8)),
        t_nplays=count(ed & c("wp").is_between(0.2, 0.8)),
        t_proe=total("pass_oe", s), t_proe_n=count(s & c("pass_oe").is_not_null()),
        t_rzpass=count(db & c("rz")), t_rzplays=count(s & c("rz")),
        t_edpass=count(db & (c("down") <= 2)), t_edplays=count(ed),
        t_sec=c("sec").filter(s & c("sec").is_between(0, 60)).sum().cast(pl.Float64),
        t_sec_n=count(s & c("sec").is_between(0, 60)),
        t_nh=total("no_huddle", s), t_shot=total("shotgun", s),
        t_p_n=count(s & pers.is_not_null() & (pers != "")),
        t_p11=count(s & pers.str.contains(r"\b1 RB\b") & pers.str.contains(r"\b1 TE\b")
                    & pers.str.contains(r"\b3 WR\b")),
        t_heavy=count(s & pers.str.contains(r"\b[2-4] TE\b")),
        t_form_n=count(s & form.is_not_null() & (form != "")),
        t_empty=count(s & (form == "EMPTY")),
        t_box=total("defenders_in_box", s),
        t_box_n=count(s & c("defenders_in_box").is_not_null()),
        t_box8=count(s & (c("defenders_in_box") >= 8)),
        t_rushers=total("number_of_pass_rushers", db),
        t_rushers_n=count(db & c("number_of_pass_rushers").is_not_null()),
        t_blitz=count(db & (c("number_of_pass_rushers") >= 5)),
        t_cov_n=count(db & cov),
        t_man=count(db & (c("defense_man_zone_type") == "MAN_COVERAGE")),
        t_cov1or3=count(db & cov & c("defense_coverage_type")
                        .is_in(["COVER_0", "COVER_1", "COVER_3"])),
        t_ftn_n=count(s & c("has_ftn")), t_ftn_db=count(db & c("has_ftn")),
        t_ftn_pa=count(db & c("is_play_action")), t_ftn_motion=count(s & c("is_motion")),
        t_ftn_screen=count(db & c("is_screen_pass")), t_ftn_rpo=count(s & c("is_rpo")),
        t_yd=total("yards_gained", s), t_epa=total("epa", s), t_suc=total("success", s),
        t_fd=total("first_down", s),
        t_expl=count(s & (((c("play_type") == "pass") & (c("yards_gained") >= 20))
                          | ((c("play_type") == "run") & (c("yards_gained") >= 10)))),
        t_db=count(db), t_db_epa=total("qb_epa", db), t_att=count(att),
        t_pa_yd=total("passing_yards", att), t_cmp=total("complete_pass", att),
        t_air=total("air_yards", att), t_sk=total("sack", db), t_qbhit=total("qb_hit", db),
        t_scr=total("qb_scramble", db),
        t_press=count(db & (c("was_pressure") == True)),  # noqa: E712
        t_press_n=count(db & c("was_pressure").is_not_null()),
        t_car=count(run), t_ru_epa=total("epa", run), t_ru_yd=total("yards_gained", run),
        t_ru_suc=total("success", run), t_stuff=count(run & (c("yards_gained") <= 0)),
        t_3att=count(s & c("d3")), t_3conv=count(s & c("d3") & (c("first_down") == 1)),
        t_edsuc=total("success", ed),
        t_4chance=count(fourth), t_4go=count(fourth & s),
        t_2pt=total("two_point_attempt"), t_td=count((c("touchdown") == 1)
                                                     & (c("td_team") == c("posteam"))),
        t_int=total("interception", att), t_fl=total("fumble_lost", s),
        t_pen=count(pen), t_pen_yd=total("penalty_yards", pen),
        d_pen=count(pen_d), d_pen_yd=total("penalty_yards", pen_d),
        t_fga=total("field_goal_attempt"), t_punt=total("punt_attempt"),
    )
    d = (p.filter(c("posteam").is_not_null() & c("fixed_drive").is_not_null())
          .sort("game_id", "play_id")
          .group_by("game_id", "posteam", "fixed_drive", maintain_order=True)
          .agg(n=count(c("scrim")), result=c("fixed_drive_result").first(),
               plays=c("drive_play_count").first(),
               best=c("yardline_100").filter(c("scrim")).min(),
               start=c("yardline_100").filter(c("scrim")).first())
          .filter(c("n") > 0))
    dd = d.group_by("game_id", "posteam").agg(
        t_drives=pl.len().cast(pl.Float64), t_rz_drives=count(c("best") <= 20),
        t_rz_td=count((c("best") <= 20) & (c("result") == "Touchdown")),
        t_drive_td=count(c("result") == "Touchdown"),
        t_drive_pts=(7.0 * count(c("result") == "Touchdown")
                     + 3.0 * count(c("result") == "Field goal")),
        t_3out=count((c("result") == "Punt") & (c("plays") <= 3)),
        t_start=(100 - c("start")).sum().cast(pl.Float64))
    g = g.join(dd, on=["game_id", "posteam"], how="left")
    g = g.with_columns(t_to=c("t_int") + c("t_fl"), g=pl.lit(1.0))
    part_cols = ["t_p_n", "t_p11", "t_heavy", "t_form_n", "t_empty", "t_box", "t_box_n", "t_box8",
                 "t_rushers", "t_rushers_n", "t_blitz", "t_cov_n", "t_man", "t_cov1or3",
                 "t_press", "t_press_n"]
    g = g.with_columns(
        [pl.when(c("season") >= 2016).then(c(x)).alias(x) for x in part_cols]
        + [pl.when(c("season") >= 2022).then(c(x)).alias(x)
           for x in g.columns if x.startswith("t_ftn")])
    g = blank_gaps(g.with_columns(
        [pl.when(c("season") <= 2022).then(c(x)).alias(x) for x in ["t_empty"]]))
    off_coach = pl.when(c("home")).then(c("home_coach")).otherwise(c("away_coach"))
    def_coach = pl.when(c("home")).then(c("away_coach")).otherwise(c("home_coach"))
    off = g.with_columns(team=c("posteam"), side=pl.lit("O"), coach=off_coach)
    # a defence's penalties are its own, not the offence's it faced
    dfn = g.with_columns(team=c("defteam"), side=pl.lit("D"), coach=def_coach,
                         t_pen=c("d_pen"), t_pen_yd=c("d_pen_yd"))
    return pl.concat([off, dfn]).drop("posteam", "defteam", "home", "home_coach", "away_coach",
                                      "d_pen", "d_pen_yd")


def main() -> None:
    CACHE.mkdir(exist_ok=True)
    p = plays()
    teams = build_teams(p)
    teams.write_parquet(CACHE / "teams.parquet")
    players = build_players(p)
    players.write_parquet(CACHE / "players.parquet")
    print("players", players.shape, "teams", teams.shape, "seasons",
          players["season"].min(), players["season"].max())


if __name__ == "__main__":
    main()
