"""The planted check for the deciding forecast (TESTS_RULES.md): made-up points on the real backs,
teams, seasons and run counts. Opens no real forecast."""

from __future__ import annotations

import common as C
import numpy as np
import polars as pl

c = pl.col
RHO = 0.0  # a franchise's team effect carries nothing to the next season: the world where the gap helps most


def main() -> None:
    x = C.runs()
    st = C.stints(x)
    sd_play = float(x["res"].std())
    print(f"backs' runs {x.height}; stints {st.height}; play sd of the residual {sd_play:.3f}; "
          f"box charted {x.filter(c('bx') != 'na').height / x.height:.3f}")
    n = st["n"].to_numpy().astype(float)
    pid_i = np.unique(st["pid"].to_numpy(), return_inverse=True)[1]
    teams = sorted(st["team"].unique().to_list())
    ti = np.array([teams.index(t) for t in st["team"]])
    si = st["season"].to_numpy() - C.SEASONS[0]

    def made(sd_team, sd_back, rng):
        back = rng.normal(0, sd_back, pid_i.max() + 1)
        u = np.zeros((len(C.SEASONS), len(teams)))
        u[0] = rng.normal(0, 1, len(teams))
        for s in range(1, len(C.SEASONS)):
            u[s] = RHO * u[s - 1] + np.sqrt(1 - RHO**2) * rng.normal(0, 1, len(teams))
        mean = back[pid_i] + sd_team * u[si, ti] + rng.normal(0, sd_play, len(n)) / np.sqrt(n)
        total = pl.Series(mean * n)
        return st.with_columns(epa=total, res=total)

    def one(sd_team, sd_back, seed, draws=1000):
        rng = np.random.default_rng(seed)
        p = C.pairs(C.seasons_of(made(sd_team, sd_back, rng)))
        f = C.forecast(p)
        t = p.filter(c("target").is_in(C.TARGETS))
        y, w, cl = t["y"].to_numpy(), t["n1"].to_numpy().astype(float), t["team"].to_numpy()
        return {m: C.removed(y, w, f["a"], f[m], cl, draws=draws, seed=seed) for m in ("b", "c")}

    grid = [0.0, 0.04, 0.06, 0.08, 0.10, 0.13, 0.17, 0.22]
    for sd_back in (0.03, 0.05, 0.07):
        size = []
        for sd in grid:
            r = [one(sd, sd_back, 1000 + i, draws=10) for i in range(60)]
            size.append(max(np.mean([v["b"][0] for v in r]), np.mean([v["c"][0] for v in r])))
        top = int(np.argmax(size))
        print(f"back sd {sd_back:.2f}: most the gap or both can remove {size[top]:+.2f}% (team sd {grid[top]:.2f})", flush=True)
        up = np.maximum.accumulate(size[: top + 1])
        want = {"nothing": 0.0}
        for pct in (1.0, 2.0, 3.0):
            if size[top] >= pct:
                want[f"{pct:.0f}%"] = float(np.interp(pct, up, grid[: top + 1]))
        want["largest"] = grid[top]
        for name, sd in want.items():
            r = [one(sd, sd_back, 5000 + i) for i in range(400)]
            hit = {m: np.mean([v[m][1] > 0 for v in r]) for m in ("b", "c")}
            either = np.mean([(v["b"][1] > 0) or (v["c"][1] > 0) for v in r])
            print(f"  planted {name} (team sd {sd:.3f}): gap removes {np.mean([v['b'][0] for v in r]):+.2f}%, "
                  f"gap+whole {np.mean([v['c'][0] for v in r]):+.2f}%; found: gap {hit['b']:.0%}, both {hit['c']:.0%}, "
                  f"either {either:.0%}", flush=True)


if __name__ == "__main__":
    main()
