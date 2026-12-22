"""The ladder, R0 to R4, on the yardstick rows. Saves `rungs.parquet` (every rung's scored rows)
and `extras.parquet` (the frame's extra columns the tests read)."""

from __future__ import annotations

import importlib

import numpy as np
import polars as pl

from common import CACHE, KEYS, compare, fmt, load, save, with_loss
from engine import load_frame, on_rows, ranges, walk
from pcf.baselines import scored
from pcf.baselines.lasso import FEATURES, Lasso
from pcf.data.gateway import for_expert
from pcf.validation import backtest
from pcf.validation.splits import steps

c = pl.col
line_points = importlib.import_module("02_frame").line_points

EXPERT_COLS = ["po_targets_if_plays", "po_carries_if_plays", "po_targets", "po_carries",
               "td_skill", "td_thrown", "cr_rec", "cr_rush", "cr_pass", "cr_qbr", "catch", "att",
               "qcar", "p_active", "p_absent", "part_share", "elo_pts", "elo_margin"]
ECR_COLS = ["ecr_rank", "ecr_log", "ecr_inv", "ecr_sd", "ecr_best", "ecr_worst", "ecr_prev",
            "ecr_prev3", "ecr_move", "ecr_new", "sd_prev", "sd_sum", "sd_mean_past"]


def lasso_features() -> None:
    """The box-score lasso's features at the Saturday run, saved for tests beside it."""
    cls = scored(Lasso, "half")
    expert = type("LassoSat", (cls,), {"run": "saturday"})()
    gw = for_expert(expert)
    every = steps(gw.calendar, expert.cadence, range(2019, 2025), expert.run, None)
    f = backtest.feature_history(expert, gw, every)
    save(f.select(*KEYS, *FEATURES).unique(KEYS), "lasso_features")


def anchored(f: pl.DataFrame, imp: str, name: str) -> pl.DataFrame:
    """R1 with the team-points anchor (I990): a team's expected TDs, scrimmage yards and
    passing TDs from its implied points (fit on earlier seasons' team-games), split by each
    player's expected TD and yard shares."""
    keys = ["game_id", "team"]
    teams = f.group_by(*keys, "season").agg(
        td=c("a_td").sum(), ptd=c("a_pass_td").sum(),
        yds=(c("a_rec_yds") + c("a_rush_yds")).sum(), imp=c(imp).first())
    fits = []
    for season in range(2020, 2025):
        past = teams.filter((c("season") < season) & c("imp").is_not_null() & (c("yds") > 0))
        if past.height < 100:
            continue
        row = {"season": season}
        for col in ("td", "ptd", "yds"):
            row[f"slope_{col}"], row[f"icpt_{col}"] = np.polyfit(
                past["imp"].to_numpy(), past[col].to_numpy().astype(float), 1)
        fits.append(row)
    fits = pl.DataFrame(fits).with_columns(c("season").cast(f["season"].dtype))
    assert not set(fits.columns) - {"season"} & set(f.columns), "fit columns collide"
    x = f.join(fits, on="season", how="left", maintain_order="left")
    yds = (c("l_rec_yds") + c("l_rush_yds")) * c("p_active").fill_null(0)
    x = x.with_columns(_yds=yds).with_columns(
        s_td=c("td_skill").sum().over(keys), s_ptd=c("td_thrown").sum().over(keys),
        s_yds=c("_yds").sum().over(keys))
    has = c(imp).is_not_null() & c("slope_td").is_not_null()
    scale = pl.when(has).then(
        ((c("icpt_yds") + c("slope_yds") * c(imp)) / c("s_yds")).clip(0.7, 1.3)).otherwise(1.0)
    x = x.with_columns(
        m_td=pl.when(has).then(c("l_td") / c("s_td") * (c("icpt_td") + c("slope_td") * c(imp)))
        .otherwise(c("l_td")),
        m_pass_td=pl.when(has & (c("l_pass_td") > 0))
        .then(c("l_pass_td") / c("s_ptd") * (c("icpt_ptd") + c("slope_ptd") * c(imp)))
        .otherwise(c("l_pass_td")),
        m_rec_yds=c("l_rec_yds") * scale, m_rush_yds=c("l_rush_yds") * scale,
        m_pass_yds=c("l_pass_yds") * scale, m_rec=c("l_rec"), m_int=c("l_int"),
        m_fum=c("l_fum"), m_two=c("l_two"))
    return f.with_columns(x.select(line_points("m_", 0.5).alias(name)))


def features(f: pl.DataFrame) -> pl.DataFrame:
    f = anchored(f.rename({"r1": "r1_raw"}), "elo_pts", "r1")
    f = anchored(f, "imp_close", "r1_close")
    f = anchored(f, "imp_open", "r1_open")
    return f.with_columns(
        ecr_log=c("ecr_rank").log(), ecr_inv=1 / c("ecr_rank"),
        ecr_move=c("ecr_rank") - c("ecr_prev"),
        ecr_new=c("ecr_prev").is_null().cast(pl.Float64),
        ecr_prev=c("ecr_prev").fill_null(c("ecr_rank")),
        ecr_prev3=c("ecr_prev3").fill_null(c("ecr_rank")))


