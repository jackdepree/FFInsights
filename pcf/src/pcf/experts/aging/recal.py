"""I200: the still-playing chance, recalibrated walk-forward (the CEO, 2026-11-28: "Yes fix the still
playing chance now"; decision 0056, call 33). Writes `projects/aging/build/i200.txt`.

**Method:** for each target season T, an isotonic map (increasing, clipped at the ends) from the
shipped logistic's chance to the share still playing, fit on the walk's own out-of-sample chances
for target seasons before T, pooled over the kind's positions (so the low tenths have rows), with
at least 500 rows. The map's input is the shipped chance; nothing else.

**Pass rules** (written 2026-11-28, about 11:03 local, before the run; the odds are I200's, 2026-11-27):
- **Pays:** the recalibrated chance beats the shipped one on log loss, pooled over the kind's
  positions (rows pooled, a 90% interval from resampling players clear of 0), 2016-2024. Claude's
  60%; about +0.5%, 80% between +0.1% and +1.5%.
- **Fixes the low tenths:** every tenth below 0.4 with 30+ rows is within 5 points (Claude's 80%).
- **No position worse:** no position's own gain is clearly below 0 (rule k).
- **Ships** if it pays and no position is worse. Then the spike's `p_nonzero` takes the
  recalibrated chance, `if_nonzero_mean` is the same mean over it, and the ranges are remade
  (`ladder.ranges`), so `mean` doesn't move. The career chain's yearly chance is not
  recalibrated (its seasons left is scored apart, F146). The walk's first saved target season has
  no earlier rows to pool for its ranges, so it keeps the shipped chance and ranges.

**Method 2, after method 1 failed** (written 2026-11-28, 11:06 local, after the isotonic result
and before this run; a second version tried): **Platt per position** (a logistic on the logit of
the shipped chance, two numbers, fit on that position's earlier target seasons, 300+ rows).
Isotonic pooled over positions fixed the low tenths but lost log loss in snap share (-0.45%, clear)
and tied in touch: one map for positions with different misses, and a step function. The same
pass rules. Claude's odds: 40% it pays in a kind; 50% the low tenths come within 5 points; it
ships in a kind only where method 1 didn't.

**Method 3, after both failed** (written 2026-11-28, 11:08 local, after methods 1 and 2 and
before this run; a third version tried): the low tenths miss the same way before and after 2020's
roster rules (0.36 forecast against 0.49-0.53 seen in both), but they're about 5% of rows; both
maps also moved the crowded middle and top tenths, where seasons differ. **Isotonic pooled, used
only below 0.4** (the shipped chance above it). The same pass rules. Claude's odds: 45% it pays in
a kind; 75% the low tenths come within 5 points. Ships in a kind only where methods 1 and 2
didn't.
"""

from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl
from sklearn.isotonic import IsotonicRegression

from pcf.experts.aging import common as K
from pcf.experts.aging import ladder as L

c = pl.col
MIN_ROWS = 500
COL = "p:recal"
LOW = 0.4


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(np.nan_to_num(p, nan=0.5), 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p)).reshape(-1, 1)


def recalibrate(f: pl.DataFrame, col: str, method: str = "isotonic") -> pl.DataFrame:
    """`f` with `p:recal`: each target season's chance mapped by a fit on earlier target seasons'
    (chance, still playing) pairs, pooled (isotonic) or per position (Platt); the shipped chance
    where too few rows."""
    from sklearn.linear_model import LogisticRegression

    out = []
    groups = [None] if method != "platt" else sorted(f["pos"].unique().to_list())
    for gq in groups:
        fg = f if gq is None else f.filter(c("pos") == gq)
        for T in sorted(fg["T"].unique().to_list()):
            te = fg.filter(c("T") == T)
            tr = fg.filter((c("T") < T) & c("gone").is_not_null() & c(col).is_not_null())
            p = te[col].to_numpy()
            y = (~tr["gone"]).to_numpy().astype(float) if tr.height else np.zeros(0)
            if method in ("isotonic", "low") and tr.height >= MIN_ROWS:
                iso = IsotonicRegression(y_min=1e-3, y_max=1 - 1e-3, out_of_bounds="clip")
                iso.fit(tr[col].to_numpy(), y)
                q = iso.predict(np.nan_to_num(p, nan=0.5))
                p = np.where(np.isfinite(p) & ((p < LOW) if method == "low" else True), q, p)
            elif method == "platt" and tr.height >= 300 and 0 < y.mean() < 1:
                lr = LogisticRegression(C=1e6, max_iter=1000).fit(_logit(tr[col].to_numpy()), y)
                p = np.where(np.isfinite(p), lr.predict_proba(_logit(p))[:, 1], p)
            out.append(te.with_columns(**{COL: pl.Series(p)}))
    return pl.concat(out)


def _low_tenths(f: pl.DataFrame, col: str) -> list[tuple[float, float, int]]:
    cal = L.calibration(f, col)
    return [(r["p"], r["s"], r["n"]) for r in cal.iter_rows(named=True) if r["p"] < 0.4 and r["n"] >= 30]


