"""Added AFTER test 1 was opened, to explain why the check that had to read zero moved (-0.07).

This throw's result decides the next down, so it can change whether the next dropback is hit.
A next hit on a later drive is much less open to that. Also: throw minus the rest, for I1678.
"""

import numpy as np
import pandas as pd
from common import Chain, boot, controls, pbp, throws


def line(label, model):
    point, b = model.fit(), boot(model)
    for k in ("total", "decision", "throw", "rest"):
        lo, hi = b[k].quantile([0.05, 0.95])
        print(f"{label:34s} {k:9s} {point[k]:+.4f} ({lo:+.4f}, {hi:+.4f})")
    return point, b


def main():
    d = throws()
    args = (controls(d), d.state.to_numpy(), d.epa.to_numpy())
    model = Chain(d, d.qb_hit.to_numpy(float), *args)
    point, b = model.fit(), boot(model)
    for k in ("rest", "away", "decision"):
        diff = -(b.throw - b[k])
        lo, hi = diff.quantile([0.05, 0.95])
        est = -(point["throw"] - point[k])
        print(f"harm, throw minus {k:9s} {est:+.4f} ({lo:+.4f}, {hi:+.4f})")

    p = pbp(
        (2022, 2023, 2024),
        ["qb_dropback", "passer_player_id", "rusher_player_id", "qb_hit", "fixed_drive"],
    ).sort_values(["game_id", "play_id"])
    p["qb"] = p.passer_player_id.fillna(p.rusher_player_id)
    p = p[(p.qb_dropback == 1) & p.qb.notna()]
    nxt = p.groupby(["game_id", "qb"])[["qb_hit", "fixed_drive"]].shift(-1)
    p["same_drive"] = np.where(nxt.fixed_drive.isna(), np.nan, nxt.fixed_drive == p.fixed_drive)
    d = d.merge(p[["game_id", "play_id", "same_drive"]], on=["game_id", "play_id"], how="left")
    print("\nshare of next dropbacks that are hit, by whether this throw was bad (uncatchable):")
    bad = 1 - d.is_catchable_ball.astype(int)
    print(d.hit_next.groupby([d.same_drive, bad]).mean().round(4).to_string())
    for same, label in ((1, "next hit, same drive"), (0, "next hit, a later drive")):
        s = d[(d.same_drive == same) & d.hit_next.notna()].reset_index(drop=True)
        m = Chain(
            s, s.hit_next.to_numpy(float), controls(s), s.state.to_numpy(), s.epa.to_numpy()
        )
        line(f"{label} ({len(s)})", m)
    pd.Series(point).to_csv("hits_point.csv")


if __name__ == "__main__":
    main()
