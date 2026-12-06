# ruff: noqa: E501
"""Spot-check of I115's 2018 reversal (the CEO's request, 2026-12-06). Diagnostics only: nothing
here changes the verdict by itself. Same board, frame and expert as n5b_i115.py (team rest of
season, beside Elo, V = the 8 interaction columns, P = the plain additive pair).

1. 2018's rows and the rows that lose the most squared error against the crude forecast.
2. The 8 interaction coefficients (target units per one unit of the input, and per sd) of the fit
   the walk uses for each test season (training = the earlier seasons only, as walked).
3. On 2018 and on 2019: V as walked; (a) V with the fit through 2023 applied to the season (a leak:
   a check, not a forecast); (b) V shrunk: Elo-only forecast + lam x (V's forecast - Elo-only's),
   lam 0.5 and 0.25; (c) P. Gains against the crude forecast, weeks resampled.
Run from pcf/: <venv python> projects/retro/batches/n5b_i115_spot.py | Out-File -Encoding utf8 projects/retro/batches/n5b_i115_spot.txt
"""

from __future__ import annotations

import dataclasses
import sys
import warnings
from pathlib import Path

import numpy as np
import polars as pl

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).parent))
from pcf.baselines.crude import inputs as I  # noqa: E402
from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.baselines.crude.model import with_experts  # noqa: E402
from pcf.validation import backtest as BT  # noqa: E402

c = pl.col
ELO = ["elo_margin", "elo_own", "elo_own_off", "elo_opp_def"]


def pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


