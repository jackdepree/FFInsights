# ruff: noqa: E501, I001
"""D12, I785: the game's swing is set before kickoff (D12_bets.md).

Odds: 65%; r +0.30 (80% +0.15 to +0.45). Pass rule (written before the run): a game's summed play.leverage
spread of win chance (`stakes`) on the absolute closing spread and the closing total, fit on 2006-2018 games
and held out on 2019-2024, has a held-out r above 0 with a 90% interval above 0 (games resampled) and above
the best of 19 copies (the spread and total moved together to other games within the season).
Second outcome: mean stakes a snap. Simpler models (total alone, spread alone) reported; a tie goes to the total alone.
"""

from pcf.core.seal import seal

seal()

import time  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from d12_common import Out, c, plays_ext, plant_check, r_ci, score, SEED, shuffled, fit_predict  # noqa: E402

out = Out("d12_i785")
out(f"I785 start {time.strftime('%H:%M')}")
p = plays_ext().filter(c("season") >= 2006)
g = (
    p.group_by("game_id", "season")
    .agg(sw=c("stakes").sum(), n=c("stakes").drop_nulls().len(), sl=c("spread_line").first(), tl=c("total_line").first(), week=c("week").first())
    .filter(c("sl").is_not_null() & c("tl").is_not_null() & (c("n") > 80))
    .with_columns(aspread=c("sl").abs(), swing_a=c("sw") / c("n"))
    .sort("game_id")
)
out(f"games {g.height} ({g['season'].min()}-{g['season'].max()}); mean summed stakes {g['sw'].mean():.2f}, mean snaps with a value {g['n'].mean():.0f}")
out(f"fit on 2006-2018, held out 2019-2024")
tests, train = range(2019, 2025), range(2006, 2019)
res = {}
for y, label in (("sw", "summed stakes (the idea)"), ("swing_a", "mean stakes a snap (second outcome)")):
    out(f"\n== {label}")
    for name, cols in (("spread and total (the idea)", ["aspread", "tl"]), ("total alone", ["tl"]), ("spread alone", ["aspread"])):
        # base = the training mean (a constant), so the gain is over no information
        r = score(out, name, g.with_columns(zero=pl.lit(0.0)), y, ["zero"], cols, tests, "game_id", copies=(y == "sw" and name.startswith("spread and")), fit_walk=False, train=train)
        res[(y, name)] = r
    # held-out r with a 90% interval for the idea
d = g.sort("game_id")
s = d["season"].to_numpy()
pred = fit_predict(d, "sw", ["aspread", "tl"], np.isin(s, list(train)), np.isin(s, list(tests)))
ok = np.isfinite(pred)
out(f"\nheld-out r (summed stakes on spread and total): {r_ci(pred[ok], d['sw'].to_numpy()[ok])[0]:+.3f}, 90% {r_ci(pred[ok], d['sw'].to_numpy()[ok])[1]:+.3f} to {r_ci(pred[ok], d['sw'].to_numpy()[ok])[2]:+.3f}")
cps = []
for k in range(19):
    sh = shuffled(d, ["aspread", "tl"], SEED + k)
    q = fit_predict(sh, "sw", ["aspread", "tl"], np.isin(s, list(train)), np.isin(s, list(tests)))
    cps.append(float(np.corrcoef(q[ok], d["sw"].to_numpy()[ok])[0, 1]))
out(f"19 shuffled copies' held-out r: best {max(cps):+.3f}")
r_obs = r_ci(pred[ok], d["sw"].to_numpy()[ok])
out(f"slopes (fit 2006-2018): " + str(np.round(np.linalg.lstsq(np.column_stack([np.ones(int(np.isin(s, list(train)).sum())), d.filter(c('season') <= 2018)[['aspread', 'tl']].to_numpy()]), d.filter(c('season') <= 2018)['sw'].to_numpy(), rcond=None)[0], 3)))
plant_check(out, g.with_columns(zero=pl.lit(0.0)), "sw", ["zero"], ["aspread", "tl"], tests, "game_id", fit_walk=False, train=train)
passed = r_obs[1] > 0 and r_obs[0] > max(cps)
out(f"\nPASS RULE (held-out r above 0 with a 90% interval above 0, above the best copy's r {max(cps):+.3f}): {'YES' if passed else 'no'}")
tie = res[("sw", "total alone")]["gain"]
out(f"simpler model (total alone) gain {tie[0]:+.2f}% (90% {tie[1]:+.2f} to {tie[2]:+.2f}) vs spread and total {res[('sw', 'spread and total (the idea)')]['gain'][0]:+.2f}%")
out(f"I785 end {time.strftime('%H:%M')}")
out.save()
