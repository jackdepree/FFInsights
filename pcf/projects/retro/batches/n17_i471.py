"""N17, I471: qb-talent's rung 2 without the opponent term, rest of season. Odds and pass rules:
N17_bets.md.

The build's own frame and walk (`qb_talent.inseason`): rung 2 chooses (delta, kd) and fits the
pooled rate beside the opponent's allowed rate; `pool_only` is the same choice and fit without the
opponent column. Test 2016-2024 and 2010-2015, QBs resampled. Next game is a reading. No seed.

Run from pcf/: <venv python> projects/retro/batches/n17_i471.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n17_common import Out, seasons_txt  # noqa: E402

from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import inseason as I  # noqa: E402
from pcf.validation.nulls import no_noise  # noqa: E402

out = Out("n17_i471")
res = I.run_all()
for tg, tag in (("rest", "the verdict"), ("next", "a reading")):
    o = res[tg]
    y, w, s, ids, sc = o["y"], o["w"], o["season"], o["ids"], o["scored"]
    with_opp, without = o["r2"], o["pool_only"]
    out(f"\n== target: {tg} ({tag})")
    for label, years in (("test 2016-2024", K.TEST), ("earlier 2010-2015", K.EARLIER)):
        m = sc & np.isin(s, years) & np.isfinite(with_opp) & np.isfinite(without) & np.isfinite(y)
        g = K.gain(y[m], w[m], with_opp[m], without[m], ids[m])

        def scored(f, m=m, y=y, w=w, ids=ids):
            # weighted squared error per row, so the harness's mean is the weighted one
            return pl.DataFrame({"row": np.flatnonzero(m), "qb": ids[m].astype(str), "loss": w[m] / w[m].mean() * (y[m] - f[m]) ** 2})

        verdict, comp = no_noise(scored(without), scored(with_opp), ["row"], block="qb")
        by = {t: 100 * v for t, v in K.per_season(y[m], w[m], with_opp[m], without[m], s[m]).items()}
        out(f"  {label}: without the term against with it {K.fmt(g)}; harness: {verdict} ({comp.verdict})")
        out(f"      per season (%): {seasons_txt({k: round(v, 2) for k, v in by.items()})}")
        out(f"      largest forecast change {np.abs(with_opp[m] - without[m]).max():.4f} EPA a dropback")
        out.season(f"I471|{tg}|{label}", by)
out.save()
