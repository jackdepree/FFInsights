"""A man who has missed and stays on the quarterback (a trace, no change): 200 plays at each of the
gate's ten settings, ball held to 5 s. ``python trace_miss.py [1.8]``."""

from __future__ import annotations

import json
import sys

import numpy as np
import real
import shape2
import shape9
import sim3
import sim6

PLAYS, HOLD, NEAR, STAY = 200, 5.0, 0.9, 0.5


def main() -> None:
    on = shape9.CHANGES
    if "1.8" in sys.argv:
        import shape10

        on = shape10.CHANGES
    kept = json.loads((real.OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())[::20][:10]
    plays = missed_men = stayers = with_stay = sacks = stay_sacked = 0
    starts, lengths, who = [], [], {"unblocked": 0, "snap winner": 0, "other": 0}
    for n, s in enumerate(kept):
        dr = dict(sim3.draws(PLAYS, 100 + n), **shape2.draws(PLAYS, 100 + n))
        o = sim6.run(4, dr, np.array([HOLD], np.float32), {k: s[k] for k in ("bust", "R", "d", "ps")}, on=on, record=True)
        t = np.array([f["t"] for f in o["frames"]])
        dt = float(t[1] - t[0])
        r = np.stack([f["r"] for f in o["frames"]])[:, :, :4]
        q = np.stack([f["q"] for f in o["frames"]]).reshape(len(t), PLAYS, 2)
        cool = np.stack([f["cool"] for f in o["frames"]])[:, :, :4]
        live = t[:, None] <= np.minimum(o["time"], HOLD)[None] + 1e-6
        on_him = cool & live[:, :, None] & (np.linalg.norm(r - q[:, :, None], axis=-1) < NEAR)
        run = np.zeros((PLAYS, 4))
        best, began = np.zeros((PLAYS, 4)), np.full((PLAYS, 4), np.nan)
        for i in range(len(t)):
            run = np.where(on_him[i], run + dt, 0)
            began = np.where((run >= STAY - 1e-6) & np.isnan(began), t[i] - run + dt, began)
            best = np.maximum(best, run)
        stay = best >= STAY - 1e-6
        plays += PLAYS
        missed_men += int(cool.any(0).sum())
        stayers += int(stay.sum())
        with_stay += int(stay.any(1).sum())
        sacks += int(o["sack"].sum())
        stay_sacked += int((o["sack"] & stay.any(1)).sum())
        starts += list(began[stay])
        lengths += list(best[stay])
        loose, quick = o["loose0"][:, :4], o["quick"][:, :4]
        who["unblocked"] += int((stay & loose).sum())
        who["snap winner"] += int((stay & quick).sum())
        who["other"] += int((stay & ~loose & ~quick).sum())
    print(f"{plays} plays held to {HOLD} s | men who missed at least once: {missed_men}")
    print(f"missed and then within {NEAR} yd for {STAY} s or more: {stayers} men ({100 * stayers / max(missed_men, 1):.0f}% of those who missed), "
          f"in {100 * with_stay / plays:.1f}% of plays")
    if stayers:
        print("  stretch starts 10/50/90: " + ", ".join(f"{v:.1f}" for v in np.percentile(starts, (10, 50, 90)))
              + " s | longest stretch 10/50/90: " + ", ".join(f"{v:.1f}" for v in np.percentile(lengths, (10, 50, 90))) + " s")
        for lo, hi in ((0, 2.4), (2.4, 3.2), (3.2, 4.0), (4.0, 5.0)):
            print(f"  starting {lo}-{hi} s: {100 * np.mean([(lo <= v < hi) for v in starts]):.0f}%")
        print(f"  who: {who}")
    print(f"sacks by 5 s: {100 * sacks / plays:.1f}% of plays | of the plays with such a man, sacked {100 * stay_sacked / max(with_stay, 1):.0f}%")


if __name__ == "__main__":
    main()
