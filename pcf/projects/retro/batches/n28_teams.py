# ruff: noqa: E501
"""N28: I41 and I54 (team-efficiency's champions) and I384 (pace), each a flat shift on flagged rows
fit inside the expert, scored beside today's shipped forecast walk-forward from 2008. Bets and
design: N28_bets.md (committed first). Flags use only what Saturday knows (experts/qb_starts.py).

Run from pcf/:  PYTHONPATH=src python projects/retro/batches/n28_teams.py team|pace
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n28_common as M  # noqa: E402

from pcf.core.contract import find  # noqa: E402
from pcf.data.gateway import for_expert  # noqa: E402
from pcf.validation import backtest as B  # noqa: E402

c = pl.col
SEASONS = list(range(2008, 2025))
COPIES = 19


def saved(expert) -> pl.DataFrame:
    """Today's saved history of this variant: the newest run that stops at 2024."""
    from pcf.config import get_config

    root = get_config().zone("outputs") / expert.id / expert.variant
    for p in sorted(root.glob("*/history.parquet"), key=lambda p: p.stat().st_mtime, reverse=True):
        h = pl.read_parquet(p)
        if h["game_id"].max() < "2025":
            return h
    raise FileNotFoundError(root)


class Walks:
    """One expert's features and outcomes, walked with whatever shifts, flags or outcomes."""

    def __init__(self, project: str, variant: str, R):
        cls = find(project, variant)
        self.cls, self.keys = cls, cls().keys()
        e = self.make(())
        self.bt = B.run(e, gateway=for_expert(e), seasons=SEASONS, bulk=True)
        self.feats, self.y = self.bt.features, self.bt.targets
        self.season = self.feats.select(*self.keys, season=c("game_id").str.slice(0, 4).cast(pl.Int32), week=c("game_id").str.slice(5, 2).cast(pl.Int32))
        R(f"{project}/{variant}: {self.feats.height:,} feature rows, walked {SEASONS[0]}-{SEASONS[-1]}")

    def make(self, shift_on):
        return type(f"N28{self.cls.__name__}", (self.cls,), {"shift_on": tuple(shift_on), "variant": self.cls.variant})()

    def walk(self, shift_on, feats=None, y=None) -> pl.DataFrame:
        pred = B.walk(self.make(shift_on), self.feats if feats is None else feats, self.y if y is None else y, self.bt.steps, self.bt.test)
        out = pred.select(*self.keys, "mean").join(self.season, on=self.keys)
        return out.join((self.y if y is None else y).select(*self.keys, "y"), on=self.keys)


def run(R, idea: str, W: Walks, flags: list[str], plant: float, check_saved: bool = True) -> None:
    R(f"\n== {idea}: shift on {flags}, beside {W.cls.variant}")
    base = W.walk(())
    if check_saved:
        s = saved(W.cls())
        j = base.join(s.select(*W.keys, old="mean"), on=W.keys)
        R(f"  today's saved history against this walk: {j.height:,} rows, largest gap {float((j['mean'] - j['old']).abs().max()):.2e}")
    new = W.walk(flags)
    d = base.rename({"mean": "base"}).join(new.select(*W.keys, new="mean"), on=W.keys)
    d = d.join(W.feats.select(*W.keys, *flags), on=W.keys)
    any_flag = pl.any_horizontal(c(f) > 0 for f in flags)
    res = M.score(R, idea, "flagged rows", d, any_flag, 2009)
    for label, (g, _, per) in res.items():
        neg = sum(v < 0 for v in per.values())
        R(f"      {label}: {neg} of {len(per)} seasons negative")
    for f in flags:
        e = d.filter((c(f) > 0) & c("season").is_between(*M.TEST))
        R(f"  {f}: {e.height:,} rows 2016-2024, mean miss today {float((e['y'] - e['base']).mean()):+.4f}, with the shift {float((e['y'] - e['new']).mean()):+.4f}, shift {float((e['new'] - e['base']).mean()):+.4f}")

    # 19 shuffled copies: the flags moved between the season's rows
    frame = W.feats.join(W.season, on=W.keys)
    pooled = res["2016-2024"][0][0]
    best = -9.0
    for k in range(COPIES):
        z = M.shuffle_rows(frame, flags, 2800 + k).drop("season", "week")
        a = W.walk(flags, feats=z).select(*W.keys, new="mean")
        dz = d.drop("new", *flags).join(a, on=W.keys).join(z.select(*W.keys, *flags), on=W.keys)
        dz = dz.filter(any_flag & c("season").is_between(*M.TEST))
        best = max(best, float(1 - M.sq(dz, "new").sum() / M.sq(dz, "base").sum()))
    R(f"  19 shuffled copies: best {100 * best:+.2f}% against {100 * pooled:+.2f}%: {'beats all' if pooled > best else 'does NOT beat all'}")

    # a planted effect on the real flagged rows: real flags must pick it up, shuffled ones mostly not
    real = frame.filter(any_flag).select(*W.keys, on=pl.lit(1.0))
    y = W.y.join(real, on=W.keys, how="left").with_columns(y=c("y") + plant * c("on").fill_null(0.0)).drop("on")
    for name, z in (("real flags", frame), ("shuffled flags", M.shuffle_rows(frame, flags, 9999))):
        z = z.drop("season", "week")
        on = z.filter(any_flag).select(*W.keys)
        a = W.walk(flags, feats=z, y=W.y).select(*W.keys, a="mean")
        b = W.walk(flags, feats=z, y=y).select(*W.keys, b="mean")
        j = a.join(b, on=W.keys).join(on, on=W.keys).join(W.season, on=W.keys).filter(c("season").is_between(*M.TEST))
        R(f"  planted {plant:+g} on the real flagged rows, {name}: the forecast on its flagged rows moves {float((j['b'] - j['a']).mean()):+.4f}")


def main(which: str) -> None:
    R = M.Rep(f"n28_{which}")
    if which == "team":
        W = Walks("team-efficiency", "def_next3_ridge", R)
        run(R, "I41", W, ["coach_new"], 0.04)
        W = Walks("team-efficiency", "off_next3_change", R)
        run(R, "I54", W, ["qb_changed"], -0.03)
    else:
        # dropbacks and runs aren't wired: I384 graduated as the pass rate
        run(R, "I384", Walks("pace", "proe_shrunk", R), ["backup_few", "backup_seen"], -0.03)
    R.save()
    M.save_rows(f"n28_{which}")


if __name__ == "__main__":
    main(sys.argv[1])
