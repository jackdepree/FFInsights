# ruff: noqa: E501
"""team-strength, the reopened round (2026-12-07): VOE on a game, as the pass rules define it (BRIEF.md, committed a01bbf9).

For each team-game, each player on this week's roster (the weekly roster, known before kickoff) gets:
  - his VOE value per chance for each job from LAST season (VOE history run 1ac8bb36, `use_in` = this season), and
  - a weight: his mean share of his team's snaps (offense for offensive jobs, defense for defensive ones) over his
    previous 3 appearances, before this game. A new signing carries his share from his old team.
Players listed Out or Doubtful on this game's injury report are dropped; what they'd have added is kept apart as
`miss_<job>` (H191). A player with no value last season counts 0 (VOE's values are against average; rct.roster_sum
does the same). Jobs: qb, back, receiver, line (offense); rush, cover, run_d (defense). `unit` is left out.

`values` can be swapped for binned values (H192): any frame keyed gsis_id, use_in, job, value.
"""

from __future__ import annotations

import polars as pl
from common import CFG, OUTS, c, lazy, src

VOE_RUN = "voe/1ac8bb36ae324e7fb24a2ab84b54a9e6"
OFF_JOBS = ["qb", "back", "receiver", "line"]
DEF_JOBS = ["rush", "cover", "run_d"]
JOBS = OFF_JOBS + DEF_JOBS
FIRST, LAST = 2016, 2024
CACHE = CFG.zone("interim") / "team_strength"
CACHE.mkdir(parents=True, exist_ok=True)


def voe_values() -> pl.DataFrame:
    h = pl.read_parquet(OUTS / VOE_RUN / "history.parquet")
    assert h["season"].max() <= 2024
    return h.filter(c("job").is_in(JOBS)).select("gsis_id", "job", "value", use_in=c("season") + 1).unique(["gsis_id", "use_in", "job"])


def weights() -> pl.DataFrame:
    """gsis_id, game_id, team, season, w_off, w_def, out (Out or Doubtful this game)."""
    path = CACHE / "voe_weights.parquet"
    if path.exists():
        return pl.read_parquet(path)
    sch = lazy(src.part("game", "schedule")).filter(c("season").is_between(FIRST - 1, LAST)).select("game_id", "kickoff")
    sn = lazy(src.part("player_game", "snaps")).filter(c("season").is_between(FIRST - 1, LAST)).select(
        "gsis_id", "game_id", c("offense_pct").fill_null(0.0), c("defense_pct").fill_null(0.0))
    sn = sn.join(sch, on="game_id").sort("gsis_id", "kickoff")
    sn = sn.with_columns(  # the mean of his previous 3 appearances' shares, carried to his next game
        w_off=c("offense_pct").rolling_mean(3, min_samples=1).over("gsis_id"),
        w_def=c("defense_pct").rolling_mean(3, min_samples=1).over("gsis_id"),
    ).select("gsis_id", "kickoff", "w_off", "w_def")
    ro = lazy(src.part("player_game", "roster")).filter(c("season").is_between(FIRST, LAST) & c("on_roster")).select(
        "gsis_id", "game_id", "season", "team").unique(["gsis_id", "game_id"])
    ro = ro.join(sch, on="game_id").sort("kickoff")
    # strictly before kickoff: shift the snaps' clock by a microsecond so this game's own snaps never count
    sn = sn.with_columns(kickoff=c("kickoff") + pl.duration(microseconds=1)).sort("kickoff")
    ro = ro.join_asof(sn, on="kickoff", by="gsis_id", strategy="backward").with_columns(c("w_off", "w_def").fill_null(0.0))
    inj = lazy(src.part("player_game", "injury")).filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id").unique().with_columns(out=pl.lit(True))
    ro = ro.join(inj, on=["gsis_id", "game_id"], how="left").with_columns(c("out").fill_null(False)).drop("kickoff")
    ro.write_parquet(path)
    return ro


def job_sums(values: pl.DataFrame | None = None, prefix: str = "") -> pl.DataFrame:
    """game_id, team, <prefix><job> (this week's VOE) and <prefix>miss_<job> (the value of players out)."""
    v = voe_values() if values is None else values
    w = weights()
    x = w.join(v, left_on=["gsis_id", "season"], right_on=["gsis_id", "use_in"], how="inner")
    x = x.with_columns(contrib=c("value") * pl.when(c("job").is_in(OFF_JOBS)).then(c("w_off")).otherwise(c("w_def")))
    agg = x.group_by("game_id", "team", "job").agg(
        s=c("contrib").filter(~c("out")).sum(), m=c("contrib").filter(c("out")).sum())
    s = agg.pivot(on="job", index=["game_id", "team"], values="s").rename(lambda k: k if k in ("game_id", "team") else f"{prefix}{k}")
    m = agg.pivot(on="job", index=["game_id", "team"], values="m").rename(lambda k: k if k in ("game_id", "team") else f"{prefix}miss_{k}")
    return s.join(m, on=["game_id", "team"], how="full", coalesce=True).fill_null(0.0)


def to_game(g: pl.DataFrame, per: pl.DataFrame, cols: list[str]) -> tuple[pl.DataFrame, list[str]]:
    """Home and away copies of per-team columns joined to the games (missing team-games count 0)."""
    h = per.select("game_id", c("team").alias("home_team"), *[c(k).alias(f"h_{k}") for k in cols])
    a = per.select("game_id", c("team").alias("away_team"), *[c(k).alias(f"a_{k}") for k in cols])
    out = g.join(h, on=["game_id", "home_team"], how="left").join(a, on=["game_id", "away_team"], how="left")
    feats = [f"{s}_{k}" for s in "ha" for k in cols]
    return out.with_columns(c(feats).fill_null(0.0)), feats
