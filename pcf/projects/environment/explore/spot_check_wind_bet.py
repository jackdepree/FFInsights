"""Environment's spot-check (the CEO's pick, 2026-11-28): the wind bet (I194). Odds in SPOT_CHECK.md,
written before this ran.

The build's bet: the under where the linear tax's total (the close plus the conditions' walk-forward
contribution) sits 1.5+ points below the closing total, 2016-2024. This checks it nine ways:
1. the forecast seasons (2022-2024) against the stand-in seasons (2016-2021, observed weather);
2. the forecast's own miss added to the stand-in rows (5 draws);
3. the close alone: no model, the under in every outdoor game at a forecast wind threshold;
4. what drives each bet's lean (the weather part against the schedule part);
5-6. bunching by season and stadium, and leave-one-out;
7. the real price (nflverse's `under_odds`, not −110);
8. ESPN BET's close on 2022-2024;
9. the record by threshold.

Run from pcf/:  python projects/environment/explore/spot_check_wind_bet.py   (writes spot_check_wind_bet.txt)
"""

# ruff: noqa: E501
from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S

c = pl.col
OUT = Path(__file__).with_suffix(".txt")
WEATHER = ["wind", "cold", "precip"]
EDGE = 1.5


def rec(b: pl.DataFrame, line: str = "line") -> str:
    r = S.under_record(b.with_columns(mean=c(line) - 99.0), line)  # every row here is a bet
    return f"{r['wins']} of {r['bets']} ({100 * r['rate']:.1f}%; 90% {100 * r['lo']:.1f}% to {100 * r['hi']:.1f}%; {r['pushes']} pushes)"


def profit(b: pl.DataFrame) -> tuple[float, int]:
    """Units won a bet at nflverse's own under price (pushes return the stake)."""
    o = b["under_odds"].to_numpy().astype(float)
    win = np.where(o < 0, 100 / np.abs(o), o / 100)
    y, line = b["y"].to_numpy(), b["line"].to_numpy()
    r = np.where(y < line, win, np.where(y > line, -1.0, 0.0))
    ok = ~np.isnan(o)
    return float(r[ok].mean()), int(ok.sum())


