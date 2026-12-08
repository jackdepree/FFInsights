"""line-play after the CEO's answers (2026-12-01; decision 0064, calls 41-50).

**The line's pass rating, QB-adjusted both ways** (the CEO: "if a quarterback is good at it, it should
not look like the offensive line is good at it. It should look like the quarterback is good at it"):
- the target is the line's own pressure: pressure over expected less the starter's own part
  (`qb_pm`, last season's ridge, I300's), so neither a pressure-prone nor a pressure-avoiding QB
  lands on the line (`poe_q`, `poe_rest_q`);
- the window takes each past game's own starter's part out of that game's sacks and hits
  (`m_shq`), so the QBs behind the line's past games don't land on it either;
- the starter's part is his ridge value as is (scale 1): QBs who changed teams carry it at about 1,
  while for stayers the slope is about 3, because their line came with them (`slopes`, a reading);
- the prior is last season's line pressure with that season's QBs' parts out (`prior_pq`).
`pressure_next_game` (the line and the QB together) stays the combined forecast.

**Fading priors** (the CEO: "ratings should be used as like priors. They should fade in to the first
couple of weeks of the next [season]"): last season's rating times 0.5^(games played this season /
h). h is picked for each target season from {1, 2, 4, 8, 16} games by the earlier test seasons'
walked error, as I301's half-life was.

**The spot-check** of F306 (run blocking forecasting the next game): the pull, the raw window, the
plain target, PFR read a week late, and the seasons.
"""

# ruff: noqa: E501

from __future__ import annotations

import json
from datetime import datetime, timedelta

import numpy as np
import polars as pl

from pcf.experts.line_play import common as K
from pcf.experts.line_play import frame as F
from pcf.experts.line_play import ladder as L
from pcf.experts.line_play import ridge as RG

c = pl.col
HALF = (1.0, 2.0, 4.0, 8.0, 16.0)
# the run prior's fade, capped at 4 games (a quarter by week 9, under 6% by week 17), was tried at the CEO's ask
# after the merge (decision 0064, call 55) and lost; the CEO then chose full weight (call 58). RUN_FADE switches it on.
RUN_HALF = (1.0, 2.0, 4.0)
RUN_FADE = False
LINE_Q = ["m_shq"]
SCALE = 1.0  # the starter's part in the ridge's own units (decision 0064, call 42)


def _stamp(out: K.Report, title: str) -> None:
    out(f"# {title}", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "")


def _within(df: pl.DataFrame, y: str, x: str, w: str) -> float:
    """The slope of `y` on `x` within team-seasons (both demeaned by team-season, weighted by `w`):
    it reads only QB changes inside a season, when the line is roughly the same."""
    d = df.filter(c(y).is_finite(), c(x).is_finite(), c(w) > 0).with_columns(
        yd=c(y) - (c(y) * c(w)).sum().over("team", "season") / c(w).sum().over("team", "season"),
        xd=c(x) - (c(x) * c(w)).sum().over("team", "season") / c(w).sum().over("team", "season"),
    )
    wv, xv, yv = d[w].to_numpy(), d["xd"].to_numpy(), d["yd"].to_numpy()
    return float(np.sum(wv * xv * yv) / np.sum(wv * xv * xv)) if d.height else 0.0


def _between(df: pl.DataFrame, y: str, x: str, w: str) -> float:
    """The weighted slope of `y` on `x` across team-games, with an intercept."""
    d = df.filter(c(y).is_finite(), c(x).is_finite(), c(w) > 0)
    if d.height < K.MIN_FIT:
        return 0.0
    X = np.column_stack([np.ones(d.height), d[x].to_numpy()])
    W, Y = d[w].to_numpy(), d[y].to_numpy()
    return float(np.linalg.solve(X.T @ (X * W[:, None]), X.T @ (W * Y))[1])


