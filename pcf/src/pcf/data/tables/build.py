"""Build the tables from the raw nflverse copy (`pcf tables build`), a season at a time.

The builders in `games`, `plays` and `player_game` are pure; this module reads their inputs with
`scan`, standardizes them, and writes the parts.
"""

import time
from collections.abc import Callable, Sequence
from functools import cache
from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.core.log import get_logger
from pcf.data import usage
from pcf.data.clean import standard
from pcf.data.clean.depth_charts import (
    daily_depth_rows,
    depth_labels,
    drop_off_roster,
    weekly_depth_rows,
)
from pcf.data.sources.nflverse import DATASETS, files, scan
from pcf.data.tables import (
    availability,
    catch_expected,
    efficiency,
    leverage,
    opportunity,
    pace,
    touchdowns,
)
from pcf.data.tables.charted import PARTICIPATION_COLUMNS, charted_rows
from pcf.data.tables.charted import PBP_COLUMNS as CHARTED_PBP
from pcf.data.tables.draft import contract_rows, draft_pick_rows
from pcf.data.tables.frames import on_spine
from pcf.data.tables.money import cash_rows, contract_term_rows, read_wire, wire_rows
from pcf.data.tables.games import game_parts, opener_lines, openers_rows, team_game_parts
from pcf.data.tables.player_game import DAILY_CHARTS_FROM, player_game_parts
from pcf.data.tables.player_pace import ON_FIELD_COLUMNS, player_pace_rows, player_season_rows
from pcf.data.tables.plays import play_parts, player_play_parts
from pcf.data.tables.store import read_part, write_parts
from pcf.data.tables.team_season import PARTICIPATION_COLUMNS as SEASON_PARTICIPATION
from pcf.data.tables.team_season import team_season_parts
from pcf.data.tables.tendencies import PBP_COLUMNS, tendency_rows
from pcf.data.timeline import Calendar, calendar, known_at, team_kickoffs

log = get_logger(__name__)


def local_seasons(dataset: str) -> list[int]:
    """Seasons of a dataset in the raw copy."""
    ds = DATASETS[dataset]
    if ds.per_season:
        return sorted({int(ds.match(p.name)["season"]) for p in files(dataset)})
    seasons = scan(dataset).select(pl.col("season").cast(pl.Int32).unique()).collect()
    return sorted(seasons["season"].to_list())


def _season(dataset: str, season: int) -> pl.DataFrame | None:
    """One season of a dataset, or None if the raw copy has none."""
    if season not in local_seasons(dataset):
        return None
    lf = scan(dataset, [season])
    if not DATASETS[dataset].per_season:  # one file for every season (grain-tables#F9)
        lf = lf.filter(pl.col("season").cast(pl.Int32) == season)
    return lf.collect()


def _schedules() -> pl.DataFrame:
    return standard.schedules(scan("schedules").collect())


def depth_labels_for(season: int, cal: Calendar) -> pl.DataFrame | None:
    """A season's depth labels: weekly charts through 2024, daily snapshots from 2025 without the
    players off the 53-man roster (grain-tables#F15)."""
    charts = _season("depth_charts", season)
    if charts is None:
        return None
    if season >= DAILY_CHARTS_FROM:
        kickoffs = team_kickoffs(cal.games.filter(pl.col("season") == season))
        rows = daily_depth_rows(charts, kickoffs)
        rosters = _rosters(season)
        return depth_labels(rows if rosters is None else drop_off_roster(rows, rosters))
    return depth_labels(weekly_depth_rows(charts))


def _rosters(season: int) -> pl.DataFrame | None:
    rosters = _season("weekly_rosters", season)
    return None if rosters is None else standard.weekly_rosters(rosters)


def _players() -> pl.DataFrame:
    return scan("players").select("pfr_id", "gsis_id").collect()


def _ecr() -> tuple[pl.DataFrame | None, pl.DataFrame | None]:
    """The ECR archive and the id map, or (None, None) if either isn't in the raw copy."""
    if not files("ecr_archive") or not files("player_ids"):
        return None, None
    return scan("ecr_archive").collect(), scan("player_ids").collect()


