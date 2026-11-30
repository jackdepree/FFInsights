"""qb-talent's build reports: next season's ladder and the in-season update (decision 0061).
Each writes `projects/qb-talent/build/<name>.txt` and adds its rows to `gains_by_season.csv`
(W13) and `verdicts.json`."""

# ruff: noqa: E501  (the report's sentences)
from __future__ import annotations

import json
import pickle
from datetime import datetime

import numpy as np
import polars as pl

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D

c = pl.col
GAINS: list[dict] = []


def _verdicts() -> dict:
    p = K.report_dir() / "verdicts.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_verdicts(update: dict) -> None:
    v = _verdicts()
    v.update(update)
    (K.report_dir() / "verdicts.json").write_text(json.dumps(v, indent=1, default=float), encoding="utf-8")


def save_gains(rows: list[dict], key: str) -> None:
    p = K.report_dir() / "gains_by_season.csv"
    new = pl.DataFrame(rows) if rows else None
    old = pl.read_csv(p) if p.exists() else None
    if old is not None:
        old = old.filter(~c("section").str.starts_with(key))
    frames = [f for f in (old, new) if f is not None and f.height]
    if frames:
        pl.concat(frames, how="diagonal_relaxed").write_csv(p)


def line(out, label, gd, ps=None, mv=None):
    t = f"  {label:62s} {K.fmt(gd)}  {'CLEAR' if K.clear(gd) else ('worse' if gd['hi'] < 0 else 'tie')}"
    if mv is not None:
        t += f"; movers {100 * mv['gain']:+.1f}% ({100 * mv['lo']:+.1f} to {100 * mv['hi']:+.1f}, n {mv['n']})"
    out(t)
    if ps:
        out(f"      per season: {K.per_season_txt(ps)}")


def ends_cache() -> dict:
    p = D.cache_dir() / "rating_ends.pkl"
    if not p.exists():
        from pcf.experts.qb_talent import inseason as I

        o = I.run_all()
        pickle.dump({k: o[k] for k in ("ends", "drifts", "sig2", "tau2")}, p.open("wb"))
    return pickle.load(p.open("rb"))


