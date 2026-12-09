"""The build's per-game counts (decision 0093, call 4): one row per player-game with every sum the
measures need, built a season at a time through the gateway (retrospective view, end of time;
participation is post-season) and cached. Regular season only, 2009-2024: the 2025 vault is never
read. Seasons before 2016 have no participation, so their on-field and route columns are zero.

Ported from the exploration (`projects/player-style/explore/first_look.py`): the same flags, with
the tackle sums also kept on road games only (`rd_` columns).
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.player_style.measures import DEEP, FIRST_PART, GROUP, LAST

c = pl.col
SEASONS = tuple(range(2009, LAST + 1))
INPUTS = {"play": ("pbp", "participation"), "player_game": ("roster",)}
TACKLES = [("solo_tackle_1_player_id", 0.0), ("solo_tackle_2_player_id", 0.0),
           ("assist_tackle_1_player_id", 1.0), ("assist_tackle_2_player_id", 1.0),
           ("assist_tackle_3_player_id", 1.0), ("assist_tackle_4_player_id", 1.0),
           ("tackle_with_assist_1_player_id", 1.0), ("tackle_with_assist_2_player_id", 1.0)]  # fmt: skip
PBP = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "play_type", "two_point_attempt",
       "qb_dropback", "qb_scramble", "pass_attempt", "sack", "complete_pass", "passer_player_id", "rusher_player_id",
       "receiver_player_id", "air_yards", "yards_after_catch", "xyac_mean_yardage", "cp", "yards_gained", "epa",
       "run_gap", "run_location", "rush_attempt", *[t for t, _ in TACKLES],
       "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id",
       "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id", "interception_player_id",
       "pass_defense_1_player_id", "pass_defense_2_player_id"]  # fmt: skip
PART = ["offense_formation", "offense_personnel", "defense_personnel", "offense_players", "defense_players",
        "time_to_throw", "was_pressure", "defense_man_zone_type", "route"]  # fmt: skip
SUMS = ["form_n", "gun", "pers_n", "p11", "heavy", "db", "ttt_n", "ttt", "press", "press_n", "man_db", "mz_db",
        "dpers_n", "nickel", "dime"]  # fmt: skip


def cache_dir() -> Path:
    path = get_config().zone("interim") / "player_style"
    path.mkdir(parents=True, exist_ok=True)
    return path


def plays(season: int) -> pl.DataFrame:
    """The season's regular-season passes and runs with participation's columns (empty before 2016)
    and the flags the measures use."""
    v = Gateway(TableSource(seasons=[season])).view(END_OF_TIME, "retrospective", INPUTS)
    p = v.table("play", seasons=[season])
    for col in PART:
        if col not in p.columns:
            p = p.with_columns(pl.lit(None, pl.Utf8).alias(col))
    p = p.select([*PBP, *PART]).filter(
        (c("season_type") == "REG") & c("play_type").is_in(["pass", "run"])
        & (c("two_point_attempt").fill_null(0) == 0)
    )
    p = p.with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32), c("week").cast(pl.Int32),
                       c("time_to_throw").cast(pl.Float64))  # fmt: skip
    form = c("offense_formation")
    per = c("offense_personnel").fill_null("")
    dper = c("defense_personnel").fill_null("")

    def n(pattern: str, col: pl.Expr) -> pl.Expr:
        return col.str.extract_all(pattern).list.eval(pl.element().str.extract(r"(\d+)").cast(pl.Int32)).list.sum().fill_null(0)

    rb, te, wr = n(r"\d+ (?:RB|FB)\b", per), n(r"\d+ TE\b", per), n(r"\d+ WR\b", per)
    dbs = n(r"\d+ (?:DB|CB|FS|SS|S)\b", dper)
    mz = c("defense_man_zone_type")
    route = pl.when(c("route").fill_null("") == "").then(None).otherwise(c("route"))
    j = p.with_columns(
        form_n=form.is_not_null().cast(pl.Float64),
        gun=form.is_in(["SHOTGUN", "EMPTY"]).fill_null(False).cast(pl.Float64),
        pers_n=(per != "").cast(pl.Float64),
        p11=((per != "") & (rb == 1) & (te == 1) & (wr == 3)).cast(pl.Float64),
        heavy=((per != "") & ((rb + te) >= 3)).cast(pl.Float64),
        dpers_n=(dper != "").cast(pl.Float64),
        nickel=((dper != "") & (dbs == 5)).cast(pl.Float64),
        dime=((dper != "") & (dbs >= 6)).cast(pl.Float64),
        db=(c("qb_dropback") == 1).cast(pl.Float64),
        man=(mz == "MAN_COVERAGE").cast(pl.Float64),
        mz_n=mz.is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]).fill_null(False).cast(pl.Float64),
        route=route,
    )
    return j.with_columns(
        ttt_n=((c("db") == 1) & c("time_to_throw").is_not_null()).cast(pl.Float64),
        ttt=pl.when(c("db") == 1).then(c("time_to_throw")).otherwise(None).fill_null(0.0),
        press=((c("db") == 1) & c("was_pressure").cast(pl.Utf8).str.to_lowercase().is_in(["true", "1"])).cast(pl.Float64),
        press_n=((c("db") == 1) & c("was_pressure").is_not_null()).cast(pl.Float64),
        man_db=(c("db") == 1) * c("man"),
        mz_db=(c("db") == 1) * c("mz_n"),
        rt_n=c("route").is_not_null().cast(pl.Float64),
        screen=(c("route") == "SCREEN").fill_null(False).cast(pl.Float64),
        deep=c("route").is_in(DEEP).fill_null(False).cast(pl.Float64),
    )


def on_field(j: pl.DataFrame) -> pl.DataFrame:
    """Per player-game sums of what was around him on the field (participation, 2016 on)."""
    keep = ["game_id", "season", "week"]
    z = {k: pl.lit(0.0) for k in ("dpers_n", "nickel", "dime")}
    o = j.select(*keep, team="posteam", gsis_id=c("offense_players").str.split(";"), **{k: k for k in SUMS if k not in z}, **z)
    d = j.select(*keep, team="defteam", gsis_id=c("defense_players").str.split(";"), **{k: k for k in SUMS})
    x = pl.concat([o, d.select(o.columns)]).explode("gsis_id").filter(c("gsis_id").is_not_null() & (c("gsis_id") != ""))
    return x.group_by("gsis_id", "game_id", "season", "week", "team").agg(*[c(k).sum() for k in SUMS], snaps=pl.len())


def events(j: pl.DataFrame) -> pl.DataFrame:
    """Per player-game sums of what he did: targets, throws, runs, tackles (all and road games
    are split later), plays made."""
    keep = ["game_id", "season", "week"]
    caught = c("complete_pass") == 1
    yac_ok = caught & c("yards_after_catch").is_not_null()
    yacoe_ok = yac_ok & c("xyac_mean_yardage").is_not_null()
    tg = j.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null()).select(
        *keep, gsis_id="receiver_player_id", targets=pl.lit(1.0),
        r_air=c("air_yards").fill_null(0.0), r_air_n=c("air_yards").is_not_null().cast(pl.Float64),
        r_catch=caught.cast(pl.Float64),
        r_yac=pl.when(caught).then(c("yards_after_catch")).otherwise(None).fill_null(0.0), r_yac_n=yac_ok.cast(pl.Float64),
        r_yacoe=pl.when(yacoe_ok).then(c("yards_after_catch") - c("xyac_mean_yardage")).otherwise(0.0), r_yacoe_n=yacoe_ok.cast(pl.Float64),
        r_coe=pl.when(c("cp").is_not_null()).then(caught.cast(pl.Float64) - c("cp")).otherwise(0.0), r_coe_n=c("cp").is_not_null().cast(pl.Float64),
        r_rt_n="rt_n", r_screen="screen", r_deep="deep",
        rec_yds=pl.when(caught).then(c("yards_gained")).otherwise(0.0),
    )  # fmt: skip
    att = (c("pass_attempt") == 1) & (c("sack") == 0)
    qb = j.filter(c("qb_dropback") == 1).select(
        *keep, gsis_id=pl.coalesce("passer_player_id", "rusher_player_id"), dropbacks=pl.lit(1.0),
        scrambles=c("qb_scramble").fill_null(0).cast(pl.Float64), q_epa=c("epa").fill_null(0.0),
        q_ttt="ttt", q_ttt_n="ttt_n", q_press="press", q_press_n="press_n",
        q_air=pl.when(att).then(c("air_yards")).otherwise(None).fill_null(0.0), q_air_n=(att & c("air_yards").is_not_null()).cast(pl.Float64),
        q_yac=pl.when(caught).then(c("yards_after_catch")).otherwise(None).fill_null(0.0), q_yac_n=yac_ok.cast(pl.Float64),
        q_yacoe=pl.when(yacoe_ok).then(c("yards_after_catch") - c("xyac_mean_yardage")).otherwise(0.0), q_yacoe_n=yacoe_ok.cast(pl.Float64),
        q_coe=pl.when((c("sack") == 0) & c("cp").is_not_null()).then(caught.cast(pl.Float64) - c("cp")).otherwise(0.0),
        q_coe_n=((c("sack") == 0) & c("cp").is_not_null() & (c("pass_attempt") == 1)).cast(pl.Float64),
        q_rt_n="rt_n", q_screen="screen", q_deep="deep",
    ).filter(c("gsis_id").is_not_null())  # fmt: skip
    ru = j.filter((c("play_type") == "run") & (c("qb_scramble").fill_null(0) == 0) & c("rusher_player_id").is_not_null()).select(
        *keep, gsis_id="rusher_player_id", carries=pl.lit(1.0), rush_yds=c("yards_gained").fill_null(0.0),
        u_out=(c("run_gap") == "end").fill_null(False).cast(pl.Float64), u_gap_n=c("run_location").is_not_null().cast(pl.Float64),
        u_mid=(c("run_location") == "middle").fill_null(False).cast(pl.Float64),
    )  # fmt: skip
    run = c("play_type") == "run"
    tk = pl.concat([
        j.filter(c(col).is_not_null()).select(
            *keep, gsis_id=c(col), game_home=c("game_id").str.split("_").list.get(3), defteam="defteam",
            tackles=pl.lit(1.0), assisted=pl.lit(a), t_out=(run & (c("run_gap") == "end")).fill_null(False).cast(pl.Float64),
            t_gap_n=(run & c("run_location").is_not_null()).cast(pl.Float64),
            t_mid=(run & (c("run_location") == "middle")).fill_null(False).cast(pl.Float64))
        for col, a in TACKLES
    ])
    road = (c("defteam") != c("game_home")).cast(pl.Float64)
    tk = tk.with_columns(*[(c(k) * road).alias(f"rd_{k}") for k in ("tackles", "assisted", "t_out", "t_mid", "t_gap_n")]).drop("game_home", "defteam")
    mk = pl.concat([
        j.filter(c(col).is_not_null()).select(*keep, gsis_id=c(col), made_front=pl.lit(w if kind == "front" else 0.0), made_cover=pl.lit(w if kind == "cover" else 0.0))
        for col, w, kind in [("sack_player_id", 1.0, "front"), ("half_sack_1_player_id", 0.5, "front"), ("half_sack_2_player_id", 0.5, "front"),
                             ("qb_hit_1_player_id", 1.0, "front"), ("qb_hit_2_player_id", 1.0, "front"),
                             ("tackle_for_loss_1_player_id", 1.0, "front"), ("tackle_for_loss_2_player_id", 1.0, "front"),
                             ("interception_player_id", 1.0, "cover"), ("pass_defense_1_player_id", 1.0, "cover"),
                             ("pass_defense_2_player_id", 1.0, "cover")]
    ])  # fmt: skip
    keys = ["gsis_id", "game_id", "season", "week"]
    out = None
    for f in (tg, qb, ru, tk, mk):
        g = f.group_by(keys).agg(pl.all().exclude(keys).sum())
        out = g if out is None else out.join(g, on=keys, how="full", coalesce=True)
    return out.with_columns(*[c(k).cast(pl.Float64).fill_null(0.0) for k in out.columns if k not in keys])


def team_of_play(j: pl.DataFrame) -> pl.DataFrame:
    """gsis_id, game_id, team: the side he was on, from the plays he is named in (seasons without
    participation)."""
    off = ["receiver_player_id", "passer_player_id", "rusher_player_id"]
    dfn = [x for x in PBP if x.endswith("_player_id") and x not in off]
    parts = [j.select("game_id", gsis_id=c(x), team="posteam") for x in off] + [j.select("game_id", gsis_id=c(x), team="defteam") for x in dfn]
    t = pl.concat(parts).drop_nulls().group_by("gsis_id", "game_id", "team").len()
    return t.sort(["gsis_id", "game_id", "len"], descending=[False, False, True]).unique(["gsis_id", "game_id"], keep="first", maintain_order=True).select("gsis_id", "game_id", "team")


def season_games(season: int) -> pl.DataFrame:
    """One season's player-game sums."""
    from pcf.experts.player_style import expected

    j = plays(season)
    ex = expected.season_expected(season)  # refit on earlier seasons only (W27); empty before 2011
    if ex is None:
        j = j.with_columns(cp=pl.lit(None, pl.Float64), xyac_mean_yardage=pl.lit(None, pl.Float64))
    else:
        j = j.join(ex, on=["game_id", "play_id"], how="left").with_columns(cp=c("cp_refit"), xyac_mean_yardage=c("xyac_refit")).drop("cp_refit", "xyac_refit")
    e = events(j)
    if season >= FIRST_PART and j["offense_players"].null_count() < j.height:
        g = on_field(j).join(e, on=["gsis_id", "game_id", "season", "week"], how="full", coalesce=True)
    else:
        g = e.join(team_of_play(j), on=["gsis_id", "game_id"], how="left")
        for k in (*SUMS, "snaps"):
            g = g.with_columns(pl.lit(0.0).alias(k))
    num = [k for k, v in g.schema.items() if v.is_numeric() and k not in ("season", "week")]
    g = g.with_columns(*[c(k).fill_null(0).cast(pl.Float64) for k in num])
    return g.with_columns(scrim=c("rush_yds") + c("rec_yds"), touch=c("carries") + c("targets"), half=c("week") % 2)


