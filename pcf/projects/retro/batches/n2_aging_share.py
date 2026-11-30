# ruff: noqa: E501
"""Night batch N2, stabilization v2: I203, aging's share in stabilization's next-season ridge
(aging's brief, "how it will be used").

Stabilization's next-season ridge with the trend (rung 4, `ridge_trend`: his M1, his other
consistent rates' M1 chosen inside the fold, his teammates' conditions, his trend; RidgeCV on
standardized inputs, no intercept, walk-forward by target season) is refit with aging's forecast of
his next-season usage share added, against the same ridge without it. Both are built here by the
same loop as `nextseason.rungs`, so the only difference is the added columns.

Aging's input: its saved walk-forward history (run 4118d457, `next_share`; rule e: read, never
refit), the forecast for the target season made from the input season (known 1 March, before
stabilization's 1 September): `touch_share_next_season` (QB, RB, WR, TE; targets 2006 on) and
`snap_share_next_season` (every position; targets 2015 on), each its `mean` (the chance he plays
times his share if he does). Each is centred by the input season's position mean (the ridge has no
intercept) and is 0 where aging has no row.

The rates: stabilization's 7 usage rates (targets a route, aDOT, carries a run snap, scramble rate,
QB aDOT, targets a coverage snap, aDOT allowed), the row's "usage rates".

Discovery only. Test targets 2016-2024 (the row's; the ridge forecasts from where it has 100
earlier pairs, so a rate's first scored season can be later). The earlier-seasons check (W14) on
targets 2010-2015 for the rates that have them (play-by-play rates, touch share only). Gains per
target season (W13) to `n2_aging_share_seasons.csv`. The 2025 vault is never read.

Odds (the row's: 40% clear for 1+ of the usage rates, about +0.5%, 80% between 0 and +2%; retro 6
moved it to 30%, after F148; not changed here).

Pass rule (written before the run, 2026-11-29): a rate counts if the ridge with aging's share
beats the ridge without it on its test targets with a 90% interval above 0 (players resampled,
2,000 draws) **and** beats all 19 copies in which aging's columns are moved to another player of
the same position and target season and the ridge refit. I203 graduates if 1+ of 7 counts. The
size is scored on the pooled gain of each that counts. A counted rate whose earlier-seasons
interval sits below 0 is flagged (W14 as amended).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n2_aging_share.py > projects/retro/batches/n2_aging_share.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.stabilization import common as K
from pcf.experts.stabilization import evaluate as E
from pcf.experts.stabilization import nextseason as N
from pcf.experts.stabilization import walks as W

c = pl.col
SEED = 203
RUN = "4118d457ae7a4811a0d69eac186c0782"
USAGE = [m.name for m in K.MEASURES if m.kind == "usage"]
TEST = list(range(2016, 2025))
EARLY = list(range(2010, 2016))
AG = ("ag_touch", "ag_snap")
OUT = Path(__file__).with_name("n2_aging_share_seasons.csv")


def aging() -> pl.DataFrame:
    h = pl.read_parquet(get_config().zone("outputs") / "aging" / "next_share" / RUN / "history.parquet")
    t = h.filter(c("quantity") == "touch_share_next_season").select("gsis_id", season="input_season", ag_touch="mean")
    s = h.filter(c("quantity") == "snap_share_next_season").select("gsis_id", season="input_season", ag_snap="mean")
    return t.join(s, on=["gsis_id", "season"], how="full", coalesce=True)


def add_aging(p: pl.DataFrame, ag: pl.DataFrame) -> pl.DataFrame:
    p = p.join(ag, on=["gsis_id", "season"], how="left")
    for a in AG:
        p = p.with_columns((c(a) - c(a).mean().over("pos", "season")).fill_null(0.0).alias(a))
    return p


def ridge_pair(p: pl.DataFrame, oth: list[str], ks: dict, cond_cols: list[str], extra: list[str]) -> pl.DataFrame:
    """`nextseason.rungs`' ridge-with-trend loop, without and with `extra` columns."""
    p = p.sort("target", "gsis_id")
    tgt, y, w = p["target"].to_numpy(), p["y"].to_numpy(), p["w"].to_numpy()
    base, new = np.full(p.height, np.nan), np.full(p.height, np.nan)
    for t in np.unique(tgt):
        tr, te = tgt < t, tgt == t
        if tr.sum() < 100:
            continue
        sel = N.chosen(p, oth, t, ks)
        X = p.select(["m1", *[f"o_{o}" for o in sel], *cond_cols, "trend"]).to_numpy()
        r, sd = N._ridge(X[tr], y[tr], w[tr])
        base[te] = (X[te] / sd) @ r.coef_
        Xe = np.column_stack([X, p.select(extra).to_numpy()])
        r2, sd2 = N._ridge(Xe[tr], y[tr], w[tr])
        new[te] = (Xe[te] / sd2) @ r2.coef_
    return p.with_columns(rt=pl.Series(base), rt_ag=pl.Series(new)).with_columns(c("rt", "rt_ag").fill_nan(None))