def main() -> None:
    b = Y.load_board("team", "rest")
    rows = b.features.select("game_id", "team", "season", "week", "as_of")
    cont = I.team_continuity(rows, I.continuity()).select(*b.keys, "off_new_pre")
    av = I.team_availability(rows)
    fr = b.features.select(*b.keys, *ELO).join(av, on=b.keys, how="left").join(cont, on=b.keys, how="left")
    fr = fr.with_columns(c("tav_skill").fill_null(c("tav_skill").median()), c("off_new_pre").fill_null(c("off_new_pre").median()))
    var = fr.select(*b.keys, **{f"{k}_x_av": c(k) * c("tav_skill") for k in ELO}, **{f"{k}_x_old": c(k) * (1 - c("off_new_pre")) for k in ELO})
    plain = fr.select(*b.keys, "tav_skill", "off_new_pre")
    vcols = [k for k in var.columns if k not in b.keys]
    pcols = ["tav_skill", "off_new_pre"]
    fv, fp = b.features.join(var, on=b.keys, how="left"), b.features.join(plain, on=b.keys, how="left")
    first = {s: min(st.index for st in b.steps if st.season == s) for s in range(2016, 2025)}

    def board(season: int) -> Y.Board:
        return dataclasses.replace(b, test=[st.index for st in b.steps if st.season == season], preds={})

    def model_at(season: int, cols: list[str], feats: pl.DataFrame):
        ex = with_experts(b.base, ("elo",), (), tuple(cols))()
        pool = feats.join(b.outcomes, on=b.keys, how="inner")
        st = {s.index: s for s in b.steps}[first[season]]
        m, _ = BT.fit_at(ex, pool, st.at, st.season, BT.HALF_LIFE)
        return ex, m

    # ---- 1. the rows
    e18 = board(2018)
    crude18 = e18.forecast()
    v18 = e18.forecast(("elo",), extra=vcols, feats=fv)
    j = crude18.select(*b.keys, "y", crude="mean").join(v18.select(*b.keys, v="mean"), on=b.keys).join(fr.select(*b.keys, "elo_margin", "tav_skill", "off_new_pre"), on=b.keys).join(rows.select(*b.keys, "week"), on=b.keys)
    j = j.with_columns(se_crude=(c("y") - c("crude")) ** 2, se_v=(c("y") - c("v")) ** 2).with_columns(loss=c("se_v") - c("se_crude"))
    tot_loss = float(j["loss"].sum())
    print(f"1. 2018 rows scored: {j.height} (weeks {j['week'].n_unique()}, teams {j['team'].n_unique()}); sum squared error crude {j['se_crude'].sum():,.0f}, V {j['se_v'].sum():,.0f} ({pct(1 - j['se_v'].sum() / j['se_crude'].sum())})")
    top = j.sort("loss", descending=True).head(10)
    print(f"   the 10 rows losing the most carry {100 * float(top['loss'].sum()) / tot_loss:.0f}% of the net loss:")
    print(top.select("team", "week", "y", "crude", "v", "elo_margin", "tav_skill", "off_new_pre", "loss").with_columns(pl.col(pl.Float64).round(3)))
    byw = j.group_by("week").agg(loss=c("loss").sum()).sort("loss", descending=True).head(5)
    byt = j.group_by("team").agg(loss=c("loss").sum()).sort("loss", descending=True).head(5)
    print("   weeks losing the most:", byw.to_dicts())
    print("   teams losing the most:", byt.to_dicts())
    without = j.sort("loss", descending=True).tail(j.height - 10)
    print(f"   without those 10 rows: {pct(1 - without['se_v'].sum() / without['se_crude'].sum())}")
    print(f"   2018 y sd {j['y'].std():.1f}, tav_skill sd {j['tav_skill'].std():.3f}, off_new_pre sd {j['off_new_pre'].std():.3f}")

    # ---- 2. the coefficients
    print("\n2. interaction coefficients per sd of the input (the lasso's own scale; 0 = dropped), fit for each test season on the earlier seasons only")
    hdr = "season " + " ".join(f"{k[:14]:>14}" for k in vcols)
    print(hdr)
    for s in range(2018, 2025):
        ex, m = model_at(s, vcols, fv)
        coef = dict(zip(ex.columns, m["lasso"]["coef"], strict=True))
        print(f"{s}   " + " ".join(f"{coef.get(k, 0.0):14.3f}" for k in vcols), f"| alpha {m['alpha']:.4g}, kept {sum(coef.get(k, 0) != 0 for k in vcols)} of 8")

    # ---- 3. alternatives
    print("\n3. gains against the crude forecast (weeks resampled)")
    ex_late, m_late = model_at(2024, vcols, fv)
    for s in (2018, 2019):
        bd = board(s)
        crude = bd.forecast()
        elo = bd.forecast(("elo",))
        vw = bd.forecast(("elo",), extra=vcols, feats=fv)
        pw = bd.forecast(("elo",), extra=pcols, feats=fp)
        rws = fv.filter(c("step").is_in(bd.test)).sort(*b.keys)
        lp = ex_late.predict(m_late, rws).join(bd.outcomes.select(*b.keys, "y"), on=b.keys)
        out = {"V as walked": vw, "P plain additive": pw, "Elo only": elo}
        out["(a) V, fit through 2023 applied (leak)"] = lp
        for lam in (0.5, 0.25):
            sh = elo.select(*b.keys, "y", base="mean").join(vw.select(*b.keys, vm="mean"), on=b.keys).with_columns(mean=c("base") + lam * (c("vm") - c("base")))
            out[f"(b) V shrunk, lam {lam}"] = sh
        print(f"   {s} (scored rows {crude.height}):")
        for k, f in out.items():
            f = f.select(*b.keys, "mean", *[x for x in ("q10", "q50", "q90") if x in f.columns])
            f = f.join(crude.select(*b.keys, "y", "step", "season", *[x for x in ("q10", "q50", "q90") if x not in f.columns]), on=b.keys)
            g = Y.gain(f, crude, b.keys)
            print(f"     {k}: {pct(g.share)} ({pct(g.lo)} to {pct(g.hi)})")

    # ---- 4. the shrunk version on 2019-2024 beside its copies
    print("\n4. V shrunk (lam 0.5) on 2019-2024, against the crude forecast, with 19 copies of the 8 columns shuffled within weeks (same shrink)")
    bd = Y.load_board("team", "rest")
    crude, elo = bd.forecast(), bd.forecast(("elo",))

    def shrunk(feats):
        vw = bd.forecast(("elo",), extra=vcols, feats=feats)
        return elo.select(*bd.keys, "y", base="mean").join(vw.select(*bd.keys, vm="mean"), on=bd.keys).with_columns(mean=c("base") + 0.5 * (c("vm") - c("base")))

    def gshare(f):
        f = f.select(*bd.keys, "mean").join(crude.select(*bd.keys, "y", "step", "season", "q10", "q50", "q90"), on=bd.keys)
        return Y.gain(f, crude, bd.keys)

    print("   per season, against the crude forecast: V as walked | Elo only (nothing added)")
    vfull = bd.forecast(("elo",), extra=vcols, feats=fv)
    for s_ in range(2019, 2025):
        sub = bd.features.filter(c("season") == s_).select(*bd.keys)
        gv, ge = Y.gain(vfull, crude, bd.keys, sub), Y.gain(elo, crude, bd.keys, sub)
        print(f"     {s_}: V {pct(gv.share)} | Elo only {pct(ge.share)}")
    g = gshare(shrunk(fv))
    null = [gshare(shrunk(Y.shuffle_within_weeks(fv, vcols, seed=1000 + k))).share for k in range(1, 20)]
    print(f"   shrunk V: {pct(g.share)} ({pct(g.lo)} to {pct(g.hi)}); copies' max {pct(max(null))}")


if __name__ == "__main__":
    main()