def games(refresh: bool = False) -> pl.DataFrame:
    """Every season's player-game sums (cached per season)."""
    parts = []
    for s in SEASONS:
        f = cache_dir() / f"games_{s}.parquet"
        if refresh or not f.exists():
            season_games(s).write_parquet(f)
        parts.append(pl.read_parquet(f))
    g = pl.concat(parts, how="diagonal_relaxed")
    return g.with_columns(*[c(k).fill_null(0.0) for k, v in g.schema.items() if v == pl.Float64], c("season").cast(pl.Int32), c("week").cast(pl.Int32))


def positions() -> pl.DataFrame:
    """gsis_id, season, group: the position he is rostered at most often that season (ties to the
    alphabetically first), mapped to a position group."""
    out = []
    for s in SEASONS:
        v = Gateway(TableSource(seasons=[s])).view(END_OF_TIME, "retrospective", INPUTS)
        r = v.table("player_game", seasons=[s]).select("gsis_id", "season", "position").drop_nulls()
        n = r.group_by("gsis_id", "season", "position").len().sort(["gsis_id", "len", "position"], descending=[False, True, False])
        out.append(n.unique(["gsis_id", "season"], keep="first", maintain_order=True).select("gsis_id", c("season").cast(pl.Int32), "position"))
    p = pl.concat(out)
    return p.select("gsis_id", "season", group=c("position").replace_strict(GROUP, default=None)).drop_nulls()
