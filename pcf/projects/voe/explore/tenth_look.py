# ruff: noqa: E501
"""voe, sixth look continued (2026-12-03): I449 on the earlier seasons (2017-2018), against I447.
Each test season's column weights are fit on all other seasons 2017-2024 (stated before the run). Discovery only.
Run from pcf/:  python projects/voe/explore/tenth_look.py > projects/voe/explore/tenth_look.txt 2> projects/voe/explore/tenth_look.log
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import Ridge

sys.path.insert(0, str(Path(__file__).parent))
import eighth_look as el  # noqa: E402
import first_look as fl  # noqa: E402
import seventh_look as sv  # noqa: E402
import sixth_look as sx  # noqa: E402

c = pl.col


def travel_other(tr, rs, cols_by_side, tests=(2017, 2018)):
    d = tr.join(tr.select("team", "side", season=c("season") + 1, last=c("rate")), on=["team", "season", "side"]).join(rs, on=["team", "season", "side"], how="left").fill_null(0.0)
    out = {}
    for side, cols in cols_by_side.items():
        ds = d.filter(c("side") == side)
        se0, se1, keys = [], [], []
        for t in tests:
            a, b = ds.filter(c("season") != t), ds.filter(c("season") == t)
            for cl, store in ((["last"], se0), (["last", *cols], se1)):
                m = Ridge(alpha=1e-6).fit(a.select(cl).to_numpy(), a["rate"].to_numpy())
                store.append((b["rate"].to_numpy() - m.predict(b.select(cl).to_numpy())) ** 2)
            keys.append(b["team"].to_numpy())
        se0, se1, keys = np.concatenate(se0), np.concatenate(se1), np.concatenate(keys)
        teams = np.unique(keys)
        idx = [np.flatnonzero(keys == k) for k in teams]
        bs = [1 - se1[pk].sum() / se0[pk].sum() for pk in (np.concatenate([idx[k] for k in fl.RNG.integers(0, len(teams), len(teams))]) for _ in range(1000))]
        out[side] = 1 - se1.sum() / se0.sum()
        lo, hi = np.percentile(bs, [5, 95])
        print(f"    {side}: adds {100 * out[side]:+.2f}% (90% {100 * lo:+.2f} to {100 * hi:+.2f}; {len(keys)} team-seasons)")
    return out


def main() -> None:
    raw = fl.plays()
    tr = fl.team_rates(raw.filter(c("season").is_in(fl.SEASONS)))
    full = sv.outcomes(raw)
    ids = fl.part("play", "pbp", range(2016, 2025), ["game_id", "play_id", *el.IDS]).with_columns(c("play_id").cast(pl.Int64))
    p = sv.resid_for(full.drop("resid"), "smoothed").join(ids, on=["game_id", "play_id"], how="left")
    on = fl.on_field(p)
    vals = [
        el.epa_job(p.filter(c("pass") == 1), "passer_player_id", 200, "qb"),
        el.epa_job(p.filter(c("pass") == 0), "rusher_player_id", 100, "back"),
        el.epa_job(p.filter(c("pass") == 1), "receiver_player_id", 60, "receiver"),
        el.rate_job(on, el.credit(p, el.IDS[3:8], [1, 0.5, 0.5, 1, 1], "rush"), True, 300, "rush"),
        el.rate_job(on, el.credit(p, el.IDS[8:11], [1, 1, 1], "cover"), True, 300, "cover"),
        el.rate_job(on, el.credit(p, el.IDS[11:13], [1, 1], "run_d"), False, 300, "run_d"),
    ]
    sums = None
    for v in vals:
        rs = fl.roster_sum(on, v.select("gsis_id", "season", "v"), "v").select("team", "season", "side", c("roster").alias(v["job"][0]))
        sums = rs if sums is None else sums.join(rs, on=["team", "season", "side"], how="full", coalesce=True)
    pm = sx.arm(on, fl.player_info(on), pooled=False, group_prior=False)
    sums = sums.join(fl.roster_sum(on, pm, "pm").select("team", "season", "side", pm=c("roster")), on=["team", "season", "side"], how="full", coalesce=True)
    res = {}
    for label, cols in [("I447 (jobs only)", {"offense": el.OFF, "defense": el.DEF}),
                        ("I449 (offense jobs plus plus-minus, defense jobs)", {"offense": [*el.OFF, "pm"], "defense": el.DEF})]:
        print(f"== {label}, test seasons 2017-2018 ==")
        g = travel_other(tr, sums, cols)
        res[label] = (g["offense"] + g["defense"]) / 2
        print(f"  mean of the two sides {100 * res[label]:+.2f}%")
    print(f"\n  I449: {100 * (res['I449 (offense jobs plus plus-minus, defense jobs)'] - res['I447 (jobs only)']):+.2f} points over I447 (pass needs +1 and no side wholly below zero)")


if __name__ == "__main__":
    main()
