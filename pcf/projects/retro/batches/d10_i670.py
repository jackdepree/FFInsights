# ruff: noqa: E501, I001
"""D10, I670: a QB's style travels across a team move (D10_bets.md). Run from pcf/ with PYTHONPATH=src."""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import Out, c, main_team, owners, passers, per_season, plays, play_action, read, text, time_to_throw, demeaned  # noqa: E402

FLOOR = 200
# measure -> (numerator, denominator)
RATES = {"adot": ("air", "air_n"), "scramble": ("scr", "db"), "sack": ("sack", "db"), "time_to_throw": ("ttt_sum", "ttt_cnt"), "play_action": ("pa_sum", "pa_n"), "epa": ("epa", "db")}
out = Out("d10_i670")
d = passers(plays(2009))
d = d.join(time_to_throw(), on=["game_id", "play_id"], how="left").join(play_action(), on=["game_id", "play_id"], how="left")
tt = (c("ttt").is_not_null() & ((c("att") == 1) | (c("sack") == 1)))
d = d.with_columns(ttt_sum=pl.when(tt).then(c("ttt")).otherwise(0.0), ttt_cnt=tt.cast(pl.Float64), pa_sum=pl.when(c("pa").is_not_null() & (c("att") == 1)).then(c("pa").cast(pl.Float64)).otherwise(0.0), pa_n=(c("pa").is_not_null() & (c("att") == 1)).cast(pl.Float64))
teams = main_team(d, "db")
s = d.group_by("pid", "season").agg(*[c(k).sum() for k in ["db", "air", "air_n", "scr", "sack", "ttt_sum", "ttt_cnt", "pa_sum", "pa_n", "epa"]])
out(f"QB-seasons with {FLOOR}+ dropbacks: {s.filter(c('db') >= FLOOR).height}; teams {teams['team'].n_unique()}")


def pairs(first: int, m: str) -> pl.DataFrame:
    num, den = RATES[m]
    x = s.filter((c("db") >= FLOOR) & (c(den) > 0) & (c("season") >= first))
    if m == "time_to_throw":
        x = x.filter(c("ttt_cnt") >= 100)
    if m == "play_action":
        x = x.filter(c("pa_n") >= 100)
    p = owners.season_pairs(x, list(dict.fromkeys([num, den, "db"])), den, 0.0, {m: (num, den)}, teams)
    return p.filter(c(m).is_finite() & c(f"{m}_n").is_finite())


def verdict(k: dict) -> str:
    if k["mv_n"] < 20:
        return "too few"
    return "PASS" if (k["stayers"] >= 0.2 and k["share_kept"] >= 0.6 and k["mv_lo"] > 0) else "no"


results, seasons = {}, []
for label, first in (("2009-2024 (play action 2022-2024, time to throw 2016-2024)", 2009), ("same window for all: 2016-2024", 2016)):
    out(f"\n== {label}")
    for m in RATES:
        f0 = {"time_to_throw": 2016, "play_action": 2022}.get(m, first) if first == 2009 else max(first, {"play_action": 2022}.get(m, first))
        pr = pairs(f0, m)
        if pr.height < 10:
            out(f"{m}: only {pr.height} pairs")
            continue
        k = read(pr, m)
        v = verdict(k)
        out(f"{m}: {text(k)}; D10 verdict at 60% kept: {v}")
        if first == 2009:
            results[m] = (v, k)
            seasons += per_season(pr, m, "QB")
pl.DataFrame(seasons).write_csv(Path(__file__).parent / "d10_i670_seasons.csv")
five = ["adot", "scramble", "sack", "time_to_throw", "play_action"]
n = sum(results[m][0] == "PASS" for m in five if m in results)
out(f"\nPASS RULE: {n} of 5 measures keep 60%+ with the movers' interval above 0 (idea passes at 3+): {'YES' if n >= 3 else 'no'}")
out.save()