def pbp_with_xpass(season: int) -> pl.DataFrame:
    """The season's play-by-play for the tendencies, with `pcf_xpass` joined from the pace
    models (empty where none can be fit: before 2002)."""
    pbp = scan("pbp", [season]).select(PBP_COLUMNS).collect()
    paced = pace_snaps(season)
    if paced is None:
        return pbp.with_columns(pcf_xpass=pl.lit(None, dtype=pl.Float64))
    rows = paced.select("game_id", "play_id", pcf_xpass="exp_pass")
    return pbp.join(rows, on=["game_id", "play_id"], how="left", maintain_order="left")


def build_games(name: str, seasons: Sequence[int], cal: Calendar, root: Path | None) -> None:
    schedules = _schedules().filter(pl.col("season").is_in(list(seasons)))
    if name == "game":
        parts = game_parts(schedules, cal)
    else:
        stats = scan("team_stats", [s for s in seasons if s in local_seasons("team_stats")])
        # A season of play-by-play at a time, and only the columns the tendencies need
        tendencies = [
            tendency_rows(pbp_with_xpass(s))
            for s in seasons
            if s in local_seasons("pbp")
        ]
        # Defenses' charted choices: seasons with participation
        charted = [
            charted_rows(
                scan("pbp", [s]).select(CHARTED_PBP).collect(),
                scan("participation", [s]).select(PARTICIPATION_COLUMNS).collect(),
            )
            for s in seasons
            if s in local_seasons("pbp") and s in local_seasons("participation")
        ]
        parts = team_game_parts(
            schedules,
            cal,
            stats.collect(),
            pl.concat(tendencies) if tendencies else None,
            pl.concat(charted) if charted else None,
        )
        paced = [pace_snaps(s) for s in seasons]
        paced = [pace.pace_rows(s) for s in paced if s is not None]
        if paced:
            rows = known_at("pbp", pl.concat(paced), cal)  # known when play-by-play is
            spine = parts["schedule"]
            parts["pace"] = on_spine(rows, spine, ["game_id", "team"], "team_game.pace")
        rated = efficiency_part(seasons, cal, parts["schedule"])
        if rated is not None:
            parts["efficiency"] = rated
        opened = openers_part(cal, parts["schedule"])
        if opened is not None:
            parts["openers"] = opened
    write_parts(parts, name, seasons, root)


def _game_lines_path() -> Path:
    return get_config().zone("interim") / "espn_odds" / "game_lines.parquet"


def openers_part(cal: Calendar, spine: pl.DataFrame) -> pl.DataFrame | None:
    """The `team_game.openers` part on `spine`'s games: ESPN's opening lines, already in our data
    from the odds collection (no new source; decision 0042 call 13), known by the start of the
    game's week + 2 days. None without the odds collection's parse or any opener."""
    path = _game_lines_path()
    if not path.exists():
        return None
    rows = openers_rows(opener_lines(pl.read_parquet(path)), spine, cal)
    if rows.is_empty():
        return None
    out = known_at("espn_openers", rows, cal).drop("week")
    return on_spine(out, spine, ["game_id", "team"], "team_game.openers")


def build_openers(seasons: Sequence[int] | None = None, root: Path | None = None) -> None:
    """Only the `team_game.openers` part (td-expert, I118), for `seasons` (default: every season
    with an opener), without rebuilding the rest of team_game."""
    schedules = _schedules()
    cal = calendar(schedules)
    spine = read_part("team_game", "schedule", seasons, root).collect()
    part = openers_part(cal, spine)
    if part is not None:
        chosen = sorted(part["season"].unique().to_list())
        write_parts({"openers": part}, "team_game", chosen, root)


@cache
def _efficiency_plays(season: int) -> pl.DataFrame:
    """A season's rated plays (`efficiency.plays`), kept for the process."""
    return efficiency.plays(scan("pbp", [season]).select(efficiency.PBP_COLUMNS).collect())


def efficiency_season(season: int) -> pl.DataFrame | None:
    """A season's `team_game.efficiency` rows (no known_at yet), from models fit only on earlier
    seasons (cached in the interim zone), or None without play-by-play or enough earlier
    seasons."""
    have = local_seasons("pbp")
    if season not in have:
        return None
    cache_dir = get_config().zone("interim") / "team-efficiency" / "models"
    t = time.time()
    models = efficiency.models_for(season, have, _efficiency_plays, cache_dir)
    if models is None:
        return None
    rated = efficiency.apply_models(_efficiency_plays(season), models)
    out = efficiency.efficiency_rows(rated)
    log.info("efficiency %d: %d team-games in %.0fs", season, out.height, time.time() - t)
    return out


