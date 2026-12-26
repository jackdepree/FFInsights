"""The other scoring formats, the checks left over, and every published variant's walk-forward
history in the standard schema, tracked in MLflow (all under this checkout's data folder).

Variants: `r1` (the stat line and its points), `lasso`, `net`, `ecr_blend` (name some to save only
those). A custom format is
the stored line scored, with ranges from the stored walk-forward lines and actuals.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta

import polars as pl

from common import CACHE, SEASONS, TEST, load, save, scored, views
from pcf.config import get_config
from pcf.core import tracking
from pcf.core.contract import check_output
from pcf.products.fantasy_projections import bar, blend, evaluate, inputs, line, ranges, walk
from pcf.products.fantasy_projections.scoring import FORMATS, STATS

c = pl.col
KEYS = ["gsis_id", "game_id"]
PROJECT = "fantasy-projections"
VARIANTS = ("r1", "lasso", "net", "ecr_blend")
TARGET = {"half": "y", "ppr": "y_ppr", "standard": "y_standard"}


def means(f: pl.DataFrame, pool) -> tuple[dict, dict]:
    """Each format's means: r1, lasso, net, the bar (best of the three fits) and the blend."""
    V = views(f)
    out, report = {}, {}
    for fmt in FORMATS:
        r1 = line.points(f, fmt, "m_")
        g = f.with_columns(y=c(TARGET[fmt]), r1=r1)
        if fmt == "half":
            m = {"lasso": load("mean_expert_lasso"), "net": load("mean_expert_net")}
            b, mix = load("bar_ridge").select(*KEYS, "mean"), load("mean_blend")
        else:
            m = {k: walk.walk(g, inputs.EXPERT, k, pool=pool) for k in ("lasso", "net")}
            fits = {k: bar.walk_fit(g, k).select(*KEYS, "mean") for k in bar.FITS}
            chosen = {k: ranges.with_both(v, g, SEASONS)["chosen"] for k, v in fits.items()}
            best = min(chosen, key=lambda k: evaluate.summary(evaluate.on_rows(chosen[k], V["yardstick"]))["score"])
            b = fits[best]
            mix, _ = blend.blend(b, m[blend.BASE], g, SEASONS)
            report[f"{fmt} bar fit"] = best
        out[fmt] = {"r1": g.select(*KEYS, mean=c("r1")), **m, "bar": b, "ecr_blend": mix}
        d = {k: ranges.with_both(v, g, SEASONS)["chosen"] for k, v in out[fmt].items()}
        on = {k: evaluate.on_rows(v, V["yardstick"]) for k, v in d.items()}
        for k in on:
            report[f"{fmt} {k}"] = evaluate.summary(on[k])
            if k != "bar":
                report[f"{fmt} {k} vs bar"] = evaluate.gain(on[k], on["bar"])
                report[f"{fmt} {k} cover by position"] = {
                    p: round(float(x["cover"].mean()), 3)
                    for (p,), x in on[k].join(f.select(*KEYS, "position"), on=KEYS, suffix="_f").group_by("position")
                }
        for k, v in d.items():
            save(v, f"scored_{k}_{fmt}")
        if fmt != "half":
            # the custom-format rule: R1's line in this format plus the model's half adjustment
            for kind in ("lasso", "net"):
                adj = out["half"][kind].join(out["half"]["r1"], on=KEYS, suffix="_r1")
                adj = adj.select(*KEYS, adj=c("mean") - c("mean_r1"))
                custom = out[fmt]["r1"].join(adj, on=KEYS).select(*KEYS, mean=c("mean") + c("adj"))
                x = ranges.with_both(custom, g, SEASONS)["chosen"]
                report[f"{fmt} custom {kind} vs direct fit"] = evaluate.gain(
                    evaluate.on_rows(x, V["yardstick"]), on[kind]
                )
    return out, report


def checks(f: pl.DataFrame, pool) -> dict:
    """Left over from the brief: the lasso against the four box-score baselines, and the ECR track
    built on the lasso instead of the net (reported, not shipped)."""
    V = views(f)
    report = {}
    lasso = scored("expert_lasso", f)
    for name in ("box_lasso", "rolling4", "season_avg", "last_season"):
        b = scored(name, f)
        for view in ("yardstick", "earlier 2019-21"):
            report[f"lasso vs {name}, {view}"] = evaluate.gain(
                evaluate.on_rows(lasso, V[view]), evaluate.on_rows(b, V[view])
            )
    the_bar = pl.read_parquet(CACHE / "bar.parquet")
    mix, _ = blend.blend(load("bar_ridge").select(*KEYS, "mean"), load("mean_expert_lasso"), f, SEASONS)
    r4 = walk.walk(f.filter(c("ecr_rank").is_not_null()), [*inputs.EXPERT, *inputs.ECR], "net", first=202101, pool=pool)
    for name, mean in (("blend on lasso", mix), ("r4 net", r4)):
        x = ranges.with_both(mean, f, SEASONS)["chosen"]
        report[f"{name} vs bar"] = evaluate.gain(
            evaluate.on_rows(x, V["yardstick"]), evaluate.on_rows(the_bar, V["yardstick"])
        )
    return report


