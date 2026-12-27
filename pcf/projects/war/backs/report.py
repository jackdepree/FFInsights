# ruff: noqa: E501
"""Version 7 against version 6 (decision 0140): the weekly rows, who moves among backs and
quarterbacks 2021-2024, the roster-change test, the sizing multipliers and how the value repeats.
Run from pcf/:  python projects/war/backs/report.py"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.core import registry
from pcf.config import get_config
from pcf.core.seal import seal
from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.experts.voe import rct

c = pl.col
SEASONS = (2021, 2022, 2023, 2024)
NAMED = ("Christian McCaffrey", "Devon Achane", "Jonathan Taylor")
ID_COLS = ("game_id", "team", "side", "model_version", "run_id")


def load(version: int, table: str) -> pl.DataFrame:
    run = registry.projects()["war"]["history_runs"][version]
    return pl.read_parquet(get_config().zone("outputs") / "war" / run / f"{table}.parquet")


def weekly(say) -> None:
    a, b = load(6, "units"), load(7, "units")
    j = a.join(b, on=["game_id", "team", "side"], suffix="_7")
    say(f"## Weekly rows: {a.height} in version 6, {b.height} in 7, {j.height} matched; same columns {a.columns == b.columns}")
    worst, nulls = 0.0, 0
    for col in a.columns:
        if col in ID_COLS:
            continue
        x, y = j[col], j[f"{col}_7"]
        nulls += int((x.is_null() != y.is_null()).sum())
        if x.dtype.is_float():
            worst = max(worst, float((x - y).abs().max() or 0.0))
        elif not x.equals(y, null_equal=True):
            say(f"  DIFFERS: {col}")
    say(f"  every row, every column but the version and run ids: largest number difference {worst:.1e}, null in one only {nulls}")


def history(say) -> None:
    a, b = load(6, "history"), load(7, "history")
    j = a.join(b, on=["gsis_id", "season", "side"], how="full", suffix="_7")
    lone = j.filter(c("gsis_id").is_null() | c("gsis_id_7").is_null())
    say(f"\n## History: {a.height} rows in version 6, {b.height} in 7, {lone.height} in one only. Rows changed, by group:")
    for col in ("vol", "grade", "rate", "points", "season_points", "forward_points", "multiplier", "mean", "voe_points"):
        d = j.filter((c(col) - c(f"{col}_7")).abs() > 1e-9).group_by("group").len().sort("group")
        say(f"- {col}: " + (", ".join(f"{g} {n}" for g, n in d.rows()) or "none"))


def sizes(say) -> None:
    say("\n## How far other positions move (2021-2024, points a player-season: typical and largest change)")
    j = load(6, "history").join(load(7, "history"), on=["gsis_id", "season", "side"], suffix="_7").filter(c("season").is_in(list(SEASONS)))
    for col in ("season_points", "forward_points"):
        d = j.with_columns(d=(c(f"{col}_7") - c(col)).abs()).group_by("group").agg(m=c("d").mean(), x=c("d").max(), size=c(col).abs().mean()).sort("group")
        say(f"- {col}: " + "; ".join(f"{g} {m:.2f} / {x:.1f} (value itself {z:.1f})" for g, m, x, z in d.rows()))
    build = Path(__file__).parents[1] / "build"
    old, new = pl.read_csv(build / "board_2024_v3.csv"), pl.read_csv(build / "board_2024_v4.csv")
    k = old.join(new, on=["name", "grp", "team", "n"], suffix="_7")
    d = k.filter((c("war_season") - c("war_season_7")).abs() > 0.002).group_by("grp").len().sort("grp")
    say("2024 board, players whose war_season moves, v3 to v4: " + ", ".join(f"{g} {n}" for g, n in d.rows()))


def movers(say, names: pl.DataFrame) -> None:
    for grp in ("RB", "QB"):
        x = {}
        for v in (6, 7):
            h = load(v, "history").filter((c("group") == grp) & c("season").is_in(list(SEASONS)))
            t = h.group_by("gsis_id").agg(points=c("forward_points").sum(), season_points=c("season_points").sum())
            x[v] = t.with_columns(
                rank=c("points").rank("ordinal", descending=True), srank=c("season_points").rank("ordinal", descending=True)
            ).join(names, on="gsis_id", how="left")
        both = x[6].join(x[7].select("gsis_id", p7="points", r7="rank", s7="season_points", sr7="srank"), on="gsis_id")
        say(f"\n## {grp}: top 15 by forward points summed 2021-2024, before (version 6) and after (7)")
        say("| # | Version 6 | points | Version 7 | points |")
        say("|---|---|---|---|---|")
        for i, (a, b) in enumerate(zip(x[6].sort("rank").head(15).iter_rows(named=True), x[7].sort("rank").head(15).iter_rows(named=True), strict=True), 1):
            say(f"| {i} | {a['name']} | {a['points']:.0f} | {b['name']} | {b['points']:.0f} |")
        for label, col in (("forward value", ("rank", "r7")), ("season value", ("srank", "sr7"))):
            top = both.filter((c(col[0]) <= 32) | (c(col[1]) <= 32)).with_columns(d=c(col[0]).cast(pl.Int64) - c(col[1]).cast(pl.Int64))
            line = lambda q: ", ".join(f"{r['name']} {r[col[0]]}->{r[col[1]]}" for r in q.iter_rows(named=True))
            say(f"{label}, in either top 32: up most {line(top.sort('d', descending=True).head(5))}; down most {line(top.sort('d').head(5))}")
        if grp == "RB":
            say("\n## The named backs: forward points (rank among backs) and season points, version 6 -> 7")
            for name in NAMED:
                r = both.filter(c("name") == name).row(0, named=True)
                say(f"- **{name}**, 2021-2024 summed: forward {r['points']:.0f} ({r['rank']}) -> {r['p7']:.0f} ({r['r7']}); season {r['season_points']:.0f} ({r['srank']}) -> {r['s7']:.0f} ({r['sr7']})")
                per = []
                for v in (6, 7):
                    h = load(v, "history").filter((c("group") == "RB") & c("season").is_in(list(SEASONS)))
                    h = h.with_columns(rank=c("forward_points").rank("ordinal", descending=True).over("season"))
                    per.append(h.filter(c("gsis_id") == r["gsis_id"]).select("season", "forward_points", "rank", "season_points"))
                for row in per[0].join(per[1], on="season", suffix="_7").sort("season").iter_rows(named=True):
                    say(f"  - {row['season']}: forward {row['forward_points']:.1f} ({row['rank']}) -> {row['forward_points_7']:.1f} ({row['rank_7']}); season {row['season_points']:.1f} -> {row['season_points_7']:.1f}")


def roster(say) -> None:
    d = Path(get_config().zone("interim")) / "voe"
    plays = pl.read_parquet(d / "outcomes.parquet").filter(c("season") <= 2024)
    on = pl.read_parquet(d / "on_field.parquet")
    sides = plays.select("game_id", "play_id", "season", "posteam")
    on = on.filter(c("side") == "offense").join(sides, on=["game_id", "play_id"]).rename({"posteam": "team"})
    on = on.drop_nulls("gsis_id")
    if "group" not in on.columns:
        on = on.with_columns(group=pl.lit("x"))
    tr = rct.team_rates(plays)
    errs = {}
    for v in (6, 7):
        h = load(v, "history").filter(c("side") == "o")
        vals = h.select("gsis_id", season=c("season").cast(pl.Int32), v=c("forward_points") / c("plays")).drop_nulls("v")
        sums = rct.sums_of(on, {"v": vals}).with_columns(c("season").cast(pl.Int32))
        ds = rct.table(tr, sums, "offense").filter(c("season") >= 2018)
        se0, se1, keys, ss = [], [], [], []
        for t in SEASONS:
            a, b = ds.filter(c("season") < t), ds.filter(c("season") == t).sort("team")
            y = b["rate"].to_numpy()
            se0.append((y - rct._fit_predict("ols", a, b, ["last"])) ** 2)
            se1.append((y - rct._fit_predict("ols", a, b, ["last", "v"])) ** 2)
            keys.append(b["team"].to_numpy())
            ss.append(np.full(b.height, t))
        errs[v] = rct.summarize(*(np.concatenate(z) for z in (se0, se1, keys, ss)))
    diff, lo, hi = rct.versus(errs[7], errs[6])
    say("\n## Offense roster-change test, forward value, 2021-2024 (already known not to be visible: a planted 0.3-point loss was found 23% of the time)")
    say(f"Version 6 removes {100 * errs[6].gain:.2f}% of last season's error, version 7 {100 * errs[7].gain:.2f}%: {100 * diff:+.2f} points (90% {100 * lo:+.2f} to {100 * hi:+.2f})")


def sizing(say) -> None:
    m = load(7, "multipliers")
    t = m.group_by("through").agg(spread=c("tau").first(), ones=(c("m") == 1).sum(), terms=pl.len()).sort("through")
    say("\n## Sizing multipliers (F1523): none may be the all-1.0 case")
    say("| Fit through | Spread around 1 | Terms at exactly 1.0 |")
    say("|---|---|---|")
    for r in t.iter_rows(named=True):
        say(f"| {r['through']} | {r['spread']:.2f} | {r['ones']} of {r['terms']} |")


def repeats(say) -> None:
    say("\n## Does a back's value repeat? (season to season, backs with 200+ plays both years, 2016-2024)")
    for v in (6, 7):
        h = load(v, "history").filter((c("group") == "RB") & (c("plays") >= 200))
        h = h.with_columns(per=c("forward_points") / c("plays"))
        for col, lab in (("rate", "rate a play"), ("per", "forward value a play")):
            j = h.select("gsis_id", "season", a=col).join(h.select("gsis_id", season=c("season") - 1, b=col), on=["gsis_id", "season"]).drop_nulls()
            say(f"- version {v}, {lab}: r {np.corrcoef(j['a'], j['b'])[0, 1]:+.3f} ({j.height} pairs)")


def main() -> None:
    lines: list[str] = []

    def say(t: str) -> None:
        lines.append(t)
        print(t, flush=True)

    view = Gateway().view(END_OF_TIME, "retrospective", {"player_game": ("roster",)})
    names = view.table("player_game", seasons=list(SEASONS)).select("gsis_id", name="full_name").unique("gsis_id")
    weekly(say)
    history(say)
    sizes(say)
    movers(say, names)
    roster(say)
    sizing(say)
    repeats(say)
    (Path(__file__).parent / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    seal()
    main()
