"""Test 1, opened (RULES.md). Run only after plant_hits.py found the planted worlds."""

import numpy as np
import pandas as pd
from common import ORDERS, Chain, boot, controls, throws


def e_value(rr: float) -> float:
    rr = max(rr, 1 / rr)
    return rr + np.sqrt(rr * (rr - 1))


def reading(d, treat, label, ttt=True) -> tuple[dict, pd.DataFrame]:
    model = Chain(d, treat, controls(d, ttt), d.state.to_numpy(), d.epa.to_numpy())
    point, b = model.fit(), boot(model)
    print(f"\n== {label}: {len(d)} throws, {int(treat.sum())} treated")
    keys = [
        "total", "away", "depth", "decision", "throw", "rest",
        "plain_away", "plain_depth", "plain_decision", "plain_throw",
        "each_throw", "each_decision", "each_away", "each_depth1", "each_depth3",
    ]
    for k in keys:
        lo, hi = b[k].quantile([0.05, 0.95])
        print(f"{k:15s} {point[k]:+.4f}  ({lo:+.4f}, {hi:+.4f})")
    return point, b


def main():
    d = throws()
    hit = d.qb_hit.to_numpy(float)
    point, b = reading(d, hit, "a hit, main reading")

    print("\nshare of the total (main order) and range over the six orders")
    for k in ("away", "depth", "decision", "throw", "rest"):
        lo, hi = (b[k] / b.total).quantile([0.05, 0.95])
        extra = ""
        if k != "rest":
            extra = f"orders {point[k + '_lo_order']:+.4f} to {point[k + '_hi_order']:+.4f}"
        print(f"{k:9s} {point[k] / point['total']:.1%} ({lo:.1%}, {hi:.1%}) {extra}")

    print("\nharm differences (positive = first hurts more), every order")
    pairs = [("throw", "decision"), ("decision", "depth"), ("throw", "depth"), ("throw", "away")]
    for a, c in pairs:
        for o, order in enumerate(ORDERS):
            diff = -(b[f"{a}_o{o}"] - b[f"{c}_o{o}"])
            lo, hi = diff.quantile([0.05, 0.95])
            est = -(point[f"{a}_o{o}"] - point[f"{c}_o{o}"])
            names = ">".join(["depth", "decision", "throw"][i] for i in order)
            print(f"{a}-{c:9s} {names:22s} {est:+.4f} ({lo:+.4f}, {hi:+.4f})")

    print("\nshares of hit throws with / without the hit, and E-values")
    for k in ("away", "decision", "throw"):
        rr = b[f"p1_{k}"] / b[f"p0_{k}"]
        lo, hi = rr.quantile([0.05, 0.95])
        r = point[f"p1_{k}"] / point[f"p0_{k}"]
        near = 1.0 if lo <= 1 <= hi else (lo if r > 1 else hi)
        print(
            f"{k:9s} {point[f'p1_{k}']:.4f} vs {point[f'p0_{k}']:.4f} RR {r:.2f} "
            f"({lo:.2f}, {hi:.2f}) E-value {e_value(r):.2f}, at the interval {e_value(near):.2f}"
        )

    reading(d, hit, "without time to throw", ttt=False)
    clean = d[d.penalty != 1].reset_index(drop=True)
    reading(clean, clean.qb_hit.to_numpy(float), "no flagged plays")
    nxt = d[d.hit_next.notna()].reset_index(drop=True)
    reading(nxt, nxt.hit_next.to_numpy(float), "MUST READ ZERO: hit on the next dropback")

    pd.DataFrame([point]).to_csv("hits.csv", index=False)


if __name__ == "__main__":
    main()
