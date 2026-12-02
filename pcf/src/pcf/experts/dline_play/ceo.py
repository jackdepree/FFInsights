"""dline-play after the CEO's answers (2026-12-01; decision 0065, calls 43 on).

- **The opponent adjustment, the CEO's form** (the CEO: "this defensive line is performing way better
  than expected ... that extra 20% would be the adjustment, and that would be its own feature").
  Each past opponent's allowed rate comes from its own previous 8 known games **not against this
  front**, raw (unpulled), as of this kickoff. The front's effect is its residual over its previous
  8 known games less those opponents' allowed rates. Next game's forecast is the next opponent's
  allowed rate (its games not against this front) plus the front's effect, at weight 1
  (`ceo_window`). It is scored unfit (the sum, with only the level walked) and fit by the walk,
  beside the build's adjusted window (`d_*`: each opponent's pulled 16-game habit before that game)
  and the raw window (`draw_*`).
- **Why adjusting ties:** the adjustment's gain split by how lopsided the front's recent schedule
  was, and by weeks.
- **Fading priors** for the front's ratings: last season's rating x 0.5^(games played / h), h picked
  per season on the earlier seasons (line-play's `fade_pick`, decision 0064 call 46).
- **The spot-check of F317** (run defense is the front's).
"""

# ruff: noqa: E501

from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

from pcf.experts.dline_play import common as K
from pcf.experts.dline_play import data as D
from pcf.experts.dline_play import frame as F
from pcf.experts.dline_play import report as R
from pcf.experts.line_play import ceo as LC
from pcf.experts.line_play import data as LD

c = pl.col
HALF = LC.HALF
WIN, LOOK = 8, 12


def _stamp(out: K.Report, title: str) -> None:
    out(f"# {title}", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "")


def _end(out: K.Report, name: str, res: dict) -> None:
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    K.write_gains()
    K.save_verdicts(
        {
            name: {
                k: ({a: b for a, b in v.items() if a != "per_season"} if isinstance(v, dict) else v)
                for k, v in res.items()
            }
        }
    )


# ---------------------------------------------------------------- the CEO's form of the adjustment
def _allowed(og: pl.DataFrame, q: pl.DataFrame) -> pl.DataFrame:
    """For each query (`off`, `dfn`, `T`): the offense's allowed residual over its previous 8 games
    known before T and not against `dfn` (looking back at most 12 games), raw: `a_s` / `a_n`."""
    q = q.unique().sort("T")
    pos = og.select("off", "kickoff", "i").sort("kickoff")
    q = q.join_asof(
        pos,
        left_on="T",
        right_on="kickoff",
        by="off",
        strategy="backward",
        allow_exact_matches=False,
    )
    q = q.drop("kickoff").filter(c("i").is_not_null())
    x = pl.concat([q.with_columns(j=c("i") - lag, lag=pl.lit(lag)) for lag in range(LOOK)])
    x = x.join(
        og.select("off", c("i").alias("j"), "against", "known", "res", "n"),
        on=["off", "j"],
        how="inner",
    )
    x = x.filter(c("known") < c("T"), c("against") != c("dfn")).sort("lag")
    x = x.group_by("off", "dfn", "T", maintain_order=True).head(WIN)
    return x.group_by("off", "dfn", "T").agg(a_s=c("res").sum(), a_n=c("n").sum(), a_g=pl.len())