def main() -> None:
    v = D.view()
    g = D.games(v)
    x = S.totals_rows(g)
    keep = ["game_id", "close_total", "under_odds", "stadium_id", "home_team", "dome", "wind", "precip", "cold", "wx_source", "month", "primetime"]
    w = L.walk(x, "total", D.GAME_X, S.TEST, offset="close_total", tax_cols=WEATHER)
    w = w.join(x.select(keep), on="game_id").with_columns(line=c("close_total"), lean=c("mean") - c("close_total"))
    bets = w.filter(c("lean") <= -EDGE)
    say = [f"# Spot-check: the wind bet (I194), {bets.height} bets, 2016-2024", ""]
    say.append(f"The build's record (reproduced): {rec(bets)}")

    # 1. forecast seasons against stand-in seasons
    say.append("\n## 1. The forecast seasons against the stand-in seasons")
    for name, e in (("2016-2021 (observed stand-in)", c("season") < 2022), ("2022-2024 (forecast)", c("season") >= 2022)):
        say.append(f"- {name}: {rec(bets.filter(e))}")

    # 2. the forecast's miss added to the stand-in rows
    err = S.error_draws(g)
    say.append("\n## 2. The forecast's miss added to the 2016-2021 stand-in rows (5 draws)")
    rows = []
    for k in range(5):
        wk = L.walk(x, "total", D.GAME_X, S.TEST, offset="close_total", transform=S.with_error(err, 2026 + k))
        wk = wk.join(x.select("game_id", "close_total"), on="game_id").with_columns(line=c("close_total"))
        r = S.under_record(wk, "line", EDGE)
        rows.append(r)
        say.append(f"- draw {k + 1}: {r['wins']} of {r['bets']} ({100 * r['rate']:.1f}%)")
    say.append(f"- mean: {np.mean([r['rate'] for r in rows]) * 100:.1f}% of about {np.mean([r['bets'] for r in rows]):.0f} bets")

    # 3. the close alone: no model
    say.append("\n## 3. The close alone: the under in every outdoor game at a forecast threshold (no model)")
    t = x.filter(c("season").is_in(S.TEST)).with_columns(y=c("total"), line=c("close_total"))
    for name, e in (
        ("wind 12+ mph", ~c("dome") & (c("wind") >= 12)),
        ("wind 15+ mph", ~c("dome") & (c("wind") >= 15)),
        ("wind 20+ mph", ~c("dome") & (c("wind") >= 20)),
        ("rain or snow 0.02+ in/h", ~c("dome") & (c("precip") >= 0.02)),
        ("wind 15+ or rain 0.02+", ~c("dome") & ((c("wind") >= 15) | (c("precip") >= 0.02))),
    ):
        b = t.filter(e)
        p, n = profit(b)
        say.append(f"- {name}: {rec(b)}; at nflverse's under prices {p:+.3f} units a bet ({n} priced)")
        if name == "wind 15+ mph":
            by = b.group_by("season").agg(n=pl.len(), won=(c("y") < c("line")).sum()).sort("season")
            say.append("  by season: " + ", ".join(f"{s} {wn}/{n}" for s, n, wn in by.iter_rows()))
            for nm, ee in (("2016-2021", c("season") < 2022), ("2022-2024", c("season") >= 2022)):
                say.append(f"  {nm}: {rec(b.filter(ee))}")

    # 4. what drives the lean
    say.append("\n## 4. What drives each bet's lean: the weather part (wind, cold, rain) against the rest")
    d = bets.with_columns(share=c("tax") / c("lean"))
    say.append(f"- weather part at least half the lean: {(d['share'] >= 0.5).sum()} of {d.height}; median share {d['share'].median():.2f}")
    say.append(f"- bets outdoors with 10+ mph or 0.02+ in/h: {d.filter(~c('dome') & ((c('wind') >= 10) | (c('precip') >= 0.02))).height}; in domes: {d.filter(c('dome')).height}; prime time: {d.filter(c('primetime')).height}")
    say.append(f"- the weather part's record (bets whose share is 0.5+): {rec(d.filter(c('share') >= 0.5))}; the rest: {rec(d.filter(c('share') < 0.5))}")

    # 5-6. bunching and leave one out
    say.append("\n## 5. Bunching")
    by = bets.group_by("season").agg(n=pl.len(), won=(c("y") < c("line")).sum()).sort("season")
    say.append("- by season (bets, won): " + ", ".join(f"{s} {n}/{wn}" for s, n, wn in by.iter_rows()) + f"; largest share {by['n'].max() / bets.height:.0%}")
    st = bets.group_by("stadium_id", "home_team").agg(n=pl.len(), won=(c("y") < c("line")).sum()).sort("n", descending=True)
    say.append("- top stadiums (bets, won): " + ", ".join(f"{h} {n}/{wn}" for _, h, n, wn in st.head(8).iter_rows()) + f"; largest share {st['n'].max() / bets.height:.0%}; {st.height} stadiums")
    mo = bets.group_by("month").agg(n=pl.len(), won=(c("y") < c("line")).sum()).sort("month")
    say.append("- by month: " + ", ".join(f"{m} {wn}/{n}" for m, n, wn in mo.iter_rows()))
    say.append("\n## 6. Leave one out")
    lo = []
    for s in S.TEST:
        r = S.under_record(bets.filter(c("season") != s), "line", -99)
        lo.append((s, r["rate"]))
    say.append("- dropping one season: " + ", ".join(f"{s} {100 * p:.1f}%" for s, p in lo) + f"; lowest {100 * min(p for _, p in lo):.1f}%")
    top = st["stadium_id"][0]
    say.append(f"- dropping the top stadium ({st['home_team'][0]}): {rec(bets.filter(c('stadium_id') != top))}")
    top3 = st["stadium_id"].head(3).to_list()
    say.append(f"- dropping the top three ({', '.join(st['home_team'].head(3).to_list())}): {rec(bets.filter(~c('stadium_id').is_in(top3)))}")

    # 7. the real price
    p, n = profit(bets)
    say.append(f"\n## 7. The real price\n- at nflverse's under prices: {p:+.3f} units a bet ({n} of {bets.height} priced); median price {bets['under_odds'].median()}")
    for nm, ee in (("2016-2021", c("season") < 2022), ("2022-2024", c("season") >= 2022)):
        pp, nn = profit(bets.filter(ee))
        say.append(f"  {nm}: {pp:+.3f} units a bet ({nn})")

    # 8. ESPN BET's close
    lines = pl.read_parquet(get_config().zone("interim") / "espn_odds" / "game_lines.parquet")
    espn = lines.filter((c("provider_name") == "ESPN BET") & c("close_total").is_between(28, 70)).group_by("game_id").agg(espn_close=c("close_total").median())
    e = w.filter(c("season") >= 2022).join(espn, on="game_id", how="inner").with_columns(espn_line=c("espn_close"))
    eb_n = e.filter(c("lean") <= -EDGE)
    eb_e = e.filter(c("mean") <= c("espn_line") - EDGE)
    say.append("\n## 8. ESPN BET's close, 2022-2024")
    say.append(f"- games with both: {e.height}; the same bets against nflverse's close: {rec(eb_n)}; graded against ESPN BET's close: {rec(eb_n, 'espn_line')}")
    say.append(f"- bets chosen and graded on ESPN BET's close: {rec(eb_e, 'espn_line')}")

    # 9. thresholds
    say.append("\n## 9. The record by threshold")
    for edge in (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0):
        b = w.filter(c("lean") <= -edge)
        p, n = profit(b)
        say.append(f"- {edge:.2f}+: {rec(b)}; {p:+.3f} units a bet")
    OUT.write_text("\n".join(say) + "\n", encoding="utf-8")
    print("\n".join(say))


if __name__ == "__main__":
    main()
