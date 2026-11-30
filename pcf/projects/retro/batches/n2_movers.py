# ruff: noqa: E501
"""Night batch N2, stabilization v2: I173, a movers' pull (the CEO's spot-check of
skill-over-expected, 2026-11-26).

The row has two parts:
1. **One movers' slope, pooled over every team-owned trait** (its first odds, 40%: "the pooled
   movers' slope beats the shared second pull for movers, 2 to 6% of their error"). Stabilization's
   build tried a movers' slope **per rate** (killed: 1 of 20); the pooled form was never run. It
   runs here, on skill-over-expected's season pairs (`traits.pairs` and `rungs`, with the CEO's
   linebacker reclassification, decision 0051 call 31).
2. **Edge pressure's new-team gain on new seasons** (45%): it needs 2025-2026's scored seasons.
   2025 is the vault and 2026 isn't over, so it can't run tonight; it goes back with a new home
   (N11, "After 2026").

The team-owned trait-groups (fixed before the run): the three skill-over-expected labels team
(the share movers keep under 50%: ILB pressures, ILB rush share, QB time to throw) and the line's
two (OL pressures and sacks on his dropbacks: R5, "a lineman's own numbers are his line's").

The movers' slope: for target season t, one slope on M1 fit on every earlier mover of the five
trait-groups pooled. The groups' units differ (seconds, shares), so each group's M1 and target are
divided by its M1's spread over that group's earlier pairs (all players), and its weights (next
season's chances) are scaled to a mean of 1, before pooling. The forecast is his M1 times the slope.
Against the shared second pull (`pull`: one slope on M1 per trait-group, fit on every earlier
player). Scored on movers only, in the same standardized units so the groups pool; players
resampled (2,000 draws).

Discovery only. The traits start in 2016 (2018 for PFR's), so their first scored targets are
2018-2019 and there is no earlier-seasons window (W14 doesn't apply). Gains per target season
(W13) to `n2_movers_seasons.csv`. The 2025 vault is never read.

Pass rule (written before the run, 2026-11-29): part 1 graduates if the pooled movers' slope beats
the shared second pull on movers of the five team-owned trait-groups pooled, 90% interval above 0,
**and** beats all 19 copies in which the slope is fit on the same number of random earlier players
per trait-group and season (not movers), scored on the same real movers. Each trait-group is also
reported alone (not scored). Part 2 isn't run (above).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n2_movers.py > projects/retro/batches/n2_movers.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.skill_over_expected import data as D
from pcf.experts.skill_over_expected import run as R
from pcf.experts.skill_over_expected import traits as T

c = pl.col
SEED = 173
OWNED = (("press_rate", "ILB"), ("rush_share", "ILB"), ("qb_ttt", "QB"), ("ol_press_rate", "OL"), ("ol_sack_rate", "OL"))
OUT = Path(__file__).with_name("n2_movers_seasons.csv")
COPIES = 19


def frames() -> pl.DataFrame:
    d = D.load()
    d["teams"] = T.regroup(d["teams"], R.roles())
    out = []
    for trait, grp in OWNED:
        rows = T.season_rows(d["games"], d["teams"], T.BY_NAME[trait])
        q = T.rungs(T.pairs(rows.filter(c("group") == grp), d["games"], rows))
        out.append(q.select("gsis_id", "season", "moved", "m1", "pull", "y", "w").with_columns(tg=pl.lit(f"{trait}/{grp}")))
    return pl.concat(out)


def standardize(f: pl.DataFrame) -> pl.DataFrame:
    """Per trait-group and target season: the spread of M1 over that group's earlier pairs (all
    players), and weights scaled to a mean of 1 within the group."""
    out = []
    for tg in f["tg"].unique().sort().to_list():
        g = f.filter(c("tg") == tg)
        sd = {}
        for s in g["season"].unique().to_list():
            tr = g.filter(c("season") < s)
            if tr.height >= 30:
                w = tr["w"].to_numpy()
                m = tr["m1"].to_numpy()
                sd[s] = float(np.sqrt(np.average((m - np.average(m, weights=w)) ** 2, weights=w)))
        g = g.with_columns(sd=c("season").replace_strict(sd, default=None, return_dtype=pl.Float64), wn=c("w") / c("w").mean())
        out.append(g)
    return pl.concat(out).with_columns(zm=c("m1") / c("sd"), zy=c("y") / c("sd"), zp=c("pull") / c("sd"))


def movers_slope(f: pl.DataFrame, fit_on: pl.Series) -> np.ndarray:
    """For each row, the slope on M1 fit on earlier rows flagged in `fit_on`, pooled over the
    trait-groups (standardized units); NaN where fewer than 30 earlier rows."""
    s = f["season"].to_numpy()
    zm, zy, wn = f["zm"].to_numpy(), f["zy"].to_numpy(), f["wn"].to_numpy()
    ok = fit_on.to_numpy() & np.isfinite(zm) & np.isfinite(zy)
    b = np.full(f.height, np.nan)
    for t in np.unique(s):
        tr = ok & (s < t)
        if tr.sum() >= 30:
            b[s == t] = np.sum(wn[tr] * zm[tr] * zy[tr]) / np.sum(wn[tr] * zm[tr] ** 2)
    return b


def gain(f: pl.DataFrame, new: str, base: str, seed: int, draws: int = 2000) -> tuple[float, float, float]:
    q = f.drop_nulls([new, base]).with_columns(en=c("wn") * (c("zy") - c(new)) ** 2, eb=c("wn") * (c("zy") - c(base)) ** 2)
    g = q.group_by("gsis_id").agg(c("en").sum(), c("eb").sum()).sort("gsis_id")
    en, eb = g["en"].to_numpy(), g["eb"].to_numpy()
    if draws == 0:
        return float(1 - en.sum() / eb.sum()), 0.0, 0.0
    idx = np.random.default_rng(seed).integers(0, len(en), (draws, len(en)))
    d = 1 - en[idx].sum(1) / eb[idx].sum(1)
    return float(1 - en.sum() / eb.sum()), float(np.quantile(d, 0.05)), float(np.quantile(d, 0.95))


def fmt(g) -> str:
    return f"{100 * g[0]:+.2f}% ({100 * g[1]:+.2f} to {100 * g[2]:+.2f})"


def main() -> None:
    f = standardize(frames()).sort("tg", "season", "gsis_id")
    b = movers_slope(f, f["moved"])
    f = f.with_columns(b_mv=pl.Series(b)).with_columns(c("b_mv").fill_nan(None)).with_columns(mvp=c("zm") * c("b_mv"))
    sc = f.filter(c("moved") & c("pull").is_not_null() & c("mvp").is_not_null() & c("sd").is_not_null())
    g = gain(sc, "mvp", "zp", SEED)
    rng = np.random.default_rng(SEED)
    cp = []
    for _ in range(COPIES):
        # the same count of earlier movers per trait-group and season, drawn from all players
        flag = np.zeros(f.height, dtype=bool)
        key = (f["tg"] + "|" + f["season"].cast(pl.String)).to_numpy()
        mv = f["moved"].to_numpy()
        for kk in np.unique(key):
            idx = np.flatnonzero(key == kk)
            n = int(mv[idx].sum())
            if n:
                flag[rng.choice(idx, n, replace=False)] = True
        bs = movers_slope(f, pl.Series(flag))
        fs = f.with_columns(b_cp=pl.Series(bs)).with_columns(c("b_cp").fill_nan(None)).with_columns(cpp=c("zm") * c("b_cp"))
        fs = fs.join(sc.select("gsis_id", "season", "tg"), on=["gsis_id", "season", "tg"], how="semi")
        cp.append(gain(fs, "cpp", "zp", SEED, draws=0)[0])
    ok = g[1] > 0 and g[0] > max(cp)
    print("I173, part 1: one movers' slope pooled over the five team-owned trait-groups, against the shared second pull, movers only (standardized units; players resampled)\n")
    print(f"movers scored: {sc.height} ({sc['gsis_id'].n_unique()} players), targets {int(sc['season'].min()) + 1}-{int(sc['season'].max()) + 1}")
    print(f"the movers' slope vs the second pull: {fmt(g)}; best of {COPIES} random-player copies {100 * max(cp):+.2f}% (median {100 * float(np.median(cp)):+.2f}%){'  GRADUATES' if ok else ''}")
    print("the movers' slope by target season (fit on earlier movers): " + ", ".join(f"{int(s) + 1} {v:.2f}" for s, v in sc.group_by("season").agg(c("b_mv").first()).sort("season").iter_rows()))
    print(f"the shared second pull vs M1, movers (standardized): {fmt(gain(sc.with_columns(zm1=c('zm')), 'zp', 'zm1', SEED))}")
    print("\neach trait-group alone (not scored):")
    for tg in sc["tg"].unique().sort().to_list():
        x = sc.filter(c("tg") == tg)
        bp = x.with_columns(r=c("zp") / c("zm")).filter(c("zm").abs() > 1e-9)["r"].median()
        print(f"  {tg}: {x.height} movers; movers' slope vs second pull {fmt(gain(x, 'mvp', 'zp', SEED))}; second pull's slope about {bp:.2f}")
    per = []
    for s in sorted(sc["season"].unique().to_list()):
        x = sc.filter(c("season") == s)
        per.append({"target": int(s) + 1, "movers": x.height, "gain": gain(x, "mvp", "zp", SEED, draws=0)[0], "slope": float(x["b_mv"][0])})
    pl.DataFrame(per).write_csv(OUT)
    print("\nby target season: " + ", ".join(f"{r['target']} ({r['movers']}) {100 * r['gain']:+.1f}%" for r in per))
    print("\nI173, part 2 (edge pressure's new-team gain on 2025-2026): not run; 2025 is the vault and 2026 isn't scored yet")


if __name__ == "__main__":
    main()
