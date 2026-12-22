"""N25, I510a: the package's lineman-absence table against N24's team-season column, and its gain.
Pass rule: N25_bets.md. No new evidence: the same seasons as N17 and N24 (F901).

    PYTHONPATH=src PCF_DATA_DIR=<main pcf/data> <python> projects/retro/batches/n25_i510a.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n8b_lib as NL  # noqa: E402
from n17_common import Out, by_season_diff, read_to_last, seasons_txt, versus_txt  # noqa: E402

from pcf.experts.voe import absence as A  # noqa: E402
from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402
from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe.run import fmt  # noqa: E402

c = pl.col
out = Out("n25_i510a")
d = D.load()
new = A.table(d["known"])

f, _, _ = NL.build("offense")
ref = f.group_by("team", "season").agg(a=c("xs").mean()).with_columns(c("season").cast(pl.Int32))
j = new.join(ref, on=["team", "season"], how="full", coalesce=True)
diff = float((j["ol_starters_missing_retro"] - j["a"]).abs().max())
out(f"team-seasons: package {new.height}, N24's {ref.height}, unmatched {j.filter(c('a').is_null() | c('games').is_null()).height}; largest difference in men missing a game {diff:.2g}")
out(f"term (0.49 x men a game): mean {new['ol_absence_term_retro'].mean():.3f}, min {new['ol_absence_term_retro'].min():.3f}, max {new['ol_absence_term_retro'].max():.3f}; as_of nulls {new['as_of'].null_count()}")

p = read_to_last(D.cache_dir() / "outcomes.parquet")
inp = L.Inputs(p, d["on_field"])
ship = L.ship_vals(inp)
OFF = L.OFF
S = rct.sums_of(inp.on, {k: ship[k] for k in L.OFF + L.DEF}).with_columns(c("season").cast(pl.Int32))
Sx = S.join(new.select("team", "season", "side", abs="ol_absence_term_retro"), on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
base, got = rct.gain(inp.tr, S, "offense", OFF), rct.gain(inp.tr, Sx, "offense", [*OFF, "abs"])
txt, dd, lo, hi = versus_txt(rct, got, base)
out(f"shipped offense sums {fmt(base)}; with the term {fmt(got)}; over shipped {txt} (N24: +4.08, +1.28 to +6.68)")
by = by_season_diff(got, base)
out(f"per season: {seasons_txt(by)}")
out.season("I510a", by)
e0 = rct.gain(inp.tr, S, "offense", OFF, seasons=rct.EARLIER, others=True)
e1 = rct.gain(inp.tr, Sx, "offense", [*OFF, "abs"], seasons=rct.EARLIER, others=True)
out(f"earlier seasons 2017-2018 over shipped: {versus_txt(rct, e1, e0)[0]}")
out(f"VERDICT I510a build: {'passes' if diff < 1e-9 and abs(100 * dd - 4.08) <= 0.05 else 'does not pass'}")
out.save()
