# ruff: noqa: E501, I001, B026
"""D9, I606: does the market overreact to the injury report? (D9_bets.md)

Run from pcf/:  python projects/retro/batches/d9_i606.py > projects/retro/batches/d9_i606.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d9_common import COPIES, DEFJ, LAST, OFFJ, SEED, SHIP, TESTS, Saver, f3, games, job_sums, shuffled, slope, team_games, to_game, wf, wf_gain  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col

m = job_sums(prefix="v_")
per = m.select("game_id", "team", miss=pl.sum_horizontal(f"v_miss_{j}" for j in SHIP),
               miss_off=pl.sum_horizontal(f"v_miss_{j}" for j in OFFJ), miss_def=pl.sum_horizontal(f"v_miss_{j}" for j in DEFJ))
d, _ = to_game(games(2017, LAST).drop_nulls("spread_line"), per, ["miss"])
d = d.with_columns(res=c("margin") - c("spread_line"), gap=c("h_miss") - c("a_miss")).sort("game_id")
t = d.filter(c("season").is_in(TESTS))
sd = float(d.filter(c("season") < 2019)["gap"].std())
t = t.with_columns(z=c("gap") / sd)
save = Saver("d9_i606")
print(f"games 2019-2024: {t.height}; the gap's sd (2017-2018) {sd:.4f}; mean margin less spread {t['res'].mean():+.2f}")
real = slope(t["res"].to_numpy(), t["z"].to_numpy(), t["sw"].to_numpy())
cps = [slope(t["res"].to_numpy(), shuffled(t, ["z"], ["sw"], SEED + k)["z"].to_numpy(), t["sw"].to_numpy())[0] for k in range(COPIES)]
print(f"\n== PASS RULE: margin less the closing spread, points per sd of (home missing - away missing)\n  {f3(real, 2)}; copies' best {max(cps):+.2f}, beats {sum(real[0] > v for v in cps)} of {COPIES}")
save.add("margin vs spread slope", {int(s): float(np.polyfit(p["z"], p["res"], 1)[0]) for (s,), p in sorted(t.partition_by("season", as_dict=True).items())}, "points_per_sd")
big = t.filter(c("gap").abs() >= c("gap").abs().quantile(0.8)).with_columns(more=pl.when(c("gap") > 0).then(c("res")).otherwise(-c("res")))
dec = big.filter(c("more") != 0)
print(f"  top fifth of gaps ({big.height} games): the team missing more value covers {(dec['more'] > 0).mean():.3f} of {dec.height}, by {big['more'].mean():+.2f} points on average")
print("  the market plus the missing value as a walk-forward forecast (from 2017):")
wf_gain(d, "margin", ["spread_line"], ["h_miss", "a_miss"], 2017, save, "market plus missing value")

print("\n== Second outcome: a team's offensive EPA a play against the market's expectation")
u = team_games(2017).drop_nulls(["off_epa", "spread", "total"]).sort("game_id", "team")
u = u.with_columns(u_res=c("off_epa") - pl.Series(wf(u, ["spread", "total"], y="off_epa", first_train=2017, tests=range(2018, LAST + 1))).fill_nan(None))
u = u.join(per.select("game_id", "team", "miss_off"), on=["game_id", "team"], how="left").join(per.select("game_id", opponent="team", miss_def="miss_def"), on=["game_id", "opponent"], how="left")
u = u.with_columns(c("miss_off", "miss_def").fill_null(0.0)).with_columns(x=c("miss_off") - c("miss_def")).filter(c("season").is_in(TESTS) & c("u_res").is_not_null())
sdx = float(u["x"].std())
print(f"  SECOND: EPA a play per sd (own offense's missing less the opponent defense's): {f3(slope(u['u_res'].to_numpy(), u['x'].to_numpy() / sdx, u['sw'].to_numpy()), 4)} ({u.height} team-games)")

print("\n== [added after the result] the same slope on the earlier seasons and by side")
e = d.filter(c("season") < 2019).with_columns(z=c("gap") / sd)
print(f"  2017-2018 ({e.height} games): {f3(slope(e['res'].to_numpy(), e['z'].to_numpy(), e['sw'].to_numpy()), 2)}")
print(f"  copies' worst over 2019-2024: {min(cps):+.2f}; the real slope is below {sum(real[0] < v for v in cps)} of {COPIES}")
for side in ("miss_off", "miss_def"):
    s_, _ = to_game(games(2017, LAST).drop_nulls("spread_line"), per, [side])
    s_ = s_.filter(c("season").is_in(TESTS)).with_columns(res=c("margin") - c("spread_line"), gap=c(f"h_{side}") - c(f"a_{side}"))
    z = s_["gap"].to_numpy() / float(s_["gap"].std())
    print(f"  {side} alone, per sd: {f3(slope(s_['res'].to_numpy(), z, s_['sw'].to_numpy()), 2)}")
save.write()
