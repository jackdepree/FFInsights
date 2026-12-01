# ruff: noqa: E501
"""The CEO's spot-check (2026-12-01: "Yes, the spot checks should be those suggested for."): N4's
I247 ties on the earlier seasons (2010-2015, −1.69%) while it clears on 2016-2024 (+2.53%). Why?

1. The rows: v2's miss on backup starts by dropbacks seen, in each window (is the gradient there
   before 2016?).
2. The offsets the walk used each season, by bin.
3. The gain by bin and by season, in each window.
4. Alternatives: two bins (under 100, 100+); the under-100 offset alone; the walk from 2010 only.
5. What would change the answer: without 2015; dropback-weighted against plain misses.

Run from pcf/:  python projects/retro/batches/n4_i247_spotcheck.py > projects/retro/batches/n4_i247_spotcheck.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import spotcheck as S

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402

c = pl.col
QBT = "cfa68589a8f64f238f565524d81c34f5"
FOUR = (("under 100", -1, 100), ("100-250", 100, 250), ("250-400", 250, 400), ("400+", 400, 1e9))
TWO = (("under 100", -1, 100), ("100+", 100, 1e9))
LOW = (("under 100", -1, 100),)


def R(s=""):
    print(s, flush=True)


def walk(d, seasons, bins, first=2007):
    out, offs = [], {}
    for T in seasons:
        e = d.filter(c("bstart"), c("season") < T, c("season") >= first)
        x = d.filter(c("season") == T).with_columns(adj=c("mean"), bin=pl.lit(None, pl.String))
        for lab, lo, hi in bins:
            eb = e.filter(c("st_seen") > lo, c("st_seen") <= hi)
            off = float(eb["miss"].mean()) if eb.height >= 20 else 0.0
            offs[(T, lab)] = (off, eb.height)
            f = c("bstart") & (c("st_seen") > lo) & (c("st_seen") <= hi)
            x = x.with_columns(adj=pl.when(f).then(c("mean") + off).otherwise(c("adj")), bin=pl.when(f).then(pl.lit(lab)).otherwise(c("bin")))
        out.append(x)
    return pl.concat(out), offs


def g(b, label):
    gd = K.gain(b["y"], b["db"], b["mean"], b["adj"], b["gsis_id"])
    R(f"  {label}: {K.fmt(gd)} {'CLEAR' if K.clear(gd) else ('worse' if gd['hi'] < 0 else 'tie')}")
    return gd


def main() -> None:
    d = S.rows(QBT)
    windows = (("2010-2015", K.EARLIER), ("2016-2024", K.TEST))
    R("# Spot-check: I247 ties on 2010-2015 and clears on 2016-2024 (backup starts, v2's next-game forecast)")
    R("\n## 1. v2's mean miss on backup starts by dropbacks seen (EPA a dropback over the situation; 90% weeks resampled)")
    for lab_w, yrs in windows:
        b = d.filter(c("bstart"), c("season").is_in(list(yrs)))
        R(f"  {lab_w} ({b.height} backup starts):")
        for lab, lo, hi in FOUR:
            x = b.filter(c("st_seen") > lo, c("st_seen") <= hi)
            m = N.mean_ci(x["miss"].to_numpy(), N.wkey(x))
            R(f"    {lab:10s} {x.height:4d} games, mean miss {m[0]:+.3f} ({m[1]:+.3f} to {m[2]:+.3f})")
    R("\n## 2. The offsets the walk used (the earlier seasons' mean miss in each bin, from 2007; games behind it)")
    a, offs = walk(d, [*K.EARLIER, *K.TEST], FOUR)
    for T in [*K.EARLIER, *K.TEST]:
        R(f"  {T}: " + "; ".join(f"{lab} {offs[(T, lab)][0]:+.3f} ({offs[(T, lab)][1]})" for lab, _, _ in FOUR))
    R("\n## 3. The gain by bin and season, each window")
    for lab_w, yrs in windows:
        z = a.filter(c("season").is_in(list(yrs)), c("bstart"))
        R(f"  {lab_w}:")
        for lab, _, _ in FOUR:
            g(z.filter(c("bin") == lab), f"  bin {lab}")
        per = K.per_season(z["y"], z["db"], z["mean"], z["adj"], z["season"])
        R(f"    by season: {K.per_season_txt(per)}")
    R("\n## 4. Alternatives (backup starts)")
    for lab_b, bins in (("four bins (graduated)", FOUR), ("two bins: under 100, 100+", TWO), ("the under-100 offset alone", LOW)):
        a2, _ = walk(d, [*K.EARLIER, *K.TEST], bins)
        for lab_w, yrs in windows:
            g(a2.filter(c("season").is_in(list(yrs)), c("bstart")), f"{lab_b}, {lab_w}")
    a3, _ = walk(d, K.TEST, FOUR, first=2010)
    g(a3.filter(c("bstart")), "four bins, the walk fit from 2010 only, 2016-2024")
    R("\n## 5. What would change the answer")
    z = a.filter(c("season").is_in([2010, 2011, 2012, 2013, 2014]), c("bstart"))
    g(z, "four bins, 2010-2014 (without 2015)")
    for lab_w, yrs in windows:
        z = a.filter(c("season").is_in(list(yrs)), c("bstart"))
        e0, e1 = ((z["mean"] - z["y"]) ** 2).to_numpy(), ((z["adj"] - z["y"]) ** 2).to_numpy()
        R(f"  {lab_w}: unweighted (each game counts the same) {100 * (1 - e1.sum() / e0.sum()):+.2f}%; dropback-weighted as scored above")
        b15 = z.filter(c("season") == 2015)
        if b15.height:
            R(f"    2015: {b15.height} backup starts; mean miss {b15['miss'].mean():+.3f}, after {float((b15['y'] - b15['adj']).mean()):+.3f}; under-100 games {b15.filter(c('st_seen') <= 100).height}")
    np.random.seed(0)


if __name__ == "__main__":
    main()
