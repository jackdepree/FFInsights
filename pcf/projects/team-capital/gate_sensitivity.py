"""Added after the gate's score, to argue against it. Changes no verdict. Treated players are by
construction later in their deals and had less guaranteed, so match on those too.

    PYTHONPATH=src uv run python projects/team-capital/gate_sensitivity.py
"""

import json
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R

from pcf.experts.team_capital import data as D
from pcf.experts.team_capital import gate as G
from pcf.experts.team_capital import panel as P

c = pl.col
g = R.gate_panel()
gw = R.gateway()
deals = pl.concat(
    [D.deals(P.march(int(t), gw)).filter(c("season") < t).with_columns(t=pl.lit(int(t), pl.Int32))
     for t in sorted(g["season"].unique())]
)  # fmt: skip
deals = deals.sort("gsis_id", "season", "signed_on", "apy", nulls_last=False).unique(
    ["gsis_id", "season", "t"], keep="last", maintain_order=True
)
terms = deals.select(
    "gsis_id", deal_season="season", season="t", years="years",
    total=c("apy") * c("years"),
)  # fmt: skip
x = g.join(terms, on=["gsis_id", "deal_season", "season"], how="left", maintain_order="left")
assert x.height == g.height
x = x.with_columns(
    deal_year=(c("season") - c("deal_season")).cast(pl.Float64),
    g_share=(c("guaranteed") / c("total")).clip(0, 1),
)
y, s1 = x["y_team"].to_numpy(), x["share_1"].to_numpy()
ids = x["gsis_id"].to_numpy()
out = {}
for name, extra in (("as run", ()), ("deal year", ("deal_year",)), ("share guaranteed", ("g_share",)),
                    ("both", ("deal_year", "g_share"))):  # fmt: skip
    ti, ci = G.match(x, (*G.EFFECT_MATCH, *extra))
    out[name] = {"effect": G.mean_ci(G.difference(y - s1, ti, ci), ids[ti]), "matched": len(ti)}
    print(name, out[name])
for col in ("deal_year", "g_share"):
    print(col, x.group_by("treated").agg(c(col).mean(), pl.len()).sort("treated").rows())
(Path(__file__).parent / "results" / "gate_sensitivity.json").write_text(
    json.dumps(out, indent=1) + "\n", encoding="utf-8"
)