def ceo_window(g: pl.DataFrame, res: str, n: str, known: str, tag: str) -> pl.DataFrame:
    """Adds `o_ceo_<tag>` (the next opponent's allowed rate, its games not against this front),
    `d_ceo_<tag>` (the front's residual over its previous 8 known games less each of those
    opponents' allowed rates as of this kickoff, their games not against this front),
    `d_ceo_n_<tag>` (the front's plays in that window) and `sched_<tag>` (those opponents' mean
    allowed rate, weighted by the plays: how hard or soft the schedule was)."""
    base = g.filter(c(res).is_not_null(), c(n) > 0).select(
        "game_id", "kickoff", off="team", against="dft", known=known, res=res, n=n
    )
    og = base.sort("kickoff", "game_id").with_columns(i=pl.int_range(pl.len()).over("off"))
    # the front's games, from the defense's side
    dg = (
        base.rename({"off": "opp", "against": "dfn"})
        .sort("kickoff", "game_id")
        .with_columns(jd=pl.int_range(pl.len()).over("dfn"))
    )
    rows = g.select("game_id", off="team", dfn="dft", T="kickoff").sort("T")
    cur = rows.join_asof(dg.select("dfn", "kickoff", "jd").sort("kickoff"), left_on="T", right_on="kickoff", by="dfn",
                         strategy="backward", allow_exact_matches=False).drop("kickoff").filter(c("jd").is_not_null())  # fmt: skip
    p = pl.concat([cur.with_columns(jp=c("jd") - lag, lag=pl.lit(lag)) for lag in range(LOOK)])
    p = p.join(dg.select("dfn", c("jd").alias("jp"), "opp", c("known").alias("pk"), c("res").alias("pr"), c("n").alias("pn_")),
               on=["dfn", "jp"], how="inner")  # fmt: skip
    p = (
        p.filter(c("pk") < c("T"))
        .sort("lag")
        .group_by("game_id", "off", "dfn", maintain_order=True)
        .head(WIN)
    )
    al = _allowed(og, p.select(off="opp", dfn="dfn", T="T"))
    p = p.join(al.rename({"off": "opp"}), on=["opp", "dfn", "T"], how="left")
    p = p.with_columns(arate=pl.when(c("a_n") > 0).then(c("a_s") / c("a_n")).otherwise(0.0))
    eff = p.group_by("game_id", "off", "dfn").agg(
        e_s=(c("pr") - c("pn_") * c("arate")).sum(),
        e_n=c("pn_").sum(),
        sched=(c("arate") * c("pn_")).sum() / c("pn_").sum(),
    )
    nx = _allowed(og, rows.select("off", "dfn", "T"))
    nx = nx.with_columns(o=pl.when(c("a_n") > 0).then(c("a_s") / c("a_n")))
    out = rows.join(eff, on=["game_id", "off", "dfn"], how="left").join(
        nx.select("off", "dfn", "T", "o"), on=["off", "dfn", "T"], how="left"
    )
    out = out.select(
        "game_id", c("off").alias("team"),
        c("o").fill_null(0.0).alias(f"o_ceo_{tag}"),
        pl.when(c("e_n") > 0).then(c("e_s") / c("e_n")).otherwise(0.0).alias(f"d_ceo_{tag}"),
        c("e_n").fill_null(0.0).alias(f"d_ceo_n_{tag}"), c("sched").fill_null(0.0).alias(f"sched_{tag}"),
    )  # fmt: skip
    return g.join(out, on=["game_id", "team"], how="left")


def _sum_fc(g: pl.DataFrame, s: np.ndarray, y: str, w: str) -> np.ndarray:
    """The CEO's sum at weight 1: only the level is walked (an intercept on y less the sum)."""
    gg = g.with_columns(_y=pl.Series(g[y].to_numpy() - s))
    return K.walk(gg, [], "_y", w) + s


