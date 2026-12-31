"""The vault run, frozen: every model and input as built (FREEZE.md), scored on one season.

    ... 13_vault.py                      dry run on 2024 (must reproduce the build's 2024 numbers)
    ... 13_vault.py --season 2025 --open the vault. ONCE. Only after the build chat's review.

It stops before reading anything of the season if an input history has no rows for it (give the
new saved run with `--runs project=run_id`). Do not add a choice here after seeing 2025.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import polars as pl
from common import CACHE, READ

from pcf.baselines import scored as baseline
from pcf.baselines.averages import LastSeason, RollingAverage, SeasonAverage
from pcf.baselines.lasso import Lasso
from pcf.config import get_config
from pcf.core import tracking
from pcf.core.seal import unseal
from pcf.data.gateway import history_run
from pcf.products.fantasy_projections import (
    bar,
    blend,
    evaluate,
    frame,
    inputs,
    ranges,
    sources,
    walk,
)
from pcf.validation import backtest

c = pl.col
KEYS = ["gsis_id", "game_id"]
VAULT = 2025  # frozen: its one-time test is all of 2025 (decision 0158)
FIRST = 2019
BAR_FIT = "ridge"  # frozen: the strongest of the three fits on 2022-2024
BOX = {"box_lasso": Lasso, "rolling4": RollingAverage, "season_avg": SeasonAverage,
       "last_season": LastSeason}


def missing(season: int, runs: dict[str, str]) -> list[str]:
    """Input histories with no row of `season` (counted at the read, nothing else read)."""
    out = []
    for pid, version in sources.PINS.items():
        run = runs.get(pid) or history_run(pid, version)
        folder = READ / "outputs" / pid
        if "/" in pid and not (folder / run / "history.parquet").exists():
            folder = READ / "outputs" / pid.partition("/")[0]
        year = c("game_id").str.slice(0, 4).cast(pl.Int32)
        n = pl.scan_parquet(folder / run / "history.parquet").filter(year == season)
        if not n.select(pl.len()).collect().item():
            out.append(pid)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2024)
    ap.add_argument("--open", action="store_true", help="required for the vault season")
    ap.add_argument("--runs", nargs="*", default=[], help="project=run_id in place of a pin")
    args = ap.parse_args()
    season, runs = args.season, dict(r.split("=", 1) for r in args.runs)
    vault = season >= VAULT
    if vault and not args.open:
        raise SystemExit(f"{season} is the vault: pass --open (once, after review)")
    if vault:
        lack = missing(season, runs)
        if lack:
            raise SystemExit(f"nothing opened. No {season} rows in: {', '.join(lack)}")
        unseal()
    seasons = list(range(FIRST, season + 1))
    gw = sources.gateway(READ, last=season, runs=runs)
    f = frame.build(sources.view(gw), gw.calendar, seasons).frame
    with ProcessPoolExecutor(max_workers=3) as pool:
        means = {
            "r1": f.select(*KEYS, mean=c("r1")),
            "lasso": walk.walk(f, inputs.EXPERT, "lasso", pool=pool),
            "net": walk.walk(f, inputs.EXPERT, "net", pool=pool),
            "bar": bar.walk_fit(f, BAR_FIT).select(*KEYS, "mean"),
        }
    means["ecr_blend"], _ = blend.blend(means["bar"], means[blend.BASE], f, seasons)
    for name, cls in BOX.items():
        v = baseline(cls, "half")
        sat = type(f"{v.__name__}Sat", (v,), {"run": "saturday"})
        bt = backtest.run(sat(), gateway=gw, seasons=seasons, open_vault=vault)
        means[name] = bt.history.select(*KEYS, "mean")
    out = CACHE / f"vault_{season}"
    out.mkdir(exist_ok=True)
    rows = bar.yardstick(f, seasons=(season,))
    scored = {}
    for name, m in means.items():
        d = ranges.with_both(m, f, seasons)["chosen"]
        d.write_parquet(out / f"{name}.parquet")
        scored[name] = evaluate.on_rows(d, rows)
    lines = [f"season {season}, {rows.height} rows"]
    for name, d in scored.items():
        s = evaluate.summary(d)
        lines.append(f"{name}: score {s['score']:.4f}, 80% range holds {s['cover']:.3f}")
        if name != "bar":
            lines.append(f"  vs ECR bar {evaluate.fmt(evaluate.gain(d, scored['bar']))}")
    for name in ("lasso", "net"):
        for base in BOX:
            lines.append(f"{name} vs {base} {evaluate.fmt(evaluate.gain(scored[name], scored[base]))}")
    text = "\n".join(lines)
    print(text)
    (out / "result.txt").write_text(text, encoding="utf-8")
    if vault:
        tracking.use_store(get_config().data_dir / "mlflow")
        with tracking.attempt("fantasy-projections", name=f"vault {season}"):
            tracking.log_text(text, "vault.txt")
            tracking.mark_vault_opened("fantasy-projections")


if __name__ == "__main__":
    main()