def stamps(f: pl.DataFrame) -> pl.DataFrame:
    """Per week: `train_end`, half a day after the last kickoff of the earlier weeks."""
    w = f.group_by("week_id").agg(last=c("kickoff").max()).sort("week_id")
    w = w.with_columns(train_end=(c("last").shift(1) + timedelta(hours=12)))
    return w.select("week_id", "train_end")


def schema(f, rows: pl.DataFrame, quantity: str, model: str, run_id: str) -> pl.DataFrame:
    info = f.select(*KEYS, "week_id", as_of=c("moment")).join(stamps(f), on="week_id")
    x = rows.select(*KEYS, "mean", "q10", "q50", "q90").drop_nulls().join(info, on=KEYS)
    x = x.drop_nulls("train_end")
    utc = pl.Datetime("us", "UTC")
    return x.select(
        *KEYS,
        c("as_of").cast(utc),
        quantity=pl.lit(quantity),
        mean=c("mean").cast(pl.Float64),
        q10=c("q10").cast(pl.Float64),
        q50=c("q50").cast(pl.Float64),
        q90=c("q90").cast(pl.Float64),
        model=pl.lit(model),
        model_version=pl.lit("1"),
        run_id=pl.lit(run_id),
        train_end=c("train_end").cast(utc),
        cadence=pl.lit("in_season"),
    )


def stat_line(f: pl.DataFrame) -> dict[str, pl.DataFrame]:
    """Each stat of R1's line with tier ranges from the earlier weeks' lines and actuals."""
    out = {}
    for stat in STATS:
        p = ranges.prepared(f.select(*KEYS, mean=c(f"m_{stat}")), f, f"a_{stat}")
        out[stat] = ranges.tier_ranges(p, SEASONS)
    return out


def write(f: pl.DataFrame, report: dict, variants: tuple[str, ...]) -> None:
    tracking.use_store(get_config().data_dir / "mlflow")
    line_parts = stat_line(f)
    root = get_config().zone("outputs") / PROJECT
    last = f["kickoff"].max() + timedelta(hours=12)
    for variant in variants:
        with tracking.attempt(PROJECT, variant=variant, name=variant, train_end=last) as run:
            run_id = run.info.run_id
            parts = [
                schema(f, pl.read_parquet(CACHE / f"scored_{variant}_{fmt}.parquet"), f"fantasy_points_{fmt}", variant, run_id)
                for fmt in FORMATS
            ]
            if variant == "r1":
                parts += [schema(f, v, k, variant, run_id) for k, v in line_parts.items()]
            out = pl.concat(parts).sort("game_id", "gsis_id", "quantity")
            check_output(out, KEYS)
            (root / variant / run_id).mkdir(parents=True, exist_ok=True)
            out.write_parquet(root / variant / run_id / "history.parquet")
            metrics = {}
            for fmt in FORMATS:
                s = report[f"{fmt} {variant}"]
                g = report[f"{fmt} {variant} vs bar"]
                metrics |= {f"score_{fmt}": s["score"], f"cover_{fmt}": s["cover"],
                            f"gain_vs_ecr_{fmt}": g["gain"]}
            tracking.log_metrics(metrics)
            print(f"{variant}: {out.height} rows, run {run_id}", flush=True)


def gains() -> pl.DataFrame:
    """W13: each tested input's gain for each season and position beside the pooled gain."""
    rows = []
    for path in sorted(CACHE.glob("test_*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        test = path.stem.removeprefix("test_")
        rows.append((test, "pooled", "all", d["gain"]))
        rows += [(test, "season", k, v) for k, v in d["by season"].items()]
        rows += [(test, "position", k, v) for k, v in d["by position"].items()]
    return pl.DataFrame(rows, schema=["test", "cut", "value", "gain_pct"], orient="row")


def main() -> None:
    f = load("frame")
    with ProcessPoolExecutor(max_workers=3) as pool:
        out, report = means(f, pool)
        report |= checks(f, pool)
    write(f, report, tuple(sys.argv[1:]) or VARIANTS)
    gains().write_csv(get_config().zone("outputs") / PROJECT / "gains.csv")
    (CACHE / "outputs.json").write_text(json.dumps(report, default=str), encoding="utf-8")
    for k, v in report.items():
        print(k, v)
    print("seasons", SEASONS, "test", TEST)


if __name__ == "__main__":
    main()