# ---------------------------------------------------------------- next season
def next_season() -> dict:
    from pcf.experts.qb_talent import nextseason as N

    out = K.Report("next_season")
    t0 = datetime.now()
    out("# qb-talent build: next season's EPA per dropback (the ladder)", "", f"Started {t0:%Y-%m-%d %H:%M} local.",
        "Fits from 2006 (targets 2007 on), test seasons 2016-2024, the earlier-seasons check 2010-2015 (W14). The 2025 vault is closed.",
        "Gains are 1 - the rung's dropback-weighted squared error over the rung below's, with a 90% interval from resampling QBs (2,000 draws). CLEAR = the interval is above 0 (a tie goes to the simpler rung).")  # fmt: skip
    rc = ends_cache()
    res = {}
    rows = []
    for floor in (K.FLOOR, K.FLOOR2):
        o = N.ladder(floor, rc["ends"])
        y, w, tgt, ids, mv = o["y"], o["w"], o["tgt"], o["ids"], o["mover"]
        out("", f"## Floor {floor}+ dropbacks both seasons: {len(y)} pairs, {int(np.isin(tgt, K.TEST).sum())} in test seasons ({int((np.isin(tgt, K.TEST) & mv).sum())} movers), {int(np.isin(tgt, K.EARLIER).sum())} in 2010-2015")
        rungs = {"r1": "rung 1, his pulled EPA (the baseline)", "r2": "rung 2, the next-season context",
                 "r3": "rung 3, the credit split (I196)", "r4": "rung 4, rungs 2 and 3 together",
                 "r5": "rung 5, the rating at season end (I224)"}  # fmt: skip
        for lab, yrs in (("test seasons 2016-2024", K.TEST), ("earlier seasons 2010-2015 (W14)", K.EARLIER)):
            m = np.isin(tgt, yrs)
            out("", f"### {lab}")
            g0 = K.gain(y[m], w[m], np.zeros(m.sum()), o["r1"][m], ids[m])
            line(out, "rung 1 against the league average", g0, K.per_season(y[m], w[m], np.zeros(m.sum()), o["r1"][m], tgt[m]))
            res[(floor, lab, "r1_vs_league")] = g0
            for r in ("r2", "r3", "r4", "r5"):
                gd = K.gain(y[m], w[m], o["r1"][m], o[r][m], ids[m])
                mm = m & mv
                gm = K.gain(y[mm], w[mm], o["r1"][mm], o[r][mm], ids[mm])
                ps = K.per_season(y[m], w[m], o["r1"][m], o[r][m], tgt[m])
                line(out, f"{rungs[r]} against rung 1", gd, ps, gm)
                res[(floor, lab, r)] = gd
                for t, v in ps.items():
                    rows.append({"section": "next_season", "floor": floor, "rung": r, "against": "r1", "season": t, "gain": v})
                if floor == K.FLOOR and yrs == K.TEST:
                    out.metric(f"ns_{r}", gd["gain"])
            for t, v in K.per_season(y[m], w[m], np.zeros(m.sum()), o["r1"][m], tgt[m]).items():
                rows.append({"section": "next_season", "floor": floor, "rung": "r1", "against": "league", "season": t, "gain": v})
            g4 = K.gain(y[m], w[m], o["r2"][m], o["r4"][m], ids[m])
            line(out, "rung 4 against rung 2 (does the credit split add to the context?)", g4)
            g4b = K.gain(y[m], w[m], o["r3"][m], o["r4"][m], ids[m])
            line(out, "rung 4 against rung 3 (does the context add to the credit split?)", g4b)
        if floor == K.FLOOR:
            out("", f"  the credit split's penalty by target (inner walk): {o['r3_pick']}")
            m = np.isin(tgt, K.TEST)
            for lam, f in o["r3_by_lam"].items():
                out(f"    (reading) penalty {lam:>6}: {K.fmt(K.gain(y[m], w[m], o['r1'][m], f[m], ids[m]))}")
            last = max(o["r2_coefs"])
            out(f"  rung 2's weights in the last fit (target {last}): " + ", ".join(f"{n} {v:+.3f}" for n, v in zip(("m1", *N.CONTEXT), o["r2_coefs"][last], strict=True)))
            r5r = K.r(o["pairs"]["rating"].to_numpy(), o["pairs"]["m1"].to_numpy())
            out(f"  the season-end rating's r with M1: {r5r:.3f}")
            # the shuffled null for rung 1
            m1 = o["pairs"]["m1"].to_numpy()
            base_err = None
            cps = []
            for z in K.shuffled_copies(m1, o["pairs"]["season"].to_numpy()):
                f = K.walk_ols(z, y, w, tgt)
                cps.append(K.gain(y[m], w[m], np.zeros(m.sum()), f[m], ids[m], draws=10)["gain"])
            g0 = res[(floor, "test seasons 2016-2024", "r1_vs_league")]
            beats = sum(g0["gain"] > x for x in cps)
            out(f"  the shuffled null (M1 shuffled among QBs within each season, 19 copies): rung 1 {100 * g0['gain']:+.2f}% against the league average; the copies' best {100 * max(cps):+.2f}%; rung 1 beats {beats} of 19")
            res["null_beats"] = beats
            del base_err
            ranges(out, o)
            res["pairs"] = o
    save_gains(rows, "next_season")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    v = {f"ns_{k[0]}_{'test' if 'test' in k[1] else 'earlier'}_{k[2]}": d for k, d in res.items() if isinstance(k, tuple)}
    save_verdicts(v)
    return res


def ranges(out, o) -> None:
    """Rung 1's 80% range for next season's rate: b^2 sig2/(n+k) (his talent's spread) + a drift
    (fit on earlier targets) + sig2 / his expected dropbacks (last season's)."""
    p = o["pairs"]
    pull = o["pull"]
    y, w, tgt = o["y"], o["w"], o["tgt"]
    f = o["r1"]
    sea = p["season"].to_numpy()
    n, k = p["n_a"].to_numpy().astype(float), p["k"].to_numpy()
    s2 = np.array([pull.sigma2(int(t)) for t in sea])
    coefs = K.walk_coefs(p["m1"].to_numpy(), y, w, tgt)
    b = np.array([coefs.get(int(t), [np.nan])[0] for t in tgt])
    talent = b**2 * s2 / (n + k)
    noise = s2 / n
    resid2 = (y - f) ** 2 - talent - s2 / w
    drift = np.full(len(y), np.nan)
    for t in np.unique(tgt):
        tr = (tgt < t) & np.isfinite(resid2) & np.isfinite(f)
        if tr.sum() >= K.MIN_FIT:
            drift[tgt == t] = max(float(np.mean(resid2[tr])), 0.0)
    sd = np.sqrt(talent + drift + noise)
    cover = np.abs(y - f) <= K.Z80 * sd
    m = np.isin(tgt, K.TEST) & np.isfinite(sd)
    out("", "### Ranges (rung 1's 80% range for next season's rate: his talent's spread, the drift fit on earlier targets, and next season's noise at last season's dropbacks)")
    for lab, sel in (("all", m), ("300+ dropbacks last season", m & (n >= 300)), ("under 300", m & (n < 300))):
        if sel.sum():
            out(f"  {lab}: coverage {cover[sel].mean():.1%} (n {sel.sum()}); mean width {np.mean(2 * K.Z80 * sd[sel]):.3f} EPA a dropback")
    out(f"  his true talent's own 80% range (b x M1 +/- z b sqrt(sig2/(n+k))): mean width {np.nanmean(2 * K.Z80 * np.sqrt(talent[m])):.3f} EPA a dropback")
    out(f"  the drift by target: " + ", ".join(f"{int(t)} {np.nanmean(drift[tgt == t]):.4f}" for t in np.unique(tgt[m])))


