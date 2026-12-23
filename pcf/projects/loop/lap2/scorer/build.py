"""Builds the scorer's frozen files (once; `score.py` calls it if they're missing).

    python build.py            reproduce F347, then freeze the search, gate and line folders
    python build.py --force    rebuild

Each stage folder under data/interim/loop_lap2/ holds the tables a try may read (cut to the
stage's last season), the opponent's features and outcomes (the scorer's alone) and a manifest
of hashes. The sources are only read. See DATA_DICTIONARY.md for every column.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import argparse
import hashlib
import json
import sys

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B
from pcf.config import get_config

c = pl.col
F347 = {"gain": 1.36, "lo": 1.14, "hi": 1.58}  # player-opportunity RESULTS.md, F347
VOLUME = "opp_volume_targets"  # the shipped volume forecast on the opponent's side
# pinned expert histories the data tables come from (projects/registry.yaml)
LINE_PLAY = "line-play/in_season/bfc3af4e70a144eeb4364f4c3dcb7414/history.parquet"
QB_TALENT = "qb-talent/talent/cfa68589a8f64f238f565524d81c34f5/history.parquet"
PRESSURE = "context-live/ebe22dcf35504a4cb20176e9ef56736d/back_situation.parquet"

PLAY_COLUMNS = [
    "game_id", "play_id", "season_type", "week", "posteam", "defteam", "home_team", "away_team",
    "drive", "qtr", "down", "ydstogo", "yardline_100", "game_seconds_remaining",
    "half_seconds_remaining", "score_differential", "wp", "play_type", "yards_gained", "shotgun",
    "no_huddle", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike", "pass_attempt",
    "rush_attempt", "complete_pass", "incomplete_pass", "interception", "sack", "qb_hit",
    "touchdown", "pass_touchdown", "rush_touchdown", "fumble_lost", "first_down", "penalty",
    "two_point_attempt", "air_yards", "yards_after_catch", "pass_length", "pass_location",
    "run_location", "run_gap", "epa", "qb_epa", "success", "cp", "cpoe", "xyac_mean_yardage",
    "xpass", "pass_oe", "passer_player_id", "receiver_player_id", "rusher_player_id",
    "receiving_yards", "rushing_yards", "passing_yards",
]  # fmt: skip
STAT_COLUMNS = [
    "gsis_id", "game_id", "season", "completions", "attempts", "passing_yards", "passing_tds",
    "passing_interceptions", "sacks_suffered", "passing_air_yards", "passing_epa", "passing_cpoe",
    "carries", "rushing_yards", "rushing_tds", "rushing_epa", "receptions", "targets",
    "receiving_yards", "receiving_tds", "receiving_air_yards", "receiving_yards_after_catch",
    "receiving_epa", "target_share", "air_yards_share", "wopr", "racr",
]  # fmt: skip
ROSTER_COLUMNS = [
    "gsis_id", "game_id", "season", "week", "team", "opponent", "position", "birth_date",
    "height", "weight", "years_exp", "entry_year", "rookie_year", "draft_number",
]  # fmt: skip
NGS_REC = [
    "ngs_rec_avg_cushion", "ngs_rec_avg_separation", "ngs_rec_avg_intended_air_yards",
    "ngs_rec_percent_share_of_intended_air_yards", "ngs_rec_receptions", "ngs_rec_targets",
    "ngs_rec_catch_percentage", "ngs_rec_yards", "ngs_rec_avg_yac", "ngs_rec_avg_expected_yac",
    "ngs_rec_avg_yac_above_expectation",
]  # fmt: skip
NGS_PASS = [
    "ngs_pass_avg_time_to_throw", "ngs_pass_avg_completed_air_yards",
    "ngs_pass_avg_intended_air_yards", "ngs_pass_avg_air_yards_to_sticks",
    "ngs_pass_aggressiveness", "ngs_pass_attempts",
    "ngs_pass_completion_percentage_above_expectation",
]  # fmt: skip

# table -> when its rows are known (the look-ahead check cuts by this)
#   pre:   before kickoff of its week        (kept for weeks up to the cut)
#   post:  after its game                    (kept for weeks before the cut)
#   after: after its season                  (kept for seasons before the cut's)
CLASSES = {
    "rows": "pre", "schedule": "pre", "pregame": "pre", "injuries": "pre", "depth": "pre",
    "roster": "pre", "line_ratings": "pre",
    "plays": "post", "snaps": "post", "stats": "post", "ngs": "post", "qb_games": "post",
    "pressure": "post", "qb_talent": "post",
    "participation": "after", "ngs_season": "after",
}  # fmt: skip


def _years(table: str, last: int) -> list[str]:
    root = paths.DATA / "tables" / table
    out = []
    for s in range(paths.FIRST_DATA, last + 1):
        p = root / f"season={s}" / "data.parquet"
        if p.exists():
            out.append(str(p))
    return out


def _read(table: str, last: int, columns: list[str] | None = None) -> pl.DataFrame:
    frames = []
    for p in _years(table, last):
        d = pl.read_parquet(p)
        if columns is not None:
            d = d.select([x for x in columns if x in d.columns])
        if "season" not in d.columns:
            d = d.with_columns(season=pl.lit(int(p.split("season=")[1][:4]), pl.Int32))
        frames.append(d)
    return pl.concat(frames, how="diagonal_relaxed")


def _games(last: int) -> pl.DataFrame:
    s = _read("game/schedule", last).with_columns(gw=(c("season") * 100 + c("week")).cast(pl.Int64))
    return s.select(
        "game_id", "season", "week", "gw", "game_type", "kickoff", "home_team", "away_team",
        "home_rest", "away_rest", "roof", "surface", "div_game", "location",
    )  # fmt: skip


def _dated(d: pl.DataFrame, games: pl.DataFrame) -> pl.DataFrame:
    """Adds gw (season*100+week) from the game."""
    return d.join(games.select("game_id", "gw"), on="game_id", how="inner")


def _before_kickoff(d: pl.DataFrame, games: pl.DataFrame, stamp: str) -> pl.DataFrame:
    return (
        d.join(games.select("game_id", "gw", "kickoff"), on="game_id", how="inner")
        .filter(c(stamp) < c("kickoff"))
        .drop("kickoff", stamp)
    )


def _history(path: str, keys: list[str], games: pl.DataFrame, quantities=None) -> pl.DataFrame:
    """A saved walk-forward history, one column a quantity, made before kickoff."""
    h = pl.read_parquet(paths.DATA / "outputs" / path)
    h = h.filter(c("game_id").is_in(games["game_id"].implode()))
    if quantities:
        h = h.filter(c("quantity").is_in(quantities))
    if h.filter(c("train_end") > c("as_of")).height:
        raise SystemExit(f"STOP: {path} holds a row whose model was trained after its as_of")
    # an expert's forecast is stamped at kickoff itself: as_of = the data it saw ends there
    h = h.join(games.select("game_id", "gw", "kickoff"), on="game_id", how="inner")
    h = h.filter(c("as_of") <= c("kickoff")).select(*keys, "gw", "quantity", "mean")
    return h.pivot(on="quantity", index=[*keys, "gw"], values="mean", aggregate_function="last")


def tables(last: int) -> dict[str, pl.DataFrame]:
    """Every table a try may read, holding seasons up to `last`."""
    games = _games(last)
    out: dict[str, pl.DataFrame] = {"schedule": games.drop("kickoff")}
    plays = []
    for p in _years("play/pbp", last):
        d = pl.read_parquet(p)
        plays.append(d.select([x for x in PLAY_COLUMNS if x in d.columns]))
    plays = pl.concat(plays, how="diagonal_relaxed")
    out["plays"] = plays.join(games.select("game_id", "season", "gw"), on="game_id", how="inner")

    drop = out["plays"].filter((c("qb_dropback") == 1) & (c("two_point_attempt").fill_null(0) == 0))
    drop = drop.with_columns(gsis_id=pl.coalesce("passer_player_id", "rusher_player_id"))
    att = (c("pass_attempt") == 1) & (c("sack") == 0)
    out["qb_games"] = drop.group_by("gsis_id", "game_id", "season", "gw", team="posteam").agg(
        dropbacks=pl.len(), sacks=c("sack").sum(), scrambles=c("qb_scramble").sum(),
        hits=c("qb_hit").sum(), attempts=att.sum(), air_yards=c("air_yards").filter(att).sum(),
        adot=c("air_yards").filter(att).mean(), deep_attempts=(att & (c("air_yards") >= 20)).sum(),
    )  # fmt: skip

    out["snaps"] = _dated(_read("player_game/snaps", last).drop("known_at"), games)
    out["stats"] = _dated(_read("player_game/stats", last, STAT_COLUMNS), games)
    ngs = _read("player_game/ngs", last, ["gsis_id", "game_id", "season", *NGS_REC, *NGS_PASS])
    out["ngs"] = _dated(ngs.filter(c("game_id").is_not_null()), games)
    raw = pl.read_parquet(paths.DATA / "raw" / "nflverse" / "ngs_receiving" / "ngs_receiving.parquet")
    out["ngs_season"] = raw.filter((c("week") == 0) & (c("season") <= last)).select(
        gsis_id="player_gsis_id", season="season", avg_cushion="avg_cushion",
        avg_separation="avg_separation", avg_intended_air_yards="avg_intended_air_yards",
        share_of_intended_air_yards="percent_share_of_intended_air_yards", targets="targets",
        receptions="receptions", yards="yards", avg_yac_above_expectation="avg_yac_above_expectation",
    )  # fmt: skip
    part = []
    for p in _years("play/participation", last):
        d = pl.read_parquet(p)
        keep = ["game_id", "play_id", "possession_team", "offense_formation", "offense_personnel",
                "defenders_in_box", "defense_personnel", "number_of_pass_rushers", "offense_players",
                "defense_players", "time_to_throw", "was_pressure", "route",
                "defense_man_zone_type", "defense_coverage_type", "season"]  # fmt: skip
        part.append(d.select([x for x in keep if x in d.columns]))
    out["participation"] = pl.concat(part, how="diagonal_relaxed")

    pr = pl.read_parquet(paths.DATA / "outputs" / PRESSURE).filter(c("season") <= last)
    pr = pr.pivot(on="quantity", index=["game_id", "play_id", "season"], values="mean",
                  aggregate_function="last")  # fmt: skip
    out["pressure"] = _dated(pr, games)
    out["qb_talent"] = _history(QB_TALENT, ["gsis_id", "game_id"], games)
    out["line_ratings"] = _history(LINE_PLAY, ["game_id", "team"], games)

    pre = _read("team_game/pregame", last).filter(c("game_id").is_in(games["game_id"].implode()))
    out["pregame"] = _dated(
        pre.select("game_id", "team", "season", "spread", "total_line", "moneyline", "qb_id", "coach"),
        games,
    )
    inj = _read("player_game/injury", last).select(
        "gsis_id", "game_id", "season", "report_primary_injury", "report_status",
        "practice_primary_injury", "practice_status", "known_at",
    )  # fmt: skip
    out["injuries"] = _before_kickoff(inj, games, "known_at")
    depth = _read("player_game/depth", last).select(
        "gsis_id", "game_id", "season", "depth", "depth_position", "weeks_listed", "known_at"
    )
    out["depth"] = _before_kickoff(depth, games, "known_at")
    out["roster"] = _dated(_read("player_game/roster", last, ROSTER_COLUMNS), games)
    return out


def volume_forecast() -> pl.DataFrame:
    """The shipped volume forecast (player-opportunity rung 2, Saturday form, targets times the
    chance of a snap), walk-forward for 2016-2024: F347's input."""
    cache = get_config().zone("interim") / "player-opportunity-build"
    d = pl.read_parquet(cache / "rows_hat.parquet")
    picks = json.loads((cache / "picks.json").read_text(encoding="utf-8"))["rung1"]["2019"]
    late = B.rung_preds(d, 1, picks["targets"], list(range(2017, 2025)), 2016, team="_sat")
    early = B.rung_preds(d, 1, picks["targets"], [2016], 2014, team="_sat")
    pred = pl.concat([early, late]).select(*B.KEYS, "targets_pred")
    p = d.select(*B.KEYS, p_use=c("p_snap").fill_null(c("p_si")))
    return p.join(pred, on=B.KEYS).select(*B.KEYS, (c("targets_pred") * c("p_use")).alias(VOLUME))


