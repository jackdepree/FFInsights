# ruff: noqa: E501
"""voe, sixth look continued (2026-12-03): I448, the hybrid: I447's job sums plus the smoothed plus-minus sum, per side.
Pass rule committed before the run (EXPLORATION.md). Discovery only; the 2025 vault not read.
Run from pcf/:  python projects/voe/explore/ninth_look.py > projects/voe/explore/ninth_look.txt 2> projects/voe/explore/ninth_look.log
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import eighth_look as el  # noqa: E402
import first_look as fl  # noqa: E402
import seventh_look as sv  # noqa: E402
import sixth_look as sx  # noqa: E402

c = pl.col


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
    for label, cols in [("I447 (jobs only, reproduced)", {"offense": el.OFF, "defense": el.DEF}),
                        ("I448 hybrid (jobs plus smoothed plus-minus)", {"offense": [*el.OFF, "pm"], "defense": [*el.DEF, "pm"]}),
                        ("side check: plus-minus on offense, jobs on defense", {"offense": ["pm"], "defense": el.DEF})]:
        print(f"== {label} ==")
        g = el.travel_multi(tr, sums, cols)
        res[label] = (g["offense"] + g["defense"]) / 2
        print(f"  mean of the two sides {100 * res[label]:+.2f}%")
    ref = res["I447 (jobs only, reproduced)"]
    print(f"\n  I448: {100 * (res['I448 hybrid (jobs plus smoothed plus-minus)'] - ref):+.2f} points over I447 (pass needs +1 and no side wholly below zero)")


if __name__ == "__main__":
    main()