def slopes(g: pl.DataFrame) -> dict[str, float]:
    """A reading behind the QB adjustment's scale (decision 0064, call 42): how much a starter's
    ridge value from last season (`qb_now`) moves a game's pressure and sacks and hits, across
    team-games 2017-2024, for QBs who changed teams (their line is new, so the slope is his alone),
    for stayers (his line came with him) and within team-seasons (QB changes inside a season)."""
    g = g.filter(c("qb_known"), c("season") >= 2017).with_columns(shr=c("sh_adj") / c("n"))
    home = (g.group_by("qb_id", "season", "team").agg(k=pl.len()).sort("k", descending=True)
            .group_by("qb_id", "season").agg(c("team").first().alias("last_team")))  # fmt: skip
    g = g.join(
        home.with_columns(season=c("season") + 1), on=["qb_id", "season"], how="left"
    ).with_columns(mover=c("last_team").is_not_null() & (c("last_team") != c("team")))
    out = {}
    for y, w, tag in (("poe", "pn", "pressure"), ("shr", "n", "sacks and hits")):
        out[f"{tag}: movers"] = _between(g.filter(c("mover")), y, "qb_now", w)
        out[f"{tag}: stayers"] = _between(g.filter(~c("mover")), y, "qb_now", w)
        out[f"{tag}: within team-seasons"] = _within(g, y, "qb_now", w)
    out["mover team-games"] = float(g.filter(c("mover")).height)
    return out


def columns(g: pl.DataFrame | None = None) -> pl.DataFrame:
    """The features plus the QB adjustment's columns and games played this season. Every input is
    known before the row's kickoff: `qb_pm` is last season's ridge; gamma is fit on earlier
    seasons; the window reads the previous 8 games known before the kickoff; games played is the
    schedule."""
    g = (L.features() if g is None else g).sort("kickoff", "team")
    v = RG.values().filter(c("qb"))
    g = g.join(
        v.select(qb_id="pid", season=c("season") + 1, qb_known=pl.lit(True)),
        on=["qb_id", "season"],
        how="left",
    )
    g = g.with_columns(c("qb_known").fill_null(False), qb_now=c("qb_pm") / 100,
                       gp=pl.int_range(pl.len()).over("team", "season").cast(pl.Float64))  # fmt: skip
    # the scale: the ridge's own units (a mover's value carries at about 1; `slopes` reads it), so no fit
    g = g.with_columns(gamma=pl.lit(SCALE), delta=pl.lit(SCALE))
    # the inputs: every past game's sacks and hits with its own starter's part out (that game's gamma)
    g = g.with_columns(sh_adjq=c("sh_adj").fill_null(0.0) - c("n") * c("gamma") * c("qb_now"))
    w = F.prior_window(
        g.select("team", "game_id", "kickoff", "db_known", "sh_adjq", nq="n"),
        "team",
        ["sh_adjq", "nq"],
        "db_known",
    )
    g = g.join(
        w.select("team", "game_id", "sh_adjq_p8", "nq_p8"), on=["team", "game_id"], how="left"
    )
    g = g.with_columns(m_shq=c("sh_adjq_p8") / (c("nq_p8") + c("k_sh")))
    # the targets: the line's own pressure, the starter's part out (next game; the rest of the season)
    g = g.with_columns(
        poe_q=c("poe") - c("delta") * c("qb_now"),
        rq=(c("delta") * c("qb_now") * c("pn"))
        .reverse()
        .cum_sum()
        .reverse()
        .over("team", "season"),
    ).with_columns(poe_rest_q=c("poe_rest") - c("rq") / c("rpn"))
    # the prior: last season's line pressure with that season's QBs' parts out (that season's ridge, its delta)
    vs = v.select(qb_id="pid", season="season", pm_same="pm")
    ts = (
        g.join(vs, on=["qb_id", "season"], how="left")
        .group_by("team", "season")
        .agg(
            ps=c("poe_sum").sum(),
            pn_s=c("pn").sum(),
            qs=(c("delta") * c("pm_same").fill_null(0.0) / 100 * c("pn")).sum(),
            has=c("pm_same").is_not_null().any(),
        )  # fmt: skip
    )
    ks = eval((F.D.cache_dir() / "k.txt").read_text(encoding="utf-8"))  # noqa: S307 (our own repr of floats)
    ts = ts.with_columns(
        prior_pq=pl.when((c("pn_s") > 0) & c("has")).then(
            (c("ps") - c("qs")) / (c("pn_s") + c("season").map_elements(lambda t: ks["poe"].get(int(t), np.nan), return_dtype=pl.Float64))
        )
    )  # fmt: skip
    g = g.join(
        ts.select("team", season=c("season") + 1, prior_pq="prior_pq"),
        on=["team", "season"],
        how="left",
    )
    for h in HALF:
        f = 0.5 ** (c("gp") / h)
        g = g.with_columns(
            (c("prior_pq") * f).alias(f"fpq_{int(h)}"), (c("prior_yb") * f).alias(f"fyb_{int(h)}")
        )
    return g