def reproduce_f347(board: Y.Board, volume: pl.DataFrame) -> dict:
    """F347 on its own seasons (2019-2024, the yardstick's squared-error share, weeks resampled)."""
    r = Y.score_input(board, volume, "volume", beside=("participation",), copies=19, seed=get_config().seed)
    got = {"gain": 100 * r["alone"], "lo": 100 * r["alone_lo"], "hi": 100 * r["alone_hi"],
           "copies_max": 100 * r["copies_max"]}  # fmt: skip
    print(f"F347: recorded +{F347['gain']}% (+{F347['lo']} to +{F347['hi']}); "
          f"now {got['gain']:+.2f}% ({got['lo']:+.2f} to {got['hi']:+.2f}), best of 19 copies {got['copies_max']:+.3f}%")
    if any(abs(got[k] - F347[k]) > 0.015 for k in F347):
        raise SystemExit("STOP: F347 does not reproduce. Report this; do not build on it.")
    return got


def _rows_of(features: pl.DataFrame, games: pl.DataFrame) -> pl.DataFrame:
    opp = pl.concat([
        games.select("game_id", team="home_team", opponent="away_team"),
        games.select("game_id", team="away_team", opponent="home_team"),
    ])  # fmt: skip
    return (
        features.select("gsis_id", "game_id", "season", "week", "team", "position")
        .join(opp, on=["game_id", "team"], how="left")
        .with_columns(gw=(c("season") * 100 + c("week")).cast(pl.Int64))
    )


