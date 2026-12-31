"""Where the edge rushers go (a trace, no change): 200 plays at each of the gate's ten settings,
ball held to 5 s. ``python trace_edges.py [1.7]``."""

from __future__ import annotations

import json
import sys

import numpy as np
import real
import shape2
import shape8
import sim3
import sim6

PLAYS, HOLD, REACH = 200, 5.0, 0.9


def collect(on: tuple) -> dict:
    kept = json.loads((real.OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())[::20][:10]
    parts = []
    for n, s in enumerate(kept):
        dr = dict(sim3.draws(PLAYS, 100 + n), **shape2.draws(PLAYS, 100 + n))
        o = sim6.run(4, dr, np.array([HOLD], np.float32), {k: s[k] for k in ("bust", "R", "d", "ps")}, on=on, record=True)
        t = np.array([f["t"] for f in o["frames"]])
        r = np.stack([f["r"] for f in o["frames"]])[:, :, :4]
        q = np.stack([f["q"] for f in o["frames"]]).reshape(len(t), PLAYS, 2)
        held = np.stack([(f["latched"] | f["h_latched"]) & ~f["free"] for f in o["frames"]])[:, :, :4]
        free = np.stack([f["free"] for f in o["frames"]])[:, :, :4]
        dt = float(t[1] - t[0])
        rows = int(round(HOLD / dt)) + 1
        ext = lambda a, rows=rows: a[np.minimum(np.arange(rows), len(a) - 1)]  # noqa: E731
        live = (t[0] + dt * np.arange(rows))[:, None] <= np.minimum(o["time"], HOLD)[None] + 1e-6
        parts.append(
            dict(
                behind=ext(q[:, :, None, 1] - r[..., 1]), wide=ext(np.abs(r[..., 0] - q[:, :, None, 0])),
                dist=ext(np.linalg.norm(r - q[:, :, None], axis=-1)), held=ext(held), free=ext(free),
                live=live, edge=np.broadcast_to(o["kind"], (PLAYS, 6))[:, :4] == 0,
                loose=o["loose0"][:, :4], t_win=o["t_win"][:, :4], end=np.minimum(o["time"], HOLD), sack=o["sack"],
            )
        )
    out = {k: np.concatenate([p[k] for p in parts], 1) for k in ("behind", "wide", "dist", "held", "free", "live")}
    out |= {k: np.concatenate([p[k] for p in parts]) for k in ("edge", "loose", "t_win", "end", "sack")}
    out["dt"], out["t0"] = dt, float(t[0])
    return out


def main() -> None:
    on = shape8.CHANGES
    if "1.7" in sys.argv:
        import shape9

        on = shape9.CHANGES
    d = collect(on)
    dt, live, edge = d["dt"], d["live"], d["edge"] & ~d["loose"]
    live4 = live[:, :, None]
    print(f"{live.shape[1]} plays held to {HOLD} s; edge rushers with a blocker: {int(edge.sum())}")
    print("   t | behind the QB (yd, + is past him) 10/50/90 | width 50 | to QB 10/50/90 | share past QB depth | of those, still held")
    for at in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5):
        k = int(round((at - d["t0"]) / dt))
        m = edge & live[k][:, None]
        b, w, x, h = (d[n][k][m] for n in ("behind", "wide", "dist", "held"))
        print(
            f"{at:4.1f} | {np.percentile(b, 10):5.1f} {np.median(b):5.1f} {np.percentile(b, 90):5.1f} | {np.median(w):4.1f} | "
            f"{np.percentile(x, 10):4.1f} {np.median(x):4.1f} {np.percentile(x, 90):4.1f} | {100 * (b >= 0).mean():3.0f}% | "
            f"{100 * h[b >= 0].mean() if (b >= 0).any() else 0:3.0f}%"
        )
    past_held = (live4 & d["held"] & (d["behind"] >= 0)).any(0) & edge
    print(f"ever past the QB's depth while still held: {100 * past_held.sum() / edge.sum():.0f}% of held-at-the-snap edge rushers")
    closest = np.where(live4, d["dist"], np.inf).min(0)
    when = np.where(live4, d["dist"], np.inf).argmin(0) * dt + d["t0"]
    never = edge & ~np.isfinite(d["t_win"])
    print(f"never win: {100 * never.sum() / edge.sum():.0f}% | their closest to the QB 10/50/90 "
          + ", ".join(f"{v:.1f}" for v in np.percentile(closest[never], (10, 50, 90)))
          + f" yd, at {np.median(when[never]):.1f} s")

    print("\nwins by time, share of all plays with at least one win in the window (edge | inside):")
    for lo, hi in ((0, 2.0), (2.0, 2.5), (2.5, 3.2), (3.2, 4.0), (4.0, 5.0)):
        in_ = (d["t_win"] >= lo) & (d["t_win"] < hi)
        print(f"  {lo}-{hi} s: {100 * (in_ & edge).any(1).mean():4.1f}% | {100 * (in_ & ~d['edge'] & ~d['loose']).any(1).mean():4.1f}%")

    late = edge & (d["t_win"] >= 2.5) & np.isfinite(d["t_win"])
    i, j = np.nonzero(late)
    k = np.minimum(np.round((d["t_win"][i, j] - d["t0"]) / dt).astype(int), live.shape[0] - 1)
    behind_at = d["behind"][k, i, j]
    dist_at = d["dist"][k, i, j]
    after = (np.arange(live.shape[0])[:, None] >= k[None]) & live[:, i]
    reach = after & (d["dist"][:, i, j] < REACH)
    got = reach.any(0)
    left = d["end"][i] - d["t_win"][i, j]
    print(f"\nedge wins at 2.5 s or later: {len(i)} | behind the QB at the win 10/50/90 "
          + ", ".join(f"{v:.1f}" for v in np.percentile(behind_at, (10, 50, 90)))
          + f" yd | already past him {100 * (behind_at >= 0).mean():.0f}% | to QB at the win, median {np.median(dist_at):.1f} yd")
    print(f"  reach him (within {REACH} yd): {100 * got.mean():.0f}%, after a median "
          f"{np.median((reach.argmax(0) - k)[got]) * dt if got.any() else np.nan:.1f} s")
    print(f"  not reached: the play ended within 0.5 s of the win {100 * (~got & (left < 0.5)).mean():.0f}%, "
          f"was past him at the win {100 * (~got & (left >= 0.5) & (behind_at >= 0)).mean():.0f}%, "
          f"was in front of him {100 * (~got & (left >= 0.5) & (behind_at < 0)).mean():.0f}%")
    for name, m in (("in front", behind_at < 0), ("past", behind_at >= 0)):
        print(f"  {name}: {int(m.sum())} wins, reach him {100 * got[m].mean() if m.any() else 0:.0f}%")


if __name__ == "__main__":
    main()
