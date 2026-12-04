# ruff: noqa: E501
"""voe, sixth look continued (2026-12-03): I447, each job on its nearest outcome, composed upward.
Reference: smoothed plus-minus (H178, held). Pass rule committed before the run (EXPLORATION.md; 13e166d).
Discovery only; the 2025 vault not read.
Run from pcf/:  python projects/voe/explore/eighth_look.py > projects/voe/explore/eighth_look.txt 2> projects/voe/explore/eighth_look.log
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import Ridge

sys.path.insert(0, str(Path(__file__).parent))
import first_look as fl  # noqa: E402
import seventh_look as sv  # noqa: E402

c = pl.col
IDS = ["passer_player_id", "rusher_player_id", "receiver_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id",
       "qb_hit_1_player_id", "qb_hit_2_player_id", "pass_defense_1_player_id", "pass_defense_2_player_id", "interception_player_id",
       "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]  # fmt: skip
OFF = ["qb", "back", "receiver"]
DEF = ["rush", "cover", "run_d"]


def credit(p: pl.DataFrame, cols: list[str], w: list[float], label: str) -> pl.DataFrame:
    parts = [p.select("season", "pass", gsis_id=c(k), cr=pl.lit(float(x))) for k, x in zip(cols, w, strict=True)]
    return pl.concat(parts).drop_nulls("gsis_id").group_by("gsis_id", "season").agg(cr=c("cr").sum()).with_columns(job=pl.lit(label))


def epa_job(p: pl.DataFrame, col: str, k: float, label: str) -> pl.DataFrame:
    return (p.drop_nulls(col).group_by(gsis_id=c(col), season=c("season")).agg(s=c("resid").sum(), n=pl.len())
            .select("gsis_id", "season", v=c("s") / (c("n") + k), job=pl.lit(label)))


def rate_job(on: pl.DataFrame, cr: pl.DataFrame, pass_snaps: bool, k: float, label: str) -> pl.DataFrame:
    snaps = on.filter((c("side") == "defense") & ((c("play_type") == "pass") if pass_snaps else (c("play_type") == "run"))).group_by("gsis_id", "season").agg(n=pl.len())
    x = snaps.join(cr.select("gsis_id", "season", "cr"), on=["gsis_id", "season"], how="left").with_columns(c("cr").fill_null(0.0))
    lg = x.group_by("season").agg(lr=c("cr").sum() / c("n").sum())
    return x.join(lg, on="season").select("gsis_id", "season", v=(c("cr") - c("lr") * c("n")) / (c("n") + k), job=pl.lit(label))


def travel_multi(tr: pl.DataFrame, rs: pl.DataFrame, cols_by_side: dict) -> dict:
    d = tr.join(tr.select("team", "side", season=c("season") + 1, last=c("rate")), on=["team", "season", "side"]).join(rs, on=["team", "season", "side"], how="left").fill_null(0.0)
    out = {}
    for side, cols in cols_by_side.items():
        ds = d.filter(c("side") == side).sort("season")
        se0, se1, keys = [], [], []
        for t in range(2019, 2025):
            a, b = ds.filter(c("season") < t), ds.filter(c("season") == t)
            for cl, store in ((["last"], se0), (["last", *cols], se1)):
                m = Ridge(alpha=1e-6).fit(a.select(cl).to_numpy(), a["rate"].to_numpy())
                store.append((b["rate"].to_numpy() - m.predict(b.select(cl).to_numpy())) ** 2)
            keys.append(b["team"].to_numpy())
        se0, se1, keys = np.concatenate(se0), np.concatenate(se1), np.concatenate(keys)
        teams = np.unique(keys)
        idx = [np.flatnonzero(keys == k) for k in teams]
        bs = [1 - se1[pk].sum() / se0[pk].sum() for pk in (np.concatenate([idx[k] for k in fl.RNG.integers(0, len(teams), len(teams))]) for _ in range(1000))]
        g = 1 - se1.sum() / se0.sum()
        lo, hi = np.percentile(bs, [5, 95])
        out[side] = g
        rs_ = ", ".join(f"{x} {fl.rr(ds[x], ds['rate'])}" for x in cols)
        print(f"    {side}: adds {100 * g:+.2f}% to last season's rate (90% {100 * lo:+.2f} to {100 * hi:+.2f}); each job's roster sum against the season: {rs_}")
    return out


def main() -> None:
    raw = fl.plays()
    tr = fl.team_rates(raw.filter(c("season").is_in(fl.SEASONS)))
    full = sv.outcomes(raw)
    ids = fl.part("play", "pbp", range(2016, 2025), ["game_id", "play_id", *IDS]).with_columns(c("play_id").cast(pl.Int64))
    p = sv.resid_for(full.drop("resid"), "smoothed").join(ids, on=["game_id", "play_id"], how="left")
    on = fl.on_field(p)
    vals = [
        epa_job(p.filter(c("pass") == 1), "passer_player_id", 200, "qb"),
        epa_job(p.filter(c("pass") == 0), "rusher_player_id", 100, "back"),
        epa_job(p.filter(c("pass") == 1), "receiver_player_id", 60, "receiver"),
        rate_job(on, credit(p, IDS[3:8], [1, 0.5, 0.5, 1, 1], "rush"), True, 300, "rush"),
        rate_job(on, credit(p, IDS[8:11], [1, 1, 1], "cover"), True, 300, "cover"),
        rate_job(on, credit(p, IDS[11:13], [1, 1], "run_d"), False, 300, "run_d"),
    ]
    print("== I447: EACH JOB ON ITS NEAREST OUTCOME (smoothed EPA where EPA is used) ==")
    sums = None
    for v in vals:
        job = v["job"][0]
        j = v.join(v.with_columns(season=c("season") - 1), on=["gsis_id", "season"], suffix="_n")
        print(f"  {job}: players {v.height:,}; value season to season {fl.rr(j['v'], j['v_n'])}")
        rs = fl.roster_sum(on, v.select("gsis_id", "season", "v"), "v").select("team", "season", "side", c("roster").alias(job))
        sums = rs if sums is None else sums.join(rs, on=["team", "season", "side"], how="full", coalesce=True)
    print("\n  the roster-change test (target: raw EPA over expected; reference smoothed plus-minus +2.29%):")
    g = travel_multi(tr, sums, {"offense": OFF, "defense": DEF})
    m = (g["offense"] + g["defense"]) / 2
    print(f"  mean of the two sides {100 * m:+.2f}%; {100 * (m - 0.0229):+.2f} points over smoothed plus-minus (pass needs +1 and no side wholly below zero)")


if __name__ == "__main__":
    main()
