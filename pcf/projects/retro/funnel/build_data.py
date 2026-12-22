"""Builds the funnel pilot's frozen data files (once; `python build_data.py`).

One folder per stage in interim/funnel/: rows.parquet (what is known before kickoff, at the
Saturday run), outcomes.parquet (what happened), folds.parquet (the shipped forecast's raw
product for each scored season's fit, for the scorer's baseline) and manifest.json (hashes).
Nothing here reads a season after 2024, and nothing writes outside interim/funnel/.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import hashlib
import json
import time

import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.config import get_config

c = pl.col
KEYS = ["gsis_id", "game_id"]
LAST = 2024
RUN = "3eb90c49c3e6446b9cea9af222e5184b"  # the shipped forecast's saved history

# Known before kickoff at the Saturday run (DATA_DICTIONARY.md says when, column by column).
ROWS = [
    "gsis_id", "game_id", "season", "week", "gw", "run_at", "team", "opponent", "pos", "home",
    "rest", "years_exp", "rookie_year", "draft_number", "age", "height", "weight",
    "report_status", "practice_status", "shipped_targets", "shipped_carries", "p_active",
    "p_snap", "snap_hat", "share_hat", "team_targets_fc", "team_carries_fc", "team_targets_r",
    "team_carries_r", "o_a_targets_r", "o_a_carries_r", "hist", "games_played", "season_last",
    "targets_r8", "carries_r8", "snap_r8", "t_sh_r8", "c_sh_r8", "snap_last",
]  # fmt: skip
OUTCOMES = [
    "gsis_id", "game_id", "played", "targets", "carries", "offense_snaps", "snap_share",
    "team_targets", "team_carries", "team_snaps", "receptions", "rec_yards", "air_yards",
    "rush_yards", "rz_targets", "rz_carries", "gl_carries", "inactive", "spread", "total_line",
    "team_score", "opp_score",
]  # fmt: skip


def participation() -> pl.DataFrame:
    """Participation's saved walk-forward forecasts, as B.participation() but never loading a
    season after 2024."""
    o = get_config().zone("outputs") / "participation"
    keep = c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST
    out = {}
    for name, run in B.PART_RUNS.items():
        h = pl.scan_parquet(o / name / run / "history.parquet").filter(keep).collect()
        out[name] = h.sort("as_of").unique(KEYS, keep="last", maintain_order=True)
    return out["trees_week"].select(
        *KEYS, part_as_of="as_of", part_train_end="train_end", snap_hat="if_nonzero_mean",
        p_snap="p_nonzero", share_hat="mean",
    ).join(out["active"].select(*KEYS, p_active="mean"), on=KEYS, how="left")  # fmt: skip


def season_frames(s: int) -> tuple[pl.DataFrame, pl.DataFrame]:
    """One season: the package's rostered rows and team-games, plus the columns the tries get."""
    rows, tgames = F._one_season(s)
    v = F._season(s)
    pg = v.table("player_game", seasons=[s])
    info = pg.unique(KEYS, keep="first", maintain_order=True).select(
        *KEYS, "injury_known_at", "draft_number", "birth_date", "height", "weight"
    )
    pbp = v.table("play", seasons=[s]).filter(
        (c("season_type") == "REG") & (c("two_point_attempt").fill_null(0) == 0)
    )
    tgt = (c("pass_attempt") == 1) & c("receiver_player_id").is_not_null()
    car = (c("rush_attempt") == 1) & c("rusher_player_id").is_not_null()
    rec = pbp.filter(tgt).group_by("game_id", gsis_id="receiver_player_id").agg(
        receptions=c("complete_pass").sum(), rec_yards=c("receiving_yards").sum(),
        air_yards=c("air_yards").sum(), rz_targets=(c("yardline_100") <= 20).sum(),
    )  # fmt: skip
    ru = pbp.filter(car).group_by("game_id", gsis_id="rusher_player_id").agg(
        rush_yards=c("rushing_yards").sum(), rz_carries=(c("yardline_100") <= 20).sum(),
        gl_carries=(c("yardline_100") <= 5).sum(),
    )  # fmt: skip
    score = pbp.group_by("game_id").agg(
        home_team=c("home_team").first(), h=c("total_home_score").max(), a=c("total_away_score").max()
    )
    rows = rows.join(info, on=KEYS, how="left").join(rec, on=KEYS, how="left").join(ru, on=KEYS, how="left")
    new = ["receptions", "rec_yards", "air_yards", "rz_targets", "rush_yards", "rz_carries", "gl_carries"]
    rows = rows.with_columns(c(*new).fill_null(0), inactive=c("status").fill_null("") == "INA")
    rows = rows.join(score, on="game_id", how="left").with_columns(
        team_score=pl.when(c("team") == c("home_team")).then("h").otherwise("a"),
        opp_score=pl.when(c("team") == c("home_team")).then("a").otherwise("h"),
    ).drop("home_team", "h", "a")  # fmt: skip
    return rows, tgames