def main() -> None:
    inp = W.Inputs()
    ag = aging()
    per, counted = [], []
    print("I203: stabilization's next-season ridge with the trend, with aging's share forecast added (players resampled)\n")
    for name in USAGE:
        m = K.BY_NAME[name]
        p, oth, cc, ks = W.next_frame(inp, m)
        p = add_aging(p, ag)
        extra = [a for a in AG if p[a].abs().sum() > 0]
        f = ridge_pair(p, oth, ks, cc, extra)
        te = f.filter(c("target").is_in(TEST)).drop_nulls(["rt", "rt_ag"])
        ea = f.filter(c("target").is_in(EARLY)).drop_nulls(["rt", "rt_ag"])
        g = E.gain(te, "rt_ag", "rt", seed=SEED)
        ge = E.gain(ea, "rt_ag", "rt", seed=SEED) if ea.height else None
        cp = []
        for i in range(K.COPIES):
            ps = E.shuffled(p, extra, ("target", "pos"), SEED + 100 + i)
            fs = ridge_pair(ps, oth, ks, cc, extra).filter(c("target").is_in(TEST))
            cp.append(E.sse_gain(fs, "rt_ag", "rt"))
        ok = g.clear and g.gain > max(cp)
        counted += [name] if ok else []
        cover = float((te["ag_touch"].abs() + te["ag_snap"].abs() > 0).mean())
        early = f"{ge.fmt()} ({ea.height} pairs)" if ge else "none"
        print(f"- {m.label} ({te.height} pairs, targets {int(te['target'].min())}-{int(te['target'].max())}; {100 * cover:.0f}% with an aging row; inputs {', '.join(extra)}): with aging {g.fmt()}; best of {K.COPIES} copies {100 * max(cp):+.2f}%; earlier 2010-2015: {early}{'  COUNTS' if ok else ''}{'  EARLIER REVERSES' if ok and ge and ge.hi < 0 else ''}")
        for t in TEST + EARLY:
            x = f.filter(c("target") == t).drop_nulls(["rt", "rt_ag"])
            if x.height:
                per.append({"rate": name, "target": t, "window": "test" if t in TEST else "earlier", "gain": E.sse_gain(x, "rt_ag", "rt"), "pairs": x.height})
    pl.DataFrame(per).write_csv(OUT)
    print(f"\n== aging's share counts (clear and beats all {K.COPIES} copies) for {len(counted)} of {len(USAGE)}: {', '.join(counted) or 'none'} (the bar: 1+)")
    p_ = pl.DataFrame(per)
    for name in counted:
        x = p_.filter((c("rate") == name) & (c("window") == "test")).sort("target")
        print(f"  {name} by test season: " + ", ".join(f"{r['target']} {100 * r['gain']:+.2f}%" for r in x.iter_rows(named=True)))


if __name__ == "__main__":
    main()
