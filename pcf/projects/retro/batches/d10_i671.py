# ruff: noqa: E501, I001
"""D10, I671: the new QB owns a moved receiver's efficiency (D10_bets.md). Run from pcf/ with PYTHONPATH=src."""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import Out, attach_qb, c, passers, plays, receiver_pairs, score  # noqa: E402

out = Out("d10_i671")
d = passers(plays(2009))
p = attach_qb(receiver_pairs(2016), d)
mean_rating = p["rating"].mean()
p = p.with_columns(rating=c("rating").fill_null(mean_rating), no_qb=c("rating").is_null().cast(pl.Float64), season_last=c("season")).with_columns(season=c("fs"))
out(f"WR/TE pairs {p.height}; movers {p.filter(c('moved')).height}; movers with no rated new QB (league mean used): {p.filter(c('moved') & (c('no_qb') == 1)).height}")
mv = p.filter(c("moved"))
tests = range(2019, 2025)
out("\n== movers, target: next season's yards a target (PASS RULE: QB term clearly adds)")
a = score(out, "yards a target: own last value + new QB's rating", mv, "ypt_n", ["ypt"], ["rating"], tests)
out("\n== beside: EPA a target as target and base")
score(out, "EPA a target: own last EPA a target + rating", mv, "epat_n", ["epat"], ["rating"], tests)
out("\n== beside: the QB term alone (no own value)")
score(out, "yards a target: rating alone vs league mean", mv.with_columns(zero=pl.lit(0.0)), "ypt_n", ["zero"], ["rating"], tests, copies=False)
out("\n== contrast: stayers (same team), does his QB's rating add")
st = p.filter(~c("moved"))
score(out, "stayers, yards a target: own + rating", st, "ypt_n", ["ypt"], ["rating"], tests)
out(f"\nPASS RULE: {'YES' if a['clear'] else 'no'} (gain {a['gain'][0]:+.2f}%, 80% bet +1.5% from -0.5 to +4)")
out.save()