def fade_pick(
    g: pl.DataFrame, base: list[str], prior: str, y: str, w: str, halves: tuple = HALF
) -> tuple[np.ndarray, dict]:
    """The fading prior's walked forecast: for each target season, the half-life (from `halves`) whose
    walk did best on the earlier test seasons (the first season with a forecast uses the longest)."""
    fcs = {h: L.walk(g, [*base, f"{prior}_{int(h)}"], y, w) for h in halves}
    yv, wv, tg = g[y].to_numpy(), g[w].cast(pl.Float64).to_numpy(), g["season"].to_numpy()
    pick, chosen = np.full(len(yv), np.nan), {}
    for t in np.unique(tg):
        err = {}
        for h, f in fcs.items():
            tr = (tg < t) & np.isfinite(f) & np.isfinite(yv) & (wv > 0)
            if tr.sum() >= K.MIN_FIT:
                err[h] = float(np.sum(wv[tr] * (yv[tr] - f[tr]) ** 2) / np.sum(wv[tr]))
        h = min(err, key=err.get) if len(err) == len(fcs) else max(halves)
        if np.isfinite(fcs[h][tg == t]).any():
            chosen[int(t)] = h
        pick[tg == t] = fcs[h][tg == t]
    return pick, chosen


def _sd(g, y, w, fc):
    return K.range_sd(
        g[y].to_numpy(),
        fc,
        g[w].cast(pl.Float64).to_numpy(),
        g[w].cast(pl.Float64).to_numpy(),
        g["season"].to_numpy(),
    )


def _table(g, fc, y, w, name) -> pl.DataFrame:
    return g.select("game_id", "team").with_columns(
        pl.Series(f"{name}_mean", fc), pl.Series(f"{name}_sd", _sd(g, y, w, fc))
    )


def _week14(g, w):
    return g.with_columns(**{w: pl.when(c("week") <= 4).then(c(w)).otherwise(0.0)})


