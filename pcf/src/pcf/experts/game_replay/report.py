"""game-replay's reports (decision 0069): the ladder, the calibration, the copies, the market, gains per season,
the earlier seasons, and the chances margin (B7). Each writes a text file in `projects/game-replay/build/`.

Range scores are the mean pinball loss over q10, q50 and q90, in points; gains are percent of the base's
range score (positive: better), with 90% intervals from 2,000 resampled season-weeks.
"""

# ruff: noqa: E501
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.game_replay import data as D
from pcf.experts.game_replay import ladder as L

c = pl.col
OUT = Path(__file__).resolve().parents[4] / "projects" / "game-replay" / "build"
REPLAYS = ("plain", "situation", "coach", "coach_bins", "coach_plain", "coach_bins_plain")


def _write(name: str, lines: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def _fmt(g) -> str:
    return f"{g[0]:+.2f}% (90% {g[1]:+.2f}% to {g[2]:+.2f}%)"


def cones() -> tuple[pl.DataFrame, dict]:
    """Every rung's walked quantiles for margin and total, one row a game (2007 on). Returns the frame and,
    per (rung, quantity), the arrays (q (n, 3), shift, factor, the raw draws' centre and deviations)."""
    f = L.frame()
    gid = f["game_id"].to_list()
    season = f["season"].to_numpy()
    out = {}
    for q in ("margin", "total"):
        y = f[q].to_numpy()
        out[("simple", q)] = {"q": L.normal_cone(f, q, f"c0_{q}")}
        out[("market", q)] = {"q": L.normal_cone(f, q, f"mk_{q}")}
        e = f.select([c(f"elo_{q}_{x}") for x in ("q10", "q50", "q90")]).to_numpy().astype(float)
        out[("elo", q)] = {"q": e}
    for r in REPLAYS:
        p = D.cache_dir() / "draws" / f"{r}.npy"
        if not p.exists():
            continue
        k, d = L.load_draws(r)
        ix = dict(zip(k["game_id"].to_list(), range(k.height), strict=True))
        order = np.array([ix[g] for g in gid])
        d = d[order]
        sm = L.summaries(d)
        for q in ("margin", "total"):
            mu, dev = sm[q]
            y = f[q].to_numpy()
            qq, sh, kk = L.calibrate(season, y, mu, dev)
            out[(r, q)] = {"q": qq, "shift": sh, "k": kk, "mu": mu, "dev": dev}
            c0 = f[f"c0_{q}"].to_numpy()
            qq3, sh3, kk3 = L.calibrate(season, y, c0, dev)
            out[(f"{r}@centre", q)] = {"q": qq3, "shift": sh3, "k": kk3, "mu": mu, "dev": dev}
    return f, out


def _blocks(f: pl.DataFrame) -> np.ndarray:
    return (f["season"] * 100 + f["week"]).to_numpy()


def best_replay(f=None, cn=None) -> str:
    """Rung 1 against rung 2 on the margin's range score, test seasons; a tie goes to the plain shuffle (rule k)."""
    if cn is None:
        f, cn = cones()
    m = f["season"].is_in(L.TEST).to_numpy()
    y = f["margin"].to_numpy()
    a = L.pinball(y, cn[("situation", "margin")]["q"])
    b = L.pinball(y, cn[("plain", "margin")]["q"])
    g = L.gain(a[m], b[m], _blocks(f)[m])
    return "situation" if g[1] > 0 else "plain"


def ladder_report() -> dict:
    f, cn = cones()
    blocks = _blocks(f)
    season = f["season"].to_numpy()
    T = np.isin(season, L.TEST)
    Ea = np.isin(season, L.EARLIER)
    lines = [
        "game-replay's ladder (decision 0069). Range score: mean pinball over q10, q50, q90, points. Gains: % of the base's range score, 90% intervals from resampled season-weeks.",
        f"Games: test seasons 2016-2024 {int(T.sum())}, earlier seasons 2009-2015 {int(Ea.sum())} (regular season; 2007-2008 are the first fits).",
    ]
    ver = {}
    best = best_replay(f, cn)
    base_coach = "coach" if best == "situation" else "coach_plain"
    bins_coach = "coach_bins" if best == "situation" else "coach_bins_plain"
    names = {"simple": "rung 0, the simple cone", "plain": "rung 1, the plain shuffle", "situation": "rung 2, the situation replay",
             f"{best}@centre": "rung 3, recentred (the better replay's shape on rung 0's centre)",
             base_coach: "rung 4 (own centre), coaches' fourth-down habit, pooled", f"{base_coach}@centre": "rung 4, coaches' habit, pooled, recentred",
             f"{bins_coach}@centre": "rung 4b (I400), coaches' habit by distance band, recentred", "elo": "Elo's own quantiles", "market": "the market (closing line, normal width)"}  # fmt: skip
    for q in ("margin", "total"):
        y = f[q].to_numpy()
        lines.append(f"\n== {q}: range score (points) and the 80% band's coverage ==")
        lines.append(
            f"   {'cone':<70} {'test':>7} {'earlier':>8} {'cover test':>11} {'cover earlier':>14}"
        )
        loss = {}
        for r, nm in names.items():
            if (r, q) not in cn:
                continue
            qq = cn[(r, q)]["q"]
            ok = np.isfinite(qq).all(1)
            pb = np.where(ok, L.pinball(y, np.nan_to_num(qq)), np.nan)
            loss[r] = pb
            inside = ((y >= qq[:, 0]) & (y <= qq[:, 2])).astype(float)
            tt, ee = T & ok, Ea & ok
            lines.append(
                f"   {nm:<70} {np.mean(pb[tt]) if tt.any() else np.nan:7.3f} {np.mean(pb[ee]) if ee.any() else np.nan:8.3f} {np.mean(inside[tt]) if tt.any() else np.nan:11.1%} {np.mean(inside[ee]) if ee.any() else np.nan:14.1%}"
            )
            ver[f"cover_test_{r}_{q}"] = float(np.mean(inside[tt])) if tt.any() else None
        lines.append("\n   gains against rung 0 (test 2016-2024 | earlier 2009-2015):")
        for r in names:
            if r in ("simple",) or r not in loss:
                continue
            gt = L.gain(loss[r][T], loss["simple"][T], blocks[T])
            okE = Ea & np.isfinite(loss[r])
            ge = L.gain(loss[r][okE], loss["simple"][okE], blocks[okE]) if okE.sum() > 100 else None
            lines.append(f"   {names[r]:<70} {_fmt(gt)} | {_fmt(ge) if ge else 'n/a'}")
            ver[f"gain_test_{r}_{q}"] = gt
            ver[f"gain_earlier_{r}_{q}"] = ge
        lines.append("   steps up the ladder (test | earlier):")
        steps = [("situation", "plain", "rung 2 against rung 1"), (f"{best}@centre", "simple", "rung 3 against rung 0"), (f"{best}@centre", best, "rung 3 against its own-centred replay"),
                 (f"{base_coach}@centre", f"{best}@centre", "rung 4 against rung 3"), (f"{bins_coach}@centre", f"{base_coach}@centre", "rung 4b (I400, by band) against rung 4 (pooled)"),
                 (base_coach, best, "rung 4 own-centred against its replay"), (best, "elo", "the best replay against Elo's own"), (f"{best}@centre", "elo", "rung 3 against Elo's own"),
                 ("simple", "elo", "rung 0 against Elo's own"), (f"{best}@centre", "market", "rung 3 against the market's cone"), (best, "market", "the best replay against the market's cone"), ("simple", "market", "rung 0 against the market's cone")]  # fmt: skip
        for a, b, nm in steps:
            if a not in loss or b not in loss:
                continue
            ok = np.isfinite(loss[a]) & np.isfinite(loss[b])
            gt = L.gain(loss[a][T & ok], loss[b][T & ok], blocks[T & ok])
            ge = (
                L.gain(loss[a][Ea & ok], loss[b][Ea & ok], blocks[Ea & ok])
                if (Ea & ok).sum() > 100
                else None
            )
            lines.append(
                f"   {nm:<70} {_fmt(gt)} {L.verdict(gt)} | {(_fmt(ge) + ' ' + L.verdict(ge)) if ge else 'n/a'}"
            )
            ver[f"step_{nm}_{q}"] = {"test": gt, "earlier": ge}
        # gains per season (W13): every rung against rung 0
        rows = []
        for r in names:
            if r == "simple" or r not in loss:
                continue
            for s in range(L.FIRST_SCORED, 2025):
                m = (season == s) & np.isfinite(loss[r]) & np.isfinite(loss["simple"])
                if m.sum():
                    rows.append(
                        {
                            "quantity": q,
                            "cone": r,
                            "season": s,
                            "games": int(m.sum()),
                            "gain_pct": round(
                                100 * (1 - loss[r][m].sum() / loss["simple"][m].sum()), 3
                            ),
                        }
                    )
        gp = pl.DataFrame(rows)
        ver[f"_gps_{q}"] = gp
        # calibration terms per season
        lines.append(
            "   the replay's walk-forward terms by season (shift: points added to the replay's centre; factor: the width scale):"
        )
        for r in (best, f"{best}@centre"):
            sh, kk = cn[(r, q)]["shift"], cn[(r, q)]["k"]
            ss = [
                f"{s}: {np.nanmean(sh[season == s]):+.1f}, x{np.nanmean(kk[season == s]):.2f}"
                for s in (2009, 2012, 2016, 2020, 2024)
            ]
            lines.append(f"     {r}: " + "; ".join(ss))
            ver[f"shift_{r}_{q}"] = float(np.nanmean(sh[T]))
            ver[f"factor_{r}_{q}"] = float(np.nanmean(kk[T]))
        # the raw replay (before the shift): its centre's mean miss, and its raw band's coverage
        mu, dev = cn[(best, q)]["mu"], cn[(best, q)]["dev"]
        raw_in = ((y >= mu + dev[:, 0]) & (y <= mu + dev[:, 2])).mean()
        lines.append(
            f"   the raw replay ({best}): mean miss of its centre {np.mean(y - mu):+.2f} points; its raw 80% band holds {raw_in:.1%}; raw sd of the draws {np.mean((dev[:, 2] - dev[:, 0]) / (2 * L.Z80)):.1f}"
        )
        ver[f"raw_miss_{q}"] = float(np.mean(y[T] - mu[T]))
        # PIT (deciles) of the calibrated replay, test seasons
        k_, d_ = L.load_draws(best)
        ix = dict(zip(k_["game_id"].to_list(), range(k_.height), strict=True))
        dd = d_[np.array([ix[g] for g in f["game_id"].to_list()])]
        v = dd[:, 0] - dd[:, 1] if q == "margin" else dd[:, 0] + dd[:, 1]
        for r, cen in ((best, mu), (f"{best}@centre", f[f"c0_{q}"].to_numpy())):
            sh, kk = cn[(r, q)]["shift"], cn[(r, q)]["k"]
            ok = T & np.isfinite(sh) & np.isfinite(cen)
            pt = L.pit(y[ok], cen[ok], sh[ok], kk[ok], v[ok], mu[ok], np.random.default_rng(L.SEED))
            h = np.histogram(pt, bins=10, range=(0, 1))[0]
            e = len(pt) / 10
            chi = float(((h - e) ** 2 / e).sum())
            from math import exp

            # chi-square, 9 degrees of freedom: p from the survival function (series)
            pval = _chi2_sf(chi, 9)
            lines.append(
                f"   PIT deciles ({r}, test): {' '.join(str(x) for x in h)}; chi-square {chi:.1f} on 9 df, p {pval:.3f}"
            )
            ver[f"pit_p_{r}_{q}"] = pval
            _ = exp
    gps = pl.concat([ver.pop("_gps_margin"), ver.pop("_gps_total")])
    gps.write_csv(OUT / "gains_by_season.csv")
    # carried by one or two seasons? (W13) share of the summed positive season gains carried by the top two
    lines.append("\n== Gains per season (W13; the whole table in gains_by_season.csv) ==")
    for (q, r), g in gps.filter(c("season").is_in(L.TEST)).group_by(
        "quantity", "cone", maintain_order=True
    ):
        v = g.sort("season")["gain_pct"].to_list()
        lines.append(f"   {q:<6} {names.get(r, r):<70} " + " ".join(f"{x:+.1f}" for x in v))
    ver["best_replay"] = best
    _write("ladder.txt", lines)
    (OUT / "ladder_verdicts.json").write_text(
        json.dumps(ver, indent=1, default=str), encoding="utf-8"
    )
    return ver


def _chi2_sf(x: float, k: int) -> float:
    """The chi-square survival function for odd or even k (regularized upper gamma, series)."""
    from math import exp, lgamma, log

    a, xx = k / 2, x / 2
    # lower regularized gamma by series, then 1 - P
    s, term, n = 0.0, 1.0 / a, 0
    while n < 500:
        s += term
        n += 1
        term *= xx / (a + n)
        if term < 1e-14:
            break
    p = exp(-xx + a * log(xx) - lgamma(a)) * s if xx > 0 else 0.0
    return max(0.0, 1 - p)


def copies_report() -> dict:
    """The expert's bar (B8): the best replay (own centre and recentred) against its 19 shuffled copies,
    each calibrated walk-forward the same way, test seasons."""
    f, cn = cones()
    season = f["season"].to_numpy()
    T = np.isin(season, L.TEST)
    best = best_replay(f, cn)
    gid = f["game_id"].to_list()
    lines = [
        f"The expert's bar: the best replay ({best}) against {L.COPIES} shuffled copies (each team's pools given to another team playing that week), each calibrated walk-forward; test seasons 2016-2024, range score (points)."
    ]
    ver = {}
    for q in ("margin", "total"):
        y = f[q].to_numpy()
        real = {
            "own": np.nanmean(L.pinball(y[T], cn[(best, q)]["q"][T])),
            "recentred": np.nanmean(L.pinball(y[T], cn[(f"{best}@centre", q)]["q"][T])),
        }
        cp = {"own": [], "recentred": []}
        for i in range(L.COPIES):
            p = D.cache_dir() / "draws" / f"copy{i}.npy"
            if not p.exists():
                continue
            k, d = L.load_draws(f"copy{i}")
            ix = dict(zip(k["game_id"].to_list(), range(k.height), strict=True))
            d = d[np.array([ix[g] for g in gid])]
            mu, dev = L.summaries(d)[q]
            qq = L.calibrate(season, y, mu, dev)[0]
            cp["own"].append(np.nanmean(L.pinball(y[T], qq[T])))
            qq3 = L.calibrate(season, y, f[f"c0_{q}"].to_numpy(), dev)[0]
            cp["recentred"].append(np.nanmean(L.pinball(y[T], qq3[T])))
        for kind in ("own", "recentred"):
            v = np.array(cp[kind])
            rank = int((v <= real[kind]).sum()) + 1
            lines.append(
                f"   {q} ({kind} centre): real {real[kind]:.3f}; copies {v.min():.3f} to {v.max():.3f} (mean {v.mean():.3f}); the real one ranks {rank} of {len(v) + 1}; beats all: {bool((v > real[kind]).all())}"
            )
            ver[f"{q}_{kind}"] = {
                "real": float(real[kind]),
                "copies_min": float(v.min()),
                "copies_mean": float(v.mean()),
                "beats_all": bool((v > real[kind]).all()),
            }
    _write("copies.txt", lines)
    (OUT / "copies.json").write_text(json.dumps(ver, indent=1), encoding="utf-8")
    return ver


# ---------------------------------------------------------------- B7: the chances margin
def chances() -> dict:
    """Each drive's expected points at its start (a table by 5-yard start bins, fit on earlier seasons), summed,
    team minus opponent; its last 8 (pulled by 4 games) against the real margin's on next game's home margin,
    walk-forward lines, and beside Elo. Squared error; gains in % with season-week intervals."""
    dr = D.load("drives").filter(c("start").is_not_null())
    dr = dr.with_columns(sb=(c("start") // 5).clip(0, 19))
    parts = []
    for s in range(D.FIRST, D.LAST + 1):
        past = [x for x in range(D.FIRST, s)] or [D.FIRST, D.FIRST + 1]
        tab = dr.filter(c("season").is_in(past)).group_by("sb").agg(ep=c("real").mean())
        parts.append(dr.filter(c("season") == s).join(tab, on="sb", how="left"))
    dr = pl.concat(parts)
    ch = dr.group_by("game_id", "posteam").agg(ch=c("ep").sum())
    g = D.load("games").filter(c("home_score").is_not_null())
    tg = pl.concat([g.select("game_id", "season", "week", "kickoff", team=c("home_team"), opp=c("away_team"), mg=(c("home_score") - c("away_score")).cast(pl.Float64)),
                    g.select("game_id", "season", "week", "kickoff", team=c("away_team"), opp=c("home_team"), mg=(c("away_score") - c("home_score")).cast(pl.Float64))])  # fmt: skip
    tg = tg.join(ch.rename({"posteam": "team"}), on=["game_id", "team"], how="left").join(
        ch.rename({"posteam": "opp", "ch": "och"}), on=["game_id", "opp"], how="left"
    )
    tg = tg.with_columns(cm=c("ch") - c("och")).sort("team", "kickoff")
    tg = tg.with_columns(L._last8(tg, "mg", 4.0), L._last8(tg, "cm", 4.0))
    f = L.frame().select(
        "game_id", "season", "week", "margin", "home_team", "away_team", elo=c("elo_margin_mean")
    )
    f = f.join(
        tg.select("game_id", "team", h_mg=c("mg8"), h_cm=c("cm8")),
        left_on=["game_id", "home_team"],
        right_on=["game_id", "team"],
    )
    f = f.join(
        tg.select("game_id", "team", a_mg=c("mg8"), a_cm=c("cm8")),
        left_on=["game_id", "away_team"],
        right_on=["game_id", "team"],
    )
    f = f.with_columns(d_mg=c("h_mg") - c("a_mg"), d_cm=c("h_cm") - c("a_cm")).filter(
        c("season") >= 2008, c("d_mg").is_not_null(), c("d_cm").is_not_null()
    )
    s = f["season"].to_numpy()
    y = f["margin"].to_numpy()

    def walk(cols, rows=None):
        X = np.column_stack(
            [np.ones(f.height)] + [f[x].fill_null(np.nan).to_numpy().astype(float) for x in cols]
        )
        p = np.full(f.height, np.nan)
        ok = np.isfinite(X).all(1)
        for t in np.unique(s):
            tr = (s < t) & ok
            if tr.sum() < 200:
                continue
            b, *_ = np.linalg.lstsq(X[tr], y[tr], rcond=None)
            m = (s == t) & ok
            p[m] = X[m] @ b
        return (y - p) ** 2

    blocks = (f["season"] * 100 + f["week"]).to_numpy()
    e_mg, e_cm, e_both = walk(["d_mg"]), walk(["d_cm"]), walk(["d_mg", "d_cm"])
    e_elo, e_elo_cm = walk(["elo"]), walk(["elo", "d_cm"])
    T = np.isin(s, L.TEST)
    Ea = np.isin(s, (2010, 2011, 2012, 2013, 2014, 2015))
    ver, lines = (
        {},
        [
            "B7, the chances margin: each drive's expected points at its start (by 5-yard start bins, fit on earlier seasons), team minus opponent, its last 8 (pulled by 4 games); next game's home margin, walk-forward lines; squared error, gains in % (90% from season-weeks). Test 2016-2024; earlier 2010-2015 (the lines need 2 seasons)."
        ],
    )
    for nm, a, b, _m in (
        ("the chances margin against the real margin", e_cm, e_mg, None),
        ("the chances margin beside the real margin", e_both, e_mg, None),
        ("the chances margin beside Elo", e_elo_cm, e_elo, "elo"),
    ):
        for wn, W in (("test", T), ("earlier", Ea)):
            ok = W & np.isfinite(a) & np.isfinite(b)
            if ok.sum() < 100:
                continue
            gg = L.gain(a[ok], b[ok], blocks[ok])
            lines.append(f"   {nm} ({wn}): {_fmt(gg)} {L.verdict(gg)}")
            ver[f"{nm}_{wn}"] = gg
    rows = []
    for nm, a, b in (
        ("chances_vs_real", e_cm, e_mg),
        ("chances_beside_real", e_both, e_mg),
        ("chances_beside_elo", e_elo_cm, e_elo),
    ):
        for t in range(2010, 2025):
            m = (s == t) & np.isfinite(a) & np.isfinite(b)
            if m.sum():
                rows.append(
                    {
                        "input": nm,
                        "season": t,
                        "games": int(m.sum()),
                        "gain_pct": round(100 * (1 - a[m].sum() / b[m].sum()), 3),
                    }
                )
    pl.DataFrame(rows).write_csv(OUT / "chances_gains_by_season.csv")
    r_ = float(np.corrcoef(f["d_mg"].to_numpy(), f["d_cm"].to_numpy())[0, 1])
    lines.append(f"   r of the two last-8 inputs: {r_:.2f}")
    _write("chances.txt", lines)
    return ver
