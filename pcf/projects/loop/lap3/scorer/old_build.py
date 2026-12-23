"""Builds the old era's frozen files (`old_v1/`). Run once: `python old_build.py`.

The same tables as `v1/`, 2009-2022, with one difference: nobody knows who was on the field before
2016, so `snaps` holds **every dropback of the team in each game the player played**, not the ones
he was on for. He played a game when the weekly roster lists him active and not inactive for it, or
when play-by-play names him in it (before 2016 the roster's status often says injured reserve for
weeks he played, so the roster alone misses about one game in ten).

targets   2009-2015 rebuilt here, every model fit on earlier seasons only; 2016-2022 from `v1/`.
          Coverage, charting and on-field lists are blank in every season.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import hashlib
import json
import sys

import polars as pl

import build
import core
from pcf.config import get_config
from pcf.data.clean import standard
from pcf.experts.voe import data as vd
from pcf.experts.voe import outcome

c = pl.col
KEY = ["game_id", "play_id"]
FIRST, LAST = 2009, 2022  # the old era's credit seasons are 2009-2015; 2017-2021 train its weights
REBUILD_LAST = 2015
RAW_FIRST = 2003  # 2009's situation model reads six seasons before it
SMOOTH_FIRST = 2006  # air yards, so completion and yards after, start here
# blank in the old world: the model-free columns participation and FTN charting supply
ON_FIELD_ONLY = ["man", "man_centred", "coverage", "catchable", "contested", "dropped", "created_catch",
                 "offense_players", "defense_players"]  # fmt: skip
POSITIONS = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE"}


def _table(name: str, season: int) -> pl.DataFrame:
    return pl.read_parquet(paths.DATA / "tables" / name / f"season={season}" / "data.parquet")


def _plays(season: int) -> pl.DataFrame:
    """VOE's play table for one season, from the tables (its `clean_plays`)."""
    cols = [x for x in vd.PBP if not x.startswith("pcf_")]
    p = _table("play/pbp", season).select(cols).with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32))
    part = paths.DATA / "tables" / "play" / "xyac" / f"season={season}" / "data.parquet"
    if part.exists():
        x = pl.read_parquet(part).select("game_id", c("play_id").cast(pl.Int64), "pcf_cp", "pcf_xyac")
        p = p.join(x, on=KEY, how="left", maintain_order="left")
    else:  # no earlier season to fit on
        p = p.with_columns(pcf_cp=pl.lit(None, pl.Float64), pcf_xyac=pl.lit(None, pl.Float64))
    return vd.clean_plays(p)


def outcomes() -> pl.DataFrame:
    """2009-2015 plays with `epa_over_sit` and `voe_outcome`, by VOE's own two steps: smoothing
    fit on up to six earlier seasons from 2006, the situation model on the six before."""
    plays = pl.concat([_plays(s) for s in range(RAW_FIRST, REBUILD_LAST + 1)], how="diagonal_relaxed")
    flags = sorted(set(outcome.PASS_P + outcome.RUN_P))
    p = plays.with_columns(*[c(x).cast(pl.Float64).fill_null(0.0) for x in flags])
    raw = outcome.situation(p, "epa", FIRST).select(*KEY, epa_over_sit="r_epa")
    early = p.filter(c("season") < SMOOTH_FIRST).with_columns(smoothed=c("epa"))  # never fit on
    sm = pl.concat([early.select(*KEY, "smoothed"), outcome.smooth(p.filter(c("season") >= SMOOTH_FIRST)).select(*KEY, "smoothed")])
    p = p.join(sm, on=KEY, how="left", maintain_order="left")
    smo = outcome.situation(p, "smoothed", FIRST).select(*KEY, voe_outcome="r_smoothed")
    keep = plays.filter(c("season").is_between(FIRST, REBUILD_LAST))
    return keep.join(raw, on=KEY, how="left").join(smo, on=KEY, how="left")


def old_targets(who: pl.DataFrame) -> pl.DataFrame:
    p = outcomes()
    t = p.filter((c("pass") == 1) & c("receiver_player_id").is_not_null() & (c("sack").fill_null(0) == 0))
    t = t.select(
        *KEY, "season", "week", team="posteam", opponent="defteam",
        passer_id="passer_player_id", receiver_id="receiver_player_id",
        complete="complete_pass", interception="interception", yards="yards_gained",
        air_yards="air_yards", yac="yards_after_catch", first_down="first_down", epa="epa",
        pcf_cp="pcf_cp", pcf_xyac="pcf_xyac", down="down", ydstogo="ydstogo",
        yardline_100="yardline_100", goal_to_go="goal_to_go", qtr="qtr",
        half_seconds="half_seconds_remaining", score_diff="score_differential", wp="wp",
        pass_location="pass_location", pass_length="pass_length",
        epa_over_sit="epa_over_sit", voe_outcome="voe_outcome",
    )  # fmt: skip
    rec = who.select(receiver_id="gsis_id", rec_position="position", rec_height="height",
                     rec_weight="weight", rec_forty="forty", rec_draft_slot="draft_slot")  # fmt: skip
    return t.join(rec, on="receiver_id", how="left")


