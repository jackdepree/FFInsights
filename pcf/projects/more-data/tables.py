# ruff: noqa: E501, E731, B007, B023, B026, B905, SIM905  (exploration scripts)
"""Small player-game and team-game tables, 1999-2024 regular season, from the saved play-by-play.

    PYTHONPATH=src python -X utf8 projects/more-data/tables.py

Written to this worktree's gitignored data/more-data/. 2025 and 2026 are never read."""

import glob
import os
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
RAW = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse"
OUT = Path(__file__).resolve().parents[2] / "data" / "more-data"
SEASONS = range(1999, 2025)
TEAM = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
COLS = (
    "season week season_type game_id play_id posteam defteam play_type down qtr score_differential "
    "yardline_100 yards_gained epa wpa wp success series fixed_drive complete_pass interception sack "
    "pass_attempt qb_dropback qb_scramble tackled_for_loss passer_player_id receiver_player_id "
    "rusher_player_id passing_yards receiving_yards rushing_yards pass_touchdown rush_touchdown "
    "solo_tackle_1_player_id assist_tackle_1_player_id sack_player_id total_home_score total_away_score "
    "home_team game_half"
).split()


def fix(col: str) -> pl.Expr:
    return c(col).replace(TEAM)


def plays(y: int) -> pl.DataFrame:
    f = glob.glob(str(RAW / "pbp" / f"season={y}" / "*.parquet"))[0]
    d = pl.read_parquet(f, columns=COLS).filter(c("season_type") == "REG")
    return d.with_columns(fix("posteam"), fix("defteam"), fix("home_team"))


def player_games(p: pl.DataFrame) -> pl.DataFrame:
    live = p.filter(c("down").is_not_null() & c("play_type").is_in(["pass", "run"]))
    key = ["season", "week", "game_id"]
    rz = (c("yardline_100") <= 20).cast(pl.Int32)
    parts = [
        live.filter(
            (c("pass_attempt") == 1) & c("receiver_player_id").is_not_null() & (c("sack") == 0)
        )
        .group_by(*key, team="posteam", pid="receiver_player_id")
        .agg(
            tgt=pl.len(),
            rec=c("complete_pass").sum(),
            recyd=c("receiving_yards").sum(),
            recepa=c("epa").sum(),
            rectd=c("pass_touchdown").sum(),
            rztgt=rz.sum(),
            rzrectd=(rz * c("pass_touchdown")).sum(),
            tint=c("interception").sum(),
            tintepa=(c("epa") * c("interception")).sum(),
        ),
        live.filter((c("play_type") == "run") & c("rusher_player_id").is_not_null())
        .group_by(*key, team="posteam", pid="rusher_player_id")
        .agg(
            car=pl.len(),
            rushyd=c("rushing_yards").sum(),
            rushepa=c("epa").sum(),
            rushtd=c("rush_touchdown").sum(),
            rzcar=rz.sum(),
            scr=c("qb_scramble").sum(),
        ),
        live.filter((c("pass_attempt") == 1) & c("passer_player_id").is_not_null())
        .group_by(*key, team="posteam", pid="passer_player_id")
        .agg(
            att=pl.len(),
            cmp=c("complete_pass").sum(),
            passyd=c("passing_yards").sum(),
            passepa=c("epa").sum(),
            passtd=c("pass_touchdown").sum(),
            ints=c("interception").sum(),
            sacks=c("sack").sum(),
        ),
    ]
    out = parts[0]
    for q in parts[1:]:
        out = out.join(q, on=[*key, "team", "pid"], how="full", coalesce=True)
    return out.with_columns(pl.exclude(*key, "team", "pid").fill_null(0).cast(pl.Float64))


def carries(p: pl.DataFrame) -> pl.DataFrame:
    return p.filter(
        c("down").is_not_null() & (c("play_type") == "run") & c("rusher_player_id").is_not_null()
    ).select("season", "game_id", pid="rusher_player_id", yl="yardline_100", td=c("rush_touchdown"))