def efficiency_part(
    seasons: Sequence[int], cal: Calendar, spine: pl.DataFrame
) -> pl.DataFrame | None:
    """The `team_game.efficiency` part for `seasons`, known when play-by-play is."""
    rows = [efficiency_season(s) for s in seasons]
    rows = [r for r in rows if r is not None]
    if not rows:
        return None
    out = known_at("pbp", pl.concat(rows), cal)
    return on_spine(out, spine, ["game_id", "team"], "team_game.efficiency")


def build_efficiency(seasons: Sequence[int] | None = None, root: Path | None = None) -> None:
    """Only the `team_game.efficiency` part, for `seasons` (default: every season with
    play-by-play), without rebuilding the rest of team_game."""
    schedules = _schedules()
    cal = calendar(schedules)
    chosen = sorted(s for s in local_seasons("pbp") if seasons is None or s in seasons)
    spine = read_part("team_game", "schedule", chosen, root).collect()
    part = efficiency_part(chosen, cal, spine)
    if part is not None:
        write_parts({"efficiency": part}, "team_game", chosen, root)


@cache
def _snaps(season: int) -> pl.DataFrame:
    """A season's snaps for the pace measures (`pace.snap_rows`), kept for the process."""
    return pace.snap_rows(scan("pbp", [season]).select(pace.PBP_COLUMNS).collect())


def pace_snaps(season: int) -> pl.DataFrame | None:
    """A season's snaps with PCF's expected pass chance and expected gap, from models fit only
    on earlier seasons (cached in the interim zone), or None without play-by-play or enough
    earlier seasons."""
    have = local_seasons("pbp")
    if season not in have:
        return None
    cache_dir = get_config().zone("interim") / "pace" / "expected"
    models = pace.expected_for(season, have, _snaps, cache_dir)
    if models is None:
        return None
    t = time.time()
    out = pace.apply_expected(_snaps(season), models)
    log.info("pace %d: expected values on %d snaps in %.0fs", season, out.height, time.time() - t)
    return out


@cache
def _throws(season: int) -> pl.DataFrame:
    """A season's throws for the expected catch models (`catch_expected.throws`)."""
    pbp = scan("pbp", [season]).select(catch_expected.PBP_COLUMNS).collect()
    return catch_expected.throws(pbp)


def catch_rows(season: int) -> pl.DataFrame | None:
    """A season's `play.xyac` rows (`pcf_xyac`, `pcf_cp`) from models fit only on earlier seasons
    (cached in the interim zone), or None without play-by-play or an earlier season."""
    have = local_seasons("pbp")
    if season not in have:
        return None
    cache_dir = get_config().zone("interim") / "xyac"
    models = catch_expected.fitted_for(season, have, _throws, cache_dir)
    if models is None:
        return None
    return catch_expected.apply_expected(_throws(season), models)


def build_catch(seasons: Sequence[int] | None = None, root: Path | None = None) -> None:
    """Only the `play.xyac` part, for `seasons` (default: every season with play-by-play)."""
    cal = calendar(_schedules())
    have = local_seasons("pbp")
    for season in sorted(s for s in have if seasons is None or s in seasons):
        rows = catch_rows(season)
        if rows is None:
            continue
        spine = read_part("play", "pbp", [season], root).select("game_id", "play_id").collect()
        rows = on_spine(rows, spine, ["game_id", "play_id"], "play.xyac")
        write_parts({"xyac": known_at("pbp", rows, cal)}, "play", [season], root)


def pbp_with_xyac(season: int) -> pl.DataFrame:
    """The season's play-by-play for `opportunity`, with `pcf_xyac` joined (empty where no model
    can be fit)."""
    pbp = scan("pbp", [season]).select(opportunity.PBP_COLUMNS).collect()
    pbp = pbp.with_columns(pl.col("play_id").cast(pl.Int64))
    rows = catch_rows(season)
    if rows is None:
        return pbp.with_columns(pcf_xyac=pl.lit(None, dtype=pl.Float64))
    return pbp.join(
        rows.select("game_id", "play_id", "pcf_xyac"),
        on=["game_id", "play_id"],
        how="left",
        maintain_order="left",
    )