# ---------------------------------------------------------------- the QB-adjusted pass rating
def qb_line() -> dict:
    out = K.Report("qb_adjusted")
    _stamp(
        out,
        "line-play: the line's pass rating with the starter's own part out, both ways (the CEO, 2026-12-01)",
    )
    g = columns().filter(c("season") >= 2016)
    res: dict = {}
    y, w = "poe_q", "pn"
    f0 = L.walk(g, [], y, w)
    out(
        "## Next game, the line's own pressure (`poe_q` = poe less the starter's part), 2018-2024",
        "",
    )
    fs, fq = L.walk(g, ["m_sh"], y, w), L.walk(g, LINE_Q, y, w)
    res["r1_vs0"] = L.compare(
        out,
        g,
        y,
        w,
        f0,
        fs,
        "the line's window alone vs the league average",
        "pass q",
        "next game",
        L.TEST,
    )
    res["C1"] = L.compare(
        out,
        g,
        y,
        w,
        fs,
        fq,
        "C1: the window with each past game's starter's part out (m_shq) vs the plain window (m_sh)",
        "pass q",
        "next game",
        L.TEST,
    )
    res["C2"] = L.copies(
        out, g, LINE_Q, y, w, f0, "C2: the QB-adjusted rating (m_shq) against 19 copies", L.TEST
    )
    ship = (
        LINE_Q if res["C1"]["verdict"] != "below" else ["m_sh"]
    )  # the CEO's call: adjusted unless it loses
    if ship != LINE_Q:
        res["C2_ship"] = L.copies(
            out,
            g,
            ship,
            y,
            w,
            f0,
            f"the shipped rating ({' + '.join(ship)}, fit on the line's own pressure) against 19 copies",
            L.TEST,
        )
    # how much the rating moves with the starter, old and new (C3)
    m = np.isin(g["season"].to_numpy(), L.TEST) & np.isfinite(fq) & np.isfinite(fs)
    old = L.walk(g, ["m_sh"], "poe", "pn")
    q = g["qb_pm"].to_numpy()
    mo = m & np.isfinite(old)
    r_old, r_new = float(np.corrcoef(old[mo], q[mo])[0, 1]), float(np.corrcoef(fq[m], q[m])[0, 1])
    m2 = m & np.isfinite(fs)
    r_ship = float(np.corrcoef(fs[m2], q[m2])[0, 1])
    res["C3"] = {
        "r_old": r_old,
        "r_new": r_new,
        "r_plain_window_on_q": r_ship,
        "held": abs(r_new) <= abs(r_old) / 2,
    }
    out(
        "",
        f"- C3: the rating's correlation with the starter's part (team-games 2018-2024): old rating {r_old:+.3f}; the plain window fit on the line's own pressure {r_ship:+.3f}; the adjusted window {r_new:+.3f}",
    )
    sl = slopes(g)
    out(
        "  the scale behind it, a reading: a starter's ridge value moves a game's rate by (per unit) "
        + "; ".join(f"{k} {v:.2f}" if "games" not in k else f"{k} {v:.0f}" for k, v in sl.items())
    )
    out(
        "  movers carry their value at about 1 (the line is new), stayers at about 3 (the line came with them), so the adjustment takes the ridge's value as is (scale 1)"
    )
    res["slopes"] = sl
    # the old rating on the new target, and the new on the old (readings)
    res["old_on_q"] = L.compare(
        out,
        g,
        y,
        w,
        f0,
        old,
        "reading: the old rating (fit on poe) scored on the line's own pressure",
        "pass q",
        "next game old",
        L.TEST,
    )
    # rest of season
    out("", "## Rest of season, the line's own pressure (`poe_rest_q`)", "")
    y2, w2 = "poe_rest_q", "rpn"
    f02 = L.walk(g, [], y2, w2)
    res["rest_C1"] = L.compare(
        out,
        g,
        y2,
        w2,
        L.walk(g, ["m_sh"], y2, w2),
        L.walk(g, LINE_Q, y2, w2),
        "the adjusted window (m_shq) vs the plain window, rest of season",
        "pass q",
        "rest of season",
        L.TEST,
    )
    res["rest_copies"] = L.copies(
        out,
        g,
        ship,
        y2,
        w2,
        f02,
        f"the QB-adjusted rating ({' + '.join(ship)}) against 19 copies, rest of season",
        L.TEST,
    )
    # the combined forecast stays: a reading only
    res["combined"] = L.compare(out, g, "poe", "pn", L.walk(g, ["m_sh", "qb_pm"], "poe", "pn"), L.walk(g, ["m_shq", "qb_pm"], "poe", "pn"),
                                "reading: pressure_next_game (line + starter) with the adjusted window in place of the plain one", "pass", "next game combined", L.TEST)  # fmt: skip
    out(
        "",
        "Earlier seasons (W14): the starter's part needs participation's ridge (2016 on), so before 2017 every `qb_pm` is 0 and the QB-adjusted rating equals the old one there. The old rating's earlier-seasons check (F308: +5.2% on 2008-2015) is the only one possible.",
    )
    out(
        "",
        f"**Ships:** line_pass = {' + '.join(ship)} on the line's own pressure",
        f"Ended {datetime.now():%Y-%m-%d %H:%M} local.",
    )
    out.save()
    L.write_gains()
    K.save_verdicts(
        {
            "qb_adjusted": {
                k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()
            },
            "qb_ship": ship,
        }
    )
    return res


