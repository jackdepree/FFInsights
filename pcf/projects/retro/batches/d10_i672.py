# ruff: noqa: E501, I001
"""D10, I672: a mover's depth is his plus his new QB's (D10_bets.md). Run from pcf/ with PYTHONPATH=src."""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import Out, attach_qb, c, passers, plays, receiver_pairs, score  # noqa: E402

out = Out("d10_i672")
d = passers(plays(2009))
p = attach_qb(receiver_pairs(2009, ("WR",)), d)
m = p["qb_adot"].mean()
p = p.with_columns(qb_adot=c("qb_adot").fill_null(m), no_qb=c("qb_adot").is_null().cast(pl.Float64)).with_columns(season=c("fs"))
out(f"WR pairs {p.height}; movers {p.filter(c('moved')).height}; movers with no QB depth (league mean used): {p.filter(c('moved') & (c('no_qb') == 1)).height}")
mv = p.filter(c("moved"))
out("\n== movers, target: next season's depth of target (PASS RULE: QB term clearly adds), test 2013-2024")
a = score(out, "depth: own last depth + new QB's last depth", mv, "adot_n", ["adot"], ["qb_adot"], range(2013, 2025))
for label, rng in (("2013-2018", range(2013, 2019)), ("2019-2024", range(2019, 2025))):
    out(f"\n== beside: test {label}")
    score(out, f"depth {label}", mv, "adot_n", ["adot"], ["qb_adot"], rng, copies=False)
out("\n== contrast: stayers")
score(out, "stayers depth: own + his QB's last depth", p.filter(~c("moved")), "adot_n", ["adot"], ["qb_adot"], range(2013, 2025))
out(f"\nPASS RULE: {'YES' if a['clear'] else 'no'} (gain {a['gain'][0]:+.2f}%, bet +6% from +1 to +15)")
out.save()
