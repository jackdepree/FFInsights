# ruff: noqa: E501
"""N28: I247, the backup-start offset in two bins of dropbacks seen (experts/qb_talent/value.py), run
through qb-talent's own pipeline and scored beside today's v2 history on the same rows. Bets and
design: N28_bets.md.

Run from pcf/:  PYTHONPATH=src python projects/retro/batches/n28_qb.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n28_common as M  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import data as D  # noqa: E402
from pcf.experts.qb_talent import history as H  # noqa: E402
from pcf.experts.qb_talent import inseason as I  # noqa: E402
from pcf.experts.qb_talent import spotcheck as S  # noqa: E402
from pcf.experts.qb_talent import value as V  # noqa: E402

c = pl.col
TODAY = "cfa68589a8f64f238f565524d81c34f5"  # v2, today's shipped history
NEW = "n28-two-bins"
Q = "next_game_epa_per_dropback"
COPIES = 19


def main() -> None:
    R = M.Rep("n28_qb")
    old = S.rows(TODAY)  # reads values.parquet's st_seen: read it before rewriting it
    g = D.qb_games()
    o = I.run_all(g)
    out = V.values(o)
    out["team_games"].write_parquet(D.cache_dir() / "values.parquet")
    tal = H.talent_and_rating(o, NEW)[0]
    new = tal.filter(c("quantity") == Q).select("game_id", "gsis_id", new="mean")
    d = old.rename({"mean": "base"}).join(new, on=["game_id", "gsis_id"])
    R(f"I247: two bins beside today's flat offset (v2). Rows matched {d.height:,} of {old.height:,}")
    moved = d.filter((c("new") - c("base")).abs() > 1e-9)
    R(f"  rows that move {moved.height:,}, of them backup starts {moved['bstart'].sum():,}; on other rows the largest change {float(d.filter(~c('bstart')).select((c('new') - c('base')).abs().max()).item()):.2e}")

    def gains(label, z, col="new"):
        g_ = K.gain(z["y"], z["db"], z["base"], z[col], z["gsis_id"])
        per = K.per_season(z["y"], z["db"], z["base"], z[col], z["season"])
        R(f"  {label}: {K.fmt(g_)}; seasons [{M.N.seasons_txt(per)}]; negative {sum(v < 0 for v in per.values())} of {len(per)}")
        for s, v in per.items():
            M.ROWS.append({"idea": "I247", "what": label, "window": "", "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g_["gain"], "lo_pct": 100 * g_["lo"], "hi_pct": 100 * g_["hi"]})
        return g_

    for lab, years in (("2016-2024", K.TEST), ("earlier 2010-2015", K.EARLIER)):
        z = d.filter(c("season").is_in(list(years)))
        gains(f"backup starts, {lab}", z.filter(c("bstart")))
        gains(f"every QB game, {lab}", z)

    # 19 shuffled copies: each season's dropbacks-seen values moved between its backup starts
    b = d.filter(c("bstart") & c("season").is_in(list(range(D.FIRST + 1, 2025))))
    season, y, base, db, seen = (b[k].to_numpy() for k in ("season", "y", "base", "db", "st_seen"))
    little = np.nan_to_num(seen) <= V.SEEN
    miss = y - base

    def two(flag):
        add = np.zeros(len(y))
        for T in K.TEST:
            past = season < T
            flat = miss[past].mean()
            for side in (True, False):
                e = past & (flag == side)
                if e.sum() >= 20:
                    add[(season == T) & (flag == side)] = miss[e].mean() - flat
        return base + add

    test = np.isin(season, list(K.TEST))

    def score(a, yy=y):
        return 1 - (db[test] * (a[test] - yy[test]) ** 2).sum() / (db[test] * (base[test] - yy[test]) ** 2).sum()

    real = score(two(little))
    best = max(score(two(M.shuffle_rows(pl.DataFrame({"season": season, "f": little}), ["f"], 4700 + k)["f"].to_numpy())) for k in range(COPIES))
    R(f"  19 shuffled copies (which backup was little seen, moved within a season): best {100 * best:+.2f}% against {100 * real:+.2f}% (the same shift built on v2's misses): {'beats all' if real > best else 'does NOT beat all'}")
    R.save()
    M.save_rows("n28_qb")


if __name__ == "__main__":
    main()
