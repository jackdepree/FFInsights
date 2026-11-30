"""Designed runs, apart from passes: H136's re-test on 2006 onward (the CEO, 2026-11-28: "the build
should retest on 2006 onward"; decision 0061, calls 16-17). Writes `runs.txt`.

- **Is his designed-run efficiency a trait?** Split halves (odd and even weeks) of designed-run EPA
  a carry (over all runs in the cell) at 20+ and 10+ carries, stepped up to a season; stayers' and
  movers' season-to-season r; stabilization's k.
- **His designed runs a game:** split halves and season to season (200+ dropbacks both seasons).
- **His pulled run rate** against the league's QB-run premium, next season (20+ carries both).
- **Separate or together (H136 as worded):** next season's EPA per play over his dropbacks and
  designed runs (200+ dropbacks both seasons): one pull on all his plays, against his passing and
  running rates each pulled on its own and combined by his last-season mix.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import report as Rp

c = pl.col
LO = {"how": "left", "maintain_order": "left"}
RUN_FLOOR, RUN_FLOOR2 = 20, 10


def banded() -> pl.DataFrame:
    """QB designed runs with his season's designed-run count band (<10, 10-19, 20+)."""
    r = D.load("runs")
    s = D.qb_seasons().select("season", "id", c("run_n").alias("season_runs"))
    r = r.join(s, on=["season", "id"], how="left")
    return r.with_columns(band=pl.when(c("season_runs") >= RUN_FLOOR).then(pl.lit("20+"))
                          .when(c("season_runs") >= RUN_FLOOR2).then(pl.lit("10-19")).otherwise(pl.lit("<10")))  # fmt: skip


def premium(min_runs: int = RUN_FLOOR) -> dict[int, float]:
    """The league's QB-run premium by season (decision 0061, call 17): designed runs' mean EPA over
    all runs in the cell, for QB seasons with `min_runs`+ designed runs (the fifth look's
    definition, the brief's +0.09). Below that floor a QB's few designed runs include aborted
    snaps and botched exchanges, which run about -0.5 EPA a carry."""
    r = banded().filter(c("season_runs") >= min_runs)
    return dict(r.group_by("season").agg(p=c("epa_r").mean()).sort("season").iter_rows())


