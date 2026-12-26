"""The exploration's own bar rows and ECR lasso, rerun from its script (`explore/01_bars.py`)
against the same tables, to explain any difference from the build's."""

import importlib
import os
import sys
from pathlib import Path

PCF = Path(__file__).resolve().parents[3]
CACHE = PCF / "data" / "interim" / "fp_build"
os.environ["FP_CACHE"] = str(CACHE / "explore")
sys.path.insert(0, str(PCF / "projects" / "fantasy-projections" / "explore"))

import polars as pl  # noqa: E402

from pcf.products.fantasy_projections import bar, evaluate, ranges, sources  # noqa: E402
from pcf.validation import backtest  # noqa: E402

c = pl.col
KEYS = ["gsis_id", "game_id"]
bars = importlib.import_module("01_bars")
gw = sources.gateway(os.environ["PCF_READ_DATA"])
theirs = {}
for name, cls, seasons in bars.variants():
    if name not in ("ecr_iso_half", "ecr_lasso_half"):
        continue
    bt = backtest.run(cls(), gateway=gw, seasons=seasons)
    h = bt.history.join(bt.features.select(KEYS).unique(), on=KEYS, how="semi")
    theirs[name] = h.select(*KEYS, "q10", "q50", "q90", "mean", "y", "step")
    theirs[name].write_parquet(CACHE / f"theirs_{name}.parquet")

f = pl.read_parquet(CACHE / "frame.parquet")
rows = theirs["ecr_iso_half"].filter(c("y").is_not_null()).select(KEYS)
ours = bar.yardstick(f)
extra = rows.join(ours, on=KEYS, how="anti")
print(f"their rows {rows.height}, ours {ours.height}, theirs only {extra.height}, ours only "
      f"{ours.join(rows, on=KEYS, how='anti').height}")
why = extra.join(f.select(*KEYS, "season", "position", "y", "ecr_rank", "kickoff"), on=KEYS, how="left")
print("not in our frame:", why["kickoff"].null_count())
have = why.drop_nulls("kickoff")
day = c("kickoff").dt.convert_time_zone("America/New_York").dt.strftime("%a")
print(have.group_by(day.alias("day"), c("ecr_rank").is_null().alias("no_ecr"), c("y").is_null().alias("no_y")).len())
pg = sources.view(gw).table("player_game", seasons=[2022, 2023, 2024])
miss = why.filter(c("kickoff").is_null()).join(
    pg.select(*KEYS, "season", "position", "ecr_position", "offense_snaps", "fantasy_points"),
    on=KEYS, how="left", suffix="_t")
print(miss.group_by("position_t", "ecr_position").agg(
    pl.len(), c("fantasy_points").mean(), (c("offense_snaps").fill_null(0) == 0).sum()))

lasso = theirs["ecr_lasso_half"].join(f.select(*KEYS, "season", "position", week_id=c("season") * 100 + c("week")), on=KEYS, how="left")
r1 = ranges.with_both(f.select(*KEYS, mean=c("r1_elo")), f, [2020, 2021, 2022, 2023, 2024])["tiers"]
for label, keys in (("their rows", rows), ("shared rows", rows.join(ours, on=KEYS, how="semi"))):
    b = theirs["ecr_lasso_half"].join(keys, on=KEYS, how="semi").drop_nulls("y")
    b = b.with_columns(ranges.loss_exprs())
    info = f.select(*KEYS, "week_id", "season", "position")
    b = b.join(info, on=KEYS, how="inner")
    a = r1.join(b.select(KEYS), on=KEYS, how="semi")
    b = b.join(a.select(KEYS), on=KEYS, how="semi")
    print(f"{label}: bar {b['loss'].mean():.4f} R1 {a['loss'].mean():.4f} ({a.height} rows) "
          f"R1 against bar {evaluate.fmt(evaluate.gain(a, b))}")