@cache
def _leverage_snaps(season: int) -> pl.DataFrame:
    """A season's snaps for the leverage model (`leverage.snap_rows`), kept for the process."""
    return leverage.snap_rows(scan("pbp", [season]).select(leverage.PBP_COLUMNS).collect())


def leverage_rows(season: int) -> pl.DataFrame | None:
    """A season's `play.leverage` rows from a fit on earlier seasons only (cached in the interim
    zone), or None without play-by-play or enough earlier seasons."""
    have = local_seasons("pbp")
    if season not in have:
        return None
    cache_dir = get_config().zone("interim") / "leverage"
    fitted = leverage.fitted_for(season, have, _leverage_snaps, cache_dir)
    if fitted is None:
        return None
    return leverage.apply(_leverage_snaps(season), fitted)


def build_play(season: int, cal: Calendar, root: Path | None) -> None:
    parts = play_parts(
        _season("pbp", season),
        cal,
        participation=_season("participation", season),
        ftn=_season("ftn_charting", season),
    )
    paced = pace_snaps(season)
    if paced is not None:
        rows = pace.play_rows(paced).with_columns(pl.col("play_id").cast(pl.Int64))
        parts["pace"] = known_at("pbp", rows, cal)  # every snap is a play on the spine
    caught = catch_rows(season)
    if caught is not None:
        parts["xyac"] = known_at("pbp", caught, cal)  # every throw is a play on the spine
    levered = leverage_rows(season)
    if levered is not None:
        parts["leverage"] = known_at("pbp", levered, cal)
    write_parts(parts, "play", [season], root)


def build_team_season(season: int, cal: Calendar, root: Path | None) -> None:
    parts = team_season_parts(
        scan("pbp", [season]).select(CHARTED_PBP).collect(),
        scan("participation", [season]).select(SEASON_PARTICIPATION).collect(),
        cal,
    )
    write_parts(parts, "team_season", [season], root)


def build_player_play(season: int, cal: Calendar, root: Path | None) -> None:
    pbp = scan("pbp", [season]).select(
        "game_id", "play_id", "play_type", "season", "week", "season_type", "posteam", "defteam"
    )
    participation = scan("participation", [season]).select(
        "nflverse_game_id", "play_id", "offense_players", "defense_players"
    )
    parts = player_play_parts(
        pbp.collect(),
        participation.collect(),
        depth_labels_for(season, cal),
        _rosters(season),
        cal,
    )
    write_parts(parts, "player_play", [season], root)


def build_player_game(season: int, cal: Calendar, root: Path | None) -> None:
    players = _players()
    snaps = _season("snap_counts", season)
    stats = _season("player_stats", season)
    ffo = _season("ff_opportunity", season)
    injuries = _season("injuries", season)
    ngs = {k: _season(f"ngs_{k}", season) for k in ("passing", "receiving", "rushing")}
    pfr = {k: _season(f"pfr_week_{k}", season) for k in ("pass", "rush", "rec", "def")}
    ecr, ids = _ecr()
    parts = player_game_parts(
        cal,
        _rosters(season),
        snaps=None if snaps is None else standard.snap_counts(snaps, players),
        stats=None if stats is None else standard.player_stats(stats),
        ff_opportunity=None if ffo is None else standard.ff_opportunity(ffo),
        injuries=None if injuries is None else standard.injuries(injuries),
        labels=depth_labels_for(season, cal),
        ngs={k: df for k, df in ngs.items() if df is not None},
        pfr={k: df for k, df in pfr.items() if df is not None},
        players=players,
        ecr=ecr,
        ids=ids,
    )
    on_field = on_field_pace(season, root)
    if on_field is not None:
        parts["on_field_pace"] = on_spine(
            on_field, parts["roster"], ["gsis_id", "game_id"], "player_game.on_field_pace"
        )
    usage_rows = leverage_usage(season, root)
    if usage_rows is not None:
        parts["leverage_usage"] = on_spine(
            usage_rows, parts["roster"], ["gsis_id", "game_id"], "player_game.leverage_usage"
        )
    write_parts(parts, "player_game", [season], root)
    build_opportunity([season], root)
    build_touchdowns([season], root)