def adjustment() -> dict:
    out = K.Report("adjustment")
    _stamp(
        out,
        "dline-play: the opponent adjustment, the CEO's form beside the build's and the raw window (the CEO, 2026-12-01)",
    )
    out("The build's adjusted window: each past game's residual less the opponent's habit (its previous 16 known games, pulled by 300 dropbacks or 150 runs, as it stood before that game), over the front's previous 8 known games, pulled by k.",
        "The CEO's form: each past opponent's allowed rate from its previous 8 known games not against this front, raw, as of this kickoff; the front's effect is its residual less those rates; the next opponent's allowed rate (its games not against this front) is the other side.",
        "The raw window: the front's previous 8 games, nothing taken out.", "")  # fmt: skip
    g = R.g_all()
    g = ceo_window(g, "sh_res", "n", "db_known", "sh")
    g = ceo_window(g, "st_res", "r", "r_known", "st")
    res: dict = {}
    for lab, y, w, o_b, d_b, d_raw, tag, own, own_w in (
        ("pressure (participation's, over expected)", "pr_oe", "pn", "o_sh", "d_sh", "draw_sh", "sh", "sh_t", "n"),
        ("stuffs a designed run (over expected)", "st_t", "r", "o_st", "d_st", "draw_st", "st", "st_t", "r"),
    ):  # fmt: skip
        o_c, d_c, sch = f"o_ceo_{tag}", f"d_ceo_{tag}", f"sched_{tag}"
        gg = g.filter(c(w) > 0, c(y).is_not_null())
        out(f"## {lab}, next game, test seasons {R.TEST[0]}-{R.TEST[-1]}", "")
        f0 = K.walk(gg, [], y, w)
        fa, fr, fc = (
            K.walk(gg, [o_b, d_b], y, w),
            K.walk(gg, [o_b, d_raw], y, w),
            K.walk(gg, [o_c, d_c], y, w),
        )
        res[f"{y}|adjusted"] = K.compare(
            out,
            gg,
            y,
            w,
            f0,
            fa,
            "the build's adjusted window (offense + defense) vs the league average",
            y,
            "adjusted",
            R.TEST,
        )
        res[f"{y}|raw"] = K.compare(
            out,
            gg,
            y,
            w,
            f0,
            fr,
            "the raw defense window (beside the offense's) vs the league average",
            y,
            "raw",
            R.TEST,
        )
        res[f"{y}|ceo_fit"] = K.compare(
            out,
            gg,
            y,
            w,
            f0,
            fc,
            "the CEO's form, fit by the walk, vs the league average",
            y,
            "ceo fit",
            R.TEST,
        )
        res[f"{y}|adj_vs_raw"] = K.compare(
            out,
            gg,
            y,
            w,
            fr,
            fa,
            "  the build's adjusted vs raw (I260 again)",
            y,
            "adj vs raw",
            R.TEST,
        )
        res[f"{y}|ceo_vs_adj"] = K.compare(
            out,
            gg,
            y,
            w,
            fa,
            fc,
            "  the CEO's form vs the build's adjusted window",
            y,
            "ceo vs adj",
            R.TEST,
        )
        res[f"{y}|ceo_vs_raw"] = K.compare(
            out, gg, y, w, fr, fc, "  the CEO's form vs the raw window", y, "ceo vs raw", R.TEST
        )
        res[f"{y}|ceo_beside_adj"] = K.compare(
            out,
            gg,
            y,
            w,
            fa,
            K.walk(gg, [o_b, d_b, d_c], y, w),
            "  the CEO's front effect beside the build's adjusted window",
            y,
            "ceo beside adj",
            R.TEST,
        )
        res[f"{y}|ceo_d_with_build_o"] = K.compare(
            out,
            gg,
            y,
            w,
            fa,
            K.walk(gg, [o_b, d_c], y, w),
            "  the CEO's front effect in place of the build's (the offense's side the build's)",
            y,
            "ceo d, build o",
            R.TEST,
        )
        # the CEO's sum at weight 1, on the residual the windows are made of
        gy = g.filter(c(own_w) > 0, c(own).is_not_null())
        s = gy[o_c].to_numpy() + gy[d_c].to_numpy()
        f0y = K.walk(gy, [], own, own_w)
        res[f"{y}|ceo_sum"] = K.compare(out, gy, own, own_w, f0y, _sum_fc(gy, s, own, own_w),
                                        f"the CEO's sum at weight 1 (the level walked, no weights fit), on {own}, vs the league average", own, "ceo sum", R.TEST)  # fmt: skip
        res[f"{y}|ceo_fit_own"] = K.compare(
            out,
            gy,
            own,
            own_w,
            f0y,
            K.walk(gy, [o_c, d_c], own, own_w),
            f"  the CEO's form fit by the walk, on {own}",
            own,
            "ceo fit own",
            R.TEST,
        )
        res[f"{y}|adj_own"] = K.compare(
            out,
            gy,
            own,
            own_w,
            f0y,
            K.walk(gy, [o_b, d_b], own, own_w),
            f"  the build's adjusted window, on {own}",
            own,
            "adjusted own",
            R.TEST,
        )
        # why it ties: the schedule's spread, and the weeks
        sv = np.abs(gg[sch].to_numpy())
        tm = np.isin(gg["season"].to_numpy(), R.TEST)
        cut = float(np.quantile(sv[tm], 2 / 3))
        out(
            "",
            f"  Adjusted vs raw, by how lopsided the front's last 8 opponents were (|their mean allowed rate| above the top-third cut, {cut:.4f} a play, or not):",
        )
        for nm, mask in (("lopsided third", sv > cut), ("the other two thirds", sv <= cut)):
            m = pl.Series(mask)
            res[f"{y}|sched|{nm}"] = K.compare(
                out,
                gg.filter(m),
                y,
                w,
                fr[mask],
                fa[mask],
                f"  adjusted vs raw, {nm}",
                y,
                f"adj vs raw, {nm}",
                R.TEST,
            )
        out("  And by weeks:")
        wk = gg["week"].to_numpy()
        for nm, lo, hi in (("weeks 1-4", 1, 4), ("weeks 5-8", 5, 8), ("weeks 9 on", 9, 30)):
            mask = (wk >= lo) & (wk <= hi)
            m = pl.Series(mask)
            res[f"{y}|weeks|{nm}"] = K.compare(
                out,
                gg.filter(m),
                y,
                w,
                fr[mask],
                fa[mask],
                f"  adjusted vs raw, {nm}",
                y,
                f"adj vs raw, {nm}",
                R.TEST,
            )
        gt = gg.filter(c("season").is_in(R.TEST))
        r1 = float(np.corrcoef(gt[d_b].to_numpy(), gt[d_raw].to_numpy())[0, 1])
        r2 = float(np.corrcoef(gt[d_c].to_numpy(), gt[d_raw].to_numpy())[0, 1])
        r3 = float(np.corrcoef(gt[d_c].to_numpy(), gt[d_b].to_numpy())[0, 1])
        e_sd = float(np.std(gt[d_c].to_numpy()))
        s_sd = float(np.std(gt[sch].to_numpy()))
        out("", f"  Correlations (test seasons): adjusted with raw r {r1:.3f}; the CEO's front effect with raw {r2:.3f}, with the build's adjusted {r3:.3f}.",
            f"  Spread: the schedule's mean allowed rate has sd {s_sd:.4f} a play; the CEO's front effect sd {e_sd:.4f}. The schedule's spread is {s_sd / max(e_sd, 1e-9):.0%} of the front effect's.", "")  # fmt: skip
        res[f"{y}|r_adj_raw"], res[f"{y}|r_ceo_raw"], res[f"{y}|r_ceo_adj"] = r1, r2, r3
        res[f"{y}|sched_sd"], res[f"{y}|effect_sd"], res[f"{y}|cut"] = s_sd, e_sd, cut
    _end(out, "adjustment", res)
    return res