def with_points(f: pl.DataFrame, rec: float, y: str) -> pl.DataFrame:
    """The frame in another scoring: outcome and stat lines scored at read time."""
    g = f.with_columns(y=c(y))
    return g.with_columns(
        r1_raw=c("r1_raw") + (rec - 0.5) * c("l_rec"),
        r1=c("r1") + (rec - 0.5) * c("l_rec"))


def rung(mean: pl.DataFrame, frame: pl.DataFrame) -> pl.DataFrame:
    return on_rows(ranges(mean, frame), frame)


def column(frame: pl.DataFrame, name: str) -> pl.DataFrame:
    return frame.filter(c("week_id") >= 201901).select(*KEYS, mean=c(name))


def main():
    if not (CACHE / "lasso_features.parquet").exists():
        lasso_features()
    f = features(load_frame())
    save(f, "model_frame")
    bars = load("bars")
    meta = f.select(*KEYS, "position", "season", "week_id")
    rows = bars.filter(c("variant") == "ecr_iso_half").filter(c("y").is_not_null()).select(KEYS)

    def bar(name):
        b = bars.filter((c("variant") == name) & c("y").is_not_null())
        return with_loss(b.join(rows, on=KEYS, how="semi").join(meta, on=KEYS, how="inner"))

    out = {}
    print("yardstick rows", rows.height)
    for scoring in ("half", "ppr"):
        for b in ("ecr_iso", "ecr_ridge", "ecr_lasso", "lasso", "rolling4", "season",
                  "last_season"):
            d = bar(f"{b}_{scoring}")
            out[f"{b}_{scoring}"] = d
            print(f"{b:12s}{scoring}: rows {d.height} score {d['loss'].mean():.4f} "
                  f"cover {d['cover'].mean():.3f}")

    for scoring, rec, y in (("half", 0.5, "y"), ("ppr", 1.0, "y_ppr"), ("std", 0.0, "y_std")):
        g = with_points(f, rec, y)
        preds = {
            "R1": column(g, "r1"),
            "R1_raw": column(g, "r1_raw"),
            "R2": walk(g, ["r1"]),
            "R3": walk(g, EXPERT_COLS),
        }
        if scoring == "half":
            preds["R1_close"] = column(g, "r1_close")
            preds["R2_close"] = walk(g, ["r1_close"])
            preds["R2_raw"] = walk(g, ["r1_raw"])
            lf = load("lasso_features")
            gl = g.join(lf, on=KEYS, how="left", suffix="_l")
            preds["R0_tiered"] = walk(gl.filter(c("games").is_not_null()),
                                      [x for x in FEATURES if x in gl.columns])
        for name, p in preds.items():
            out[f"{name}_{scoring}"] = rung(p, g)
            save(p, f"mean_{name}_{scoring}")
        # R4: the best ECR-free rung plus ECR (this week and past weeks)
        best = min(("R2", "R3"), key=lambda n: out[f"{n}_{scoring}"]["loss"].mean())
        h = g.join(preds[best].rename({"mean": "best"}), on=KEYS, how="left").filter(
            c("ecr_rank").is_not_null() & c("best").is_not_null())
        p4 = walk(h, ["best", *ECR_COLS], first=202101)
        p4b = walk(h, ["best", *EXPERT_COLS, *ECR_COLS], first=202101)
        for name, p in (("R4", p4), ("R4_full", p4b)):
            out[f"{name}_{scoring}"] = rung(p, g)
            save(p, f"mean_{name}_{scoring}")
        print(scoring, "best ECR-free rung for R4:", best)
    save(pl.concat([d.select(*KEYS, "week_id", "season", "position", "y", "mean", "q10", "q50",
                             "q90", "loss", "cover").with_columns(rung=pl.lit(k))
                    for k, d in out.items()], how="vertical_relaxed"), "rungs")

    for scoring in ("half", "ppr", "std"):
        bar_names = [k for k in out if k.startswith("ecr_") and k.endswith(scoring)]
        base_bar = min(bar_names, key=lambda k: out[k]["loss"].mean()) if bar_names else None
        r0 = f"lasso_{scoring}" if f"lasso_{scoring}" in out else None
        print(f"\n== {scoring} (ECR bar: {base_bar})")
        for k, d in out.items():
            if not k.endswith(scoring) or k.startswith(("ecr", "rolling", "season", "last_s")):
                continue
            line = f"{k:16s} rows {d.height} score {d['loss'].mean():.4f} cover {d['cover'].mean():.3f}"
            if base_bar:
                line += f"  vs bar {fmt(compare(d, out[base_bar]))}"
            if r0:
                line += f"  vs R0 {fmt(compare(d, out[r0]))}"
            print(line)


if __name__ == "__main__":
    main()