@cache
def _opportunity_chances(season: int) -> pl.DataFrame:
    """A season's chances (`opportunity.chance_rows`), from the raw play-by-play and the saved
    roster part, kept for the process."""
    roster = read_part("player_game", "roster", [season]).select("gsis_id", "game_id", "position")
    return opportunity.chance_rows(pbp_with_xyac(season), roster.collect())


def build_opportunity(seasons: Sequence[int] | None = None, root: Path | None = None) -> None:
    """Only `play.xfp` and `player_game.opportunity` (decision 0041), for `seasons` (default:
    every season with play-by-play and a roster part), without rebuilding anything else. The
    expected models for a season are fit on earlier seasons only and cached in the interim zone."""
    cal = calendar(_schedules())
    have = local_seasons("pbp")
    chosen = sorted(s for s in have if seasons is None or s in seasons)
    cache_dir = get_config().zone("interim") / "opportunity_quality" / "xfp"
    for season in chosen:
        t = time.time()
        try:
            roster = read_part("player_game", "roster", [season], root).collect()
        except (FileNotFoundError, pl.exceptions.ComputeError):
            continue
        pbp = pbp_with_xyac(season)
        fitted = opportunity.fitted_for(season, have, _opportunity_chances, cache_dir)
        chances = opportunity.chance_rows(pbp, roster.select("gsis_id", "game_id", "position"))
        if fitted is None:
            none = pl.lit(None, dtype=pl.Float64)
            empty = [none.alias(f"oq_{p}_exp") for p in ("catch", "yards", "td")]
            plays = chances.with_columns(empty).select(
                "game_id", "play_id", "season", "oq_gsis_id", "oq_kind", "oq_position",
                "oq_catch_exp", "oq_yards_exp", "oq_td_exp", "oq_catch", "oq_yards", "oq_td",
                "oq_yac_oe",
            )  # fmt: skip
        else:
            plays = opportunity.apply(chances, fitted)
        spine = read_part("play", "pbp", [season], root).select("game_id", "play_id").collect()
        plays = on_spine(plays, spine, ["game_id", "play_id"], "play.xfp")
        write_parts({"xfp": known_at("pbp", plays, cal)}, "play", [season], root)
        pg = opportunity.player_game_rows(plays, pbp, roster, fitted is not None)
        write_parts({"opportunity": known_at("pbp", pg, cal)}, "player_game", [season], root)
        log.info("opportunity %d: %d chances in %.0fs", season, plays.height, time.time() - t)


@cache
def _touchdown_chances(season: int) -> pl.DataFrame:
    """A season's chances by anyone (`touchdowns.chance_rows`), kept for the process."""
    pbp = scan("pbp", [season]).select(touchdowns.PBP_COLUMNS).collect()
    roster = read_part("player_game", "roster", [season]).select("gsis_id", "game_id", "position")
    return touchdowns.chance_rows(pbp, roster.collect())


@cache
def _drive_snaps(season: int) -> pl.DataFrame:
    return touchdowns.drive_snaps(scan("pbp", [season]).select(touchdowns.PBP_COLUMNS).collect())


