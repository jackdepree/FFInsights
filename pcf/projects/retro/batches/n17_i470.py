"""N17, I470: team-efficiency's defense split into pass and run ratings, rest of season.
Odds and pass rules: N17_bets.md.

The champion's own walk (`def_rest_ridge`: Saturday moments, the harness's refit at every step and
its age weighting, ranges from the training misses). The challenger changes only the columns: the
defense's pass and run ratings and the window's opponents' pass and run offense ratings, in place
of the all-plays pair. Test 2016-2024, earlier seasons 2010-2015. No fit has a seed.

Run from pcf/: <venv python> projects/retro/batches/n17_i470.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n17_common import LAST, Out, data_dir, seasons_txt  # noqa: E402

from pcf.data.gateway import Gateway, TableSource  # noqa: E402
from pcf.experts.team_efficiency import features as F  # noqa: E402
from pcf.experts.team_efficiency import model as M  # noqa: E402
from pcf.validation import backtest as B  # noqa: E402
from pcf.validation import scores  # noqa: E402
from pcf.validation.nulls import no_noise  # noqa: E402

c = pl.col
out = Out("n17_i470")
t0 = time.time()

# publish the opponents' pass and run ratings too (the package averages opponents for RUNGS only)
F.RUNGS = (*F.RUNGS, "pass", "run")
F.EXTRA = ("ssr",)

Champion = M.VARIANTS["def_rest_ridge"]


class Split(Champion):
    variant = "def_rest_passrun"

    def _x(self, rows):
        cols = ["def_pass", "def_run", "opp_rest_def_pass", "opp_rest_def_run", "home_rest"]
        return np.column_stack([np.ones(rows.height), rows.select(cols).to_numpy().astype(float)])

    def explain(self, model):
        return {}


gw = Gateway(TableSource(seasons=range(1999, LAST + 1)))
champ, split = Champion(), Split()
every = B.steps(gw.calendar, champ.cadence, range(2006, LAST + 1), champ.run, champ.event)
feats = B.feature_history(champ, gw, every, bulk=True)
outcomes = B.targets(champ, gw)
test = [s.index for s in every if s.season >= 2010]
out(f"features: {feats.height:,} team-games ({time.time() - t0:.0f}s)")


def scored(e) -> pl.DataFrame:
    pred = B.walk(e, feats, outcomes, every, test)
    h = B.standard(e, pred).join(outcomes.select(*e.keys(), "y"), on=e.keys(), how="inner")
    h = scores.row_losses(h, e.kind)
    season = c("game_id").str.slice(0, 4).cast(pl.Int32)
    return h.with_columns(season=season, inside=((c("y") >= c("q10")) & (c("y") <= c("q90"))))


base, new = scored(champ), scored(split)
out(f"walked ({time.time() - t0:.0f}s)")

# the challenger's base must be the shipped champion: compare with the stored histories
for run in sorted((data_dir() / "outputs" / "team-efficiency" / "def_rest_ridge").iterdir()):
    h = pl.scan_parquet(run / "history.parquet").filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST).collect()
    j = base.join(h.select("game_id", "team", stored="mean"), on=["game_id", "team"])
    if j.height:
        out(f"  stored run {run.name[:8]}: {j.height:,} shared rows, largest difference in the forecast {float((j['mean'] - j['stored']).abs().max()):.2e}")

for label, lo, hi in (("test 2016-2024", 2016, LAST), ("earlier 2010-2015", 2010, 2015)):
    a, b = new.filter(c("season").is_between(lo, hi)), base.filter(c("season").is_between(lo, hi))
    verdict, comp = no_noise(a, b, ["game_id", "team"], block="step")
    bl = b["loss"].mean()
    j = a.select("game_id", "team", "season", "loss").join(b.select("game_id", "team", b="loss"), on=["game_id", "team"])
    by = j.group_by("season").agg(g=100 * (1 - c("loss").sum() / c("b").sum()))
    by = dict(zip(by["season"].to_list(), by["g"].to_list(), strict=True))
    mse = 100 * (1 - ((a["y"] - a["mean"]) ** 2).sum() / ((b["y"] - b["mean"]) ** 2).sum())
    out(f"\n== {label}: {comp.rows if hasattr(comp, 'rows') else a.height:,} team-games")
    out(f"  range score gain {-100 * comp.diff / bl:+.3f}% (90% {-100 * comp.hi / bl:+.3f} to {-100 * comp.lo / bl:+.3f}); harness: {verdict} ({comp.verdict}); squared error {mse:+.3f}%")
    out(f"  inside the 80% range: champion {100 * b['inside'].mean():.1f}%, split {100 * a['inside'].mean():.1f}%")
    out(f"  by season (% of range score): {seasons_txt({k: round(v, 3) for k, v in by.items()})}")
    out.season(f"I470|{label}", by)

out(f"\ndone ({time.time() - t0:.0f}s)")
out.save()