# ---------------------------------------------------------------- in season
def in_season() -> dict:
    from pcf.experts.qb_talent import inseason as I

    out = K.Report("in_season")
    t0 = datetime.now()
    out("# qb-talent build: the in-season update (the next game and the rest of the season)", "", f"Started {t0:%Y-%m-%d %H:%M} local.",
        "Rows: QB games with 15+ dropbacks; the next game's squared error weighted by its dropbacks, the rest of the season's by his remaining dropbacks; QBs resampled (1,000 draws). Fits from 2006.")  # fmt: skip
    o = I.run_all()
    pickle.dump({k: o[k] for k in ("ends", "drifts", "sig2", "tau2")}, (D.cache_dir() / "rating_ends.pkl").open("wb"))
    out(f"  the per-dropback noise (2006) {o['sig2']:.3f}; a new QB's spread {o['tau2']:.5f} (k {o['sig2'] / o['tau2']:.0f} dropbacks)")
    out("  the rating's drifts chosen walk-forward (QB game, QB season, defense game, defense season): " + "; ".join(f"{t} {v}" for t, v in o["drifts"].items() if t >= 2010))
    res, rows = {}, []
    for tg in ("next", "rest"):
        x = o[tg]
        y, w, s, ids, sc = x["y"], x["w"], x["season"], x["ids"], x["scored"]
        out("", f"## Target: {'the next game' if tg == 'next' else 'the rest of the season'}")
        out(f"  rung 2's (delta, kd) by season: {x['r2_pick']}")
        for lab, yrs in (("test seasons 2016-2024", K.TEST), ("earlier seasons 2010-2015 (W14)", K.EARLIER)):
            m = sc & np.isin(s, yrs)
            out("", f"### {lab}: {m.sum():,} QB games")
            for a, b_, name in (("zero", "r1", "rung 1 (the first update) against the league average"),
                                ("r1", "r2", "rung 2 (pooled rate + opponent, I221) against rung 1"),
                                ("r2", "r3", "rung 3 (the rating with the opponent, I224) against rung 2"),
                                ("r1", "r3", "rung 3 against rung 1"),
                                ("r1", "pool_only", "(reading) the pooled rate alone against rung 1"),
                                ("pool_only", "r3_no_opp", "(reading) the rating without the opponent against the pooled rate"),
                                ("r2", "r3_no_opp", "(reading) the rating without the opponent against rung 2")):  # fmt: skip
                base = np.zeros(len(y)) if a == "zero" else x[a]
                gd = K.gain(y[m], w[m], base[m], x[b_][m], ids[m], draws=1000)
                ps = K.per_season(y[m], w[m], base[m], x[b_][m], s[m])
                line(out, name, gd, ps)
                res[(tg, "test" if yrs == K.TEST else "earlier", f"{b_}_vs_{a}")] = gd
                for t, v in ps.items():
                    rows.append({"section": f"in_season_{tg}", "floor": K.GAME_FLOOR, "rung": b_, "against": a, "season": t, "gain": v})
                if yrs == K.TEST:
                    out.metric(f"is_{tg}_{b_}_vs_{a}", gd["gain"])
        if tg == "next":
            rg = I.rating_range(o["frame"], x, o["sig2"])
            m = sc & np.isin(s, K.TEST) & np.isfinite(rg["lo"])
            cov = (y[m] >= rg["lo"][m]) & (y[m] <= rg["hi"][m])
            out("", f"  the rating's 80% range for the next game: coverage {cov.mean():.1%} (n {m.sum():,}); mean width {np.mean(rg['hi'][m] - rg['lo'][m]):.3f}")
            # rung 2's range: a normal with the spread of earlier seasons' misses at the expected dropbacks
            r2 = x["r2"]
            nexp = rg["nexp"]
            z2 = (y - r2) ** 2 * nexp
            cov2 = []
            for t in np.unique(s[m]):
                tr = sc & (s < t) & np.isfinite(z2)
                a2 = float(np.mean(z2[tr]))
                te = m & (s == t)
                sd = np.sqrt(a2 / nexp[te])
                cov2.append(np.abs(y[te] - r2[te]) <= K.Z80 * sd)
            cov2 = np.concatenate(cov2)
            out(f"  rung 2's 80% range (a normal, its variance = earlier seasons' mean squared miss times dropbacks, over his expected dropbacks): coverage {cov2.mean():.1%}")
            res["next_cover_r3"] = float(cov.mean())
            res["next_cover_r2"] = float(cov2.mean())
    save_gains(rows, "in_season")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    save_verdicts({f"is_{k[0]}_{k[1]}_{k[2]}": d for k, d in res.items() if isinstance(k, tuple)})
    return o
