"""I1621: what is a right answer worth? Scramble the named defenders and see how corners'
rates carry.

Run from pcf/: python -u projects/war/coverage/value.py > projects/war/coverage/value.txt
"""

from statistics import NormalDist

import numpy as np
import polars as pl
from common import OUT, YEARS, c, defense_on, dropbacks, main_position, ranges

LEVELS = (0.6, 0.7, 0.8, 0.9, 1.0)
DRAWS = 200
MIN = 200


def corner_snaps():
    db = dropbacks(YEARS).select("game_id", "play_id", "defense_man_zone_type")
    on = defense_on(YEARS).join(db, on=["game_id", "play_id"])
    man = main_position(on)
    s = on.group_by("pid", "season").agg(
        snaps=pl.len(), man=(c("defense_man_zone_type") == "MAN_COVERAGE").sum()
    )
    return (
        man.filter(c("grp") == "CB")
        .select("pid", "season")
        .join(s, on=["pid", "season"])
        .filter(c("snaps") >= MIN)
    )


def pairs(cs):
    """Index of season s and s+1 rows for each corner."""
    i = cs.with_row_index("i")
    j = i.join(i.select("pid", season=c("season") - 1, j="i"), on=["pid", "season"]).sort(
        "pid", "season"
    )
    return j["i"].to_numpy(), j["j"].to_numpy(), j["season"].to_numpy(), j["pid"].to_numpy()


def corr(v, a, b, season):
    x, y = v[a].copy(), v[b].copy()
    for s in np.unique(season):
        m = season == s
        x[m] -= x[m].mean()
        y[m] -= y[m].mean()
    return float(np.corrcoef(x, y)[0, 1])


def main():
    t = pl.read_parquet(OUT / "throws.parquet")
    p = pl.read_parquet(OUT / "probs.parquet").sort("row", "pid")
    p = p.with_columns(
        truth_named=pl.when(c("row").is_in(t.filter(c("comp") == 0)["row"].implode()))
        .then(c("pd"))
        .otherwise(c("solo"))
    )
    p = p.join(p.group_by("row").agg(nt=c("truth_named").sum()), on="row").sort("row", "pid")
    p = p.filter(c("nt") >= 1)
    cs = corner_snaps().sort("pid", "season")
    a, b, season, pid = pairs(cs)
    print(
        f"corners with {MIN}+ coverage snaps: {cs.height:,} seasons, {len(a):,} season pairs, "
        f"{len(set(pid))} men"
    )
    p = p.join(
        cs.with_row_index("cs").select("pid", "season", "cs"),
        on=["pid", "season"],
        how="left",
        maintain_order="left",
    )
    p = p.join(
        t.select("row", "yards", "comp", "defense_man_zone_type"),
        on="row",
        how="left",
        maintain_order="left",
    )
    row = p["row"].to_numpy()
    start = np.r_[0, np.flatnonzero(np.diff(row)) + 1]
    end = np.r_[start[1:], len(row)]
    cs_of = p["cs"].fill_null(-1).to_numpy().astype(np.int64)
    truth = p["truth_named"].to_numpy()
    # the named man: the first named on the play
    order = np.lexsort((~truth, row))
    true_i = order[start]
    w = np.where(truth, 0.0, np.maximum(p["p_hidden"].to_numpy(), 1e-9))
    cum = np.cumsum(w)
    lo, hi = np.r_[0, cum][start], np.r_[0, cum][end]
    yards = p["yards"].to_numpy()[start]
    isman = (p["defense_man_zone_type"].fill_null("") == "MAN_COVERAGE").to_numpy()[start]
    print(
        f"named throws: {len(start):,} ({(p['comp'].to_numpy()[start] == 1).mean():.0%} "
        f"completions, named by the tackle)"
    )
    ncs = cs.height
    snaps, mansnaps = cs["snaps"].to_numpy().astype(float), cs["man"].to_numpy().astype(float)

    def rates(idx):
        k = cs_of[idx]
        m = k >= 0
        tgt = np.bincount(k[m], minlength=ncs)
        yd = np.bincount(k[m], yards[m], ncs)
        mt = np.bincount(k[m], isman[m], ncs)
        return tgt / snaps, yd / snaps, mt / np.maximum(mansnaps, 1)

    rng = np.random.default_rng(11)
    names = ("target rate", "yards a coverage snap", "man-coverage target rate")
    res = np.zeros((len(LEVELS), DRAWS, 3))
    rows = []
    for li, level in enumerate(LEVELS):
        keep = []
        for d in range(DRAWS):
            move = rng.random(len(start)) > level
            other = np.searchsorted(cum, lo + rng.random(len(start)) * (hi - lo), side="right")
            other = np.minimum(other, len(row) - 1)
            v = rates(np.where(move, other, true_i))
            res[li, d] = [corr(v[m], a, b, season) for m in range(3)]
            keep.append(v)
        rows.append(np.stack([np.stack(k) for k in keep]))  # draws x measure x corner-season
    print("\nseason-to-season repeat (correlation), by share of throws charged to the right man")
    print("  right   " + "".join(f"{n:>28s}" for n in names))
    for li, level in enumerate(LEVELS):
        print(f"  {level:>4.0%}   " + "".join(f"{res[li, :, m].mean():>28.3f}" for m in range(3)))

    u, inv = np.unique(pid, return_inverse=True)
    groups = [np.flatnonzero(inv == g) for g in range(len(u))]
    boot_rng = np.random.default_rng(12)
    i70, i90 = LEVELS.index(0.7), LEVELS.index(0.9)
    print("\nlift in repeat from 70% to 90% right, resampling men")
    for m, n in enumerate(names):
        out = []
        for _ in range(1000):
            pick = np.concatenate([groups[g] for g in boot_rng.integers(0, len(u), len(u))])
            out.append(
                np.mean(
                    [
                        corr(rows[i90][s, m], a[pick], b[pick], season[pick])
                        - corr(rows[i70][s, m], a[pick], b[pick], season[pick])
                        for s in range(0, DRAWS, 5)
                    ]
                )
            )  # over many scrambles: the lift expected, not one draw's
        out = np.array(out)
        est = res[i90, :, m].mean() - res[i70, :, m].mean()
        r = ranges(out - out.mean() + est)
        seen = NormalDist().cdf(0.04 / out.std() - 1.96)
        print(
            f"  {n:26s} {est:+.3f}  95% {r['r95'][0]:+.3f} to {r['r95'][1]:+.3f}; 80% "
            f"{r['r80'][0]:+.3f} to {r['r80'][1]:+.3f};"
            f" planted +0.04 seen {seen:.0%}"
        )
    print("\nby season pair, target rate / yards: repeat at 70% and 90%")
    for s in np.unique(season):
        m = season == s
        vals = [
            np.mean([corr(rows[li][d, k], a[m], b[m], season[m]) for d in range(0, DRAWS, 5)])
            for k in (0, 1)
            for li in (i70, i90)
        ]
        print(
            f"  {s}->{s + 1}: {vals[0]:.3f} {vals[1]:.3f} | {vals[2]:.3f} {vals[3]:.3f}  "
            f"({m.sum()} corners)"
        )


if __name__ == "__main__":
    main()