def dropbacks(season: int) -> pl.DataFrame:
    p = _table("play/pbp", season).filter(
        (c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("qb_spike") != 1)
        & (c("two_point_attempt") == 0) & c("posteam").is_not_null() & c("epa").is_not_null()
    )  # fmt: skip
    p = p.with_columns(c("play_id").cast(pl.Int64), c("week").cast(pl.Int32), season=pl.lit(season, pl.Int32),
                       qb=pl.coalesce("passer_id", "passer_player_id", "rusher_player_id"))  # fmt: skip
    p = standard.standard_teams(p, "posteam")
    return p.select("game_id", "play_id", "season", "week", team="posteam", qb="qb",
                    epa="epa", yards=c("yards_gained").fill_null(0.0))  # fmt: skip


def played(season: int) -> pl.DataFrame:
    """gsis_id, season, week, team, position: the games each QB, RB, WR and TE played."""
    root = get_config().zone("raw") / "nflverse" / "weekly_rosters" / f"season={season}"
    w = pl.scan_parquet(root / "*.parquet").filter((c("game_type") == "REG") & c("gsis_id").is_not_null())
    w = w.select("gsis_id", "team", c("week").cast(pl.Int32), "position", "status", abbr="status_description_abbr").collect()
    w = w.with_columns(position=c("position").replace_strict(POSITIONS, default=None)).filter(c("position").is_not_null())
    w = standard.standard_teams(w, "team").unique(["gsis_id", "week", "team"], keep="first", maintain_order=True)
    p = _table("play/pbp", season).filter(c("season_type") == "REG").with_columns(c("week").cast(pl.Int32))
    ids = [x for x in p.columns if x.endswith("player_id") and x != "fantasy_player_id"]
    named = p.unpivot(on=ids, index="week", value_name="gsis_id").select("gsis_id", "week").drop_nulls().unique()
    active = (c("status") == "ACT") & (c("abbr").fill_null("") != "I01")
    got = w.join(named.with_columns(named=pl.lit(True)), on=["gsis_id", "week"], how="left")
    got = got.filter(active | c("named").fill_null(False)).select("gsis_id", "week", "team", "position")
    # a passer, rusher or receiver played for the offense, whatever the roster says
    off = pl.concat([p.select("week", team="posteam", gsis_id=x) for x in ("passer_player_id", "rusher_player_id", "receiver_player_id")])
    off = standard.standard_teams(off.drop_nulls().unique(), "team")
    pos = w.unique("gsis_id", keep="last", maintain_order=True).select("gsis_id", "position")
    extra = off.join(got, on=["gsis_id", "week", "team"], how="anti").join(pos, on="gsis_id")
    both = pl.concat([got, extra.select(got.columns)])
    return both.unique(["gsis_id", "week", "team"]).with_columns(season=pl.lit(season, pl.Int32))


def snaps(drop: pl.DataFrame, games: pl.DataFrame, tg: pl.DataFrame) -> pl.DataFrame:
    s = drop.select("game_id", "play_id", "season", "week", "team").join(games, on=["team", "season", "week"])
    hit = tg.select(*KEY, gsis_id="receiver_id", targeted=pl.lit(1.0))
    s = s.join(hit, on=[*KEY, "gsis_id"], how="left").with_columns(c("targeted").fill_null(0.0))
    return s.select("game_id", "play_id", "season", "week", "team", "gsis_id", "position", "targeted").sort("season", "week", *KEY, "gsis_id")


def depth() -> pl.DataFrame:
    frames = []
    for s in range(FIRST, LAST + 1):
        frames.append(_table("player_game/depth", s).select("gsis_id", "game_id", "depth", "depth_position").with_columns(season=pl.lit(s, pl.Int32)))
    d = pl.concat(frames, how="diagonal_relaxed").filter(c("game_id").str.slice(5, 2) == "01")
    d = d.filter(c("depth_position").is_in(["WR", "TE", "RB", "HB", "FB", "QB"]))
    return d.group_by("gsis_id", "season").agg(depth_rank=c("depth").min()).sort("gsis_id", "season")


def make() -> None:
    d = paths.OLD_BUILD
    if (d / "manifest.json").exists():
        return
    new = core.real_world()
    old = old_targets(new["players"])
    keep = new["targets"].filter(c("season").is_between(REBUILD_LAST + 1, LAST))
    old = old.with_columns([pl.lit(None, keep[x].dtype).alias(x) for x in keep.columns if x not in old.columns])
    old = old.select([c(x).cast(keep[x].dtype) for x in keep.columns])
    tg = pl.concat([old, keep.with_columns([pl.lit(None, keep[x].dtype).alias(x) for x in ON_FIELD_ONLY])])
    tg = tg.sort("season", "week", *KEY)
    drop = pl.concat([dropbacks(s) for s in range(FIRST, LAST + 1)])
    games = pl.concat([played(s) for s in range(FIRST, LAST + 1)])
    files = {"targets": tg, "snaps": snaps(drop, games, tg), "judge/dropbacks": drop, "judge/depth": depth()}
    (d / "judge").mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name, f in files.items():
        assert f["season"].max() <= LAST, name
        path = d / f"{name}.parquet"
        f.write_parquet(path)
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f"{name}: {f.height:,} rows, {f['season'].min()}-{f['season'].max()}")
    (d / "manifest.json").write_text(json.dumps(hashes, indent=1), encoding="utf-8")
    print(f"written to {d}")


if __name__ == "__main__":
    build.build()
    make()
    sys.exit(0)
