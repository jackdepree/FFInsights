# ruff: noqa: E501
"""Night batch N12, environment v2: I213, a level that follows the league, for the play mix
(environment#F159: the walk over-forecasts runs by 0.41 a team-game, 0.73 since 2022, because it
trains on every season from 2000 and the league runs less each year).

Environment's play-mix walks (`run.mix`): the baseline (each side's previous-8 means, the closing
spread and total) and the linear tax (the baseline plus the 11 conditions), fit walk-forward on every
earlier season. Two ways to let the level follow the league (fixed before the run):
- **the trend** (primary, the row's first): a season term, (season - 2012) / 10, in both;
- **the window** (second): each test season fit on the 5 seasons before it only.
Scored on runs (the target) and dropbacks, and for the taxes' check on all four outcomes. Weeks
resampled (1,000 draws, environment's `gain`).

Discovery only. Test seasons 2016-2024; the earlier-seasons check (W14) on 2008-2015. Gains per
season (W13) to `n12_level_seasons.csv`. The 2025 vault is never read.

Odds (the row's, written 2026-11-27 before any test; retro 6 moved the first to 70%; not changed
here): 65% clear for runs; +0.5% of runs' squared error (80% +0.1% to +1.2%); the taxes' gains
barely move (80% within +-0.1%).

Pass rule (written before the run, 2026-11-29): I213 graduates if the trend in the runs baseline
beats the shipped runs baseline on 2016-2024 with a 90% interval above 0. If only the window
clears, it graduates in that form, labelled the second form tried. The size is scored on the form
that graduates. "The taxes barely move" holds if each outcome's tax gain (linear against its own
baseline) changes by under 0.1 points with the level term in both. No copies: a season term isn't
weather, so the shuffled-weather null doesn't test it. A reversal on 2008-2015 is flagged (W14).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n12_level.py > projects/retro/batches/n12_level.txt
"""

from __future__ import annotations

from pathlib import Path

import polars as pl
from n12_common import EARLIER, SEED, TEST, base_cols, load, mix_rows, pct

from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L

c = pl.col
OUT = Path(__file__).with_name("n12_level_seasons.csv")
WINDOW = 5


def walkw(x: pl.DataFrame, y: str, cols: list[str], test: list[int], window: int | None = None) -> pl.DataFrame:
    if window is None:
        return L.walk(x, y, cols, test)
    return pl.concat([L.walk(x.filter(c("season") >= s - window), y, cols, [s]) for s in test])


def forms(x: pl.DataFrame, o: str, Ts: list[int]) -> dict[str, pl.DataFrame]:
    b = base_cols(o)
    lin = [*b, *D.TEAM_X]
    return {
        "base": walkw(x, o, b, Ts),
        "base_trend": walkw(x, o, [*b, "yr"], Ts),
        "base_w5": walkw(x, o, b, Ts, WINDOW),
        "lin": walkw(x, o, lin, Ts),
        "lin_trend": walkw(x, o, [*lin, "yr"], Ts),
        "lin_w5": walkw(x, o, lin, Ts, WINDOW),
    }


def miss(w: pl.DataFrame) -> dict[int, float]:
    return {int(s): float(v) for s, v in w.group_by("season").agg((c("y") - c("mean")).mean()).sort("season").iter_rows()}


def main() -> None:
    _, t = load()
    t = t.with_columns(yr=(c("season") - 2012) / 10)
    per = []
    print("I213: the play mix's level following the league (a season trend; a 5-season window), weeks resampled\n")
    verdict = {}
    for o in D.MIX:
        x = mix_rows(t, o)
        print(f"### {D.LABEL[o]} ({x.height:,} team-games)")
        for lab, Ts in (("2016-2024", TEST), ("2008-2015", EARLIER)):
            f = forms(x, o, Ts)
            gt, gw = L.gain(f["base_trend"], f["base"], seed=SEED), L.gain(f["base_w5"], f["base"], seed=SEED)
            tax0, taxt, taxw = (L.gain(f[a], f[b], seed=SEED) for a, b in (("lin", "base"), ("lin_trend", "base_trend"), ("lin_w5", "base_w5")))
            print(f"- {lab}: the baseline with the trend {gt.fmt()}; with the window {gw.fmt()}")
            print(f"    the tax (linear against its baseline): as shipped {pct(tax0.share)}; with the trend in both {pct(taxt.share)} (moves {100 * (taxt.share - tax0.share):+.2f} points); with the window {pct(taxw.share)} ({100 * (taxw.share - tax0.share):+.2f})")
            if o in ("runs", "dropbacks"):
                m0, mt, mw = miss(f["base"]), miss(f["base_trend"]), miss(f["base_w5"])
                print("    the baseline's miss a team-game by season (actual less forecast): " + ", ".join(f"{s} {m0[s]:+.2f}/{mt[s]:+.2f}/{mw[s]:+.2f}" for s in m0) + "  (as shipped/trend/window)")
            for s, v in L.by_season(f["base_trend"], f["base"]).items():
                per.append({"outcome": o, "window": lab, "season": s, "form": "trend", "gain": v})
            for s, v in L.by_season(f["base_w5"], f["base"]).items():
                per.append({"outcome": o, "window": lab, "season": s, "form": "window", "gain": v})
            verdict[(o, lab)] = (gt, gw, tax0, taxt, taxw)
        print()
    pl.DataFrame(per).write_csv(OUT)
    gt, gw, *_ = verdict[("runs", "2016-2024")]
    form = "trend" if gt.clear() else ("window" if gw.clear() else None)
    print(f"== runs: the trend {'clears' if gt.clear() else 'does not clear'}; the window {'clears' if gw.clear() else 'does not clear'} -> {'GRADUATES (' + form + ')' if form else 'killed'}")
    moves = {o: 100 * (verdict[(o, '2016-2024')][3].share - verdict[(o, '2016-2024')][2].share) for o in D.MIX}
    print("== the taxes' gains move (points, trend in both, 2016-2024): " + ", ".join(f"{o} {v:+.2f}" for o, v in moves.items()) + f" -> barely move (all under 0.1): {all(abs(v) < 0.1 for v in moves.values())}")


if __name__ == "__main__":
    main()