def report() -> dict:
    out = K.Report("runs")
    out("# qb-talent build: designed runs apart from passes (H136, re-tested on 2006-2024)", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.")
    g = D.qb_games()
    s = D.qb_seasons(g)
    res = {}
    pr = premium()
    out(f"  QB designed runs {D.load('runs').height:,} (rushers with 50+ dropbacks that season); the QB-run premium by season: " + "; ".join(f"{t} {v:+.3f}" for t, v in pr.items()))
    allr = banded()
    pf = allr.filter(c("season_runs") >= RUN_FLOOR)
    out(f"  the premium (QB seasons with 20+ designed runs) over 2006-2024: {pf['epa_r'].mean():+.3f} EPA a carry; 2016-2024 {pf.filter(c('season') >= 2016)['epa_r'].mean():+.3f}")
    tb = allr.with_columns(era=pl.when(c("season") >= 2016).then(pl.lit("2016-2024")).otherwise(pl.lit("2006-2015"))).group_by("era", "band").agg(n=pl.len(), p=c("epa_r").mean()).sort("era", "band")
    out("  by his season's designed runs (all QB designed runs, over all runs in the cell): " + "; ".join(f"{a} {b}: {p:+.3f} ({n:,} carries)" for a, b, n, p in tb.iter_rows()))
    res["premium_all"] = float(pf["epa_r"].mean())
    res["premium_all_runs"] = float(allr["epa_r"].mean())
    # split halves
    gw = g.filter(c("run_n") > 0).with_columns(odd=c("week") % 2 == 1).group_by("season", "id", "odd").agg(e=c("run_epa").sum(), n=c("run_n").sum())
    gw = gw.pivot(on="odd", index=["season", "id"], values=["e", "n"]).fill_null(0)
    out("", "## Is his designed-run EPA a carry a trait?")
    for fl in (RUN_FLOOR, RUN_FLOOR2):
        kp = gw.filter(c("n_true") + c("n_false") >= fl, c("n_true") > 0, c("n_false") > 0)
        a, b = (kp["e_true"] / kp["n_true"]).to_numpy(), (kp["e_false"] / kp["n_false"]).to_numpy()
        rr = K.r(a, b)
        lo, hi = K.boot_r(kp["id"].to_numpy(), a, b)
        sb = lambda x: 2 * x / (1 + x)  # noqa: E731
        out(f"  {fl}+ carries: split-half r {rr:+.3f} ({lo:+.2f} to {hi:+.2f}); stepped up to a season {sb(rr):+.3f} ({sb(lo):+.2f} to {sb(hi):+.2f}); QB seasons {kp.height}")
        res[f"split_{fl}"] = (rr, lo, hi, kp.height)
    pull = K.Pull(g, s, "run_epa", "run_n", RUN_FLOOR, "run_n")
    out(f"  stabilization's k for designed-run EPA a carry (through 2023): {pull.k(2023):.1f} carries; (through 2015) {pull.k(2015):.1f}")
    res["run_k"] = pull.k(2023)
    # season to season
    P = s.select("season", "id", "team", "run_n", "run_epa", "n_games", "db")
    pp = P.join(P.with_columns(c("season") - 1), on=["season", "id"], suffix="_b").with_columns(mover=c("team") != c("team_b"))
    for lab, sub, xa, xb in (
        ("designed-run EPA a carry (20+ both)", pp.filter(c("run_n") >= RUN_FLOOR, c("run_n_b") >= RUN_FLOOR), c("run_epa") / c("run_n"), c("run_epa_b") / c("run_n_b")),
        ("designed-run EPA a carry (10+ both)", pp.filter(c("run_n") >= RUN_FLOOR2, c("run_n_b") >= RUN_FLOOR2), c("run_epa") / c("run_n"), c("run_epa_b") / c("run_n_b")),
        ("designed runs a game (200+ dropbacks both)", pp.filter(c("db") >= K.FLOOR, c("db_b") >= K.FLOOR), c("run_n") / c("n_games"), c("run_n_b") / c("n_games_b")),
    ):
        q = sub.with_columns(xa=xa, xb=xb)
        st_, mv = q.filter(~c("mover")), q.filter(c("mover"))
        rs, rm = K.r(st_["xa"], st_["xb"]), K.r(mv["xa"], mv["xb"])
        lo, hi = K.boot_r(st_["id"].to_numpy(), st_["xa"].to_numpy(), st_["xb"].to_numpy())
        out(f"  {lab:45s} stayers r {rs:+.2f} ({lo:+.2f} to {hi:+.2f}, n {st_.height}); movers r {rm:+.2f} (n {mv.height}); kept {rm / rs:.0%}")
        res[lab] = (rs, lo, hi, rm, st_.height, mv.height)
    # designed runs a game, split halves
    gr = g.filter(c("db") + c("run_n") > 0).with_columns(odd=c("week") % 2 == 1).group_by("season", "id", "odd").agg(rn=c("run_n").sum(), gm=pl.len())
    gr = gr.pivot(on="odd", index=["season", "id"], values=["rn", "gm"]).fill_null(0).join(s.filter(c("db") >= K.FLOOR).select("season", "id"), on=["season", "id"])
    gr = gr.filter(c("gm_true") > 0, c("gm_false") > 0)
    rv = K.r((gr["rn_true"] / gr["gm_true"]).to_numpy(), (gr["rn_false"] / gr["gm_false"]).to_numpy())
    out(f"  designed runs a game, split-half r {rv:.3f}, stepped up {2 * rv / (1 + rv):.3f} (QB seasons {gr.height})")
    # his pulled run rate against the league
    out("", "## His pulled run rate against the league's premium (next season, 20+ carries both)")
    RB = pp.filter(c("run_n") >= RUN_FLOOR, c("run_n_b") >= RUN_FLOOR).with_columns(target=c("season") + 1).sort("target", "id")
    k = np.array([pull.k(int(t)) for t in RB["season"]])
    mu = np.array([pull.mu_of(int(t)) for t in RB["season"]])
    mub = np.array([pull.mu_of(int(t)) for t in RB["target"]])
    n = RB["run_n"].to_numpy().astype(float)
    m1 = n / (n + k) * (RB["run_epa"].to_numpy() / n - mu)
    y = RB["run_epa_b"].to_numpy() / RB["run_n_b"].to_numpy() - mub
    w = RB["run_n_b"].to_numpy().astype(float)
    tgt = RB["target"].to_numpy()
    f = K.walk_ols(np.nan_to_num(m1), y, w, tgt)
    m = np.isin(tgt, K.TEST) & np.isfinite(f)
    gd = K.gain(y[m], w[m], np.zeros(m.sum()), f[m], RB["id"].to_numpy()[m])
    Rp.line(out, f"pulled run rate against the premium ({m.sum()} pairs, test seasons)", gd)
    res["run_rate"] = gd
    # separate or together
    out("", "## H136 as worded: separate pulls against one pull on all his plays (next season's EPA per play over dropbacks and designed runs, 200+ dropbacks both)")
    s2 = s.with_columns(all_e=c("epa_x") + c("run_epa"), all_n=c("db") + c("run_n"))
    pe = K.Pull(g, s, "epa_x", "db", K.FLOOR)
    ga = g.with_columns(all_e=c("epa_x") + c("run_epa"), all_n=c("db") + c("run_n"))
    pa = K.Pull(ga, s2, "all_e", "all_n", K.FLOOR)
    A = s2.filter(c("db") >= K.FLOOR).select("season", "id", "team", "db", "epa_x", "run_n", "run_epa", "all_e", "all_n")
    B = s2.filter(c("db") >= K.FLOOR).select(c("season") - 1, "id", team_b="team", ye="all_e", yn="all_n")
    J = A.join(B, on=["season", "id"]).with_columns(target=c("season") + 1, mover=c("team") != c("team_b")).sort("target", "id")
    ss, tt = J["season"].to_numpy(), J["target"].to_numpy()
    mu_all = np.array([pa.mu_of(int(t)) for t in ss])
    mu_all_b = np.array([pa.mu_of(int(t)) for t in tt])
    mu_e = np.array([pe.mu_of(int(t)) for t in ss])
    mu_r = np.array([pull.mu_of(int(t)) if np.isfinite(pull.mu_of(int(t))) else pr.get(int(t), 0.0) for t in ss])
    ka = np.array([pa.k(int(t)) for t in ss])
    ke = np.array([pe.k(int(t)) for t in ss])
    kr = np.array([pull.k(int(t)) for t in ss])
    kr = np.where(np.isfinite(kr), kr, 1e9)
    na, ne, nr = (J[x].to_numpy().astype(float) for x in ("all_n", "db", "run_n"))
    tog = na / (na + ka) * (J["all_e"].to_numpy() / na - mu_all)
    me = ne / (ne + ke) * (J["epa_x"].to_numpy() / ne - mu_e)
    mr = np.where(nr > 0, nr / (nr + kr) * (J["run_epa"].to_numpy() / np.maximum(nr, 1) - mu_r), 0.0)
    sh = nr / na
    sep = (1 - sh) * (mu_e + me) + sh * (mu_r + mr) - mu_all
    y = J["ye"].to_numpy() / J["yn"].to_numpy() - mu_all_b
    w = J["yn"].to_numpy().astype(float)
    ids = J["id"].to_numpy()
    ft, fs = K.walk_ols(tog, y, w, tt), K.walk_ols(sep, y, w, tt)
    res["sep_vs_tog"] = {}
    for lab, yrs in (("test seasons 2016-2024", K.TEST), ("earlier seasons 2010-2015", K.EARLIER)):
        m = np.isin(tt, yrs) & np.isfinite(ft) & np.isfinite(fs)
        Rp.line(out, f"together against the league average, {lab}", K.gain(y[m], w[m], np.zeros(m.sum()), ft[m], ids[m]))
        gd = K.gain(y[m], w[m], ft[m], fs[m], ids[m])
        Rp.line(out, f"separate against together, {lab}", gd, K.per_season(y[m], w[m], ft[m], fs[m], tt[m]))
        res["sep_vs_tog"][lab] = gd
        run_ = m & (sh >= 0.08)
        if run_.sum() >= 10:
            Rp.line(out, f"  (reading) runners only (8%+ of plays designed runs), {lab}", K.gain(y[run_], w[run_], ft[run_], fs[run_], ids[run_]))
    out(f"  the mean designed-run share of his plays {np.mean(sh):.3f} (max {np.max(sh):.3f}); the run pull's k {np.median(kr):.0f} carries (median)")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    Rp.save_verdicts({"h136_sep_vs_tog_test": res["sep_vs_tog"]["test seasons 2016-2024"], "h136_run_rate": res["run_rate"],
                      "h136_split20": res["split_20"], "run_premium": res["premium_all"]})  # fmt: skip
    return res
