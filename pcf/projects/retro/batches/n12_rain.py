# ruff: noqa: E501
"""Night batch N12, environment v2: I212, rain as any measurable rain, beside the close.

Environment's totals ladder (`run.totals`): the closing total plus the linear tax (the 9
conditions, wind, cold and precipitation in inches an hour among them), fit walk-forward on every
earlier season. Here the same rung with two flags added: **wet** (outdoors and 0.02+ inches an hour
in the game's window) and **snow** (outdoors and any snow in the window), from the weather the
build reads (the archived forecast from 2022, the observed stand-in before). Against the linear
rung without them. Weeks resampled (1,000 draws, environment's `gain`).

Copies: 19, with the two flags moved together to another game of the same month and roof
(environment's `shuffle_conditions`), the rest of the conditions left real.

The forecast's flag against the observed (2022-2024, outdoor games with both): how often a wet or
snowy forecast is wet or snowy in fact, and the reverse.

Discovery only. Test seasons 2016-2024; the earlier-seasons check (W14) on 2008-2015. Gains per
season (W13) to `n12_rain_seasons.csv`. The 2025 vault is never read.

Odds (the row's, written 2026-11-27 before any test; not changed here): 30% clear beside the linear
rung; +0.2% of the total's squared error (80% -0.1% to +0.6%).

Pass rule (written before the run, 2026-11-29): I212 graduates if the linear rung with the flags
beats the linear rung on 2016-2024 with a 90% interval above 0 **and** beats all 19 copies. The
size is scored on the pooled gain. Rain games (wet) alone are reported, not scored. A reversal on
2008-2015 (interval below 0) is flagged (W14 as amended).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n12_rain.py > projects/retro/batches/n12_rain.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl
from n12_common import EARLIER, SEED, TEST, load, pct

from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S

c = pl.col
FLAGS = ["wet", "snow"]
OUT = Path(__file__).with_name("n12_rain_seasons.csv")


def flags(x: pl.DataFrame) -> pl.DataFrame:
    return x.with_columns(
        wet=(~c("dome") & (c("precip") >= 0.02)).fill_null(False),
        snow=(~c("dome") & (c("wx_snow").fill_null(0.0) > 0)).fill_null(False),
    )


def main() -> None:
    g, _ = load()
    x = flags(S.totals_rows(g))
    lin = list(D.GAME_X)
    out = []
    print("I212: the totals' linear rung beside the close, with a wet flag and a snow flag added (weeks resampled)\n")
    print(f"rows {x.height:,}; outdoor wet games {int(x['wet'].sum())}, snow games {int(x['snow'].sum())}; 2016-2024 wet {int(x.filter(c('season').is_in(TEST))['wet'].sum())}, snow {int(x.filter(c('season').is_in(TEST))['snow'].sum())}")
    res = {}
    for lab, Ts in (("2016-2024", TEST), ("2008-2015", EARLIER)):
        base = L.walk(x, "total", lin, Ts, offset="close_total")
        new = L.walk(x, "total", [*lin, *FLAGS], Ts, offset="close_total")
        close = S.fixed(x, "close_total", Ts, "total")
        wet = x.filter(c("wet") & c("season").is_in(Ts))["game_id"]
        res[lab] = (L.gain(new, base, seed=SEED), L.gain(new, base, wet, SEED), L.gain(new, close, seed=SEED), L.gain(base, close, seed=SEED))
        for s, v in L.by_season(new, base).items():
            out.append({"window": lab, "season": s, "gain": v})
        if lab == "2016-2024":
            keep = (base, new)
    g0, gw, gc, gb = res["2016-2024"]
    cp = []
    for i in range(S.COPIES):
        xs = L.shuffle_conditions(x, FLAGS, SEED + 7000 + i)
        w = L.walk(xs, "total", [*lin, *FLAGS], TEST, offset="close_total")
        cp.append(L.gain(w, keep[0], seed=SEED, draws=10).share)
    ok = g0.clear() and g0.share > max(cp)
    e0, ew, _, _ = res["2008-2015"]
    print(f"\n2016-2024: the flags beside the linear rung {g0.fmt()}; best of {S.COPIES} copies {pct(max(cp))}{'  GRADUATES' if ok else ''}")
    print(f"  on wet games: {gw.fmt()}")
    print(f"  the linear rung with the flags against the close {gc.fmt()} (without them {gb.fmt()})")
    print(f"2008-2015 (W14): the flags beside the linear rung {e0.fmt()}; wet games {ew.fmt()}{'  EARLIER REVERSES' if ok and e0.hi < 0 else ''}")
    print("by season (2016-2024): " + ", ".join(f"{r['season']} {pct(r['gain'])}" for r in out if r["window"] == "2016-2024"))
    # the flags' fitted terms (all seasons 1999-2024 fit, for sanity)
    f = L.fit(x, x["total"].to_numpy() - x["close_total"].to_numpy(), [*lin, *FLAGS])
    names = ["intercept", *lin, *FLAGS]
    se = np.sqrt(np.diag(f.cov))
    print("  the fit on 1999-2024 beside the close (points; t): " + ", ".join(f"{n} {b:+.2f} ({b / s:+.1f})" for n, b, s in zip(names, f.beta, se, strict=True) if n in ("precip", "wet", "snow", "wind")))
    # forecast against observed flags, 2022-2024
    o = g.filter(~c("dome") & c("season").is_in([2022, 2023, 2024]) & (c("wx_source") == "forecast") & c("obs_precip").is_not_null())
    o = o.with_columns(fw=c("wx_precip") >= 0.02, ow=c("obs_precip") >= 0.02, fs=c("wx_snow").fill_null(0) > 0, os=c("obs_snow").fill_null(0) > 0)
    for a, b, lab in (("fw", "ow", "wet"), ("fs", "os", "snow")):
        tp = o.filter(c(a) & c(b)).height
        fa = o.filter(c(a) & ~c(b)).height
        mi = o.filter(~c(a) & c(b)).height
        print(f"  forecast {lab} against observed {lab}, 2022-2024 ({o.height} outdoor games): forecast {tp + fa}, observed {tp + mi}, both {tp}; of the forecast, {100 * tp / max(tp + fa, 1):.0f}% came true; of the observed, {100 * tp / max(tp + mi, 1):.0f}% were forecast")
    r = np.corrcoef(o["wx_precip"].to_numpy(), o["obs_precip"].to_numpy())[0, 1]
    print(f"  the amounts' r (inches an hour): {r:.2f}")
    pl.DataFrame(out).write_csv(OUT)


if __name__ == "__main__":
    main()
