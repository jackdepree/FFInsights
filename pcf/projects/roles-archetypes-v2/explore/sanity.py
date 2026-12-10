"""Football sanity: 2024 members of each held or near-held type (names), by method."""
# ruff: noqa: E501, I001, E402
from pcf.core.seal import seal

seal()
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import first_look as FL
import frames as F
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
s, h = F.season_frames()
s, h = FL.derive(s), FL.derive(h)
v = Gateway(TableSource(seasons=[2023, 2024])).view(END_OF_TIME, "retrospective", {"player_game": ("roster",)})
names = v.table("player_game", seasons=[2023, 2024]).select("gsis_id", "full_name").unique("gsis_id")
for grp, picks in {"QB": ["mixture", "archetypes"], "RB": ["archetypes"], "S": ["archetypes"], "IDL": ["archetypes"], "CB": ["mixture"]}.items():
    fcol, floor, side, fit, test, feats = FL.G[grp]
    nm = list(feats)
    sp = FL.shrink_params(s, h, grp)
    sg = s.filter((c("group") == grp) & (c(fcol) >= floor))
    for f, (n, d) in feats.items():
        sg = sg.filter(c(d) > 0)
    P = FL.profiles(sg, grp, sp)
    fitP = P.filter(c("season").is_in(list(fit)))
    raw = fitP.select(nm).to_numpy()
    mu, sd = raw.mean(0), raw.std(0)
    meth = FL.fit_methods((raw - mu) / sd, raw, feats, FL.TYPES[grp])
    Q = P.filter(c("season") == 2024).join(names, on="gsis_id", how="left").sort(fcol, descending=True)
    for m in picks:
        lab = meth[m][0]((Q.select(nm).to_numpy() - mu) / sd, Q.select(nm).to_numpy())
        for t, mem in lab.items():
            who = Q.filter(pl.Series(mem))["full_name"].head(10).to_list()
            print(f"{grp} {m} {t} ({int(np.sum(mem))} in 2024): {', '.join(str(x) for x in who)}")
