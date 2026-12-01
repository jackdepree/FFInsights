"""player-opportunity's build: the earlier-seasons check (W14) on the shipped form, rung 2's
Saturday form (no line), against rung 1, 2014-2015 with the stand-ins. `run.py`'s check scored
rung 2 with the line; the line ties beside the opponent (+0.09%), so this should match it.

Run from pcf/:  python projects/player-opportunity/build/earlier_saturday.py > projects/player-opportunity/build/earlier_saturday.txt
"""

import json

import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import run as RUN

c = pl.col
dh = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
a = json.loads((F.cache_dir() / "picks.json").read_text(encoding="utf-8"))["a_mode"]
y = dh.select(*B.KEYS, "season", "played", "targets", "carries", "opps", "team_season")
R = RUN.Report()
e1 = B.rung_preds(dh, 1, a, B.EARLIER, 2013, standin=True)
e2 = B.rung_preds(dh, 1, a, B.EARLIER, 2013, standin=True, team="_sat")
RUN.compare(e2, e1, y, c("played") & c("season").is_in(B.EARLIER), "earlier: rung 2 Saturday (stand-in) against rung 1", R)