def load_raw() -> tuple[pl.DataFrame, pl.DataFrame]:
    parts = [season_frames(s) for s in range(F.FIRST, LAST + 1)]
    pg = pl.concat([a for a, _ in parts], how="diagonal_relaxed")
    tg = pl.concat([b for _, b in parts], how="diagonal_relaxed")
    weeks = F.week_index(tg)
    pg = pg.join(weeks, on=["season", "week"]).sort("gsis_id", "gw", "game_id")
    tg = tg.join(weeks, on=["season", "week"]).sort("team", "gw")
    return pg, tg


def frames(pg: pl.DataFrame, tg: pl.DataFrame, part: pl.DataFrame):
    """(rows, outcomes, folds, picks) for every season in `pg`: the package's own steps, in the
    order run.py takes them."""
    t = F.team_games(tg)
    d = B.assemble(pg, t, part)
    dh = B.with_team_hat(d, t, list(range(2014, LAST + 1)), line=False, suffix="_sat")
    walk = list(B.WALK)
    ship, picks = B.pick_alpha(dh, 1, team="_sat", test=walk)
    scored = [s for s in B.TEST]
    folds = []
    for s in scored:
        part_s = dh.filter(c("season").is_between(paths.TRAIN_FROM, s))
        cols = {}
        for y in ("targets", "carries"):
            p = B.prep_pull(picks[s][y])(part_s, s)
            cols[y] = p.select(*KEYS, B.rung_raw(1, "_sat")[y].alias(f"raw_{y}"), "nohist")
        both = cols["targets"].join(cols["carries"].drop("nohist"), on=KEYS)
        folds.append(both.with_columns(fold=pl.lit(s)))
    folds = pl.concat(folds)
    out = dh.join(
        ship.select(*KEYS, shipped_targets="targets_pred", shipped_carries="carries_pred"),
        on=KEYS, how="left",
    )  # fmt: skip
    day_before = c("kickoff") - pl.duration(days=1)
    out = out.with_columns(run_at=c("part_as_of").fill_null(day_before))
    late = (c("injury_known_at") > c("run_at")).fill_null(False)
    out = out.with_columns(
        report_status=pl.when(~late).then("report_status"),
        practice_status=pl.when(~late).then("practice_status"),
        age=(c("kickoff").dt.date() - c("birth_date")).dt.total_days() / 365.25,
        team_targets_fc="team_targets_sat",
        team_carries_fc="team_carries_sat",
    ).sort("gw", "game_id", "gsis_id")  # fmt: skip
    return out.select(ROWS), out.select(OUTCOMES), folds.sort("fold", *KEYS), picks


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(rows: pl.DataFrame, outcomes: pl.DataFrame, folds: pl.DataFrame) -> None:
    for stage, (end, scored) in paths.STAGES.items():
        d = paths.HOME / stage
        d.mkdir(parents=True, exist_ok=True)
        r = rows.filter(c("season") <= end)
        keys = r.select(KEYS)
        r.write_parquet(d / "rows.parquet")
        outcomes.join(keys, on=KEYS, how="semi", maintain_order="left").write_parquet(d / "outcomes.parquet")
        folds.filter(c("fold").is_in(scored)).write_parquet(d / "folds.parquet")
        files = {f: sha(d / f) for f in ("rows.parquet", "outcomes.parquet", "folds.parquet")}
        man = {"stage": stage, "last_season": end, "scored": scored, "shipped_run": RUN, "files": files}
        (d / "manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
        print(f"{stage}: {r.height:,} rows to {end}, in {d}")


def main() -> None:
    t0 = time.time()
    if (paths.HOME / "final" / "manifest.json").exists():
        raise SystemExit(f"{paths.HOME} already holds frozen files; delete them by hand to rebuild")
    pg, tg = load_raw()
    rows, outcomes, folds, picks = frames(pg, tg, participation())
    print(f"the recency weights picked: {picks}")
    write(rows, outcomes, folds)
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
