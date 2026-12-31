"""The on/off judge's pass-rush main test on one season it never saw (2025 weeks 1-16), both gaps in
one model. The season's plays come only through reader.py. `PR_NEW=2025 python .../onoff_new.py 2025`.
Dry run: `python .../onoff_new.py 2024` must reproduce war/onoff's own 2024 rows."""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "onoff"))
import build  # noqa: E402
import judge  # noqa: E402
import onoff_repeat  # noqa: E402
import reader  # noqa: E402

c = pl.col


def plays_new(s: int) -> tuple[pl.DataFrame, pl.DataFrame]:
    """build.plays_of and build.on_field, read through the reader."""
    pbp = reader.season_rows("raw/nflverse/pbp", s, build.PBP).with_columns(c("play_id").cast(pl.Int64))
    pbp = pbp.filter(
        (c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0)
        & (c("qb_kneel") == 0) & (c("qb_spike") == 0) & c("down").is_not_null()
    )  # fmt: skip
    par = reader.season_rows("raw/nflverse/participation", s, ["game_id", "play_id", "offense_personnel", "defense_personnel", "was_pressure"], {"nflverse_game_id": "game_id"})
    x = pbp.join(par.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="left")
    n = lambda col, pos: c(col).str.extract(rf"(\d+) {pos}\b").cast(pl.Float64).fill_null(0)  # noqa: E731
    x = x.with_columns(
        o_rb=n("offense_personnel", "RB"), o_te=n("offense_personnel", "TE"), o_wr=n("offense_personnel", "WR"),
        d_dl=n("defense_personnel", "DL"), d_lb=n("defense_personnel", "LB"), d_db=n("defense_personnel", "DB"),
        press=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64)),
    ).drop("offense_personnel", "defense_personnel", "was_pressure")  # fmt: skip
    on = reader.season_rows("tables/player_play/on_field", s, ["game_id", "play_id", "team", "side", "gsis_id", "position"])
    on = on.with_columns(c("play_id").cast(pl.Int64)).drop_nulls("gsis_id").join(x.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")
    return x, on


def rows(season: int) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame, dict]:
    """build.main's `main` design for the rush job, for one season: rows, gap weights, ratings, constants."""
    R = build.ratings().filter((c("job") == "rush") & (c("season") == season))
    history, history_on = [], []
    for s in range(2016, season):
        p = build.plays_of(s)
        history.append(p)
        history_on.append(build.on_field(s, p).select("game_id", "play_id", "side", "gsis_id"))
    k = build.constants(pl.concat(history, how="vertical_relaxed"), pl.concat(history_on, how="vertical_relaxed"))
    sh = build.shares(history[-1], history_on[-1])
    plays, on = plays_new(season)
    side, subj_pos, pool, _, table = build.JOBS["rush"]
    unit = plays.with_columns(team=c("defteam")).select("game_id", "play_id", "team", "week").sort("game_id", "play_id")
    o = on.filter(c("side") == side)
    men = o.filter(c("position").is_in(subj_pos)).join(R.filter(c("subj")).select("pid"), left_on="gsis_id", right_on="pid", how="semi")
    men = men.select("game_id", "team", "play_id", pid="gsis_id")
    games = men.group_by("pid", "game_id", "team").agg(a=c("play_id").min(), b=c("play_id").max())
    grid = games.join(unit, on=["game_id", "team"])
    grid = grid.join(men.select("pid", "game_id", "play_id", on=pl.lit(1)), on=["pid", "game_id", "play_id"], how="left").with_columns(off=1 - c("on").fill_null(0)).drop("on")
    d = grid.filter(c("play_id").is_between(c("a"), c("b")))
    d = d.filter((c("off").mean().over("pid", "game_id") <= 0.5) & (c("off").sum().over("pid", "game_id") >= 2))
    d = d.with_columns(key=pl.concat_str("pid", "game_id", pl.lit(str(season)), separator="|"))
    lineup = d.select("key", "pid", "game_id", "play_id", "off")
    mates = lineup.join(o.filter(c("position").is_in(pool)).select("game_id", "play_id", mate="gsis_id"), on=["game_id", "play_id"]).filter(c("mate") != c("pid"))
    cnt = lineup.group_by("key").agg(non=(c("off") == 0).sum(), noff=(c("off") == 1).sum())
    w = mates.group_by("key", "mate").agg(on_=(c("off") == 0).sum(), off_=(c("off") == 1).sum()).join(cnt, on="key")
    w = w.with_columns(w=(c("off_") / c("noff") - c("on_") / c("non")).clip(0, None)).filter(c("w") > 0)
    w = w.with_columns(w=c("w") / c("w").sum().over("key")).select("key", "mate", "w")
    gap = w.join(d.select("key", "pid").unique().join(sh, on="pid", how="left"), on="key").with_columns(job=pl.lit("rush"), design=pl.lit("main"), season=pl.lit(season))
    d = d.join(w.select("key").unique(), on="key", how="semi")
    y = build.outcome_rows(plays, table).select("game_id", "play_id", is_y=pl.lit(True))
    d = d.join(y, on=["game_id", "play_id"], how="inner")
    d = d.join(plays.drop("season", "week", "posteam", "defteam"), on=["game_id", "play_id"], how="left")
    d = d.with_columns(is_z=pl.lit(False), job=pl.lit("rush"), season=pl.lit(season), side_loc=pl.lit(None, pl.Utf8), fake=pl.lit(None, pl.Int32))
    return d, gap, R, {season: k}


def main() -> None:
    season = int(sys.argv[1])
    d, gap, R, K = rows(season)
    if season <= 2024:
        saved = pl.read_parquet(judge.OUT / "main.parquet").filter((c("job") == "rush") & (c("season") == season) & c("is_y"))
        print(f"dry run {season}: {d.height} rows against war/onoff's {saved.height}; off plays {d['off'].sum()} against {saved['off'].sum()}")
    judge.GAP, judge.RAT, judge.K = gap, R, K
    judge.rows_of = lambda design, job, what: d.with_columns(y=c("press")).drop_nulls(["y", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining"])
    onoff_repeat.joint(f"{season}" + (" weeks 1-16" if season == 2025 else ""))


if __name__ == "__main__":
    main()
