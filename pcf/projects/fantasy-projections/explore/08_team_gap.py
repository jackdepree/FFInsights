"""H267's team outcomes (the team's points and the yardstick's team yards), and the opener
versions of I990 and H267. The openers exist from 2023 only, so their tests train on closing
lines and are fed the opener from 2023 (what a Saturday run would have).

    uv run python projects/fantasy-projections/explore/08_team_gap.py
"""

from __future__ import annotations

import glob
import importlib
import warnings

import numpy as np
import polars as pl

from common import KEYS, compare, fmt, load, season_gains
from engine import on_rows, ranges, walk

warnings.filterwarnings("ignore")
c = pl.col
fr = importlib.import_module("02_frame")
L = importlib.import_module("03_ladder")
COPIES = 19


def gap_line(name, f, base_cols, added, seasons, rows_of, by):
    def run(g, cols):
        d = rows_of(ranges(walk(g, cols), g, by=by), g)
        return d.filter(c("season").is_in(seasons))

    base, with_ = run(f, base_cols), run(f, base_cols + added)
    rng = np.random.default_rng
    copies = []
    for seed in range(1, COPIES + 1):
        # permute the added columns together within week and position
        order = f.select("week_id", "position").with_row_index("i").with_columns(
            _r=pl.Series(rng(seed).random(f.height)))
        src = order.sort("week_id", "position", "_r")["i"].to_numpy()
        dst = order.sort("week_id", "position", "i")["i"].to_numpy()
        take = np.empty(f.height, dtype=np.int64)
        take[dst] = src
        s = f.with_columns([f[x].gather(take).alias(x) for x in added])
        copies.append(compare(run(s, base_cols + added), base)["gain"])
    cmp = compare(with_, base)
    print(f"{name}: score {base['loss'].mean():.4f} -> {with_['loss'].mean():.4f}  gain {fmt(cmp)}"
          f"  largest shuffled {max(copies):+.2f}%  beaten {sum(cmp['gain'] > x for x in copies)}/"
          f"{COPIES}  by season {season_gains(with_, base)}", flush=True)


def team_frame() -> pl.DataFrame:
    res = fr.table("team_game/result").select("game_id", "team", "points_for")
    st = fr.table("team_game/stats").select(
        "game_id", "team",
        yards=c("passing_yards") + c("rushing_yards") - c("sack_yards_lost").abs())
    sch = fr.table("team_game/schedule").select("game_id", "team", "season", "week")
    crude = pl.read_parquet(glob.glob(
        f"{fr.OUT}/crude-forecaster/team_next_lasso/*/history.parquet")[0]).select(
        "game_id", "team", crude="mean")
    players = load("model_frame").group_by("game_id", "team").agg(
        elo_pts=c("elo_pts").first(), imp_close=c("imp_close").first(),
        imp_open=c("imp_open").first())
    t = (sch.join(res, on=["game_id", "team"]).join(st, on=["game_id", "team"])
         .join(players, on=["game_id", "team"]).join(crude, on=["game_id", "team"], how="left"))
    print("team rows", t.height, "crude mean", round(t["crude"].mean(), 1), "yards mean",
          round(t["yards"].mean(), 1))
    return t.with_columns(
        gsis_id=c("team"), position=pl.lit("QB"), week_id=c("season") * 100 + c("week"),
        gap_close=c("elo_pts") - c("imp_close"),
        imp_o=pl.coalesce(c("imp_open"), c("imp_close")))


def main():
    t = team_frame()
    rows = lambda d, g: d  # noqa: E731
    every = [2022, 2023, 2024]
    for target, base in (("points_for", ["imp_close"]), ("yards", ["crude", "imp_close"])):
        g = t.with_columns(y=c(target).cast(pl.Float64))
        gap_line(f"H267 team {target}: gap beside {base}", g, base, ["gap_close"], every, rows,
                 ("position",))
    g = t.with_columns(y=c("yards").cast(pl.Float64))
    gap_line("team yards: closing implied points beside crude", g, ["crude"], ["imp_close"],
             every, rows, ("position",))

    f = load("model_frame")
    keys = ["game_id", "team"]
    f = f.with_columns(imp_o=pl.when(c("season") >= 2023).then(
        pl.coalesce(c("imp_open"), c("imp_close"))).otherwise(c("imp_close")))
    f = L.anchored(f, "imp_o", "r1_o")
    yds = (c("l_rec_yds") + c("l_rush_yds")) * c("p_active").fill_null(0)
    f = f.with_columns(_y=yds).with_columns(
        sh_td=c("td_skill") / c("td_skill").sum().over(keys),
        sh_yds=c("_y") / c("_y").sum().over(keys)).drop("_y")
    # the columns in training are the closing line's; from 2023 their values are the opener's
    f = f.with_columns(
        o_imp=c("imp_o"), o_td=c("imp_o") * c("sh_td"), o_yds=c("imp_o") * c("sh_yds"),
        o_gap=c("elo_pts") - c("imp_o"))
    f = f.with_columns(o_gap_td=c("o_gap") * c("sh_td"), o_gap_yds=c("o_gap") * c("sh_yds"))
    base = ["r1", *L.EXPERT_COLS]
    total = ["o_imp", "o_td", "o_yds", "r1_o"]
    on = lambda d, g: on_rows(d, g)  # noqa: E731
    gap_line("I990 opener fed from 2023 (2023-24)", f, base, total, [2023, 2024], on,
             ("position", "tier"))
    gap_line("H267 gap to the opener beside it (2023-24)", f, base + total,
             ["o_gap", "o_gap_td", "o_gap_yds"], [2023, 2024], on, ("position", "tier"))
    print("openers on rows from 2023:", f.filter(c("season") >= 2023)["imp_open"].is_not_null()
          .mean(), "| corr with close", round(f.select(pl.corr("imp_open", "imp_close")).item(), 3))
    _ = KEYS


if __name__ == "__main__":
    main()
