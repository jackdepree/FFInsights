"""The third reading (TESTS_RULES.md): 1999-2015, 2016-2024 with the same reduced situation, and both
pooled. `python era.py planted` first, then `python era.py open`."""

from __future__ import annotations

import sys

import common as C
import numpy as np
import polars as pl
import share as S
from sharper import pulled, show, slopes

c = pl.col
ERAS = {"1999-2015": range(1999, 2016), "2016-2024": range(2016, 2025)}
SAMPLES = ("1999-2015", "2016-2024", "pooled")
FORECAST_TARGETS = {"1999-2015": range(2002, 2016), "pooled": range(2002, 2025)}


def all_runs() -> dict[str, pl.DataFrame]:
    out = {}
    for name, seasons in ERAS.items():
        C.SEASONS = list(seasons)
        out[name] = C.runs(box_held=False).select("season", "team", "pid", "res", "epa", "short")
    out["pooled"] = pl.concat([out["1999-2015"], out["2016-2024"]])
    return out


def made_up(st, sd_play, sd_back, sd_team, seed):
    """planted.py's world on this sample's backs and teams: no team carry-over."""
    n = st["n"].to_numpy().astype(float)
    pid_i = np.unique(st["pid"].to_numpy(), return_inverse=True)[1]
    ti = np.unique(st["team"].to_numpy(), return_inverse=True)[1]
    si = st["season"].to_numpy() - st["season"].min()
    rng = np.random.default_rng(seed)
    back = rng.normal(0, sd_back, pid_i.max() + 1)
    u = rng.normal(0, 1, (si.max() + 1, ti.max() + 1))
    mean = back[pid_i] + sd_team * u[si, ti] + rng.normal(0, sd_play, len(n)) / np.sqrt(n)
    total = pl.Series(mean * n)
    return C.pairs(C.seasons_of(st.with_columns(epa=total, res=total)))


def forecast_on(p, targets, draws):
    C.TARGETS = list(targets)
    f = C.forecast(p)
    t = p.filter(c("target").is_in(C.TARGETS))
    y, w, cl = t["y"].to_numpy(), t["n1"].to_numpy().astype(float), t["team"].to_numpy()
    return {m: C.removed(y, w, f["a"], f[m], cl, draws=draws) for m in ("b", "c")}


def planted(data):
    worlds = [("nothing", 0.05, 0.0), ("1%", 0.05, 0.066), ("1% (spread backs)", 0.07, 0.047), ("3%", 0.07, 0.095)]
    for name in SAMPLES:
        st = C.stints(data[name])
        sd = float(data[name]["res"].std())
        print(f"\n## {name}: stints {st.height}, play sd {sd:.3f}")
        for label, sd_back, sd_team in worlds:
            hit = {"sharper": [], "movers": [], "forecast": []}
            for i in range(400):
                p = made_up(st, sd, sd_back, sd_team, 9000 + i)
                cols = lambda q: {"whole": pulled(q, "whole", "runs"), "gap": pulled(q, "gap", "neff")}
                hit["sharper"].append(slopes(p, cols(p), draws=1000, seed=i)["gap"][1] > 0)
                m = p.filter(c("moved"))
                hit["movers"].append(slopes(m, cols(m), draws=1000, seed=i)["gap"][1] > 0)
                if name in FORECAST_TARGETS:
                    r = forecast_on(p, FORECAST_TARGETS[name], 1000)
                    hit["forecast"].append(r["b"][1] > 0 or r["c"][1] > 0)
            print(f"planted {label:18s} found: " + ", ".join(f"{k} {np.mean(v):.0%}" for k, v in hit.items() if v), flush=True)


