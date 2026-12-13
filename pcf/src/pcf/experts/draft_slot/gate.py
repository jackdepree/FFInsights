"""The causal gate, I744: does contract vacancy, known before the draft, add to rookie usage
beside log pick and position? Fit on classes 2014-2020, held out on 2021-2024; it holds if the
gain's 90% interval is above zero and it beats 19 shuffled copies.

    python -m pcf.experts.draft_slot.gate
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.draft_slot import data as D
from pcf.experts.draft_slot import model as M
from pcf.experts.draft_slot import walk as W

c = pl.col
SPLIT = 2021
COPIES = 19


def rows(frames: D.Frames) -> pl.DataFrame:
    """Rookie rows of classes 2014-2024 with contract vacancy; benchmarks from seasons before
    the split, so the held-out seasons never set the scale."""
    view = frames.view()
    drafted, ps = D.picks(view), D.player_seasons(view)
    bench = D.benchmarks(ps, drafted, SPLIT)
    r = D.career_rows(drafted.filter(c("cls") > D.FIRST), ps, bench).filter(c("k") == 1)
    vacs = []
    for s in range(D.FIRST + 1, D.LAST + 1):
        v = frames.view(D.draft_moment(view, s))  # only what was known at that draft
        vacs.append(D.room_vacancy(D.player_seasons(v), v.table("contract"), s))
    r = r.join(pl.concat(vacs), on=["cls", "team", "room"], how="left")
    return r.with_columns(missing=c("vac").is_null(), vac=c("vac").fill_null(1.0))


def gate(frames: D.Frames, seed: int | None = None) -> dict:
    seed = get_config().seed if seed is None else seed
    r = rows(frames)
    train, test = r.filter(c("cls") < SPLIT), r.filter(c("cls") >= SPLIT)
    base = test.with_columns(pred=pl.Series(M.linear_rung(train, test)))
    with_vac = test.with_columns(pred=pl.Series(M.linear_rung(train, test, vac=True)))
    cluster = test["gsis_id"].to_numpy()
    g, lo, hi = W.gain(W.sq(base), W.sq(with_vac), cluster, seed)
    keys = (r["group"] + "_" + r["cls"].cast(pl.String)).to_numpy()
    rng = np.random.default_rng(seed)
    copies = []
    for _ in range(COPIES):
        s = r.with_columns(vac=pl.Series(D.keys_shuffle(r["vac"].to_numpy(), keys, rng)))
        p = M.linear_rung(s.filter(c("cls") < SPLIT), s.filter(c("cls") >= SPLIT), vac=True)
        cp = test.with_columns(pred=pl.Series(p))
        copies.append(1 - W.sq(cp).sum() / W.sq(base).sum())
    by_season = {
        int(s): float(1 - W.sq(with_vac.filter(c("cls") == s)).sum()
                      / W.sq(base.filter(c("cls") == s)).sum())
        for s in sorted(test["cls"].unique().to_list())
    }  # fmt: skip
    x = M._linear_x(train, True)
    slope = float(np.linalg.lstsq(x, train["rel"].to_numpy(), rcond=None)[0][-1])
    return {
        "gain": g, "lo": lo, "hi": hi, "copies_max": float(max(copies)), "slope": slope,
        "holds": bool(lo > 0 and g > max(copies)), "n_train": train.height, "n_test": test.height,
        "no_team_room": int(r["missing"].sum()), "vac_mean": float(r["vac"].mean()),
        "vac_sd": float(r["vac"].std()), "by_season": by_season,
    }  # fmt: skip


if __name__ == "__main__":
    from pcf.core.seal import seal

    seal()
    for key, value in gate(D.Frames()).items():
        print(f"{key}: {value}")