# ---------------------------------------------------------------- fading priors
def columns(g: pl.DataFrame | None = None) -> pl.DataFrame:
    """Adds `gp` (the defense's games this season before this kickoff) and the fading priors
    `fp_<h>` (last season's pass rating) and `fs_<h>` (its run rating), x 0.5^(gp / h)."""
    g = R.g_all() if g is None else g
    g = g.sort("kickoff", "game_id").with_columns(
        gp=pl.int_range(pl.len()).over("dft", "season").cast(pl.Float64)
    )
    cols = []
    for h in HALF:
        f = 0.5 ** (c("gp") / h)
        cols += [
            (c("prior_p") * f).alias(f"fp_{int(h)}"),
            (c("prior_st") * f).alias(f"fs_{int(h)}"),
        ]
    return g.with_columns(cols)


def _fade(g, base, prior, y, w):
    """The fading prior's walk; the run prior's half-life is capped at 4 games (the CEO's call after
    the merge, 2026-12-01; decision 0065, call 52)."""
    gw = g.with_columns(c(w).cast(pl.Float64))
    return LC.fade_pick(
        gw, base, prior, y, w, LC.RUN_HALF if prior == "fs" else HALF
    )  # the run fade, capped (off in the history: call 54)


def run_fade() -> dict:
    """The front's own run rating with last season's run rating fading (capped at 4 games), against
    the constant prior and no prior: next game and rest of season (the CEO, after the merge)."""
    out = K.Report("run_fade")
    _stamp(
        out,
        "dline-play: last season's run rating fades, capped at 4 games (the CEO's call, 2026-12-01, after the merge)",
    )
    g = columns().filter(c("r") > 0, c("fst").is_not_null())
    res: dict = {}
    y, w, yr, wr_ = "fst", "r", "fst_rest", "rr"
    fb, fk = K.walk(g, ["d_st"], y, w), K.walk(g, ["d_st", "prior_st"], y, w)
    fu, cu = LC.fade_pick(g.with_columns(c(w).cast(pl.Float64)), ["d_st"], "fs", y, w)
    ff, chosen = _fade(g, ["d_st"], "fs", y, w)
    out("## The front's own run rating, next game (`front_run_next_game`)", "")
    res["next|uncapped_vs_const"] = K.compare(
        out,
        g,
        y,
        w,
        fk,
        fu,
        "the uncapped fade (half-lives to 16 games) vs the constant prior",
        "front run",
        "next game, uncapped vs const",
        R.TEST,
    )
    res["next|fade_vs_const"] = K.compare(
        out,
        g,
        y,
        w,
        fk,
        ff,
        "the capped fade vs the constant prior",
        "front run",
        "next game, capped vs const",
        R.TEST,
    )
    res["next|fade_vs_none"] = K.compare(
        out,
        g,
        y,
        w,
        fb,
        ff,
        "the capped fade vs no prior",
        "front run",
        "next game, capped vs none",
        R.TEST,
    )
    e = g["week"].to_numpy() <= 4
    ge = g.filter(pl.Series(e))
    res["next|fade_vs_const_w14"] = K.compare(
        out,
        ge,
        y,
        w,
        fk[e],
        ff[e],
        "  weeks 1-4: the capped fade vs the constant prior",
        "front run",
        "next game w1-4, capped vs const",
        R.TEST,
    )
    out(
        f"  half-life picked (capped), by season: {', '.join(f'{t}: {int(h)}' for t, h in sorted(chosen.items()) if t in R.TEST)}; uncapped: {', '.join(f'{t}: {int(h)}' for t, h in sorted(cu.items()) if t in R.TEST)}",
        "",
    )
    res["h"] = {str(t): h for t, h in chosen.items()}
    out(
        "## Rest of season (`front_run_rest_of_season`, which ships without a prior; reported, not changed)",
        "",
    )
    gr = g.filter(c(wr_) > 0, c(yr).is_not_null())
    tg = gr["season"].to_numpy()
    fhr = {h: K.walk(gr, ["d_st", f"fs_{int(h)}"], yr, wr_) for h in LC.RUN_HALF}
    frr = np.full(gr.height, np.nan)
    for t, h in chosen.items():
        frr[tg == t] = fhr[h][tg == t]
    fbr, fkr = K.walk(gr, ["d_st"], yr, wr_), K.walk(gr, ["d_st", "prior_st"], yr, wr_)
    res["rest|fade_vs_const"] = K.compare(
        out,
        gr,
        yr,
        wr_,
        fkr,
        frr,
        "rest of season: the capped fade vs the constant prior",
        "front run",
        "rest, capped vs const",
        R.TEST,
    )
    res["rest|fade_vs_none"] = K.compare(
        out,
        gr,
        yr,
        wr_,
        fbr,
        frr,
        "rest of season: the capped fade vs no prior",
        "front run",
        "rest, capped vs none",
        R.TEST,
    )
    res["rest|const_vs_none"] = K.compare(
        out,
        gr,
        yr,
        wr_,
        fbr,
        fkr,
        "rest of season: the constant prior vs no prior",
        "front run",
        "rest, const vs none",
        R.TEST,
    )
    out(
        "",
        "Next season (`front_run_next_season`) is forecast between seasons from the season's rating and doesn't read the in-season prior: unchanged.",
    )
    _end(out, "run_fade", res)
    return res