# ---------------------------------------------------------------- fading priors
def fading() -> dict:
    out = K.Report("fading_prior")
    _stamp(
        out,
        "line-play: last season's ratings as priors that fade over the first weeks (the CEO, 2026-12-01)",
    )
    res: dict = {}
    g = columns().filter(c("season") >= 2016)
    vj = K.report_dir() / "verdicts.json"
    qship = (
        json.loads(vj.read_text(encoding="utf-8")).get("qb_ship", LINE_Q) if vj.exists() else LINE_Q
    )
    tables = []
    for lab, gg, base, prior, const, y, w, yr, wr_, seasons in (
        ("pass (the line's own pressure)", g, qship, "fpq", "prior_pq", "poe_q", "pn", "poe_rest_q", "rpn", L.TEST),
        ("run (yards before contact over expected)", g.filter(c("season") >= 2018, c("yb_oe").is_not_null()), ["m_yb"], "fyb", "prior_yb", "yb_oe", "car", "yb_rest", "rcar", L.TEST_RUN),
    ):  # fmt: skip
        key = lab.split()[0]
        out(f"## {lab}, test seasons {seasons[0]}-{seasons[-1]}", "")
        f1 = L.walk(gg, base, y, w)
        fc = L.walk(gg, [*base, const], y, w)
        halves = HALF if key == "pass" else RUN_HALF
        if key == "run":
            out(
                "  The run prior's fade, half-life capped at 4 games, tried at the CEO's ask; it ships only with RUN_FADE on (off: the CEO chose full weight, call 58)."
            )
            fu, cu = fade_pick(gg, base, prior, y, w)
            res["run|uncapped_vs_const"] = L.compare(
                out,
                gg,
                y,
                w,
                fc,
                fu,
                "the uncapped fade (half-lives to 16 games) vs the constant prior",
                key,
                "next game uncapped vs const",
                seasons,
            )
            out(f"  (uncapped half-life picked: {cu})")
        ff, chosen = fade_pick(gg, base, prior, y, w, halves)
        out(f"  half-life picked for each target season (games played this season): {chosen}")
        res[f"{key}|fade_vs_r1"] = L.compare(
            out,
            gg,
            y,
            w,
            f1,
            ff,
            "the fading prior vs no prior (rung 1)",
            key,
            "next game fade",
            seasons,
        )
        res[f"{key}|const_vs_r1"] = L.compare(
            out,
            gg,
            y,
            w,
            f1,
            fc,
            "the constant prior vs no prior (rung 1)",
            key,
            "next game const",
            seasons,
        )
        res[f"{key}|fade_vs_const"] = L.compare(
            out,
            gg,
            y,
            w,
            fc,
            ff,
            "the fading prior vs the constant prior",
            key,
            "next game fade vs const",
            seasons,
        )
        wk = _week14(gg, w)
        res[f"{key}|fade_w14"] = L.compare(
            out,
            wk,
            y,
            w,
            f1,
            ff,
            "  weeks 1-4 only: the fading prior vs no prior",
            key,
            "next game fade w1-4",
            seasons,
        )
        res[f"{key}|chosen"] = {str(k): v for k, v in chosen.items()}
        # rest of season: the same half-life per season (picked on next game), against rung 1 and the constant
        fhr = {h: L.walk(gg, [*base, f"{prior}_{int(h)}"], yr, wr_) for h in HALF}
        tg = gg["season"].to_numpy()
        frr = np.full(gg.height, np.nan)
        for t, h in chosen.items():
            frr[tg == t] = fhr[h][tg == t]
        f1r, fcr = L.walk(gg, base, yr, wr_), L.walk(gg, [*base, const], yr, wr_)
        res[f"{key}|rest_fade_vs_r1"] = L.compare(
            out,
            gg,
            yr,
            wr_,
            f1r,
            frr,
            "rest of season: the fading prior vs no prior",
            key,
            "rest fade",
            seasons,
        )
        res[f"{key}|rest_fade_vs_const"] = L.compare(
            out,
            gg,
            yr,
            wr_,
            fcr,
            frr,
            "rest of season: the fading prior vs the constant prior",
            key,
            "rest fade vs const",
            seasons,
        )
        # what ships (the CEO's rule: the prior fades in unless it loses; runs fade anyway, the CEO's call)
        nxt = (
            (ff, "fade")
            if (key == "run" and RUN_FADE)
            or res[f"{key}|fade_vs_r1"]["verdict"] != "below"
            and res[f"{key}|fade_vs_const"]["verdict"] != "below"
            else (
                (fc, "constant")
                if res[f"{key}|const_vs_r1"]["verdict"] == "clears"
                else (f1, "none")
            )
        )
        res[f"{key}|rest_const_vs_r1"] = L.compare(
            out,
            gg,
            yr,
            wr_,
            f1r,
            fcr,
            "rest of season: the constant prior vs no prior",
            key,
            "rest const",
            seasons,
        )
        rst = (
            (frr, "fade")
            if (key == "run" and RUN_FADE)
            or res[f"{key}|rest_fade_vs_r1"]["verdict"] != "below"
            and res[f"{key}|rest_fade_vs_const"]["verdict"] != "below"
            else (
                (fcr, "constant")
                if res[f"{key}|rest_const_vs_r1"]["verdict"] == "clears"
                else (f1r, "none")
            )
        )
        res[f"{key}|ship"] = {"next": nxt[1], "rest": rst[1]}
        out("", f"**Ships ({key}):** next game, prior {nxt[1]}; rest of season, prior {rst[1]}", "")
        name = "pass" if key == "pass" else "run"
        tables.append(
            _table(gg, nxt[0], y, w, f"{name}_next").join(
                _table(gg, rst[0], yr, wr_, f"{name}_rest"), on=["game_id", "team"]
            )
        )
    pl.concat([tables[0], tables[1]], how="diagonal_relaxed").group_by("game_id", "team").agg(
        pl.all().drop_nulls().first()
    ).write_parquet(F.D.cache_dir() / "forecast_ceo.parquet")
    # the copies for the shipped forms
    out("## The expert's bar for the shipped forms (19 copies)", "")
    for key, gg, y, w, seasons in (
        ("pass", g, "poe_q", "pn", L.TEST),
        (
            "run",
            g.filter(c("season") >= 2018, c("yb_oe").is_not_null()),
            "yb_oe",
            "car",
            L.TEST_RUN,
        ),
    ):
        s = res[f"{key}|ship"]["next"]
        base = qship if key == "pass" else ["m_yb"]
        h = 16.0 if s != "fade" else float(np.median(list(res[f"{key}|chosen"].values())))
        cols = base + (
            [f"{'fpq' if key == 'pass' else 'fyb'}_{int(h)}"]
            if s == "fade"
            else [("prior_pq" if key == "pass" else "prior_yb")]
            if s == "constant"
            else []
        )
        res[f"{key}|copies"] = L.copies(
            out,
            gg,
            cols,
            y,
            w,
            L.walk(gg, [], y, w),
            f"{key}, next game ({' + '.join(cols)}; the median half-life)",
            seasons,
        )
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    L.write_gains()
    K.save_verdicts(
        {
            "fading": {
                k: (
                    {a: b for a, b in v.items() if a != "per_season"}
                    if isinstance(v, dict) and "gain" in v
                    else v
                )
                for k, v in res.items()
            }
        }
    )
    return res