def build_touchdowns(seasons: Sequence[int] | None = None, root: Path | None = None) -> None:
    """Only the touchdown parts (decision 0043): `play.xtd`, `drive.td_chance`,
    `player_game.touchdowns` and `team_game.touchdowns`, for `seasons` (default: every season with
    expected touchdowns, 2012 on). Needs `play.xfp` and the roster part built first. The QB
    carries' and the drive model's fits are cached in the interim zone, per season."""
    cal = calendar(_schedules())
    have = local_seasons("pbp")
    chosen = sorted(
        s for s in have if s >= touchdowns.FIRST_SEASON and (seasons is None or s in seasons)
    )
    folder = get_config().zone("interim") / "td_expert"
    oq_dir = get_config().zone("interim") / "opportunity_quality" / "xfp"
    for season in chosen:
        t = time.time()
        try:
            roster = read_part("player_game", "roster", [season], root).collect()
            xfp = read_part("play", "xfp", [season], root).collect()
        except (FileNotFoundError, pl.exceptions.ComputeError):
            continue
        oq_fit = opportunity.fitted_for(season, have, _opportunity_chances, oq_dir)
        qb_fit = touchdowns.cached_fit(
            season, have, touchdowns.FIRST_FIT, _touchdown_chances, touchdowns.fit_qb_carry,
            folder / "qb_carry" / f"season={season}" / "fit.pkl", "qb carries",
        )  # fmt: skip
        drive_fit = touchdowns.cached_fit(
            season, have, touchdowns.FIRST_DRIVE_FIT, _drive_snaps, touchdowns.fit_drive,
            folder / "drive" / f"season={season}" / "fit.pkl", "drive model",
        )  # fmt: skip
        if oq_fit is None or qb_fit is None or drive_fit is None:
            continue
        pbp = scan("pbp", [season]).select(touchdowns.PBP_COLUMNS).collect()
        chances = touchdowns.chance_rows(pbp, roster.select("gsis_id", "game_id", "position"))
        plays = touchdowns.expected(chances, xfp, qb_fit, oq_fit)
        spine = read_part("play", "pbp", [season], root).select("game_id", "play_id").collect()
        plays = on_spine(plays, spine, ["game_id", "play_id"], "play.xtd")
        write_parts({"xtd": known_at("pbp", plays, cal)}, "play", [season], root)
        drives = touchdowns.drive_rows(touchdowns.drive_snaps(pbp), drive_fit)
        d_spine = read_part("drive", "summary", [season], root).select(
            "game_id", "fixed_drive"
        ).collect()
        drives = on_spine(drives, d_spine, ["game_id", "fixed_drive"], "drive.td_chance")
        write_parts({"td_chance": known_at("pbp", drives, cal)}, "drive", [season], root)
        pg = touchdowns.player_game_rows(plays, roster)
        write_parts({"touchdowns": known_at("pbp", pg, cal)}, "player_game", [season], root)
        tg = touchdowns.team_game_rows(plays, drives, pbp)
        t_spine = read_part("team_game", "schedule", [season], root).select(
            "game_id", "team"
        ).collect()
        tg = on_spine(tg, t_spine, ["game_id", "team"], "team_game.touchdowns")
        write_parts({"touchdowns": known_at("pbp", tg, cal)}, "team_game", [season], root)
        log.info("touchdowns %d: %d chances, %d drives in %.0fs", season, plays.height,
                 drives.height, time.time() - t)  # fmt: skip


def _variant_dir(variant: str) -> Path:
    return get_config().zone("interim") / "opportunity_quality" / f"xfp_{variant}"


def build_opportunity_variant(variant: str, seasons: Sequence[int] | None = None) -> None:
    """`play.xfp` and `player_game.opportunity` from another set of expected models
    (`opportunity.VARIANT_INPUTS`, e.g. "position" for I100), fit on earlier seasons only like
    the table's, saved in the interim zone (`read_opportunity_variant`), never as table parts."""
    have = local_seasons("pbp")
    chosen = sorted(s for s in have if seasons is None or s in seasons)
    folder = _variant_dir(variant)
    for season in chosen:
        t = time.time()
        try:
            roster = read_part("player_game", "roster", [season]).collect()
        except (FileNotFoundError, pl.exceptions.ComputeError):
            continue
        fitted = opportunity.fitted_for(season, have, _opportunity_chances, folder, variant)
        if fitted is None:
            continue
        pbp = pbp_with_xyac(season)
        chances = opportunity.chance_rows(pbp, roster.select("gsis_id", "game_id", "position"))
        plays = opportunity.apply(chances, fitted)
        pg = opportunity.player_game_rows(plays, pbp, roster, True)
        for name, frame in (("play", plays), ("player_game", pg)):
            path = folder / name / f"season={season}.parquet"
            path.parent.mkdir(parents=True, exist_ok=True)
            frame.write_parquet(path)
        log.info("opportunity %s %d: %d chances in %.0fs", variant, season, plays.height,
                 time.time() - t)  # fmt: skip


