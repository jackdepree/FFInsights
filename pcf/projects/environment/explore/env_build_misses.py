"""Environment's build, where it misses: the saved walk-forward history's average miss (actual less
forecast) by condition group, with a 90% interval resampling weeks. The miss-lenses report
(`pcf.validation.misses`) is player-game; these are the game and team-game outputs, so the groups
are the conditions themselves plus the month and prime time.

Run from pcf/:  python projects/environment/explore/env_build_misses.py RUN_ID   (writes env_build_misses.txt)
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.environment import data as D

c = pl.col
OUT = Path(__file__).with_suffix(".txt")


def groups(prefix: str = "") -> dict[str, pl.Expr]:
    return {
        "all": pl.lit(True),
        "domes": c("dome"),
        "outdoors, calm (<10 mph, dry)": ~c("dome") & (c("wind") < 10) & (c("precip") < 0.02),
        "10-15 mph": ~c("dome") & c("wind").is_between(10, 15, closed="left"),
        "15+ mph": ~c("dome") & (c("wind") >= 15),
        "rain or snow (0.02+ in/h)": ~c("dome") & (c("precip") >= 0.02),
        "40°F or colder": ~c("dome") & (c("cold") >= 10),
        "December and later": c("kickoff").dt.month().is_in([12, 1]),
        "prime time": c("primetime"),
        "forecast weather (2022+)": c("wx_source") == "forecast",
    }


def interval(d: pl.DataFrame, rng: np.random.Generator) -> tuple[float, float]:
    weeks = d.group_by("season", "week").agg(s=c("miss").sum(), n=pl.len())
    s, n = weeks["s"].to_numpy(), weeks["n"].to_numpy()
    k = len(s)
    draws = [s[i].sum() / n[i].sum() for i in (rng.integers(0, k, k) for _ in range(1000))]
    return float(np.quantile(draws, 0.05)), float(np.quantile(draws, 0.95))


def table(x: pl.DataFrame, name: str, unit: str, say: list[str]) -> None:
    rng = np.random.default_rng(2026)
    say.append(f"## {name} ({unit}; actual less forecast)")
    for g, e in groups().items():
        d = x.filter(e)
        if d.height < 30:
            continue
        lo, hi = interval(d, rng)
        say.append(f"- {g}: {d['miss'].mean():+.2f} ({lo:+.2f} to {hi:+.2f}; {d.height:,} rows)")
    say.append("")


def main(run_id: str) -> None:
    out = get_config().zone("outputs") / "environment" / run_id
    v = D.view()
    g = D.games(v)
    t = D.team_games(v, g)
    gc = ["game_id", "dome", "wind", "precip", "cold", "kickoff", "primetime", "wx_source"]
    gm = pl.read_parquet(out / "game.parquet")
    say = [f"# Where environment v1 misses (run {run_id}, 2016-2024)", ""]
    tot = gm.filter(c("quantity") == "total").join(g.select(*gc, "total"), on="game_id")
    table(tot.with_columns(miss=c("total") - c("mean")), "The total (shipped: the close plus an intercept)", "points", say)
    lin = gm.filter(c("quantity") == "total_beyond_close").join(g.select(*gc, "total", "close_total"), on="game_id")
    lin = lin.with_columns(miss=c("total") - c("close_total") - c("mean"))
    table(lin, "The total beyond the close (the linear rung's number, not shipped)", "points", say)
    h = pl.read_parquet(out / "history.parquet")
    for o, unit in (("dropbacks", "dropbacks"), ("runs", "runs"), ("proe", "pass rate over expected"), ("yards_per_play", "yards")):
        x = h.filter(c("quantity") == o).join(t.select("game_id", "team", o), on=["game_id", "team"])
        x = x.join(g.select(*gc), on="game_id")
        miss = x.with_columns(miss=c(o) - c("mean")).drop_nulls("miss")
        table(miss, f"{o} (team-game, shipped rung)", unit, say)
    OUT.write_text("\n".join(say) + "\n", encoding="utf-8")
    print("\n".join(say))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "6fd6dfa86d524a9ab5be188c00f513d6")