# ---------------------------------------------------------------- the shipped forms alone
def shipped(g: pl.DataFrame) -> dict[str, tuple]:
    """The five in-season quantities as they shipped, and nothing else (no comparisons, no
    copies): quantity -> (rows, forecast, target, weight). `g` is `columns()` from 2016. The pass
    rating is `m_sh` with last season's QB-adjusted rating fading in (`fading`'s pick), the run
    rating `m_yb` with last season's at full weight (call 58), and `pressure_next_game` rung 1
    with the starter's part (I300)."""
    nxt, chosen = fade_pick(g, ["m_sh"], "fpq", "poe_q", "pn", HALF)
    walks = {h: L.walk(g, ["m_sh", f"fpq_{int(h)}"], "poe_rest_q", "rpn") for h in HALF}
    tg = g["season"].to_numpy()
    rest = np.full(g.height, np.nan)
    for t, h in chosen.items():
        rest[tg == t] = walks[h][tg == t]
    run = g.filter(c("season") >= 2018, c("yb_oe").is_not_null())
    cols = ["m_yb", "prior_yb"]
    both = L.walk(g, ["m_sh", "qb_pm"], "poe", "pn")
    return {
        "line_pass_next_game": (g, nxt, "poe_q", "pn"),
        "line_pass_rest_of_season": (g, rest, "poe_rest_q", "rpn"),
        "pressure_next_game": (g, both, "poe", "pn"),
        "line_run_next_game": (run, L.walk(run, cols, "yb_oe", "car"), "yb_oe", "car"),
        "line_run_rest_of_season": (run, L.walk(run, cols, "yb_rest", "rcar"), "yb_rest", "rcar"),
    }


# ---------------------------------------------------------------- the between-seasons rating, QB-adjusted
def season_q() -> tuple[pl.DataFrame, pl.DataFrame]:
    """Team-seasons with participation (2016 on): the season's pass rating with its QBs' parts out
    (`x_pq`, pulled by the k known at the season's end; that season's ridge values, scale 1), and
    the pairs with next season's line pressure (`y_pq1`, its own QBs' parts out)."""
    g = columns()
    v = RG.values().filter(c("qb")).select(qb_id="pid", season="season", pm_same="pm")
    ks = eval((F.D.cache_dir() / "k.txt").read_text(encoding="utf-8"))  # noqa: S307 (our own repr of floats)
    kp = c("season").map_elements(lambda t: ks["poe"].get(int(t), np.nan), return_dtype=pl.Float64)
    s = (g.join(v, on=["qb_id", "season"], how="left").group_by("team", "season")
         .agg(ps=c("poe_sum").sum(), pn=c("pn").sum(), qs=(SCALE * c("pm_same").fill_null(0.0) / 100 * c("pn")).sum(), has=c("pm_same").is_not_null().any())
         .filter(c("has"), c("pn") > 0))  # fmt: skip
    s = s.with_columns(
        x_pq=(c("ps") - c("qs")) / (c("pn") + kp),
        y_pq=(c("ps") - c("qs")) / c("pn"),
        x_p=c("ps") / (c("pn") + kp),
    )
    p = s.join(
        s.select("team", season=c("season") - 1, y_pq1="y_pq", pn1="pn"), on=["team", "season"]
    )
    p = p.with_columns(target=c("season") + 1, ts_id=c("team") + c("season").cast(pl.Utf8)).sort(
        "team", "target"
    )
    return s.sort("team", "season"), p


