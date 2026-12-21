"""The noise ceiling on half-PPR points, by position: hindsight oracles, split-half
repeatability, and the fit's own noise across row orders."""

from __future__ import annotations

import importlib

import numpy as np
import polars as pl

from common import KEYS, POSITIONS, compare, fmt, load
from engine import on_rows, ranges, walk

c = pl.col
L = importlib.import_module("03_ladder")
BASE = ["r1", *L.EXPERT_COLS]


def main():
    f = load("model_frame")
    keys = ["game_id", "team"]
    f = f.with_columns(
        t_tgt=c("a_targets").sum().over(keys), t_car=c("a_carries").sum().over(keys),
        t_att=c("a_attempts").sum().over(keys), t_pts=c("y").sum().over(keys))
    # actual share of the team's volume times the forecast team volume
    f = f.with_columns(
        o_sh_tgt=(c("a_targets") / c("t_tgt").clip(1)) * c("po_team_targets").fill_null(34),
        o_sh_car=(c("a_carries") / c("t_car").clip(1)) * c("po_team_carries").fill_null(26),
        o_sh_att=(c("a_attempts") / c("t_att").clip(1)) * c("po_team_targets").fill_null(34))
    oracles = {
        "actual share": ["o_sh_tgt", "o_sh_car", "o_sh_att"],
        "actual volume": ["a_targets", "a_carries", "a_attempts"],
        "actual volume and touchdowns": ["a_targets", "a_carries", "a_attempts", "a_td",
                                         "a_pass_td"],
        "actual team fantasy points": ["t_pts"],
    }
    base = on_rows(ranges(walk(f, BASE), f), f)
    print(f"base (lasso on the composed line and experts): {base['loss'].mean():.4f}, "
          f"mean miss {(base['mean'] - base['y']).abs().mean():.3f} points")
    for name, extra in oracles.items():
        d = on_rows(ranges(walk(f, BASE + extra), f), f)
        by = {p: round(compare(d.filter(c("position") == p), base)["gain"], 1) for p in POSITIONS}
        print(f"oracle {name:30s} score {d['loss'].mean():.4f} removes "
              f"{compare(d, base)['gain']:.1f}%  by position {by}")
    for p in POSITIONS:
        print(f"base score {p}: {base.filter(c('position') == p)['loss'].mean():.4f}")

    # fitting noise: the same model on five row orders within each week
    scores = [base["loss"].mean()]
    for seed in range(1, 6):
        d = on_rows(ranges(walk(f, BASE, order_seed=seed), f), f)
        scores.append(d["loss"].mean())
    s = np.array(scores)
    print(f"fit noise across 6 row orders: score {s.min():.4f} to {s.max():.4f}, "
          f"spread {100 * (s.max() - s.min()) / s.mean():.3f}%")

    # split-half repeatability on yardstick rows: odd against even games of a player-season
    rows = f.join(load("bars").filter((c("variant") == "ecr_lasso_half") & c("y").is_not_null())
                  .select(*KEYS, bar="mean"), on=KEYS)
    rows = rows.with_columns(
        miss=c("y") - c("bar"), vol=c("a_vol"),
        ppt=c("y") / c("a_vol").clip(1))
    rows = rows.sort("gsis_id", "week_id").with_columns(
        half=(pl.int_range(pl.len()) % 2).over("gsis_id", "season"))
    print("\nsplit-half repeatability (Spearman-Brown), player-seasons with 8+ games")
    for p in POSITIONS:
        line = [p]
        for col, label in (("y", "points"), ("vol", "volume"), ("ppt", "points per touch"),
                           ("miss", "ECR bar's miss")):
            g = (rows.filter(c("position") == p).group_by("gsis_id", "season")
                 .agg(a=c(col).filter(c("half") == 0).mean(),
                      b=c(col).filter(c("half") == 1).mean(), n=pl.len())
                 .filter(c("n") >= 8))
            r = np.corrcoef(g["a"], g["b"])[0, 1]
            line.append(f"{label} {2 * r / (1 + r):.2f}")
        print("  " + ", ".join(line) + f"  (player-seasons {g.height})")


if __name__ == "__main__":
    main()
