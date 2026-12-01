"""dline-play's reports (BRIEF.md, "The build"; decision 0065). Each writes `projects/dline-play/build/<name>.txt`
and adds its verdicts to `verdicts.json`; every tested input's gain per test season goes to
`gains_by_season.csv` (W13).

The rows are game-offense pairs read from the defense's side; intervals resample the **defense's**
team-seasons; the copies shuffle the defense's columns among defenses in the same season-week.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

from pcf.experts.dline_play import common as K
from pcf.experts.dline_play import ladder as L

c = pl.col
TEST = tuple(range(2018, 2025))
TEST_PFR = tuple(range(2019, 2025))
EARLIER = tuple(range(2008, 2016))


def _head(out: K.Report, title: str) -> None:
    out(f"# {title}", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "")


def _end(out: K.Report) -> None:
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    K.write_gains()


def _r(x, y, w=None) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    w = np.ones(len(x)) if w is None else np.asarray(w, float)
    ok = np.isfinite(x) & np.isfinite(y) & (w > 0)
    x, y, w = x[ok], y[ok], w[ok]
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    return float(np.average((x - mx) * (y - my), weights=w) / np.sqrt(np.average((x - mx) ** 2, weights=w) * np.average((y - my) ** 2, weights=w)))


def _boot_r(ids, x, y, w, draws: int = 1000) -> tuple[float, float]:
    ids, x, y, w = (np.asarray(a) for a in (ids, x, y, w))
    u, inv = np.unique(ids, return_inverse=True)
    rows = [np.flatnonzero(inv == i) for i in range(len(u))]
    rng = np.random.default_rng(7)
    rs = []
    for _ in range(draws):
        pick = np.concatenate([rows[i] for i in rng.integers(0, len(u), len(u))])
        rs.append(_r(x[pick], y[pick], w[pick]))
    return tuple(np.percentile(rs, [5, 95]))


def g_all() -> pl.DataFrame:
    return L.features().with_columns(
        c("d_pf").fill_null(0.0), c("o_pf").fill_null(0.0), c("prior_p").fill_null(0.0), c("prior_st").fill_null(0.0),
        c("prior_tb").fill_null(0.0), c("prior_sk").fill_null(0.0), early=(c("week") <= 4).cast(pl.Float64),
    )  # fmt: skip


# ---------------------------------------------------------------- the stand-in
def standin() -> dict:
    """B3: per defense team-season, sacks and hits over expected allowed (the offense's habit out)
    against participation's pressure over expected allowed (the same, `fpoe`), 2016-2024; and per
    team-game."""
    out = K.Report("standin")
    _head(out, "dline-play: the live stand-in (sacks and QB hits) against participation's pressure, the defense's side")
    g = g_all().filter(c("season") >= 2016, c("pn") > 0)
    g = g.with_columns(sh_d=(c("sh_res_t") / c("n")) - (c("sh_res_t").sum().over("team", "season") - c("sh_res_t")) / (c("n").sum().over("team", "season") - c("n")))
    s = g.group_by("dft", "season").agg(a=(c("sh_d") * c("n")).sum() / c("n").sum(), b=(c("fpoe") * c("pn")).sum() / c("pn").sum(), w=c("pn").sum())
    s = s.with_columns(ts=c("dft") + c("season").cast(pl.Utf8))
    r_s = _r(s["a"], s["b"])
    lo, hi = _boot_r(s["ts"], s["a"], s["b"], np.ones(s.height))
    r_g = _r(g["sh_d"], g["fpoe"], g["pn"])
    out("| Level | r | 90% interval | Rows |", "|---|---|---|---|",
        f"| Defense team-season | {r_s:.2f} | {lo:.2f} to {hi:.2f} | {s.height} |",
        f"| Defense team-game (dropback-weighted) | {r_g:.2f} | | {g.height:,} |")  # fmt: skip
    res = {"r_season": r_s, "r_season_lo": lo, "r_season_hi": hi, "r_game": r_g, "B3_held": r_s >= 0.7}
    K.save_verdicts({"standin": res})
    _end(out)
    return res


# ---------------------------------------------------------------- pass rush, next game
def pass_rush() -> dict:
    out = K.Report("pass")
    _head(out, "dline-play: the pass rush, next game's pressure over expected (the matchup), test 2018-2024")
    g = g_all().filter(c("season") >= 2016, c("pn") > 0)
    y, w, res = "pr_oe", "pn", {}
    f0 = K.walk(g, [], y, w)
    fo = K.walk(g, ["o_sh"], y, w)
    f1 = K.walk(g, ["o_sh", "d_sh"], y, w)
    out("## Rung 1, the matchup (sacks and hits)", "")
    res["rung1_vs_0"] = K.compare(out, g, y, w, f0, f1, "rung 1 (offense + defense) vs rung 0 (the league's rate)", "pressure", "next game", TEST)
    res["offense_vs_0"] = K.compare(out, g, y, w, f0, fo, "the offense's side alone vs rung 0", "pressure", "next game", TEST)
    res["B1"] = K.bar(out, g, ["o_sh"], ["d_sh"], y, w, "B1: the defense's side beside the offense's (copies shuffle the defense)", TEST, "pressure", "next game")
    fr = K.walk(g, ["o_sh", "draw_sh"], y, w)
    res["I260"] = K.compare(out, g, y, w, fr, f1, "I260: the adjusted defense effect vs the raw last 8 (both beside the offense)", "pressure", "next game", TEST)
    res["raw_vs_offense"] = K.compare(out, g, y, w, fo, fr, "the raw last 8 beside the offense (reading)", "pressure", "next game", TEST)
    out("", "## Rung 1b, PFR's pressures (2019-2024)", "")
    gp = g.filter(c("season") >= 2018)
    f1p = K.walk(gp, ["o_sh", "d_sh"], y, w)
    res["B13"] = K.compare(out, gp, y, w, f1p, K.walk(gp, ["o_sh", "d_sh", "d_pf"], y, w), "B13: + the defense's PFR pressures vs rung 1", "pressure", "next game", TEST_PFR)
    res["pfr_both"] = K.compare(out, gp, y, w, f1p, K.walk(gp, ["o_sh", "d_sh", "o_pf", "d_pf"], y, w), "+ both sides' PFR pressures vs rung 1 (reading)", "pressure", "next game", TEST_PFR)
    out("", "## Rung 2, last season's retrospective rating", "")
    f2 = K.walk(g, ["o_sh", "d_sh", "prior_p"], y, w)
    res["rung2"] = K.compare(out, g, y, w, f1, f2, "rung 2 (+ last season's rating) vs rung 1, all weeks", "pressure", "next game", TEST)
    ge = g.filter(c("week") <= 4)
    m = (g["week"] <= 4).to_numpy()
    res["B4"] = K.compare(out, ge, y, w, f1[m], f2[m], "B4: rung 2 vs rung 1, weeks 1-4 (the same fit)", "pressure", "next game, weeks 1-4", TEST)
    f2tb = K.walk(g, ["o_sh", "d_sh", "prior_tb", "prior_sk"], y, w)
    res["B21"] = K.compare(out, g, y, w, f2, f2tb, "B21: H156's time-binned prior (+ sacks) vs the plain prior", "pressure", "next game", TEST)
    ship2 = K.clear(res["rung2"])
    below_cols = ["o_sh", "d_sh", "prior_p"] if ship2 else ["o_sh", "d_sh"]
    out("", f"  Rung 2 {'ships' if ship2 else 'ties: rung 1 stays (rule k)'}; rung 3 is tested beside {below_cols}.", "")
    out("## Rung 3, the expected front (2019-2024)", "")
    g3 = g.filter(c("season") >= 2018).with_columns(c("ravg").fill_null(c("ravg").median()), c("star_out").fill_null(0.0),
                                                     *[c(f"rpow_{int(p)}").fill_null(c(f"rpow_{int(p)}").median()) for p in L.POWERS])  # fmt: skip
    fb3 = K.walk(g3, below_cols, y, w)
    f3 = K.walk(g3, [*below_cols, "ravg", "star_out"], y, w)
    res["B5"] = K.compare(out, g3, y, w, fb3, f3, "B5: rung 3 (+ the rushers' average and the star out) vs the rung below", "pressure", "next game", TEST_PFR)
    fa = K.walk(g3, [*below_cols, "ravg"], y, w)
    res["ravg_alone"] = K.compare(out, g3, y, w, fb3, fa, "+ the rushers' average alone (reading)", "pressure", "next game", TEST_PFR)
    res["I261"] = K.compare(out, g3, y, w, fa, f3, "I261: + the star out beside the rushers' average", "pressure", "next game", TEST_PFR)
    # the power mean: p picked each target season by earlier seasons' walked error (B6)
    cand = {1: fa} | {int(p): K.walk(g3, [*below_cols, f"rpow_{int(p)}"], y, w) for p in L.POWERS}
    yv, wv, sv = g3[y].to_numpy(), g3["pn"].cast(pl.Float64).to_numpy(), g3["season"].to_numpy()
    fp, picks = np.full(len(yv), np.nan), {}
    for t in TEST_PFR:
        prev = np.isin(sv, [s for s in TEST_PFR if s < t]) if t > TEST_PFR[0] else (sv == t - 1)
        errs = {p: np.nansum(wv[prev] * (yv[prev] - f[prev]) ** 2) for p, f in cand.items()}
        pbest = min(errs, key=errs.get)
        picks[t] = pbest
        fp[sv == t] = cand[pbest][sv == t]
    out(f"  the power mean's p by target season: {picks}")
    res["B6"] = K.compare(out, g3, y, w, fa, fp, "B6: the power mean (p fit) vs the plain average", "pressure", "next game", TEST_PFR)
    ship3 = K.clear(res["B5"])
    out("", "## Rung 4, the offense's side from line-play's and qb-talent's histories (2018-2024)", "")
    g4 = g.filter(c("lp_press").is_not_null(), c("qb_tal").is_not_null())
    own = below_cols
    f4b = K.walk(g4, own, y, w)
    rep = ["lp_press", "qb_tal", *[x for x in own if x != "o_sh"]]
    res["B7"] = K.compare(out, g4, y, w, f4b, K.walk(g4, rep, y, w), "B7: line-play's pressure_next_game + qb-talent's talent in place of the offense's own effect", "pressure", "next game", TEST)
    res["rung4_lp_only"] = K.compare(out, g4, y, w, f4b, K.walk(g4, ["lp_press", *[x for x in own if x != "o_sh"]], y, w),
                                     "line-play's pressure_next_game alone in place of the offense's effect (reading)", "pressure", "next game", TEST)  # fmt: skip
    res["rung4_beside"] = K.compare(out, g4, y, w, f4b, K.walk(g4, [*own, "lp_press", "qb_tal"], y, w), "the two histories beside the offense's own effect (reading)", "pressure", "next game", TEST)
    ship4 = K.clear(res["B7"])
    res["B22_trees_run"] = bool(ship3 or ship4)
    out("", f"  Rung 3 {'clears' if ship3 else 'does not clear'}; rung 4 {'clears' if ship4 else 'does not clear'}; trees {'run' if ship3 or ship4 else 'not run (the ladder stops)'}.")
    out("", "## The front's own pass rating, rest of season (`fpoe_rest`, the offense's habit out)", "")
    res["B14"] = K.bar(out, g, [], ["d_sh"], "fpoe_rest", "rpn", "B14: the defense's effect vs the league average, rest of season", TEST, "front pressure", "rest of season")
    res["rest_prior"] = K.compare(out, g, "fpoe_rest", "rpn", K.walk(g, ["d_sh"], "fpoe_rest", "rpn"), K.walk(g, ["d_sh", "prior_p"], "fpoe_rest", "rpn"),
                                  "+ last season's rating, rest of season (reading)", "front pressure", "rest of season", TEST)  # fmt: skip
    res["front_next"] = K.bar(out, g, [], ["d_sh"], "fpoe", "pn", "the front's own rating on next game's front pressure (the offense's habit out)", TEST, "front pressure", "next game")
    res["ships"] = {"rung2": ship2, "rung3": ship3, "rung4": ship4}
    K.save_verdicts({"pass": {k: ({a: b for a, b in v.items() if a != "per_season"} if isinstance(v, dict) else v) for k, v in res.items()}})
    _end(out)
    return res


# ---------------------------------------------------------------- run defense
def run_defense() -> dict:
    out = K.Report("run")
    _head(out, "dline-play: run defense, next game's stuffs a designed run (the matchup), test 2018-2024")
    g = g_all().filter(c("r") > 0)
    y, w, res = "st_t", "r", {}
    f0, fo, f1 = K.walk(g, [], y, w), K.walk(g, ["o_st"], y, w), K.walk(g, ["o_st", "d_st"], y, w)
    res["rung1_vs_0"] = K.compare(out, g, y, w, f0, f1, "rung 1 (offense + defense) vs rung 0", "stuffs", "next game", TEST)
    res["offense_vs_0"] = K.compare(out, g, y, w, f0, fo, "the offense's side alone vs rung 0", "stuffs", "next game", TEST)
    res["B8"] = K.bar(out, g, ["o_st"], ["d_st"], y, w, "B8: the defense's side beside the offense's", TEST, "stuffs", "next game")
    res["I260_run"] = K.compare(out, g, y, w, K.walk(g, ["o_st", "draw_st"], y, w), f1, "I260 (runs): the adjusted defense effect vs the raw last 8", "stuffs", "next game", TEST)
    f2 = K.walk(g, ["o_st", "d_st", "prior_st"], y, w)
    res["rung2"] = K.compare(out, g, y, w, f1, f2, "rung 2 (+ last season's run rating) vs rung 1", "stuffs", "next game", TEST)
    m = (g["week"] <= 4).to_numpy()
    res["rung2_w14"] = K.compare(out, g.filter(c("week") <= 4), y, w, f1[m], f2[m], "rung 2 vs rung 1, weeks 1-4", "stuffs", "next game, weeks 1-4", TEST)
    out("", "## The front's own run rating, rest of season (`fst_rest`)", "")
    res["B23"] = K.bar(out, g, [], ["d_st"], "fst_rest", "rr", "B23: the defense's stuff effect vs the league average, rest of season", TEST, "front stuffs", "rest of season")
    out("", "## Yards before contact allowed (PFR, 2019-2024)", "")
    gy = g_all().filter(c("season") >= 2018, c("car") > 0, c("yba").is_not_null())
    res["B20"] = K.bar(out, gy, ["o_yb"], ["d_yb"], "yba", "car", "B20: the defense's yards-before-contact effect beside the offense's", TEST_PFR, "yards before contact allowed", "next game")
    out("", "## I32 in part: the pulls, pass against run (dropbacks against designed runs)", "")
    ks = eval((L.D.cache_dir() / "k.txt").read_text(encoding="utf-8"))  # noqa: S307 (our own repr of floats)
    ratio = {t: ks["d_sh"][t] / ks["d_st"][t] for t in ks["d_sh"] if t in ks["d_st"]}
    out("  the defense's pass pull (sacks and hits, dropbacks) over its run pull (stuffs, designed runs), by season fit through: "
        + "; ".join(f"{t} {v:.2f}" for t, v in ratio.items()))  # fmt: skip
    rv = np.array(list(ratio.values()))
    res["B18"] = {"ratio_median": float(np.median(rv)), "held": bool(np.median(rv) >= 1.5 or np.median(rv) <= 1 / 1.5)}
    out(f"  median ratio {np.median(rv):.2f}; I32's pass pull larger than run's: {np.median(rv) > 1}")
    K.save_verdicts({"run": {k: ({a: b for a, b in v.items() if a != "per_season"} if isinstance(v, dict) else v) for k, v in res.items()}})
    _end(out)
    return res


# ---------------------------------------------------------------- sacks
def sacks() -> dict:
    out = K.Report("sacks")
    _head(out, "dline-play: the front's part of the sack, next game's sacks a dropback (the matchup), test 2018-2024")
    g = g_all().filter(c("season") >= 2008)
    y, w, res = "sk_tr", "n", {}
    res["B16"] = K.bar(out, g, ["o_sh", "o_sk"], ["d_sh"], y, w, "B16: the defense's sacks-and-hits effect beside the offense's (its sacks and hits, and its sacks)", TEST, "sacks", "next game")
    res["d_sk"] = K.bar(out, g, ["o_sh", "o_sk"], ["d_sh", "d_sk"], y, w, "+ the defense's own sacks effect too (reading)", TEST, "sacks", "next game")
    res["earlier"] = K.bar(out, g, ["o_sh", "o_sk"], ["d_sh"], y, w, "B16 on 2008-2015 (W14)", EARLIER, "sacks", "next game, earlier")
    K.save_verdicts({"sacks": {k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()}})
    _end(out)
    return res


# ---------------------------------------------------------------- the earlier seasons (W14)
def earlier() -> dict:
    out = K.Report("earlier")
    _head(out, "dline-play: the earlier-seasons check (W14), 2008-2015, on the matchup's sacks and hits and stuffs")
    g = g_all()
    res = {}
    for y, w, keep, test, name in (("sh_t", "n", ["o_sh"], ["d_sh"], "sacks and hits"), ("st_t", "r", ["o_st"], ["d_st"], "stuffs")):
        gg = g.filter(c(w) > 0, c(y).is_not_null())
        f0, f1 = K.walk(gg, [], y, w), K.walk(gg, keep + test, y, w)
        for seasons, tag in ((EARLIER, "2008-2015"), (TEST, "2018-2024")):
            res[f"{name} rung1 {tag}"] = K.compare(out, gg, y, w, f0, f1, f"{name}: rung 1 vs rung 0, {tag}", name, f"next game, {tag}", seasons)
            res[f"{name} defense {tag}"] = K.compare(out, gg, y, w, K.walk(gg, keep, y, w), f1, f"{name}: the defense's side beside the offense's, {tag}", name, f"next game, {tag}", seasons)
    res["B11_reversal"] = any(K.below(v) for k, v in res.items() if "2008-2015" in k)
    out("", f"  A reversal on 2008-2015: {res['B11_reversal']}")
    K.save_verdicts({"earlier": {k: ({a: b for a, b in v.items() if a != "per_season"} if isinstance(v, dict) else v) for k, v in res.items()}})
    _end(out)
    return res


# ---------------------------------------------------------------- next season
def season_pairs() -> pl.DataFrame:
    """Defense team-seasons (x: this season's ratings) and the next season's front rates (y)."""
    g = g_all()
    ks = eval((L.D.cache_dir() / "k.txt").read_text(encoding="utf-8"))  # noqa: S307
    s = g.group_by("dft", "season").agg(fp=(c("fpoe") * c("pn")).sum(), pn=c("pn").sum(), fs=(c("fst") * c("r")).sum(), r=c("r").sum(),
                                        dsh=(c("da_sh")).sum(), n=c("n").sum())  # fmt: skip

    def kk(name):
        return c("season").map_elements(lambda t: ks[name].get(int(t), np.nan), return_dtype=pl.Float64)

    s = s.with_columns(x_p=pl.when(c("pn") > 0).then(c("fp") / (c("pn") + kk("fpoe"))), x_st=c("fs") / (c("r") + kk("fst")),
                       x_sh=c("dsh") / (c("n") + kk("d_sh")))  # fmt: skip
    nxt = s.select("dft", season=c("season") - 1, y_p=pl.when(c("pn") > 0).then(c("fp") / c("pn")), pn1=c("pn"), y_st=c("fs") / c("r"), r1=c("r"))
    p = s.join(nxt, on=["dft", "season"], how="inner").with_columns(target=c("season") + 1)
    return p.with_columns(ts_id=c("dft") + c("target").cast(pl.Utf8), wk=c("target").cast(pl.Utf8))


def next_season() -> dict:
    out = K.Report("next_season")
    _head(out, "dline-play: between seasons, next season's front rates (the offense's habit out)")
    p = season_pairs().rename({"target": "tgt"}).with_columns(season=c("tgt"))
    res = {}
    pp = p.filter(c("y_p").is_not_null(), c("x_p").is_not_null())
    res["B15"] = K.bar(out, pp, [], ["x_p"], "y_p", "pn1", "B15: the retrospective pass rating vs the league average, next season", tuple(range(2019, 2025)), "front pressure", "next season", min_rows=60)
    res["live_pass"] = K.bar(out, pp, [], ["x_sh"], "y_p", "pn1", "the live sacks-and-hits rating alone (reading)", tuple(range(2019, 2025)), "front pressure", "next season", min_rows=60)
    res["live_beside"] = K.bar(out, pp, ["x_p"], ["x_sh"], "y_p", "pn1", "the live rating beside the retrospective one (reading)", tuple(range(2019, 2025)), "front pressure", "next season", min_rows=60)
    pr = p.filter(c("y_st").is_not_null(), c("x_st").is_not_null())
    res["run_next_season"] = K.bar(out, pr, [], ["x_st"], "y_st", "r1", "the run rating vs the league average, next season", tuple(range(2010, 2025)), "front stuffs", "next season", min_rows=60)
    res["run_next_season_test"] = K.bar(out, pr, [], ["x_st"], "y_st", "r1", "the same, 2018-2024", TEST, "front stuffs", "next season, 2018-2024", min_rows=60)
    K.save_verdicts({"next_season": {k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()}})
    _end(out)
    return res