def defender_games(p: pl.DataFrame) -> pl.DataFrame:
    live = p.filter(c("down").is_not_null() & c("play_type").is_in(["pass", "run"]))
    run = c("play_type") == "run"
    a = [
        live.filter(c(col).is_not_null()).select(
            "season",
            "game_id",
            team="defteam",
            pid=col,
            tfl=(
                run & (c("tackled_for_loss") == 1) & pl.lit(col == "solo_tackle_1_player_id")
            ).cast(pl.Int32),
            stop=(run & (c("success") == 0) & pl.lit(col != "sack_player_id")).cast(pl.Int32),
        )
        for col in ("solo_tackle_1_player_id", "assist_tackle_1_player_id", "sack_player_id")
    ]
    return (
        pl.concat(a)
        .group_by("season", "game_id", "team", "pid")
        .agg(c("tfl").sum(), c("stop").sum())
    )


def team_games(p: pl.DataFrame) -> pl.DataFrame:
    live = p.filter(
        c("down").is_not_null() & c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null()
    )
    key = ["season", "week", "game_id"]
    neutral = (c("down") <= 2) & (c("qtr") <= 3) & (c("score_differential").abs() <= 7)
    off = live.group_by(*key, team="posteam", opp="defteam").agg(
        plays=pl.len(),
        epa=c("epa").sum(),
        passn=(c("qb_dropback") == 1).sum(),
        passepa=c("epa").filter(c("qb_dropback") == 1).sum(),
        runn=(c("play_type") == "run").sum(),
        runepa=c("epa").filter(c("play_type") == "run").sum(),
        runyd=c("yards_gained").filter(c("play_type") == "run").sum(),
        passyd=c("passing_yards").sum(),
        neun=neutral.sum(),
        neupass=(neutral & (c("qb_dropback") == 1)).sum(),
        series=pl.struct("fixed_drive", "series").n_unique(),
        wpa=c("wpa").sum(),
    )
    w = p.filter(
        c("wp").is_not_null() & c("posteam").is_not_null() & c("play_type").is_in(["pass", "run"])
    )
    wp = (
        pl.concat(
            [
                w.select("game_id", team="posteam", wp="wp"),
                w.select("game_id", team="defteam", wp=1 - c("wp")),
            ]
        )
        .group_by("game_id", "team")
        .agg(c("wp").mean())
    )
    half = (
        p.filter(c("game_half") == "Half1")
        .group_by("game_id")
        .agg(h1home=c("total_home_score").max(), h1away=c("total_away_score").max())
    )
    return off.join(wp, on=["game_id", "team"], how="left").join(half, on="game_id", how="left")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    got = {k: [] for k in ("pg", "car", "def", "tg")}
    for y in SEASONS:
        p = plays(y)
        got["pg"].append(player_games(p))
        got["car"].append(carries(p))
        got["def"].append(defender_games(p))
        got["tg"].append(team_games(p))
    for k, v in got.items():
        d = pl.concat(v, how="vertical_relaxed")
        d.write_parquet(OUT / f"{k}.parquet")
        print(k, d.shape)
    ro = []
    for y in SEASONS:
        f = glob.glob(str(RAW / "rosters" / f"season={y}" / "*.parquet"))[0]
        r = pl.read_parquet(
            f, columns=["season", "team", "position", "gsis_id", "height", "weight", "birth_date"]
        )
        ro.append(
            r.with_columns(
                c("birth_date").cast(pl.String),
                c("height").cast(pl.Float64),
                c("weight").cast(pl.Float64),
            )
        )
    r = (
        pl.concat(ro, how="vertical_relaxed")
        .filter(c("gsis_id").is_not_null())
        .with_columns(fix("team"))
    )
    r.rename({"gsis_id": "pid"}).write_parquet(OUT / "roster.parquet")
    s = pl.read_parquet(glob.glob(str(RAW / "schedules" / "**" / "*.parquet"), recursive=True))
    s = s.filter((c("game_type") == "REG") & c("season").is_between(1999, 2024))
    s.with_columns(fix("home_team"), fix("away_team")).write_parquet(OUT / "sched.parquet")
    print("roster", r.shape, "sched", s.shape, np.__version__)


if __name__ == "__main__":
    main()
