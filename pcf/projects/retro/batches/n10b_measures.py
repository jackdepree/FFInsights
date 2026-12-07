# ruff: noqa: E501
"""N10b: every real-but-unpaid measure as a `Grid` (N10b_bets.md), and its week r.

Per-game measures are the unit's previous 16 games (at least 4); participation's charted and
on-field measures are last season's. Every read names its seasons and stops at 2024.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.gateway import TableSource

sys.path.insert(0, str(Path(__file__).parent))
import n10b_common as C  # noqa: E402

c = pl.col
SEASONS = list(range(C.FIRST, C.LAST + 1))
PBP = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "home_team", "down", "ydstogo", "yardline_100",
       "score_differential", "pass", "rush", "play_type", "qb_scramble", "qb_dropback", "qb_kneel", "yards_gained", "epa", "wp", "result",
       "fumble", "fumble_recovery_1_team", "fumbled_1_team", "return_touchdown", "td_team", "touchdown", "field_goal_result",
       "kick_distance", "interception", "goal_to_go", "passer_player_id", "sack"]  # fmt: skip


def part(table: str, name: str, seasons=SEASONS) -> pl.DataFrame:
    out = []
    for s in seasons:
        try:
            p = TableSource(seasons=[s]).part(table, name)
        except Exception as e:  # a part that starts later
            print(f"  ({table}.{name} {s}: {type(e).__name__})", flush=True)
            continue
        if p.height:
            out.append(p.with_columns(season=pl.lit(s, pl.Int32)))
    return pl.concat(out, how="diagonal_relaxed")


def schedule() -> pl.DataFrame:
    s = part("team_game", "schedule")
    return s.select("game_id", "team", "opponent", "season", c("week").cast(pl.Int32), "game_type", "home")


def plays(sched: pl.DataFrame) -> pl.DataFrame:
    out = []
    for s in SEASONS:
        p = TableSource(seasons=[s]).part("play", "pbp")
        p = p.select([x for x in PBP if x in p.columns]).filter(c("season_type") == "REG")
        out.append(p.with_columns(season=pl.lit(s, pl.Int32), week=c("week").cast(pl.Int32)))
    return pl.concat(out, how="diagonal_relaxed")


def _games(df: pl.DataFrame, unit: str, num: pl.Expr, den: pl.Expr) -> pl.DataFrame:
    return df.group_by(c(unit).alias("unit"), "season", "week").agg(num=num.sum(), den=den.sum()).filter(c("unit").is_not_null())


def team_games(sched: pl.DataFrame) -> dict[str, tuple[str, pl.DataFrame]]:
    """name -> (row side, unit-games). Offense measures use "team", defense "opponent"."""
    reg = sched.filter(c("game_type") == "REG")
    out: dict[str, tuple[str, pl.DataFrame]] = {}

    def table(name: str) -> pl.DataFrame:
        t = part("team_game", name).drop("season", strict=False)
        return reg.join(t, on=["game_id", "team"], how="inner")

    def add(name: str, side: str, df: pl.DataFrame, num: pl.Expr, den: pl.Expr, unit: str = "team"):
        out[name] = (side, _games(df, unit, num, den))

    t = table("tendencies")
    one = c("neutral_plays").is_not_null().cast(pl.Float64)
    add("off_shotgun", "team", t, c("shotgun_rate") * c("neutral_plays"), c("neutral_plays"))
    add("off_no_huddle", "team", t, c("no_huddle_rate") * c("neutral_plays"), c("neutral_plays"))
    add("off_pass_oe", "team", t, c("neutral_pass_oe") * c("neutral_plays"), c("neutral_plays"))
    add("off_depth", "team", t, c("air_yards_per_att") * c("air_attempts"), c("air_attempts"))
    add("off_deep_rate", "team", t, c("deep_rate") * c("air_attempts"), c("air_attempts"))
    add("off_tempo", "team", t, c("tempo_seconds") * c("tempo_plays"), c("tempo_plays"))
    t = table("pace")
    one = c("plays").is_not_null().cast(pl.Float64)
    add("off_pace_oe", "team", t, c("pace_oe") * c("pace_snaps"), c("pace_snaps"))
    add("off_plays_per_drive", "team", t, c("plays"), c("drives"))
    add("off_plays", "team", t, c("plays"), one)
    add("def_pass_oe_faced", "opponent", t, c("def_proe") * c("def_plays"), c("def_plays"))
    add("def_plays_allowed", "opponent", t, c("def_plays"), one)
    t = table("efficiency")
    add("off_pass_epa", "team", t, c("eff_pass_epa"), c("eff_pass_plays"))
    add("off_rush_epa", "team", t, c("eff_run_epa"), c("eff_run_plays"))
    add("off_series_success", "team", t, c("eff_series_success"), c("eff_series"))
    add("def_pass_epa", "opponent", t, c("eff_pass_epa"), c("eff_pass_plays"), unit="opponent")
    add("def_rush_epa", "opponent", t, c("eff_run_epa"), c("eff_run_plays"), unit="opponent")
    add("def_series_success", "opponent", t, c("eff_series_success"), c("eff_series"), unit="opponent")
    t = table("touchdowns")
    one = c("tdx_chances").is_not_null().cast(pl.Float64)
    add("off_td_over_hindsight", "team", t, c("tdx_tds") - c("tdx_hind"), one)
    add("off_near_misses", "team", t, c("tdx_near_miss"), one)
    add("off_goal_pass_share", "team", t, c("tdx_i10_targets"), c("tdx_i10_targets") + c("tdx_i10_carries"))

    # play-by-play
    p = plays(sched)
    rp = p.filter(((c("pass") == 1) | (c("rush") == 1)) & c("posteam").is_not_null())
    db = p.filter((c("qb_dropback") == 1) & c("posteam").is_not_null())
    run = p.filter((c("play_type") == "run") & (c("qb_kneel").fill_null(0) != 1))
    add("off_scramble", "team", db, c("qb_scramble"), pl.lit(1.0), unit="posteam")
    add("off_sack_rate", "team", db, c("sack"), pl.lit(1.0), unit="posteam")
    add("def_sack_rate", "opponent", db, c("sack"), pl.lit(1.0), unit="defteam")
    add("def_stuff_rate", "opponent", run, (c("yards_gained") <= 0).cast(pl.Float64), pl.lit(1.0), unit="defteam")
    add("def_explosive", "opponent", rp, (c("yards_gained") >= 20).cast(pl.Float64), pl.lit(1.0), unit="defteam")
    # fourth-down go over the season's rate for the same distance, field and score cell (n7's)
    yb = pl.when(c("ydstogo") <= 1).then(1).when(c("ydstogo") <= 2).then(2).when(c("ydstogo") <= 5).then(5).when(c("ydstogo") <= 10).then(10).otherwise(99)
    fb = pl.when(c("yardline_100") <= 35).then(35).when(c("yardline_100") <= 50).then(50).when(c("yardline_100") <= 70).then(70).otherwise(100)
    sb = pl.when(c("score_differential") <= -9).then(-9).when(c("score_differential") < 0).then(-1).otherwise(0)
    four = p.filter((c("down") == 4) & c("play_type").is_in(["pass", "run", "punt", "field_goal"]) & (c("qb_kneel").fill_null(0) != 1))
    four = four.with_columns(go=c("play_type").is_in(["pass", "run"]).cast(pl.Float64), cell=pl.concat_str([yb, fb, sb], separator="_"))
    four = four.with_columns(go_oe=c("go") - c("go").mean().over("season", "cell"))
    add("off_go_oe", "team", four, c("go_oe"), pl.lit(1.0), unit="posteam")
    # play action over the season's rate for the down and distance (FTN, 2022 on)
    ftn = part("play", "ftn", [2022, 2023, 2024]).select("game_id", c("play_id").cast(pl.Float64), "is_play_action")
    pa = db.with_columns(c("play_id").cast(pl.Float64)).join(ftn, on=["game_id", "play_id"]).with_columns(pa=c("is_play_action").cast(pl.Float64), cell=pl.concat_str([c("down").fill_null(0), yb], separator="_"))
    pa = pa.with_columns(pa_oe=c("pa") - c("pa").mean().over("season", "cell"))
    add("off_play_action_oe", "team", pa, c("pa_oe"), pl.lit(1.0), unit="posteam")
    # luck-like items
    fum = p.filter((c("fumble") == 1) & c("fumble_recovery_1_team").is_not_null())
    fum = fum.with_columns(kept=(c("fumble_recovery_1_team") == c("fumbled_1_team")).cast(pl.Float64))
    fum = fum.with_columns(luck=c("kept") - c("kept").mean().over("season"))
    add("off_fumble_luck", "team", fum, c("luck"), pl.lit(1.0), unit="fumbled_1_team")
    games = reg.select(c("team"), "game_id", "season", "week", "opponent")
    long_td = rp.group_by("game_id", "posteam").agg(n=((c("touchdown") == 1) & (c("yards_gained") >= 40)).sum().cast(pl.Float64))
    g = games.join(long_td, left_on=["game_id", "team"], right_on=["game_id", "posteam"], how="left").with_columns(c("n").fill_null(0), one=pl.lit(1.0))
    add("off_long_td", "team", g, c("n"), c("one"))
    add("def_long_td", "opponent", g, c("n"), c("one"), unit="opponent")
    ret = p.filter(c("return_touchdown") == 1).group_by("game_id", "td_team").agg(r=pl.len().cast(pl.Float64))
    g = games.join(ret, left_on=["game_id", "team"], right_on=["game_id", "td_team"], how="left").with_columns(c("r").fill_null(0), one=pl.lit(1.0))
    add("off_return_td", "team", g, c("r"), c("one"))
    fg = p.filter(c("play_type") == "field_goal").with_columns(made=(c("field_goal_result") == "made").cast(pl.Float64), d=(c("kick_distance") // 5))
    fg = fg.with_columns(oe=c("made") - c("made").mean().over("season", "d"))
    add("off_kicking", "team", fg, c("oe"), pl.lit(1.0), unit="posteam")
    ints = p.filter(c("play_type") == "pass")
    add("off_int_rate", "team", ints, c("interception"), pl.lit(1.0), unit="posteam")
    add("def_int_rate", "opponent", ints, c("interception"), pl.lit(1.0), unit="defteam")
    # finishing: the result less the game's average win chance (elo's H3)
    w = rp.group_by("game_id", "posteam").agg(wp=c("wp").mean())
    res = p.group_by("game_id").agg(result=c("result").first(), home=c("home_team").first())
    f = games.join(w, left_on=["game_id", "team"], right_on=["game_id", "posteam"]).join(res, on="game_id")
    m = pl.when(c("team") == c("home")).then(c("result")).otherwise(-c("result"))
    f = f.with_columns(fin=(m > 0).cast(pl.Float64) + (m == 0).cast(pl.Float64) * 0.5 - c("wp"), one=pl.lit(1.0))
    add("off_finishing", "team", f, c("fin"), c("one"))
    add("off_avg_wp", "team", f, c("wp"), c("one"))
    return out


CHARTED = {
    "off_11": ("team", "off_11_rate_oe"), "off_12": ("team", "off_12_rate_oe"), "off_21": ("team", "off_21_rate_oe"),
    "off_heavy": ("team", "off_heavy_rate_oe"), "off_pistol": ("team", "off_pistol_rate_oe"),
    "off_time_to_throw": ("team", "off_time_to_throw_oe"), "off_faced_box": ("team", "off_faced_box_oe"),
    "off_faced_man": ("team", "off_faced_man_rate_oe"), "off_faced_two_high": ("team", "off_faced_two_high_rate_oe"),
    "off_faced_blitz": ("team", "off_faced_blitz_rate_oe"),
    "def_box": ("opponent", "def_box_oe"), "def_blitz": ("opponent", "def_blitz_rate_oe"), "def_rushers": ("opponent", "def_rushers_oe"),
    "def_man": ("opponent", "def_man_rate_oe"), "def_two_high": ("opponent", "def_two_high_rate_oe"),
    "def_nickel": ("opponent", "def_nickel_rate_oe"), "def_dime": ("opponent", "def_dime_rate_oe"),
}  # fmt: skip
FIVE_CALLS = ("def_box", "def_blitz", "def_rushers", "def_man", "def_two_high")


def charted() -> pl.DataFrame:
    t = part("team_season", "charted", list(range(2016, C.LAST + 1)))
    return t.with_columns(c("season").cast(pl.Int32))


# QB measures: his own previous 16 games, filed under the team he starts for
def qb_games(p: pl.DataFrame, sched: pl.DataFrame) -> dict[str, pl.DataFrame]:
    db = p.filter((c("qb_dropback") == 1) & c("passer_player_id").is_not_null())
    st = part("player_game", "stats").drop("season", "week", strict=False)
    games = sched.filter(c("game_type") == "REG").select("game_id", "season", "week").unique()
    st = st.join(games, on="game_id")
    qb = st.filter(c("attempts") >= 5)
    ngs = part("player_game", "ngs", list(range(2016, C.LAST + 1))).drop("season", "week", strict=False).join(games, on="game_id")
    scr = p.filter(c("qb_dropback") == 1)
    ids = part("player_game", "stats")  # scrambles are charged to the rusher in play-by-play
    out = {
        "qb_sack": _games(qb, "gsis_id", c("sacks_suffered"), c("attempts") + c("sacks_suffered")),
        "qb_depth": _games(qb, "gsis_id", c("passing_air_yards"), c("attempts")),
        "qb_cpoe": _games(qb.filter(c("passing_cpoe").is_not_null()), "gsis_id", c("passing_cpoe") * c("attempts"), c("attempts")),
        "qb_int": _games(qb, "gsis_id", c("passing_interceptions"), c("attempts")),
        "qb_time_to_throw": _games(ngs.filter(c("ngs_pass_avg_time_to_throw").is_not_null()), "gsis_id", c("ngs_pass_avg_time_to_throw") * c("ngs_pass_attempts"), c("ngs_pass_attempts")),
        # his carries a game stand for the scramble and run habit (pass-down scrambles are in them)
        "qb_runs": _games(qb, "gsis_id", c("carries"), c("attempts") + c("sacks_suffered") + c("carries")),
    }
    del db, scr, ids
    return out


def player_games(sched: pl.DataFrame) -> dict[str, tuple[tuple[str, ...], pl.DataFrame, str]]:
    """name -> (positions, player-games, form): form "rolled" or "season" (last season's)."""
    games = sched.filter(c("game_type") == "REG").select("game_id", "season", "week").unique()

    def table(name: str, seasons=SEASONS) -> pl.DataFrame:
        return part("player_game", name, seasons).drop("season", "week", strict=False).join(games, on="game_id")

    rec, rb, skill = ("WR", "TE", "RB"), ("RB",), ("WR", "TE", "RB")
    o = table("opportunity")
    st = table("stats")
    ng = table("ngs", list(range(2016, C.LAST + 1)))
    pf = table("pfr", list(range(2018, C.LAST + 1)))
    onf = table("on_field_pace", list(range(2016, C.LAST + 1))).filter(c("onf_side") == "offense")
    if not onf.height:
        onf = table("on_field_pace", list(range(2016, C.LAST + 1)))
    lev = table("leverage_usage", list(range(2016, C.LAST + 1)))
    xp = c("oq_catch_exp") + 0.1 * (c("oq_rec_yards_exp") + c("oq_rush_yards_exp")) + 6 * (c("oq_rec_td_exp") + c("oq_rush_td_exp"))
    pts = c("oq_catches") + 0.1 * (c("oq_rec_yards") + c("oq_rush_yards")) + 6 * (c("oq_rec_tds") + c("oq_rush_tds"))
    one = pl.lit(1.0)
    r = lambda df, num, den: _games(df, "gsis_id", num, den)  # noqa: E731
    out = {
        "pl_points_oe": (skill, r(o, pts - xp, one), "rolled"),
        "pl_xfp_per_chance": (skill, r(o, xp, c("oq_chances")), "rolled"),
        "pl_yac_oe": (rec, r(o, c("oq_yac_oe"), c("oq_targets")), "rolled"),
        "pl_goal_share": (skill, r(o, c("oq_gl_carries") + c("oq_ez_targets"), c("oq_chances")), "rolled"),
        "pl_deep_share": (rec, r(o, c("oq_deep_targets"), c("oq_targets")), "rolled"),
        "pl_adot": (rec, r(o, c("oq_air_yards"), c("oq_targets")), "rolled"),
        "pl_catch_rate": (rec, r(o, c("oq_catches"), c("oq_targets")), "rolled"),
        "pl_yards_per_target": (rec, r(st, c("receiving_yards"), c("targets")), "rolled"),
        "pl_yards_per_carry": (rb, r(st, c("rushing_yards"), c("carries")), "rolled"),
        "pl_separation": (("WR", "TE"), r(ng.filter(c("ngs_rec_avg_separation").is_not_null()), c("ngs_rec_avg_separation") * c("ngs_rec_targets"), c("ngs_rec_targets")), "rolled"),
        "pl_cushion": (("WR", "TE"), r(ng.filter(c("ngs_rec_avg_cushion").is_not_null()), c("ngs_rec_avg_cushion") * c("ngs_rec_targets"), c("ngs_rec_targets")), "rolled"),
        "pl_before_contact": (rb, r(pf, c("pfr_rush_rushing_yards_before_contact"), c("pfr_rush_carries")), "rolled"),
        "pl_after_contact": (rb, r(pf, c("pfr_rush_rushing_yards_after_contact"), c("pfr_rush_carries")), "rolled"),
        "pl_broken_tackles": (rb, r(pf, c("pfr_rush_rushing_broken_tackles"), c("pfr_rush_carries")), "rolled"),
        "pl_onfield_proe": (skill, r(onf, c("onf_proe_on") * c("onf_plays"), c("onf_plays")), "season"),
        "pl_proe_plusminus": (skill, r(onf, c("onf_pm_proe") * c("onf_w_proe"), c("onf_w_proe")), "season"),
        "pl_role_gap": (skill, r(lev, c("lev_role_gap"), one), "season"),
        "pl_trust_oe": (skill, r(lev, c("lev_trust_oe"), one), "season"),
    }
    return out


def positions_by_season() -> pl.DataFrame:
    r = part("player_game", "roster")
    return r.group_by(c("gsis_id").alias("unit"), "season").agg(group=c("position").drop_nulls().mode().sort().first()).with_columns(c("season").cast(pl.Int32))


def week_r(g: pl.DataFrame, floor_q: float = 0.25) -> float:
    """Odd weeks against even weeks, unit-season ratios centred by season; units in the bottom
    quarter of volume are left out."""
    g = g.filter(c("den") > 0, c("num").is_finite(), c("season") <= C.LAST)
    a = g.with_columns(odd=c("week") % 2).group_by("unit", "season", "odd").agg(v=c("num").sum() / c("den").sum(), n=c("den").sum())
    w = a.filter(c("odd") == 1).join(a.filter(c("odd") == 0), on=["unit", "season"], suffix="_e")
    w = w.filter((c("n") + c("n_e")) >= (c("n") + c("n_e")).quantile(floor_q))
    w = w.with_columns(c("v") - c("v").mean().over("season"), c("v_e") - c("v_e").mean().over("season"))
    return float(np.corrcoef(w["v"].to_numpy(), w["v_e"].to_numpy())[0, 1])


# register values (schemes-v2 `team_season`, CONSISTENCY.md) for the season-level charted rows
CHARTED_WEEK_R = {
    "off_11": 0.90, "off_12": 0.84, "off_21": 0.95, "off_heavy": 0.91, "off_pistol": 0.94, "off_time_to_throw": 0.56,
    "off_faced_box": 0.44, "off_faced_man": 0.18, "off_faced_two_high": 0.36, "off_faced_blitz": 0.24,
    "def_box": 0.73, "def_blitz": 0.67, "def_rushers": 0.67, "def_man": 0.75, "def_two_high": 0.69, "def_nickel": 0.87, "def_dime": 0.93,
}  # fmt: skip


def grids() -> tuple[list[C.Grid], dict[str, float], pl.DataFrame]:
    """Every grid, each input's week r, and the schedule."""
    sched = schedule()
    reg = sched.filter(c("game_type") == "REG")
    out: list[C.Grid] = []
    wr: dict[str, float] = {}
    teams = reg.select(unit=c("team"), season=c("season")).unique()

    def rolled_team(games: pl.DataFrame) -> pl.DataFrame:
        # every team gets a value at every week, including its bye
        have = games.select("unit", "season").unique()
        pad = teams.join(have, on=["unit", "season"], how="anti").with_columns(week=pl.lit(None, pl.Int32), num=None, den=None)
        return C.rolled(pl.concat([games.with_columns(c("week").cast(pl.Int32)), pad.select(games.columns)], how="diagonal_relaxed"))

    for name, (side, games) in team_games(sched).items():
        out.append(C.Grid(name, side, rolled_team(games)))
        wr[name] = week_r(games)
        print(f"  {name}: week r {wr[name]:+.2f}", flush=True)
    ch = charted()
    for name, (side, col) in CHARTED.items():
        out.append(C.Grid(name, side, C.last_season(ch.select(unit="team", season="season", v=col))))
        wr[name] = CHARTED_WEEK_R[name]
    starters = reg.join(part("team_game", "pregame").select("game_id", "team", "qb_id"), on=["game_id", "team"])
    starters = starters.select("team", "season", "week", "qb_id")
    for name, games in qb_games(plays(sched), sched).items():
        t = C.rolled(games).rename({"unit": "qb_id"})
        t = starters.join(t, on=["qb_id", "season", "week"], how="left").select(unit="team", season="season", week="week", v="v")
        out.append(C.Grid(name, "team", t))
        wr[name] = week_r(games)
        print(f"  {name}: week r {wr[name]:+.2f}", flush=True)
    pos = positions_by_season()
    for name, (positions, games, form) in player_games(sched).items():
        mine = games.join(pos.filter(c("group").is_in(list(positions))).select("unit", "season"), on=["unit", "season"], how="semi")
        wr[name] = week_r(mine)
        # a value for every rostered player at every week (so a bye or an absence leaves no gap)
        if form == "season":
            s = games.group_by("unit", "season").agg(v=c("num").sum() / c("den").sum())
            t = C.last_season(s)
        else:
            pad = pos.join(games.select("unit", "season").unique(), on=["unit", "season"], how="anti")
            pad = pad.join(games.select("unit").unique(), on="unit", how="semi").select("unit", "season", week=pl.lit(None, pl.Int32), num=None, den=None)
            t = C.rolled(pl.concat([games.with_columns(c("week").cast(pl.Int32)), pad], how="diagonal_relaxed"))
        out.append(C.Grid(name, "player", t, positions=positions, groups=pos))
        print(f"  {name}: week r {wr[name]:+.2f}", flush=True)
    return out, wr, sched