def next_season_q() -> dict:
    out = K.Report("next_season_q")
    _stamp(
        out,
        "line-play: the between-seasons pass rating with the QBs' parts out (next season's line pressure)",
    )
    _, p = season_q()
    q = p.with_columns(season=c("target"), wk=c("target").cast(pl.Utf8))
    seasons = tuple(range(2019, 2025))
    f0 = L.walk(q, [], "y_pq1", "pn1", 30)
    res = {
        "C9": L.copies(
            out,
            q,
            ["x_pq"],
            "y_pq1",
            "pn1",
            f0,
            "C9: the QB-adjusted season rating vs the league average, next season's line pressure",
            seasons,
            min_rows=30,
        )
    }
    res["old_x"] = L.copies(
        out,
        q,
        ["x_p"],
        "y_pq1",
        "pn1",
        f0,
        "reading: the old season rating (QBs in) on the same target",
        seasons,
        min_rows=30,
    )
    res["adj_vs_old"] = L.compare(out, q, "y_pq1", "pn1", L.walk(q, ["x_p"], "y_pq1", "pn1", 30), L.walk(q, ["x_pq"], "y_pq1", "pn1", 30),
                                  "the QB-adjusted season rating vs the old one, next season's line pressure", "pass q", "next season adj vs old", seasons)  # fmt: skip
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    L.write_gains()
    K.save_verdicts(
        {
            "next_season_q": {
                k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()
            }
        }
    )
    return res


