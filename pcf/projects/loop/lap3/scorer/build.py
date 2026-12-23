"""Builds the frozen files the scorer reads, 2016-2024 (never 2025). Run once: `python build.py`.

targets   one row a pass with a named receiver (regular season, no two-point tries)
snaps     one row a player (QB, RB, WR, TE) on the field for a dropback
players   one row a player: size, forty, draft slot
judge/    what only the judges read: every dropback's outcome, week-1 depth ranks, VOE's values
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import hashlib
import json
import sys

import polars as pl

from pcf.config import get_config

c = pl.col
FIRST, LAST = paths.FIRST, paths.LAST
SEASONS = list(range(FIRST, LAST + 1))
VOE_RUN = "voe/1ac8bb36ae324e7fb24a2ab84b54a9e6/history.parquet"
SKILL = ["QB", "RB", "WR", "TE"]
KEY = ["game_id", "play_id"]


def table(name: str, cols: list[str] | None = None) -> pl.DataFrame:
    root = paths.DATA / "tables" / name
    frames = []
    for s in SEASONS:
        f = root / f"season={s}" / "data.parquet"
        if f.exists():
            lf = pl.scan_parquet(f)
            frames.append((lf.select(cols) if cols else lf).collect().with_columns(season=pl.lit(s, pl.Int32)))
    return pl.concat(frames, how="diagonal_relaxed")


def voe(name: str) -> pl.DataFrame:
    return pl.scan_parquet(paths.DATA / "interim" / "voe" / f"{name}.parquet")


def players() -> pl.DataFrame:
    raw = get_config().zone("raw") / "nflverse"
    p = (
        pl.scan_parquet(raw / "players" / "players.parquet")
        .filter(c("rookie_season").fill_null(0) <= LAST)
        .select("gsis_id", "pfr_id", name="display_name", position="position",
                height="height", weight="weight", birth_date="birth_date", draft_slot="draft_pick")
        .filter(c("gsis_id").is_not_null())
        .collect()
        .unique("gsis_id", keep="first", maintain_order=True)
    )  # fmt: skip
    combine = (
        pl.scan_parquet(raw / "combine" / "combine.parquet")
        .filter((c("season") <= LAST) & c("pfr_id").is_not_null() & c("forty").is_not_null())
        .select("pfr_id", "forty")
        .collect()
        .unique("pfr_id", keep="first", maintain_order=True)
    )
    return p.join(combine, on="pfr_id", how="left").drop("pfr_id").sort("gsis_id")


def on_field() -> pl.DataFrame:
    return voe("on_field").filter(c("game_id").str.slice(0, 4) <= str(LAST)).collect()


def dropbacks() -> pl.DataFrame:
    """Every regular-season dropback (throws, sacks, scrambles; spikes and two-point tries out)."""
    p = table("play/pbp", ["game_id", "play_id", "week", "season_type", "posteam", "qb_dropback", "qb_spike",
                           "two_point_attempt", "epa", "yards_gained", "passer_player_id", "passer_id",
                           "rusher_player_id", "receiver_player_id"])  # fmt: skip
    p = p.filter(
        (c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("qb_spike") != 1)
        & (c("two_point_attempt") == 0) & c("posteam").is_not_null() & c("epa").is_not_null()
    )  # fmt: skip
    p = p.with_columns(c("play_id").cast(pl.Int64), c("week").cast(pl.Int32),
                       qb=pl.coalesce("passer_id", "passer_player_id", "rusher_player_id"))  # fmt: skip
    from pcf.data.clean import standard

    p = standard.standard_teams(p, "posteam")
    return p.select("game_id", "play_id", "season", "week", team="posteam", qb="qb",
                    epa="epa", yards=c("yards_gained").fill_null(0.0))  # fmt: skip


def targets(who: pl.DataFrame, on: pl.DataFrame) -> pl.DataFrame:
    plays = voe("plays").filter((c("season") >= FIRST) & (c("season") <= LAST)).collect()
    t = plays.filter((c("pass") == 1) & c("receiver_player_id").is_not_null() & (c("sack").fill_null(0) == 0))
    t = t.select(
        *KEY, "season", "week", team="posteam", opponent="defteam",
        passer_id="passer_player_id", receiver_id="receiver_player_id",
        complete="complete_pass", interception="interception", yards="yards_gained",
        air_yards="air_yards", yac="yards_after_catch", first_down="first_down", epa="epa",
        pcf_cp="pcf_cp", pcf_xyac="pcf_xyac", down="down", ydstogo="ydstogo",
        yardline_100="yardline_100", goal_to_go="goal_to_go", qtr="qtr",
        half_seconds="half_seconds_remaining", score_diff="score_differential", wp="wp",
        pass_location="pass_location", pass_length="pass_length",
    )  # fmt: skip
    out = voe("outcomes").filter(c("season") <= LAST).select(*KEY, epa_over_sit="resid", voe_outcome="sresid").collect()
    t = t.join(out, on=KEY, how="left", validate="1:1")
    part = table("play/participation", [*KEY, "defense_man_zone_type", "defense_coverage_type"])
    part = part.with_columns(c("play_id").cast(pl.Int64)).drop("season").unique(KEY)
    ftn = table("play/ftn", [*KEY, "is_catchable_ball", "is_contested_ball", "is_drop", "is_created_reception"])
    ftn = ftn.with_columns(c("play_id").cast(pl.Int64)).drop("season").unique(KEY)
    t = t.join(part, on=KEY, how="left").join(ftn, on=KEY, how="left")
    man = pl.when(c("defense_man_zone_type") == "MAN_COVERAGE").then(1.0).when(c("defense_man_zone_type") == "ZONE_COVERAGE").then(0.0)
    t = t.with_columns(man=man).with_columns(man_centred=c("man") - c("man").mean().over("season"))
    t = t.rename({"defense_coverage_type": "coverage", "is_catchable_ball": "catchable",
                  "is_contested_ball": "contested", "is_drop": "dropped",
                  "is_created_reception": "created_catch"}).drop("defense_man_zone_type")  # fmt: skip
    t = t.with_columns(c("catchable", "contested", "dropped", "created_catch").cast(pl.Float64))
    ids = on.join(t.select(KEY), on=KEY, how="semi").sort(*KEY, "gsis_id")
    lists = ids.group_by(*KEY, "side", maintain_order=True).agg(ids=c("gsis_id").str.join(";"))
    for side in ("offense", "defense"):
        t = t.join(lists.filter(c("side") == side).select(*KEY, c("ids").alias(f"{side}_players")), on=KEY, how="left")
    rec = who.select(receiver_id="gsis_id", rec_position="position", rec_height="height",
                     rec_weight="weight", rec_forty="forty", rec_draft_slot="draft_slot")  # fmt: skip
    return t.join(rec, on="receiver_id", how="left").sort("season", "week", *KEY)


def snaps(drop: pl.DataFrame, on: pl.DataFrame, tg: pl.DataFrame) -> pl.DataFrame:
    s = on.filter((c("side") == "offense") & c("group").is_in(SKILL)).join(drop.select(*KEY, "season", "week", "team"), on=KEY)
    hit = tg.select(*KEY, gsis_id="receiver_id", targeted=pl.lit(1.0))
    s = s.select(*KEY, "season", "week", "team", "gsis_id", position="group").join(hit, on=[*KEY, "gsis_id"], how="left")
    return s.with_columns(c("targeted").fill_null(0.0)).sort("season", "week", *KEY, "gsis_id")


def depth() -> pl.DataFrame:
    """Each skill player's week-1 depth rank (known before the season's first game)."""
    d = table("player_game/depth", ["gsis_id", "game_id", "depth", "depth_position"])
    d = d.filter(c("game_id").str.slice(5, 2) == "01")
    d = d.filter(c("depth_position").is_in(["WR", "TE", "RB", "HB", "FB", "QB"]))
    return d.group_by("gsis_id", "season").agg(depth_rank=c("depth").min()).sort("gsis_id", "season")


def voe_values() -> pl.DataFrame:
    h = pl.scan_parquet(paths.DATA / "outputs" / VOE_RUN).filter(c("season") <= LAST)
    return h.filter(c("job").is_in(["qb", "back", "receiver"])).select("gsis_id", "season", "job", "value", "chances").collect().sort("gsis_id", "season", "job")


def war_units() -> pl.DataFrame:
    w = paths.DATA / "outputs" / "war" / "a8774897749247efa568f2b4e8a69108" / "units.parquet"
    u = pl.scan_parquet(w).filter((c("season") <= LAST) & (c("side") == "o"))
    return u.select("game_id", "team", "season", "week", "mean", "actual").collect().sort("season", "week", "team")


def build() -> None:
    if (paths.BUILD / "manifest.json").exists():
        return
    (paths.BUILD / "judge").mkdir(parents=True, exist_ok=True)
    who, on = players(), on_field()
    tg = targets(who, on)
    drop = dropbacks()
    files = {
        "targets": tg,
        "snaps": snaps(drop, on, tg),
        "players": who,
        "judge/dropbacks": drop,
        "judge/depth": depth(),
        "judge/voe": voe_values(),
        "judge/war_units": war_units(),
    }
    hashes = {}
    for name, f in files.items():
        path = paths.BUILD / f"{name}.parquet"
        if "season" in f.columns:
            assert f["season"].max() <= LAST, name
        f.write_parquet(path)
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f"{name}: {f.height:,} rows, {f.width} columns")
    (paths.BUILD / "manifest.json").write_text(json.dumps(hashes, indent=1), encoding="utf-8")
    print(f"written to {paths.BUILD}")


if __name__ == "__main__":
    build()
    sys.exit(0)
