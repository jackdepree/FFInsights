"""N6: I62 (the post-game mode gives the runners' old numbers) and I45 (the seed's luck in the
no-noise interval, on snap-leverage's real case, with the package's `compare_seeds`)."""

import sys
from datetime import timedelta
from pathlib import Path

import polars as pl
from n6_common import LAST, Out, c, gateway

from pcf.core.seal import seal
from pcf.data.timeline.moments import runs
from pcf.experts.participation_late import reconstruct as late
from pcf.experts.participation_live import reconstruct as live
from pcf.validation import backtest as B
from pcf.validation.compare import compare
from pcf.validation.nulls import no_noise
from pcf.validation.scores import mean_pinball
from pcf.validation.splits import steps

seal()
out = Out("n6_harness")


def old_moments(gw, lag):
    """The two runners' own code before this batch."""
    r = runs(gw.calendar).select("at").sort("at")
    games = gw.calendar.games.select("game_id", "kickoff").with_columns(known=c("kickoff") + lag).sort("known")
    return games.join_asof(r, left_on="known", right_on="at", strategy="forward").select("game_id", as_of="at")


gw = gateway(2006)
for name, new, lag in (("participation-live", live.moments(gw)[0], timedelta(days=1)), ("participation-late and context-live", late.moments(gw), timedelta(days=14))):
    old = old_moments(gw, lag)
    through = c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST
    a, b = old.filter(through).sort("game_id"), new.filter(through).sort("game_id")
    out(f"I62 {name}: {a.height} games, identical to the old code: {a.equals(b)}")

# I45: snap-leverage's retired variants (commit 892d39c): trees that stop early on a random split
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "snap-leverage" / "explore"))
from spot_check_seeds import SEEDS, K, retired  # noqa: E402

M = retired()
plain = M.VARIANTS["snap_next3_plain"]()
gw = gateway(2012)
every = steps(gw.calendar, plain.cadence, range(2019, 2025), plain.run, None)
test = [s.index for s in every if s.season >= 2020]
feats = B.feature_history(plain, gw, every)
y = B.targets(plain, gw)


def scored(rung):
    p = B.walk(M.VARIANTS[f"snap_next3_{rung}"](), feats, y, every, test, refit="season")
    return p.join(y.select(*K, "y"), on=K).with_columns(loss=mean_pinball()).select(*K, "step", "loss")


made = {}
for s in SEEDS:
    M.TREES["random_state"] = s
    made[s] = {r: scored(r) for r in ("plain", "lev", "full")}
base = made[0]["plain"]["loss"].mean()
for rung in ("lev", "full"):
    out(f"I45 {rung} added to plain snap share (range score change, % of plain's; + = worse), 2020-2024")
    widths = []
    for s in SEEDS:
        verdict, comp = no_noise(made[s][rung], made[s]["plain"], K)
        widths.append(comp.hi - comp.lo)
        out(f"  seed {s} alone: {100 * comp.diff / base:+.3f}% ({100 * comp.lo / base:+.3f} to {100 * comp.hi / base:+.3f}): {verdict}")
    verdict, comp = no_noise([made[s][rung] for s in SEEDS], [made[s]["plain"] for s in SEEDS], K)
    wider = (comp.hi - comp.lo) / (sum(widths) / len(widths)) - 1
    out(f"  {comp.seeds} seeds together: {100 * comp.diff / base:+.3f}% ({100 * comp.lo / base:+.3f} to {100 * comp.hi / base:+.3f}): {verdict}; {100 * wider:+.0f}% wider than one seed's")

# the old compare() grouped weeks in no fixed order, so the same rows gave different intervals
a, b = made[0]["lev"], made[0]["plain"]
ends = set()
for i in range(10):
    comp = compare(a.sample(fraction=1, shuffle=True, seed=i), b, K)
    ends.add((round(comp.lo, 12), round(comp.hi, 12)))
out(f"compare() after sorting blocks: {len(ends)} distinct interval(s) over 10 row orders")
out.save()