def opened(data, movers_open, forecast_open):
    widths = {}
    for name in SAMPLES:
        x = data[name]
        st = C.stints(x)
        st = st.join(C.teammate_quality(st), on=["season", "team", "pid"], how="left")
        p = C.pairs(C.seasons_of(st))
        whole, gap = pulled(p, "whole", "runs"), pulled(p, "gap", "neff")
        print(f"\n## {name}: season pairs {p.height}, movers {p['moved'].sum()}")
        r = show("the gap beside the whole run (deciding)", p, {"whole": whole, "gap": gap})
        widths[name] = r["gap"][2] - r["gap"][1]
        show("whole alone", p, {"whole": whole})
        show("gap alone", p, {"gap": gap})
        show("adjusted gap beside whole", p, {"whole": whole, "adj gap": pulled(p, "gap2", "neff")})
        long = C.pairs(C.seasons_of(st, res="res_long", n="n_long")).join(p.select("pid", "season"), on=["pid", "season"]).sort("season", "pid")
        show("without goal-line and short-yardage runs", long, {"whole": pulled(long, "whole", "runs"), "gap": pulled(long, "gap", "neff")})
        if name in movers_open:
            m = p.filter(c("moved"))
            show("movers alone", m, {"whole": pulled(m, "whole", "runs"), "gap": pulled(m, "gap", "neff")})
        else:
            print("movers alone: can't see it, closed")
        if name in forecast_open:
            res = forecast_on(p, FORECAST_TARGETS[name], 4000)
            for k, label in (("b", "gap alone"), ("c", "gap and whole")):
                v = res[k]
                print(f"forecast, {label}: removes {v[0]:+.2f}% of the whole run's error ({v[1]:+.2f} to {v[2]:+.2f}, 90%)")
        else:
            print("walk-forward forecast: closed")

        sh = S.shape(st)
        counts = np.stack([np.bincount(r_, minlength=sh[1]) for r_ in np.random.default_rng(0).integers(0, sh[1], (4000, sh[1]))])
        n = st["n"].to_numpy().astype(float)
        (b, t, s), (_, _, sb) = S.estimate(S.demeaned(st, st["res"].to_numpy() / n), sh, counts)
        # the share's made-up check at this sample's shape and the data's spread
        pid_i = np.unique(st["pid"].to_numpy(), return_inverse=True)[1]
        ti = np.unique(st["team"].to_numpy(), return_inverse=True)[1]
        si = st["season"].to_numpy() - st["season"].min()
        sd, total, within = float(x["res"].std()), 0.042, []
        for true in (0.25, 0.5, 0.75):
            got = []
            for k in range(400):
                g = np.random.default_rng(100 + k)
                v = g.normal(0, total * np.sqrt(true), pid_i.max() + 1)[pid_i]
                v += g.normal(0, total * np.sqrt(1 - true), (si.max() + 1, ti.max() + 1))[si, ti]
                v += g.normal(0, sd, len(n)) / np.sqrt(n)
                got.append(S.estimate(S.demeaned(st, v), sh, counts[:1])[0][2])
            within.append(np.mean(np.abs(np.array(got) - true) <= 0.25))
        if min(within) >= 0.8:
            print(f"back's share {s:.2f} ({np.nanquantile(sb, 0.05):.2f} to {np.nanquantile(sb, 0.95):.2f}, 90%); made-up check within 0.25 in {min(within):.0%} or more")
        else:
            print(f"back's share: the data can't say (made-up check {min(within):.0%})")
        for season in sorted(p["target"].unique().to_list()) if name != "pooled" else []:
            sub = p.filter(c("target") == season)
            v = slopes(sub, {"whole": pulled(sub, "whole", "runs"), "gap": pulled(sub, "gap", "neff")}, draws=1000)["gap"]
            print(f"  target {season}: gap {v[0]:+.2f} ({v[1]:+.2f} to {v[2]:+.2f})")
    print("\nrange width of the deciding weight:", {k: round(v, 3) for k, v in widths.items()},
          f"| pooled is {100 * (1 - widths['pooled'] / widths['2016-2024']):.0f}% narrower than 2016-2024 alone")


def main() -> None:
    data = all_runs()
    if sys.argv[1] == "planted":
        planted(data)
    else:
        opened(data, set(filter(None, sys.argv[2].split(","))), set(filter(None, sys.argv[3].split(","))))


if __name__ == "__main__":
    main()
