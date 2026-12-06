# ruff: noqa: E501
"""Night batch N5b, I243: the opponent's shrink past its grid's edge (qb-talent rung 2).

Rung 2's opponent part chose kd 8000 dropbacks, the shipped grid's top, in most seasons. Here the
grid runs 250 to 64,000 (adds 16,000, 32,000, 64,000), and a variant uses the defense's allowed
rate from last season alone (h_ae / (h_an + kd)). Everything else is the build's (qb-talent
inseason.rungs): same frame, same walk-forward choice of (delta, kd) on earlier seasons, the same
final slope. Next game and rest of season, test seasons 2016-2024 (K.TEST), the earlier seasons
2010-2015 (K.EARLIER) beside them, QBs resampled; gains per season in n5b_i243_seasons.csv.

Odds (IDEAS.md, Claude 2026-11-29, before any test): 25% clear; about +0.1% (80% -0.1% to +0.4%).
Pass rule, written before the run (N5b.md): clear if the 90% interval of the extended grid's gain
over the shipped rung 2 is above 0; a tie ships the shipped grid. The last-season-alone variant is
read the same way. The 2025 vault is never read (qb-talent's data stops at 2024).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n5b_i243.py | Out-File -Encoding utf8 projects/retro/batches/n5b_i243.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import inseason as I

HERE = Path(__file__).parent
KD_OLD = (250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0)
KD_NEW = (*KD_OLD, 16000.0, 32000.0, 64000.0)
ORDER_OLD = (1000.0, 500.0, 2000.0, 250.0, 4000.0, 8000.0)
ORDER_NEW = (*ORDER_OLD, 16000.0, 32000.0, 64000.0)


def variant(fr: pl.DataFrame, o: dict, kds, order, last_only: bool):
    y, w, season = o["y"], o["w"], o["season"]
    fit = o["scored"]
    yf = np.where(fit, y, np.nan)
    opp = {}
    for kd in kds:
        if last_only:
            opp[kd] = (fr["h_ae"] / (fr["h_an"] + kd)).to_numpy()
        else:
            opp[kd] = ((fr["pre_ae"] + 0.5 * fr["h_ae"]) / (fr["pre_an"] + 0.5 * fr["h_an"] + kd)).to_numpy()
    cands = {(dl, kd): np.column_stack([o["pools"][dl], opp[kd]]) for dl in I.DELTAS for kd in kds}
    ordr = [(dl, kd) for kd in order for dl in I.DELTAS]
    return I.choose(cands, yf, w, season, ordr)


def main() -> None:
    res = I.run_all()
    fr = res["frame"]
    rows = []
    for tg in ("next", "rest"):
        o = res[tg]
        y, w, s, ids, sc = o["y"], o["w"], o["season"], o["ids"], o["scored"]
        shipped = o["r2"]
        new, pick_new = variant(fr, o, KD_NEW, ORDER_NEW, False)
        last, pick_last = variant(fr, o, KD_OLD, ORDER_OLD, True)
        print(f"\n## Target: {tg}")
        print("  shipped kd by season:", {t: v[1] for t, v in o["r2_pick"].items() if t >= 2016})
        print("  extended kd by season:", {t: v[1] for t, v in pick_new.items() if t >= 2016})
        for lab, yrs in (("test 2016-2024", K.TEST), ("earlier 2010-2015", K.EARLIER)):
            m = sc & np.isin(s, yrs)
            for name, f in (("extended grid (to 64,000)", new), ("last season's rate alone", last)):
                g = K.gain(y[m], w[m], shipped[m], f[m], ids[m])
                print(f"  {lab}, {name} against shipped rung 2: {K.fmt(g)}")
                if lab.startswith("test"):
                    for t, v in K.per_season(y[m], w[m], shipped[m], f[m], s[m]).items():
                        rows.append({"target": tg, "variant": name, "season": t, "gain_pct": 100 * v, "pooled_pct": 100 * g["gain"], "lo_pct": 100 * g["lo"], "hi_pct": 100 * g["hi"]})
                    print("      per season:", K.per_season_txt(K.per_season(y[m], w[m], shipped[m], f[m], s[m])))
    pl.DataFrame(rows).write_csv(HERE / "n5b_i243_seasons.csv")


if __name__ == "__main__":
    main()
