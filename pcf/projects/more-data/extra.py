# ruff: noqa: E501, E731, B007, B023, B026, B905, SIM905  (exploration scripts)
"""Added after the answers, to read them: these decide nothing (RESULTS.md says so).

python -X utf8 projects/more-data/extra.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import items as I  # noqa: E402
import reopen as R  # noqa: E402

c = pl.col
ERAS = {"old": R.OLD, "new": R.NEW, "pooled": lambda s: s > 0}


def show(name, kind, d, spec):
    out = {}
    for era, f in ERAS.items():
        est, boot, n = R.estimate(kind, d, spec, f, 5000)
        out[era] = [
            round(float(est), 4),
            round(float(np.quantile(boot, 0.05)), 4),
            round(float(np.quantile(boot, 0.95)), 4),
            n,
        ]
    print(name, out, flush=True)
    return out


def main() -> None:
    res = {}
    # F124: what sign does the trend get?
    _, d, spec = I.F124()
    cols = spec["alt"]
    X = np.column_stack([np.ones(d.height), d.select(cols).to_numpy()])
    y, season = d["y"].to_numpy(), d["season"].to_numpy()
    for era, f in ERAS.items():
        m = f(season)
        beta = np.linalg.lstsq(X[m], y[m], rcond=None)[0]
        coefs = {k[2:]: round(float(v), 3) for k, v in zip(cols, beta[1:]) if k.startswith("t_")}
        res[f"F124 trend coefficients {era}"] = coefs
        print("F124 trend", era, coefs)

    # H355: is the mover gap special to tackles for loss?
    dg = I.load("def").join(I.pos(), on=["season", "pid"]).filter(c("pos").is_in(I.DEF))
    dg = dg.group_by("season", "pid").agg(
        g=pl.len(),
        tfl=c("tfl").sum(),
        stop=c("stop").sum(),
        team=c("team").mode().sort().first(),
        pos=c("pos").first(),
    )
    for stat in ("tfl", "stop", "g"):
        t = dg.filter(c("g") >= 8).with_columns(r=c(stat) / (c("g") if stat != "g" else 1))
        t = t.with_columns((c("r") / c("r").std().over("season")).alias("r"))
        t = I.nxt(t, ["pid"], ["r", "team"]).with_columns(
            y=c("r_n"), mover=(c("team") != c("team_n")).cast(pl.Float64), cl=c("pid")
        )
        t, _ = I.dummies(t, "pos", I.DEF)
        kind, t, spec = I.coef(
            t, ["r", "mover"], ["r", "mover", "is_DL", "is_LB"], perm="mover", sign=-1
        )
        res[f"mover slope gap, {stat} (in SDs)"] = show(f"mover gap {stat}", kind, t, spec)

    # F64: backs only, and quarterbacks only
    base = (
        I._xtd()
        .filter(c("n") >= 30)
        .with_columns(rate=c("over") / c("n"))
        .join(I.pos(), on=["season", "pid"])
    )
    for who in ("RB", "QB"):
        t = I.nxt(base.filter(c("pos") == who), ["pid"], ["rate"]).with_columns(
            y=c("rate_n"), cl=c("pid")
        )
        res[f"F64 {who} only"] = show(f"F64 {who}", *I.coef(t, ["rate"], []))

    # F953 and H268 by season: is the gain carried by a few?
    for name in ("F953", "F1002", "H268", "F124"):
        kind, d, spec = I.ITEMS[name][0]()
        e0, e1 = R.gain_rows(d, spec)
        season = d["season"].to_numpy()
        ok = np.isfinite(e0)
        by = {
            int(s): 100 * float((e0 - e1)[(season == s) & ok].sum() / e0[(season == s) & ok].sum())
            for s in np.unique(season[ok])
        }
        res[f"{name} by season"] = {k: round(v, 2) for k, v in by.items()}
        print(
            name,
            "seasons up",
            sum(v > 0 for v in by.values()),
            "of",
            len(by),
            "old up",
            sum(v > 0 for k, v in by.items() if k <= 2015),
            "of",
            sum(k <= 2015 for k in by),
        )
    (HERE / "explore" / "extra.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