def _write(folder, frames: dict[str, pl.DataFrame], meta: dict) -> None:
    empty = [name for name, frame in frames.items() if not frame.height]
    if empty:
        raise SystemExit(f"STOP: no rows in {empty} for {folder.name}")
    folder.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, frame in frames.items():
        frame.write_parquet(folder / f"{name}.parquet")
        files[name] = hashlib.sha256((folder / f"{name}.parquet").read_bytes()).hexdigest()
    (folder / "manifest.json").write_text(json.dumps(meta | {"files": files}, indent=1), encoding="utf-8")


def freeze() -> None:
    board = Y.load_board("receiving", "next")
    volume = volume_forecast()
    f347 = reproduce_f347(board, volume)
    features = board.features.join(volume, on=board.keys, how="left")
    if features["season"].max() >= paths.BLOCKED:
        raise SystemExit("the board holds a blocked season")
    features = features.with_columns(c(VOLUME).fill_null(c(VOLUME).median()))
    outcomes = board.outcomes
    for stage, spec in paths.STAGES.items():
        last = spec["last"]
        t = tables(last)
        # the last season's after-season files could never be used by any of the stage's rows
        for name in ("participation", "ngs_season"):
            t[name] = t[name].filter(c("season") < last)
        feats = features.filter(c("season") <= last)
        oc = outcomes.join(feats.select("gsis_id", "game_id"), on=["gsis_id", "game_id"], how="semi")
        t["rows"] = _rows_of(feats, _games(last))
        # who played (a stats line or an offensive snap): only for the coverage printout
        took = pl.concat([
            t["stats"].select("gsis_id", "game_id"),
            t["snaps"].filter(c("offense_snaps") > 0).select("gsis_id", "game_id"),
        ]).unique()  # fmt: skip
        _write(paths.HOME / stage, {**t, "features": feats, "outcomes": oc, "played": took},
               {"stage": stage, "last": last, "f347": f347})  # fmt: skip
        print(f"{stage}: {feats.height:,} rows, seasons {feats['season'].min()}-{feats['season'].max()}")
    freeze_line(features, outcomes, f347)


