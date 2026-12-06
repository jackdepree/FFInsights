# ruff: noqa: E501
"""Round 2, rest of season: R0-R3 on ROS opportunities per team game (S1, S2, S5, S6, G9).
Run from pcf/:  python projects/player-opportunity/build2/ros.py > projects/player-opportunity/build2/ros.txt"""
import json
import numpy as np
import polars as pl
from pcf.composites.player_opportunity import build as B, frame as F, model as M, ros as R

c = pl.col
TEST = B.TEST
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731


def main():
    pg, tg = F.player_games()
    t = F.team_games(tg)
    d = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
    d = R.with_rest(d, t)
    d.write_parquet(F.cache_dir() / "rows_ros.parquet")
    picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
    print(f"ROS rows {d.height:,}; ros_ok {d['ros_ok'].mean():.3f}; participation's rest forecast covers {100*d.filter(c('season').is_between(2019,2024))['rest_snap'].is_not_null().mean():.1f}% of test rows; picks {picks}")
    rows = c("season").is_in(TEST) & c("ros_ok")
    preds = {
        "r0": R.rung(d, 0, picks, TEST),
        "r1": R.rung(d, 1, picks, TEST),
        "r2": R.rung(d, 2, picks, TEST, team="_sat"),
    }
    prev = {"r1": "r0", "r2": "r1"}
    for k, p in preds.items():
        p.write_parquet(F.cache_dir() / f"ros_{k}.parquet")
    for k, b in prev.items():
        for col, truth in (("targets_pred", "ros_targets"), ("carries_pred", "ros_carries"), ("opps_pred", "ros_opps")):
            g, lo, hi, per = R.gain_table(preds[k], preds[b], d, rows, col, truth, 0)
            print(f"{k} against {b}, {truth}: {pct(g)} (90% {pct(lo)} to {pct(hi)}) " + " ".join(f"{s%100:02d}:{100*v:+.2f}" for s, v in per.items()))
    # by position, opps
    for pos in ("RB", "WR", "TE"):
        g, lo, hi, _ = R.gain_table(preds["r1"], preds["r0"], d, rows & (c("pos") == pos), "opps_pred", "ros_opps", 0)
        g2, lo2, hi2, _ = R.gain_table(preds["r2"], preds["r1"], d, rows & (c("pos") == pos), "opps_pred", "ros_opps", 0)
        print(f"  {pos}: r1/r0 {pct(g)} ({pct(lo)},{pct(hi)}); r2/r1 {pct(g2)} ({pct(lo2)},{pct(hi2)})")
    # copies
    for name, mk, base in (
        ("r1", lambda s: R.rung(d, 1, picks, TEST, shuffle_seed=s), "r0"),
        ("r2", lambda s: R.rung(d, 2, picks, TEST, team="_sat", shuffle_seed=s), "r1"),
    ):
        best = -9
        for s in range(1, 20):
            g = R.gain_table(mk(s), preds[base], d, rows, "opps_pred", "ros_opps", 0)[0]
            best = max(best, g)
        print(f"{name}: copies' best (19) against {base}: {pct(best)}")
    # I149
    for mode in ("mint", "prop"):
        for team in ("_sat", "_r"):
            rec = R.reconcile_walk(d, preds["r2"], TEST, team, mode)
            rec = rec.rename({"targets_rec": "targets_pred", "carries_rec": "carries_pred", "opps_rec": "opps_pred"})
            preds[f"r3_{mode}{team}"] = rec
            for col, truth in (("targets_pred", "ros_targets"), ("carries_pred", "ros_carries"), ("opps_pred", "ros_opps")):
                g, lo, hi, per = R.gain_table(rec, preds["r2"], d, rows, col, truth, 0)
                print(f"I149 {mode} (team {team}) against r2, {truth}: {pct(g)} (90% {pct(lo)} to {pct(hi)}) " + " ".join(f"{s%100:02d}:{100*v:+.2f}" for s, v in per.items()))
    for team in ("_sat", "_r"):
        g, lo, hi, _ = R.gain_table(preds[f"r3_mint{team}"], preds[f"r3_prop{team}"], d, rows, "opps_pred", "ros_opps", 0)
        print(f"I149 MinT against proportional (team {team}), opps: {pct(g)} ({pct(lo)},{pct(hi)})")
    # next-game level: reconcile next-game forecasts? skipped here (see nextgame.py)
    preds["r3_mint_sat"].write_parquet(F.cache_dir() / "ros_r3.parquet")


main()