def read_opportunity_variant(variant: str) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The saved `build_opportunity_variant` rows: (plays, player-games), every season built."""
    folder = _variant_dir(variant)
    return tuple(
        pl.read_parquet(sorted((folder / name).glob("season=*.parquet")))
        for name in ("play", "player_game")
    )  # type: ignore[return-value]


def leverage_usage(season: int, root: Path | None) -> pl.DataFrame | None:
    """Each player-game's usage weighted by the stakes (`pcf.data.usage`), from the saved `play`
    and `player_play` parts (built first: TABLE_ORDER). None without them (participation starts
    in 2016 and comes after the season)."""
    try:
        on = read_part("player_play", "on_field", [season], root).select(
            "game_id", "play_id", "season", "side", "team", "gsis_id", "known_at"
        )
        lev = read_part("play", "leverage", [season], root).select(
            "game_id", "play_id", "leverage", "high_stakes"
        )
        paced = read_part("play", "pace", [season], root).select("game_id", "play_id", "pcf_xpass")
        plays = lev.join(paced, on=["game_id", "play_id"], how="left").collect()
        on = on.collect()
    except (FileNotFoundError, pl.exceptions.ComputeError):
        return None
    if plays.is_empty() or on.is_empty():
        return None
    return usage.part_rows(on, usage.plays(plays))


def on_field_pace(season: int, root: Path | None) -> pl.DataFrame | None:
    """Each player's team rates on and off the field (`player_pace`), from the saved `play` and
    `player_play` parts, so those tables are built first (TABLE_ORDER). None without them."""
    try:
        on = read_part("player_play", "on_field", [season], root).select(ON_FIELD_COLUMNS)
        paced = read_part("play", "pace", [season], root).select(
            "game_id", "play_id", "pcf_pass_oe", "pace_oe"
        )
        pbp = read_part("play", "pbp", [season], root).select("game_id", "play_id", "posteam")
        pers = read_part("play", "participation", [season], root).select(
            "game_id", "play_id", "offense_personnel"
        )
        plays = (
            paced.join(pbp, on=["game_id", "play_id"])
            .join(pers, on=["game_id", "play_id"], how="left")
            .collect()
        )
        on = on.collect()
    except (FileNotFoundError, pl.exceptions.ComputeError):
        return None
    if plays.is_empty() or on.is_empty():
        return None
    plays = standard.standard_teams(plays, "posteam")
    return player_pace_rows(plays, on)


def build_player_season(season: int, cal: Calendar, root: Path | None) -> None:
    """`player_season.on_field_pace` from the saved `player_game` parts (built first)."""
    try:
        games = read_part("player_game", "on_field_pace", [season], root).collect()
        roster = (
            read_part("player_game", "roster", [season], root)
            .select("gsis_id", "game_id", "team", "position")
            .collect()
        )
    except FileNotFoundError:
        return
    if games.is_empty():
        return
    rows = player_season_rows(games, roster, cal.games.select("game_id", "kickoff"))
    write_parts({"on_field_pace": rows}, "player_season", [season], root)


Builder = Callable[[int, Calendar, Path | None], None]
# Each table: the dataset that decides its seasons, and its builder (per season, or all at once).
def build_roster_week(season: int, cal: Calendar, root: Path | None) -> None:
    """`roster_week.status` (2016 on) and `player_game.injured` (2013 on) for one season
    (availability, decision 0047). Needs `player_game`'s roster part built first (TABLE_ORDER)."""
    from pcf.data.tables.frames import team_games

    if season >= availability.FIRST_SEASON:
        rosters = _rosters(season)
        if rosters is not None:
            rows = availability.roster_week_rows(
                known_at("weekly_rosters", rosters, cal), team_games(cal.games)
            )
            write_parts({"status": rows}, "roster_week", [season], root)
    if season < availability.FIRST_INJURED or season not in local_seasons("pbp"):
        return
    try:
        roster = read_part("player_game", "roster", [season], root).collect()
    except (FileNotFoundError, pl.exceptions.ComputeError):
        return
    pbp = scan("pbp", [season]).select(availability.PBP_COLUMNS).collect()
    pbp = pbp.with_columns(pl.col("season").cast(pl.Int32), pl.col("play_id").cast(pl.Int64))
    hurt = on_spine(
        availability.injured_rows(pbp, roster), roster, ["gsis_id", "game_id"],
        "player_game.injured",
    )  # fmt: skip
    write_parts({"injured": known_at("pbp", hurt, cal)}, "player_game", [season], root)


