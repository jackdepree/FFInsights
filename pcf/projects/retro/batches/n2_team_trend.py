# ruff: noqa: E501
"""Night batch N2, stabilization v2: I186, the trend for teams (stabilization#F124's twin).

Stabilization's next-season team ladder (`report.teams_next`): M1 and the second pull, for 14 team
sides (7 rates, offense and defense). Here the pull plus the trend: one walk-forward fit (weighted,
no intercept, on pairs with earlier targets only) of next season's centred rate on [his M1, the
trend], the trend being the side's M1 change over its last two seasons (`nextseason.features`,
F124's term). Against the second pull alone (one slope on M1). Teams resampled (2,000 draws).

Discovery only (NIGHT_BATCHES.md, "How a batch runs"). Test targets 2018-2024 (stabilization's
test seasons); the earlier-seasons check (W14) on targets 2010-2017, which the walk forecasts
(team rates from 2006) and the build never scored. Gains per target season (W13) are saved to
`n2_team_trend_seasons.csv`. The 2025 vault is never read (stabilization stops at 2024).

Odds (the row's, IDEAS.md, written 2026-11-26 before any test; not changed here): 35% clear for 2+
of 14 sides; 2-6% where it is.

Pass rule (written before the run, 2026-11-29):
- A side counts if the pull plus the trend beats the second pull on 2018-2024 with a 90% interval
  above 0 (teams resampled) **and** beats all 19 shuffled copies (the trend moved to another team
  of the same target season, the fit rerun).
- I186 graduates if 2+ of 14 sides count (the row's bar). The odds' size is scored on the sides
  that count: 2-6% each.
- The earlier seasons (2010-2017) are reported for every side that counts; one whose interval
  there sits below 0 is flagged (W14 as amended: a reversal blocks shipping; a tie is reported).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n2_team_trend.py > projects/retro/batches/n2_team_trend.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.stabilization import common as K
from pcf.experts.stabilization import evaluate as E
from pcf.experts.stabilization import report as Rp
from pcf.experts.stabilization import walks as W
from pcf.validation import stabilize as S

c = pl.col
SEED = 186
TEST = list(range(2018, 2025))
EARLY = list(range(2010, 2018))
OUT = Path(__file__).with_name("n2_team_trend_seasons.csv")


def with_trend(f: pl.DataFrame, trend: str = "trend") -> pl.DataFrame:
    f = f.sort("target", "gsis_id")
    X = np.column_stack([f["m1"].to_numpy(), f[trend].to_numpy()])
    fc, b = S.walk_slopes(X, f["y"].to_numpy(), f["w"].to_numpy(), f["target"].to_numpy())
    return f.with_columns(pull_trend=pl.Series(fc), b_trend=pl.Series(b[:, 1])).with_columns(c("pull_trend", "b_trend").fill_nan(None))


def main() -> None:
    inp = W.Inputs()
    rows_out, counted = [], []
    print("I186: the pull plus the trend against the second pull, next season, 14 team sides (teams resampled)\n")
    print(f"{'side':<16}{'pairs':>6}  {'2018-2024':<28}{'copies best':>12}  {'2010-2017':<28} trend slope")
    for name, games, rows, _lag, _kind, _label in Rp.team_units(inp):
        sm = W.N.season_m1(rows, games)
        p = W.N.pairs(sm, rows)
        p = W.N.features(p, {}, None, None, sm, None, None)
        f = W.next_rungs(p, [], [], {})
        f = with_trend(f)
        te = f.filter(c("target").is_in(TEST))
        ea = f.filter(c("target").is_in(EARLY))
        g = E.gain(te, "pull_trend", "pull", seed=SEED)
        ge = E.gain(ea, "pull_trend", "pull", seed=SEED)
        cp = []
        for i in range(K.COPIES):
            fs = E.shuffled(f, ["trend"], ("target",), SEED + 100 + i)
            fs = with_trend(fs).filter(c("target").is_in(TEST))
            cp.append(E.sse_gain(fs, "pull_trend", "pull"))
        best = max(cp)
        ok = g.clear and g.gain > best
        if ok:
            counted.append(name)
        flag = ""
        if ok and ge.hi < 0:
            flag = "  EARLIER REVERSES"
        b = float(te["b_trend"].mean())
        print(f"{name:<16}{te.drop_nulls('pull_trend').height:>6}  {g.fmt():<28}{100 * best:>+11.1f}%  {ge.fmt():<28} {b:+.2f}{'  COUNTS' if ok else ''}{flag}")
        for s in TEST + EARLY:
            x = f.filter(c("target") == s)
            if x.drop_nulls(["pull_trend", "pull"]).height:
                rows_out.append({"side": name, "target": s, "window": "test" if s in TEST else "earlier", "gain": E.sse_gain(x, "pull_trend", "pull"), "pairs": x.drop_nulls("pull_trend").height})
    pl.DataFrame(rows_out).write_csv(OUT)
    print(f"\n== sides that count (clear and beat all {K.COPIES} copies): {len(counted)} of 14: {', '.join(counted) or 'none'} (the bar: 2+)")
    per = pl.DataFrame(rows_out)
    for name in counted:
        x = per.filter((c("side") == name) & (c("window") == "test")).sort("target")
        print(f"  {name} by test season: " + ", ".join(f"{r['target']} {100 * r['gain']:+.1f}%" for r in x.iter_rows(named=True)))


if __name__ == "__main__":
    main()