# ---------------------------------------------------------------- the spot-check of F306
def spotcheck() -> dict:
    out = K.Report("spotcheck_f306")
    _stamp(out, "line-play: the CEO's spot-check of F306, run blocking forecasting the next game")
    g = L.features().filter(c("season") >= 2018, c("yb_oe").is_not_null())
    y, w, T = "yb_oe", "car", L.TEST_RUN
    res = {}
    f0 = L.walk(g, [], y, w)
    out("## 1. The finding as shipped (rung 2: the live rate + last season's run rating)", "")
    res["shipped"] = L.compare(
        out,
        g,
        y,
        w,
        f0,
        L.walk(g, ["m_yb", "prior_yb"], y, w),
        "rung 2 vs the league average",
        "spot",
        "f306 shipped",
        T,
    )
    res["r1"] = L.compare(
        out,
        g,
        y,
        w,
        f0,
        L.walk(g, ["m_yb"], y, w),
        "rung 1 (the live rate alone) vs the league average",
        "spot",
        "f306 r1",
        T,
    )
    res["prior_only"] = L.compare(
        out,
        g,
        y,
        w,
        f0,
        L.walk(g, ["prior_yb"], y, w),
        "last season's run rating alone vs the league average",
        "spot",
        "f306 prior",
        T,
    )
    out(
        "", "## 2. The pull: does the gain hang on k? (k carries added to the window's carries)", ""
    )
    ks = eval((F.D.cache_dir() / "k.txt").read_text(encoding="utf-8"))  # noqa: S307
    out(
        f"  the fitted k (yards before contact), by season: {', '.join(f'{t}: {v:.0f}' for t, v in sorted(ks['yb'].items()))}"
    )
    for k in (0.0, 100.0, 1000.0):
        gk = g.with_columns(mk=(c("yb_adj_p8") / (c("car_p8") + k)).fill_null(0.0))
        res[f"k{int(k)}"] = L.compare(
            out,
            gk,
            y,
            w,
            f0,
            L.walk(gk, ["mk"], y, w),
            f"rung 1 with k = {int(k)} carries vs the league average",
            "spot",
            f"f306 k{int(k)}",
            T,
        )
    out(
        "",
        "  Why the pull matters little to a straight line: the window's carries vary little between lines (about 200 over 8 games), so k mostly rescales the column; the exploration's near-0 room came from scoring the unpulled rate directly, not from the fit.",
    )
    out(
        "",
        "## 3. The alternatives: the raw window (the defense not taken out) and the plain target",
        "",
    )
    rows = g.select("team", "game_id", "kickoff", "pfr_known", "yb_res", "car").filter(
        c("yb_res").is_not_null()
    )
    wr = F.prior_window(rows, "team", ["yb_res", "car"], "pfr_known", suffix="_r8")
    g2 = g.join(
        wr.select("team", "game_id", "yb_res_r8", "car_r8"), on=["team", "game_id"], how="left"
    ).with_columns(
        m_raw=(c("yb_res_r8") / (c("car_r8") + c("k_yb"))).fill_null(0.0),
        yb_plain=c("ybc") / c("car") - c("yb_mu"),
    )
    res["raw_vs_adj"] = L.compare(
        out,
        g2,
        y,
        w,
        L.walk(g2, ["m_raw"], y, w),
        L.walk(g2, ["m_yb"], y, w),
        "the adjusted window vs the raw window (both alone)",
        "spot",
        "f306 raw",
        T,
    )
    res["raw_vs_adj_r2"] = L.compare(
        out,
        g2,
        y,
        w,
        L.walk(g2, ["m_raw", "prior_yb"], y, w),
        L.walk(g2, ["m_yb", "prior_yb"], y, w),
        "  the same with last season's run rating beside both (rung 2)",
        "spot",
        "f306 raw r2",
        T,
    )
    res["raw_r2_vs0"] = L.compare(
        out,
        g2,
        y,
        w,
        f0,
        L.walk(g2, ["m_raw", "prior_yb"], y, w),
        "  rung 2 with the raw window vs the league average",
        "spot",
        "f306 raw r2 vs0",
        T,
    )
    res["plain"] = L.compare(
        out,
        g2,
        "yb_plain",
        w,
        L.walk(g2, [], "yb_plain", w),
        L.walk(g2, ["m_yb", "prior_yb"], "yb_plain", w),
        "rung 2 on the plain target (the defense's habit left in)",
        "spot",
        "f306 plain",
        T,
    )
    out("", "## 4. What if PFR's numbers arrived a week later than their known-at says? (S2)", "")
    late = rows.with_columns(pfr_known=c("pfr_known") + timedelta(days=7)).rename(
        {"yb_res": "yb_x"}
    )
    late = late.join(g.select("team", "game_id", "yb_adj"), on=["team", "game_id"], how="left")
    wl = F.prior_window(late, "team", ["yb_adj", "car"], "pfr_known", suffix="_l8")
    g3 = g.join(
        wl.select("team", "game_id", "yb_adj_l8", "car_l8"), on=["team", "game_id"], how="left"
    ).with_columns(m_late=(c("yb_adj_l8") / (c("car_l8") + c("k_yb"))).fill_null(0.0))
    res["S2"] = L.compare(
        out,
        g3,
        y,
        w,
        f0,
        L.walk(g3, ["m_late"], y, w),
        "S2: rung 1 with PFR a week late vs the league average",
        "spot",
        "f306 late",
        T,
    )
    res["S2_r2"] = L.compare(
        out,
        g3,
        y,
        w,
        f0,
        L.walk(g3, ["m_late", "prior_yb"], y, w),
        "  rung 2 with PFR a week late vs the league average",
        "spot",
        "f306 late r2",
        T,
    )
    out(
        "",
        "## 5. The rows: the five best and worst run-blocking lines by the shipped forecast, 2024 (weeks 9-18), against what they did",
        "",
    )
    fc = L.walk(g, ["m_yb", "prior_yb"], y, w)
    x = g.with_columns(pl.Series("fc", fc)).filter(c("season") == 2024, c("week") >= 9)
    tm = (
        x.group_by("team")
        .agg(
            fc=(c("fc") * c("car")).sum() / c("car").sum(),
            act=(c("yb_oe") * c("car")).sum() / c("car").sum(),
            car=c("car").sum(),
        )
        .sort("fc")
    )
    out("| Team | Forecast (yards a carry over expected) | Actual | Carries |", "|---|---|---|---|")
    for r in [*tm.head(5).iter_rows(named=True), *tm.tail(5).iter_rows(named=True)]:
        out(f"| {r['team']} | {r['fc']:+.2f} | {r['act']:+.2f} | {r['car']:.0f} |")
    rr = float(np.corrcoef(tm["fc"], tm["act"])[0, 1])
    out("", f"  team-level r between forecast and actual, 2024 weeks 9-18: {rr:.2f} (32 teams)")
    res["team_r_2024"] = rr
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    L.write_gains()
    K.save_verdicts(
        {
            "spotcheck_f306": {
                k: ({a: b for a, b in v.items() if a != "per_season"} if isinstance(v, dict) else v)
                for k, v in res.items()
            }
        }
    )
    return res