def fading() -> dict:
    out = K.Report("fading_prior")
    _stamp(
        out,
        "dline-play: last season's front ratings as priors that fade over the first games (the CEO, 2026-12-01)",
    )
    out(
        "The fade: last season's rating x 0.5^(games played this season / h), h in 1, 2, 4, 8, 16 games, picked for each season by the earlier seasons' walked error.",
        "",
    )
    g0 = columns()
    res: dict = {}
    for lab, y, w, base, prior, const, first, seasons in (
        ("matchup pressure, rung 4 (line-play's pressure_next_game + the defense's window)", "pr_oe", "pn", ["lp_press", "d_sh"], "fp", "prior_p", 2016, R.TEST_PFR),
        ("the front's own pass rating (fpoe), next game", "fpoe", "pn", ["d_sh"], "fp", "prior_p", 2016, R.TEST),
        ("matchup stuffs, rung 1 (offense + defense)", "st_t", "r", ["o_st", "d_st"], "fs", "prior_st", 2008, R.TEST),
        ("the front's own run rating (fst), next game", "fst", "r", ["d_st"], "fs", "prior_st", 2008, R.TEST),
    ):  # fmt: skip
        g = g0.filter(
            c("season") >= first, c(w) > 0, c(y).is_not_null(), *[c(x).is_not_null() for x in base]
        )
        if "lp_press" in base:
            g = g.filter(c("lp_press").is_not_null())
        key = f"{y}|{'+'.join(base)}"
        out(f"## {lab}", "")
        fb = K.walk(g, base, y, w)
        fk = K.walk(g, [*base, const], y, w)
        ff, chosen = _fade(g, base, prior, y, w)
        res[f"{key}|const_vs_base"] = K.compare(
            out, g, y, w, fb, fk, "the constant prior vs no prior", y, "const vs none", seasons
        )
        res[f"{key}|fade_vs_base"] = K.compare(
            out, g, y, w, fb, ff, "the fading prior vs no prior", y, "fade vs none", seasons
        )
        res[f"{key}|fade_vs_const"] = K.compare(
            out,
            g,
            y,
            w,
            fk,
            ff,
            "the fading prior vs the constant prior",
            y,
            "fade vs const",
            seasons,
        )
        early = pl.Series(g["week"].to_numpy() <= 4)
        e = early.to_numpy()
        res[f"{key}|fade_vs_base_w14"] = K.compare(
            out,
            g.filter(early),
            y,
            w,
            fb[e],
            ff[e],
            "  the fading prior vs no prior, weeks 1-4",
            y,
            "fade vs none, w1-4",
            seasons,
        )
        res[f"{key}|fade_vs_const_w14"] = K.compare(
            out,
            g.filter(early),
            y,
            w,
            fk[e],
            ff[e],
            "  the fading prior vs the constant prior, weeks 1-4",
            y,
            "fade vs const, w1-4",
            seasons,
        )
        out(
            f"  half-life picked (games), by season: {', '.join(f'{t}: {int(h)}' for t, h in sorted(chosen.items()) if t in seasons)}"
        )
        res[f"{key}|h"] = {str(t): h for t, h in chosen.items()}
        ship = "fade"
        if K.below(res[f"{key}|fade_vs_base"]):
            ship = "none"
        elif K.below(res[f"{key}|fade_vs_const"]):
            ship = "const" if not K.below(res[f"{key}|const_vs_base"]) else "none"
        res[f"{key}|ship"] = ship
        out(f"  -> ships: {ship} (the CEO's rule: the fade ships unless it loses)", "")
    _end(out, "fading", res)
    return res


