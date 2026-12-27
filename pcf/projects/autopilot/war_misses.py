# ruff: noqa: E501
"""What WAR's biggest weekly misses share, 2018-2020 only, from columns known before kickoff.

    PYTHONPATH=src python -X utf8 projects/autopilot/war_misses.py

A description, not a test: many columns are looked at and nothing is held out. Forecasts are WAR
version 1's saved walk-forward units. No 2021-2024 row is read into any number; no saved WAR weekly
forecast covers 2016-2017. A miss is what happened minus the forecast, in the units' own terms (EPA a
play, turned round for a defense), so positive always means the unit did better than forecast."""

from pathlib import Path

import numpy as np
import polars as pl
from tables import regulars_out  # noqa: E402  (same folder)

from pcf.config import get_config
from pcf.experts.war import data as D

c = pl.col
YEARS = [2018, 2019, 2020]


def table() -> pl.DataFrame:
    saved = get_config().zone("outputs") / "war" / "a8774897749247efa568f2b4e8a69108"
    u = pl.read_parquet(saved / "units.parquet").filter(c("season").is_in(YEARS))
    u = u.select("game_id", "team", "side", "season", "week", "mean", "actual")
    f = D.frames(range(2018, 2021))
    g = f.games.filter(c("season").is_in(YEARS)).sort("team", "season", "week")
    g = g.with_columns(
        new_qb=(c("qb_id") != c("qb_id").shift(1).over("team", "season")).cast(pl.Float64),
        short_week=(c("rest") < 6).cast(pl.Float64),
    )
    mine = g.select(
        "game_id",
        "team",
        "opponent",
        "home",
        "rest",
        "short_week",
        "div_game",
        "new_qb",
        "total_line",
        "spread",
    )
    theirs = g.select("game_id", opponent="team", opp_rest="rest", opp_new_qb="new_qb")
    d = u.join(mine, on=["game_id", "team"]).join(theirs, on=["game_id", "opponent"])
    other = u.select("game_id", opponent="team", side="side", opp_mean="mean")
    other = other.with_columns(
        side=pl.when(c("side") == "o").then(pl.lit("d")).otherwise(pl.lit("o"))
    )
    d = d.join(other, on=["game_id", "opponent", "side"])
    out = regulars_out(f, u.drop("mean", "actual"))
    groups = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]
    counts = out.filter(c("grp").is_in(groups)).with_columns(v=pl.lit(1.0))
    wide = counts.pivot(
        on="grp", index=["game_id", "team", "side"], values="v", aggregate_function="first"
    )
    d = d.join(
        wide.rename({x: f"own_out_{x}" for x in wide.columns[3:]}),
        on=["game_id", "team", "side"],
        how="left",
    )
    across = wide.rename({"team": "opponent", **{x: f"opp_out_{x}" for x in wide.columns[3:]}})
    across = across.with_columns(
        side=pl.when(c("side") == "o").then(pl.lit("d")).otherwise(pl.lit("o"))
    )
    d = d.join(across, on=["game_id", "opponent", "side"], how="left")
    d = d.with_columns(
        [c(x).fill_null(0.0) for x in d.columns if x.startswith(("own_out_", "opp_out_"))]
    )
    d = d.with_columns(miss=c("actual") - c("mean")).sort("team", "side", "season", "week")
    d = d.with_columns(last_miss=c("miss").shift(1).over("team", "side", "season").fill_null(0),
                       season_miss=((c("miss").cum_sum().over("team", "side", "season") - c("miss")) / (c("miss").cum_count().over("team", "side", "season") - 1)).fill_nan(0).fill_null(0))  # fmt: skip
    return d.with_columns(c("home", "div_game").cast(pl.Float64), week=c("week").cast(pl.Float64))


COLS = [
    "mean",
    "opp_mean",
    "home",
    "rest",
    "opp_rest",
    "short_week",
    "div_game",
    "week",
    "new_qb",
    "opp_new_qb",
    "total_line",
    "spread",
    "last_miss",
    "season_miss",
]


LEADS = """## What it says

- **The forecast doesn't look at who the unit is playing.** It misses low when the opponent's own WAR forecast is weak and high when it is strong (r -0.20 offense, -0.30 defense, same sign every season). This is by far the biggest lead.
- **Favorites beat their forecast** (the spread column: negative means favored). Much of that is likely the same thing: the opponent, and what the market knows.
- **A missing quarterback still isn't fully counted** (version 1 has no quarterback seat; F1171 already covers the offense). For a defense, an opposing regular quarterback being out goes with doing better than forecast.
- **The size of the miss has almost nothing to go on:** every correlation is 0.06 or less.

Draft ideas from this are in [`IDEAS.md`](../IDEAS.md), I1275 to I1278. None is tested."""


def main() -> None:
    d = table()
    cols = COLS + sorted(x for x in d.columns if x.startswith(("own_out_", "opp_out_")))
    lines = [
        "# WAR's biggest weekly misses, 2018-2020",
        "",
        "What goes with them, from columns known before kickoff. A description of three seasons, not a test: about "
        f"{2 * len(cols)} columns a side were looked at, so a few will line up by chance. Forecast: WAR version 1's saved walk-forward units "
        "(no saved WAR weekly forecast covers 2016-2017). Script: [`war_misses.py`](war_misses.py).",
        "",
    ]
    for side, name in (("o", "Offense"), ("d", "Defense")):
        s = d.filter(c("side") == side)
        miss = s["miss"].to_numpy()
        size = np.abs(miss)
        big = size >= np.quantile(size, 0.9)
        lines += [f"## {name}: {s.height} unit-games", "",
                  f"Typical miss {np.sqrt((miss**2).mean()):.3f} EPA a play; average miss {miss.mean():+.3f}. "
                  f"The biggest tenth are at least {np.quantile(size, 0.9):.3f}; {100 * (miss[big] > 0).mean():.0f}% of them are above the forecast.", "",
                  "Columns that line up with the miss's direction, or its size, with the same sign in all three seasons (top 6 each):", "",
                  "| Column | Goes with | r, three seasons | r by season | Biggest tenth's mean | Everyone's mean | Games where it isn't 0 |", "|---|---|---|---|---|---|---|"]  # fmt: skip
        for label, y in (("direction", miss), ("size", size)):
            found = []
            for col in cols:
                x = s[col].to_numpy().astype(float)
                if np.nanstd(x) == 0:
                    continue
                by = []
                for year in YEARS:
                    m = (s["season"] == year).to_numpy()
                    by.append(np.corrcoef(x[m], y[m])[0, 1] if np.std(x[m]) else 0.0)
                if min(by) > 0 or max(by) < 0:
                    r = np.corrcoef(x, y)[0, 1]
                    found.append((abs(r), col, r, by, x[big].mean(), x.mean(), int((x != 0).sum())))
            for _, col, r, by, a, b, n in sorted(found, reverse=True)[:6]:
                lines.append(
                    f"| {col} | {label} | {r:+.3f} | {', '.join(f'{v:+.2f}' for v in by)} | {a:.3f} | {b:.3f} | {n} |"
                )
        lines.append("")
    lines += [LEADS]
    out = __file__.replace("war_misses.py", "WAR_MISSES.md")
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(
        d.group_by("side", "season")
        .agg(a=c("actual").mean(), m=c("mean").mean(), n=pl.len())
        .sort("side", "season")
    )


if __name__ == "__main__":
    main()
