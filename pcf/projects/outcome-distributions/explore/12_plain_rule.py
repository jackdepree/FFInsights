"""The strategy chat's review check, written after round two's results: is the plain stacking rule
better than simply picking by projection with no stack? Two pools of the same size (10,000 a week):
lineups with no teammate of the QB, and lineups holding the QB and his highest-projected receiver.
Each takes its 150 best by projection, no two sharing more than 6 players. After the fact, so it
informs the brief; it settles nothing."""

from __future__ import annotations

import importlib

import numpy as np
import od
import polars as pl

m8 = importlib.import_module("08_main")
s9 = importlib.import_module("09_stacks")
s10 = importlib.import_module("10_pick")
N = 10000


def lineup_sets(w) -> dict[str, np.ndarray]:
    pairs = []
    for q in w.idx["QB"]:
        mine = np.flatnonzero(w.receiver & (w.team == w.team[q]))
        if len(mine):
            pairs.append((q, mine[np.argmax(w.mean[mine])]))
    rng = np.random.default_rng([w.week, 41])
    return {"none": s9.build(w, "none", N, rng), "stack": s9.build(w, "one", N, rng, np.array(pairs))}


def main() -> None:
    weeks = s9.pool()
    prep = []
    for w in weeks:
        field = m8.lineups(w.pos, w.price, np.random.default_rng([w.week, 1]))
        sets = lineup_sets(w)
        got = {k: lu[s10.pick(w.mean[lu].sum(axis=1), lu)] for k, lu in sets.items()}
        prep.append((w, field, got))

    def table(seed: int | None) -> pl.DataFrame:
        rows = []
        for w, field, got in prep:
            y = w.y if seed is None else w.world(seed, 0.0)
            real = np.sort(y[field].sum(axis=1))
            for name, lu in got.items():
                a = y[lu].sum(axis=1)
                rows.append({"week_id": w.week, "season": w.week // 100, "method": name,
                             "top1": 100 * float((a >= np.quantile(real, 0.99)).mean()),
                             "top5": 100 * float((a >= np.quantile(real, 0.95)).mean()),
                             "middle": 100 * float((a > np.median(real)).mean()), "points": float(a.mean()),
                             "projected": float(w.mean[lu].sum(axis=1).mean()), "picks": float(len(lu))})
        return pl.DataFrame(rows)

    res = table(None)
    for v in ("picks", "projected", "points", "top1", "top5", "middle"):
        x, y, d, lo, hi = s10.versus(res, v, "stack", "none")
        by = [round(s10.versus(res, v, "stack", "none", [s])[2], 2) for s in od.TEST]
        print(f"{v:10s} stack {x:.2f} none {y:.2f}: {d:+.2f} ({lo:+.2f} to {hi:+.2f}); by season {by}")
    null = [s10.versus(table(s), "top1", "stack", "none")[2] for s in range(1, 20)]
    print(f"null worlds, top1 difference: {min(null):+.2f} to {max(null):+.2f}, mean {np.mean(null):+.2f}")

    # the sharper version: step 1's matched swap, on the lineups the plain rule picks
    swaps = []
    for w, field, got in prep:
        base, sw, mask = s9.swap(w, got["stack"], [1])
        if len(base):
            swaps.append({"w": w, "base": base, "sw": sw, "mask": mask, "field": field, "best": False,
                          "n": len(base), "by_game": False})
    kept = [p["n"] / s10.PICKS for p in swaps]
    print(f"\nmatched swap on the picks: {len(swaps)} weeks, {100 * np.mean(kept):.0f}% of picks matched")
    s = s9.score(swaps, None)
    season = np.array([p["w"].week // 100 for p in swaps])
    print(f"points {s['stack_pts'].mean():.2f} vs {s['swap_pts'].mean():.2f}")
    for n in s9.TARGETS:
        fmt = lambda e: "{:+.0f}% ({:+.0f} to {:+.0f})".format(*e)  # noqa: E731
        print(f"{n}: {100 * s[f'stack_{n}'].mean():.2f}% vs {100 * s[f'swap_{n}'].mean():.2f}%, "
              f"{fmt(s9.effect(s, n))}; " + ", ".join(
                  f"{y} {fmt(s9.effect(s, n, season == y))}" for y in od.TEST))
    for shock in (0, 3, 6):
        x = np.array([s9.effect(s9.score(swaps, 100 + i, shock), "top1") for i in range(100)])
        print(f"planted shock {shock}: true {x[:, 0].mean():+.0f}%, interval above zero in "
              f"{100 * (x[:, 1] > 0).mean():.0f}% of worlds")


if __name__ == "__main__":
    main()