# ---------------------------------------------------------------- the spot-check of F317
SCRIPT = "runs_script.parquet"


def _runs_script(season: int) -> pl.DataFrame:
    p = LD.view("in_season", [season]).table("play", seasons=[season])
    keep = ["game_id", "play_id", "season", "season_type", "posteam", "defteam", "down", "ydstogo", "rush_attempt", "qb_scramble",
            "qb_kneel", "yards_gained", "qtr", "score_differential"]  # fmt: skip
    p = p.select([x for x in keep if x in p.columns]).filter(
        c("season_type") == "REG", c("rush_attempt") == 1, c("qb_scramble").fill_null(0) != 1,
        c("qb_kneel").fill_null(0) != 1, c("posteam").is_not_null(), c("yards_gained").is_not_null(),
    )  # fmt: skip
    return p.select(
        "game_id",
        "play_id",
        "season",
        "posteam",
        "down",
        "ydstogo",
        "yards_gained",
        "qtr",
        "score_differential",
    )


def runs_script(refresh: bool = False) -> pl.DataFrame:
    """The designed runs with the quarter, the score and the yards (the spot-check's targets only)."""
    path = D.cache_dir() / SCRIPT
    if refresh or not path.exists():
        pl.concat([_runs_script(s) for s in D.SEASONS], how="diagonal_relaxed").write_parquet(path)
    r = pl.read_parquet(path)
    return r.with_columns(
        down=c("down").fill_null(0).cast(pl.Int8),
        dist=pl.when(c("ydstogo") <= 3).then(0).when(c("ydstogo") <= 7).then(1).otherwise(2).cast(pl.Int8),
        band=pl.when(c("score_differential") <= -9).then(0).when(c("score_differential") <= -4).then(1)
        .when(c("score_differential") <= 3).then(2).when(c("score_differential") <= 8).then(3).otherwise(4).cast(pl.Int8),
        q=pl.when(c("qtr") >= 4).then(4).otherwise(c("qtr")).cast(pl.Int8),
        stuff=(c("yards_gained") <= 0).cast(pl.Float64), stuff1=(c("yards_gained") <= 1).cast(pl.Float64),
    )  # fmt: skip