PER_SEASON: dict[str, tuple[str, Builder]] = {
    "team_season": ("participation", build_team_season),
    "play": ("pbp", build_play),
    "player_play": ("participation", build_player_play),
    "player_game": ("weekly_rosters", build_player_game),
    "player_season": ("participation", build_player_season),
    "roster_week": ("weekly_rosters", build_roster_week),
}
def build_draft_pick(seasons: Sequence[int], cal: Calendar, root: Path | None) -> None:
    rows = draft_pick_rows(scan("draft_picks").collect(), cal)
    write_parts({"pick": rows.filter(pl.col("season").is_in(list(seasons)))}, "draft_pick",
                seasons, root)  # fmt: skip


def build_contract(seasons: Sequence[int], cal: Calendar, root: Path | None) -> None:
    raw = scan("contracts").collect()
    rows = contract_rows(raw, cal)
    terms = contract_term_rows(raw, cal)
    wanted = pl.col("season").is_in(list(seasons))
    write_parts({"signed": rows.filter(wanted), "terms": terms.filter(wanted)}, "contract",
                seasons, root)  # fmt: skip


def build_cap_year(seasons: Sequence[int], cal: Calendar, root: Path | None) -> None:
    rows = cash_rows(scan("contracts").collect(), cal)
    write_parts({"cash": rows.filter(pl.col("season").is_in(list(seasons)))}, "cap_year",
                seasons, root)  # fmt: skip


def build_transaction(seasons: Sequence[int] | None, cal: Calendar, root: Path | None) -> None:
    rows = wire_rows(read_wire(), cal)
    chosen = sorted(s for s in rows["season"].unique() if seasons is None or s in seasons)
    write_parts({"wire": rows.filter(pl.col("season").is_in(chosen))}, "transaction",
                chosen, root)  # fmt: skip


# One file for every season: the dataset, its season column, and a builder for all seasons at once
ONE_FILE = {
    "draft_pick": ("draft_picks", "season", build_draft_pick),
    "contract": ("contracts", "year_signed", build_contract),
    "cap_year": ("contracts", "year_signed", build_cap_year),
}
ALL_SEASONS = {"game", "team_game"}
TABLE_ORDER = [
    "game", "team_game", "team_season", "play", "player_play", "player_game", "player_season",
    "roster_week", "draft_pick", "contract", "cap_year", "transaction",
]  # fmt: skip


def build(
    names: Sequence[str] | None = None,
    seasons: Sequence[int] | None = None,
    root: Path | None = None,
) -> None:
    """Build tables (default: all) for `seasons` (default: every season their source has).

    Each table's tags (`pcf.data.tags`) are rebuilt right after it; `play` also builds `drive`.
    """
    from pcf.data.tags import build_tags

    names = list(names or TABLE_ORDER)
    unknown = set(names) - set(TABLE_ORDER)
    if unknown:
        raise ValueError(f"no tables {sorted(unknown)}. Tables: {', '.join(TABLE_ORDER)}")
    schedules = _schedules()
    cal = calendar(schedules)
    for name in names:
        if name == "transaction":
            build_transaction(seasons, cal, root)
            continue
        if name in ONE_FILE:
            dataset, column, builder = ONE_FILE[name]
            found = scan(dataset).select(pl.col(column).cast(pl.Int32).unique()).collect()
            chosen = sorted(
                s for s in found[column].drop_nulls() if s > 0
                and (seasons is None or s in seasons)
            )  # fmt: skip
            builder(chosen, cal, root)
            log.info("%s: %d seasons built", name, len(chosen))
            continue
        source = "schedules" if name in ALL_SEASONS else PER_SEASON[name][0]
        have = (
            schedules["season"].unique().to_list()
            if source == "schedules"
            else local_seasons(source)
        )
        chosen = sorted(s for s in have if seasons is None or s in seasons)
        started = time.time()
        if name in ALL_SEASONS:
            build_games(name, chosen, cal, root)
        else:
            for season in chosen:
                t = time.time()
                PER_SEASON[name][1](season, cal, root)
                log.info("%s %d built in %.0fs", name, season, time.time() - t)
        build_tags(name, chosen, root)
        log.info("%s: %d seasons built in %.0fs", name, len(chosen), time.time() - started)