def freeze_line(features: pl.DataFrame, outcomes: pl.DataFrame, f347: dict) -> None:
    """The line check's folder: the closing receiving-yards lines of 2024 and 2025 weeks 1-13
    (scrimmage 1's frozen files), the tables to 2025 week 13, and the opponent through 2024."""
    lap1 = paths.DATA / "interim" / "loop_lap1" / "gate"
    lines = pl.read_parquet(lap1 / "lines.parquet").filter(c("stat") == "receiving_yards")
    oc = pl.read_parquet(lap1 / "outcomes.parquet").filter(c("stat") == "receiving_yards")
    last_gw = paths.LINE_SEASON * 100 + paths.LINE_LAST_WEEK
    lines = lines.filter(c("gw") <= last_gw).join(
        oc.select("gsis_id", "game_id", "y", "void", "push", "over"), on=["gsis_id", "game_id"]
    ).filter(~c("void") & ~c("push") & c("pos").is_in(["WR", "TE", "RB"]))  # fmt: skip
    t = tables(paths.LINE_SEASON)
    games = _games(paths.LINE_SEASON)
    for name, frame in t.items():  # nothing past week 13 of 2025
        if "gw" in frame.columns:
            t[name] = frame.filter(c("gw") <= last_gw)
    for name in ("participation", "ngs_season"):  # 2025's season files are never usable
        t[name] = t[name].filter(c("season") < paths.LINE_SEASON)
    # line players who aren't on the board (all of 2025's, and a few of 2024's) still need rows
    extra = lines.join(features.select("gsis_id", "game_id"), on=["gsis_id", "game_id"], how="anti").select(
        "gsis_id", "game_id", "season", "week", "team", position="pos"
    )
    both = pl.concat([features.select(extra.columns), extra], how="vertical_relaxed")
    t["rows"] = _rows_of(both, games)
    t["lines"] = lines.select("gsis_id", "game_id", "season", "week", "gw", "team", "pos", "close", "y", "over")
    _write(paths.HOME / "line", {**t, "features": features, "outcomes": outcomes},
           {"stage": "line", "last": paths.LINE_SEASON, "last_gw": last_gw, "f347": f347})  # fmt: skip
    print(f"line: {lines.height:,} receiving-yards lines, {lines['gw'].min()}-{lines['gw'].max()}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    if not a.force and all((paths.HOME / s / "manifest.json").exists() for s in (*paths.STAGES, "line")):
        print(f"already built in {paths.HOME} (--force rebuilds)")
        return 0
    freeze()
    return 0


if __name__ == "__main__":
    sys.exit(main())