def _per_game(r: pl.DataFrame) -> pl.DataFrame:
    cell = ["season", "down", "dist"]
    sc = [*cell, "band", "q"]
    r = r.with_columns(
        st_sc=c("stuff") - c("stuff").mean().over(sc),
        st1_cell=c("stuff1") - c("stuff1").mean().over(cell),
    )
    last = r.group_by(cell).agg(m=c("stuff1").mean()).with_columns(season=c("season") + 1)
    r = r.join(last, on=cell, how="left").with_columns(st1_res=c("stuff1") - c("m"))
    return r.group_by("game_id", c("posteam").alias("team")).agg(
        st_sc=c("st_sc").sum(),
        st1_tt=c("st1_cell").sum(),
        st1_res=c("st1_res").sum(),
        r_s=pl.len().cast(pl.Float64),
    )


def spotcheck() -> dict:
    out = K.Report("spotcheck_f317")
    _stamp(
        out,
        "dline-play: the CEO's spot-check of F317 (run defense is the front's: the defense's stuff effect beside the offense's)",
    )
    g = R.g_all().filter(c("r") > 0)
    y, w, res = "st_t", "r", {}
    keep, test = ["o_st"], ["d_st"]
    out("## The finding as shipped", "")
    res["B8"] = K.bar(
        out,
        g,
        keep,
        test,
        y,
        w,
        "B8: the defense's side beside the offense's",
        R.TEST,
        "stuffs",
        "next game",
    )
    out("  (the line above gives the gain for each test season)", "")
    out("## The pull (k)", "")
    for k in (0.0, 150.0, 1000.0):
        gk = g.with_columns(d_k=c("d_st_x8") / (c("d_st_n8") + k))
        res[f"k{int(k)}"] = K.compare(out, gk, y, w, K.walk(gk, keep, y, w), K.walk(gk, ["o_st", "d_k"], y, w),
                                      f"the defense's window with k = {int(k)} designed runs, beside the offense's", "stuffs", f"next game, k {int(k)}", R.TEST)  # fmt: skip
    ks = g.filter(c("season").is_in(R.TEST))["k_d_st"]
    out(f"  (the fitted k, by season: {ks.min():.0f} to {ks.max():.0f} runs)", "")
    out(
        "## The game's script: the stuff target re-celled by season x down x distance x score band x quarter",
        "",
    )
    rs = runs_script()
    pg = _per_game(rs)
    gs = g.join(pg, on=["game_id", "team"], how="left").filter(c("r_s") > 0)
    gs = gs.with_columns(st_sc_t=c("st_sc") / c("r_s"), st1_t=c("st1_tt") / c("r_s"))
    out(f"  runs matched: {gs['r_s'].sum():,.0f} of {g['r'].sum():,.0f}")
    res["S3_script"] = K.bar(
        out,
        gs,
        keep,
        test,
        "st_sc_t",
        w,
        "S3: the defense's side beside the offense's, the target re-celled by the script",
        R.TEST,
        "stuffs (script cells)",
        "next game",
    )
    out("", "## A stuff as a gain of 1 yard or less (target and windows rebuilt)", "")
    g1 = R.g_all().join(
        pg.select("game_id", "team", "st1_res", "st1_tt"), on=["game_id", "team"], how="left"
    )
    g1 = g1.with_columns(st1_res=pl.when(c("season") > D.FIRST).then(c("st1_res")))
    g1 = F._habit(g1, "team", "st1_res", "r", "r_known", F.K_HAB_RUN, "oh_st1")
    g1 = F._habit(g1, "dft", "st1_res", "r", "r_known", F.K_HAB_RUN, "dh_st1")
    g1 = g1.with_columns(
        da_st1=c("st1_res") - c("r") * c("oh_st1"), oa_st1=c("st1_res") - c("r") * c("dh_st1")
    )
    g1 = F._window(g1, "dft", "da_st1", "r", "r_known", "d_st1")
    g1 = F._window(g1, "team", "oa_st1", "r", "r_known", "o_st1")
    g1 = g1.with_columns(d_st1=c("d_st1_x8") / (c("d_st1_n8") + c("k_d_st")), o_st1=c("o_st1_x8") / (c("o_st1_n8") + c("k_o_st")),
                         st1_t=pl.when(c("r") > 0).then(c("st1_tt") / c("r")))  # fmt: skip
    g1 = g1.filter(c("r") > 0, c("st1_t").is_not_null())
    res["S4_stuff1"] = K.bar(
        out,
        g1,
        ["o_st1"],
        ["d_st1"],
        "st1_t",
        w,
        "S4: the defense's side beside the offense's, a stuff at 1 yard or less",
        R.TEST,
        "stuffs (<= 1 yard)",
        "next game",
    )
    out("", "## Raw or adjusted (I260, the runs)", "")
    res["raw_vs_adj"] = K.compare(out, g, y, w, K.walk(g, ["o_st", "draw_st"], y, w), K.walk(g, ["o_st", "d_st"], y, w),
                                  "the adjusted defense window vs the raw one, beside the offense's", "stuffs", "next game", R.TEST)  # fmt: skip
    out(
        "",
        "## By team: 2024 weeks 9-18, the front's run rating before each game against its own stuffs (the offense's habit out)",
        "",
    )
    t = g.filter(c("season") == 2024, c("week").is_between(9, 18), c("fst").is_not_null())
    tt = (
        t.group_by("dft")
        .agg(
            fc=(c("d_st") * c("r")).sum() / c("r").sum(),
            act=(c("fst") * c("r")).sum() / c("r").sum(),
            runs=c("r").sum(),
        )
        .sort("fc")
    )
    rr = float(np.corrcoef(tt["fc"].to_numpy(), tt["act"].to_numpy())[0, 1])
    out(f"  r {rr:.2f} over {tt.height} fronts. Forecast (stuffs a run over expected) and actual:")
    for row in [
        *tt.tail(4).reverse().iter_rows(named=True),
        None,
        *tt.head(4).iter_rows(named=True),
    ]:
        out(
            "  ..."
            if row is None
            else f"  {row['dft']}: forecast {row['fc']:+.3f}, actual {row['act']:+.3f} ({row['runs']:.0f} runs)"
        )
    res["team_r_2024h2"] = rr
    _end(out, "spotcheck_f317", res)
    return res
