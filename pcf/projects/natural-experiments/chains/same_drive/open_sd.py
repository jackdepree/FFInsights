"""Opens what the plants passed (plant.csv), with the zero checks and the bounds (RULES.md)."""

import numpy as np
import pandas as pd
from sd import Reading, anchors, build, controls, effects, pairs, paths, plays, table, weights

# never planted on its own: opened with the reading it sits beside
BESIDE = ["epa", "play action, down not held"]


def passed() -> set:
    p = pd.read_csv("plant.csv")
    p = p[(p.world == "planted") & (p.found >= 0.6) & (p.planted != 0)]
    return set(zip(p.reading, p.span, p.what, strict=True))


def shown(name, span, out, ok) -> dict:
    """The planted quantities that passed, and what can be read off them."""
    have = {w for r, s, w in ok if (r, s) == (name, span)}
    keep = {w: v for w, v in out.items() if w in have}
    if "total" in have:
        keep.update({w: out[w] for w in BESIDE if w in out})
    if {"total", "distance"} <= have:
        keep["total less distance"] = out["total"] - out["distance"]
        if "play action" in have:
            keep["rest, box inside it"] = keep["total less distance"] - out["play action"]
        if "box" in have:
            keep["rest but play action"] = out["total"] - out["distance"] - out["box"]
    if {"distance", "box"} <= have:
        keep["distance less box"] = out["distance"] - out["box"]
        keep["box, down not held"] = out["box, down not held"]
    return keep


def missing(d, w) -> None:
    """Who never got a later dropback, and the worst that could do to (a)."""
    a = anchors(d)
    got = pairs(d)["same"]
    a = a.merge(got[["game_id", "posteam", "series", "moved"]].rename(columns={"moved": "y"}),
                on=["game_id", "posteam", "series"], how="left", suffixes=("", "_"))
    later = pairs(d)["first_all"]
    a = a.merge(later[["game_id", "posteam", "series"]].assign(any_drop=True),
                on=["game_id", "posteam", "series"], how="left")
    a["any_drop"] = a.any_drop.fillna(False).astype(bool)
    third = pd.qcut(a.x, 3, labels=["worst third", "middle", "best third"])
    print("\nanchors", len(a), "; SD of the run result in yards:", round(a.over.std(), 2))
    print("never needed a later dropback (run moved the chains, none came):")
    print((a.run_moved.eq(1) & ~a.any_drop).groupby(third, observed=True).mean().round(3))
    s = a[a.run_moved == 0].reset_index(drop=True)
    s["seen"] = s.y.notna()
    print("short of the sticks: share with a later dropback, by run result")
    print(s.seen.groupby(third[a.run_moved == 0].to_numpy()).mean().round(3))
    # Lee bounds: longer against shorter than the median run
    hi = s.x > s.x.median()
    o = s[s.seen].reset_index(drop=True)
    group = pd.factorize(o.game_id + "|" + o.posteam)[0]
    from common import demean

    z = demean(np.column_stack([o.y, controls(o)]), group)
    res = z[:, 0] - z[:, 1:] @ np.linalg.lstsq(z[:, 1:], z[:, 0], rcond=None)[0]
    ohi = (o.x > s.x.median()).to_numpy()
    q_hi, q_lo = s.seen[hi].mean(), s.seen[~hi].mean()
    step = s.x[hi].mean() - s.x[~hi].mean()
    top, bot = np.sort(res[ohi]), np.sort(res[~ohi])
    drop_hi = q_hi > q_lo
    big = top if drop_hi else bot
    k = int(round(len(big) * abs(q_hi - q_lo) / max(q_hi, q_lo)))
    low_part, high_part = big[: len(big) - k], big[k:]
    if drop_hi:
        bounds = (low_part.mean() - bot.mean(), high_part.mean() - bot.mean())
    else:
        bounds = (top.mean() - high_part.mean(), top.mean() - low_part.mean())
    raw = top.mean() - bot.mean()
    print(f"response {q_hi:.3f} (longer) {q_lo:.3f} (shorter); halves per SD: {raw / step:+.4f};")
    print(f"Lee bounds per SD: {bounds[0] / step:+.4f} to {bounds[1] / step:+.4f}")


def main():
    d = plays()
    ng = int(d.game.max()) + 1
    w = weights(ng)
    b = effects(d, w)
    for span, v in b.items():
        sd = v[1:].std(axis=0)
        print(f"effects {span}: {v[0].round(4).tolist()} +/- {(1.645 * sd).round(4).tolist()}")
    models = build(d)
    ok = passed()
    out_rows = []

    def emit(label, span, values, n):
        t = table(values)
        t.insert(0, "span", span)
        t.insert(0, "reading", label)
        t["rows"] = n
        out_rows.append(t)
        print(f"\n== {label} [{span}] rows {n}")
        print(t[["what", "point", "lo", "hi"]].round(4).to_string(index=False), flush=True)

    opened = set()
    for name in ("same", "next", "before", "next_any"):
        for span in ("short", "long"):
            m = models[name, span]
            out = paths(m.slopes(w), b[span], span)
            keep = shown(name, span, out, ok)
            if keep:
                opened.add((name, span))
                emit(name, span, keep, m.n)
            else:
                print(f"\n== {name} [{span}]: closed")
    zero = {"same": "earlier", "next": "earlier_for_next", "before": "before_opp"}
    for name, check in zero.items():
        for span in ("short", "long"):
            if (name, span) in opened:
                m = models[check, span]
                emit(f"zero check for {name}", span, {"total": m.slopes(w)[:, 0]}, m.n)

    # third downs alone
    rows = pairs(d)["same"]
    rows = rows[(rows.down2 == 3) & rows.box_x.notna()]
    for span in ("short", "long"):
        r = rows[(rows.season >= 2022) & rows.pa_x.notna()] if span == "short" else rows
        r = r.reset_index(drop=True)
        m = Reading(r, controls(r), ["game_id", "posteam"], ng)
        s = m.slopes(w)
        emit("same, third downs alone", span, {"total": s[:, 0], "distance": s[:, 1]}, m.n)

    missing(d, w)
    pd.concat(out_rows).round(5).to_csv("open.csv", index=False)


if __name__ == "__main__":
    main()