def report(write: bool = True) -> dict:
    import json

    verdicts = json.loads((K.report_dir() / "verdicts.json").read_text(encoding="utf-8"))
    out = K.Report("i200")
    out("# I200: the still-playing chance, recalibrated walk-forward", "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local. Pass rules: `recal.py`'s header, written before the run.", "")  # fmt: skip
    res = {}
    for kind in ("touch", "snap"):
        walks = {}
        for pos in K.KINDS[kind]:
            f = pl.read_parquet(K.cache_dir() / f"walk_{kind}_{pos}.parquet")
            walks[pos] = f.with_columns(_pc=c(f"p:{verdicts[kind][pos]['lchamp']}"))
        base = pl.concat([w.select("gsis_id", "season", "T", "pos", "gone", "y", "_pc") for w in walks.values()])
        for method in ("isotonic", "platt", "low"):
            pooled = recalibrate(base, "_pc", method)
            r = _score(out, kind, method, pooled, walks)
            if r["ships"] or method == "low":
                break
        res[kind] = r
        if write and r["ships"]:
            _write(out, kind, pooled, walks, verdicts, res)
    out(f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    (K.report_dir() / "i200.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    return res


def _score(out, kind, method, pooled, walks) -> dict:
    sc = L.scored(pooled)
    g = K.cluster_gain(L.log_loss(sc, "_pc"), L.log_loss(sc, COL), sc["gsis_id"].to_numpy())
    out(f"## {kind}, method {method} ({sc.height:,} scored rows, targets 2016-2024)", "",
        f"- **pooled: recalibrated against shipped {K.fmt(g)}** -> {'pays' if K.clear(g) else 'tie or worse'} "
        + {"isotonic": "(Claude 60%; +0.5%, 80% +0.1% to +1.5%)", "platt": "(Claude 40%)", "low": "(Claude 45%)"}[method], "",
        "| Position | Gain (log loss) | Low tenths before (forecast/seen, rows) | Low tenths after | Worst gap before | Worst gap after |",
        "|---|---|---|---|---|---|")  # fmt: skip
    worse, lows_ok, per = False, True, {}
    for pos, w in walks.items():
        x = L.scored(pooled.filter(c("pos") == pos))
        gp = K.cluster_gain(L.log_loss(x, "_pc"), L.log_loss(x, COL), x["gsis_id"].to_numpy())
        worse |= gp[2] < 0
        b, a = _low_tenths(x, "_pc"), _low_tenths(x, COL)
        lows_ok &= all(abs(p - s) <= 0.05 for p, s, _ in a)
        gb = L.calibration(x, "_pc").filter(c("n") >= 30).select((c("p") - c("s")).abs().max()).item()
        ga = L.calibration(x, COL).filter(c("n") >= 30).select((c("p") - c("s")).abs().max()).item()
        fm = lambda t: ", ".join(f"{p:.2f}/{s:.2f} ({n})" for p, s, n in t) or "none"  # noqa: E731
        out(f"| {pos} | {K.fmt(gp)} | {fm(b)} | {fm(a)} | {100 * gb:.1f} | {100 * ga:.1f} |")
        per[pos] = {"gain": gp, "gap_before": gb, "gap_after": ga}
    ships = K.clear(g) and not worse
    out("", f"- low tenths within 5 points after: {lows_ok} (Claude {dict(isotonic=80, platt=50, low=75)[method]}%); a position clearly worse: {worse}",
        f"- **ships: {ships}**", "")  # fmt: skip
    return {"method": method, "gain": g, "ships": ships, "lows_ok": lows_ok, "positions": per}


def _write(out, kind, pooled, walks, verdicts, res) -> None:
    rc = pooled.select("gsis_id", "season", COL)
    for pos, w in walks.items():
        w = w.drop([x for x in w.columns if x == COL]).join(rc, on=["gsis_id", "season"], how="left")
        keep = [x for x in w.columns if x not in ("p_nonzero", "_m", "if_nonzero_mean", "mean", "range_scale",
                                                  "q10", "q50", "q90", "if_nonzero_q10", "if_nonzero_q50",
                                                  "if_nonzero_q90", "_pc")]  # fmt: skip
        fcol = f"f:{verdicts[kind][pos]['shipped']}" if verdicts[kind][pos]["shipped"] != "trees" else "f:trees"
        r = L.ranges(w.select(keep), fcol, COL)
        # the walk's first saved target season has no earlier rows left to pool: it keeps its
        # shipped chance and ranges (its rows are before the test seasons or the first one)
        first = w.join(r.select("gsis_id", "season"), on=["gsis_id", "season"], how="anti").drop("_pc")
        r = pl.concat([first.with_columns(**{COL: c("p_nonzero")}), r], how="diagonal_relaxed").sort("T")
        cov = L.range_scores(L.scored(r))["coverage"]
        out(f"- {kind} {pos}: ranges remade on the recalibrated chance, 80% coverage {100 * cov:.1f}%")
        res[kind]["positions"][pos]["coverage"] = cov
        r.write_parquet(K.cache_dir() / f"walk_{kind}_{pos}.parquet")
    out("")
