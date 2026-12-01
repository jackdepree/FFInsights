"""line-play's reports (decision 0064): the live stand-in check first, then each ladder.

standin   how well the live stand-ins agree with participation's pressure over expected
pass      pass protection: next game and rest of season, rungs 0-4, the copies, I300, I301
run       run blocking: next game and rest of season
nextseason  both ratings, next season (team-season pairs)
sacks     the line's rating beside the QB's plain sack rate (H140's finding, B7)
earlier   the sacks-and-hits rating on 2008-2015 (W14)
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

from pcf.experts.line_play import common as K
from pcf.experts.line_play import ladder as L

c = pl.col
SH = ["m_sh"]
PF = ["m_sh", "m_pf"]


def _r(x, y, w=None) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    w = np.ones(ok.sum()) if w is None else np.asarray(w, float)[ok]
    x, y = x[ok], y[ok]
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    return float(
        np.average((x - mx) * (y - my), weights=w)
        / np.sqrt(np.average((x - mx) ** 2, weights=w) * np.average((y - my) ** 2, weights=w))
    )


def _boot_r(ids, x, y, w, draws: int = 1000) -> tuple[float, float]:
    _, inv = np.unique(np.asarray(ids), return_inverse=True)
    groups = [np.where(inv == k)[0] for k in range(inv.max() + 1)]
    g = K.rng(3)
    out = [
        _r(x[ix], y[ix], w[ix])
        for ix in (
            np.concatenate([groups[k] for k in g.integers(0, len(groups), len(groups))])
            for _ in range(draws)
        )
    ]
    return tuple(np.nanpercentile(out, [5, 95]))


def standin() -> dict:
    out = K.Report("standin")
    out(
        "# line-play: the live stand-ins against participation's pressure over expected (the build's first check)",
        "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.",
        "",
    )
    g = L.features().filter(c("poe").is_not_null())
    # PFR's pressures in hindsight, measured like the target: the season's league rate and the defense's habit with this game left out
    g = g.with_columns(pfr_t=c("pf") / c("n") - c("pf_mu")).with_columns(
        pfr_oe=c("pfr_t")
        - ((c("pfr_t") * c("n")).sum().over("defteam", "season") - c("pfr_t") * c("n"))
        / (c("n").sum().over("defteam", "season") - c("n"))
    )
    res = {}
    for lab, col, rows in (("sacks and QB hits over expected (play-by-play, at once)", "sh_oe", g),
                           ("PFR's pressures over expected (8 days late)", "pfr_oe", g.filter(c("pfr_oe").is_not_null())),
                           ("sacks alone (play-by-play)", "sack_rate", g)):  # fmt: skip
        ts = rows.group_by("team", "season").agg(
            x=(c(col) * c("n")).sum() / c("n").sum(),
            y=(c("poe") * c("pn")).sum() / c("pn").sum(),
            w=c("n").sum(),
        )
        rs = _r(ts["x"], ts["y"], ts["w"])
        lo, hi = _boot_r(
            ts["team"].to_numpy(), ts["x"].to_numpy(), ts["y"].to_numpy(), ts["w"].to_numpy()
        )
        rg = _r(rows[col], rows["poe"], rows["n"])
        lo2, hi2 = _boot_r(
            rows["ts_id"].to_numpy(),
            rows[col].to_numpy(),
            rows["poe"].to_numpy(),
            rows["n"].to_numpy(),
        )
        out(
            f"- {lab}: per team-season r {rs:.2f} ({lo:.2f} to {hi:.2f}), {ts.height} team-seasons; per team-game r {rg:.2f} ({lo2:.2f} to {hi2:.2f}), {rows.height:,} games"
        )
        res[col] = {
            "season_r": rs,
            "season_lo": lo,
            "season_hi": hi,
            "game_r": rg,
            "game_lo": lo2,
            "game_hi": hi2,
        }
    out(
        "",
        "  (r weighted by dropbacks; 90% intervals resample teams for team-seasons and team-seasons for games; 2016-2024 for play-by-play, 2018-2024 for PFR)",
    )
    # by era: the 2023 provider change of the pressure flag
    for lab, lo_, hi_ in (("2016-2022", 2016, 2022), ("2023-2024", 2023, 2024)):
        x = g.filter(c("season").is_between(lo_, hi_))
        ts = x.group_by("team", "season").agg(
            x=(c("sh_oe") * c("n")).sum() / c("n").sum(),
            y=(c("poe") * c("pn")).sum() / c("pn").sum(),
            w=c("n").sum(),
        )
        out(
            f"  sacks and hits, {lab}: team-season r {_r(ts['x'], ts['y'], ts['w']):.2f}; team-game r {_r(x['sh_oe'], x['poe'], x['n']):.2f}"
        )
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    K.save_verdicts({"standin": res})
    return res


def _ship(
    out, g, y, w, base_cols, cand_cols, label, target, horizon, seasons, simpler
) -> tuple[list[str], dict]:
    """Rung `cand_cols` against `base_cols`: it ships if it clears; the tie goes to the simpler (rule k)."""
    fb = L.walk(g, base_cols, y, w)
    fc = L.walk(g, cand_cols, y, w)
    gd = L.compare(out, g, y, w, fb, fc, label, target, horizon, seasons)
    return (cand_cols if gd["verdict"] == "clears" else base_cols), gd


def _ladder(out: K.Report, g: pl.DataFrame, y: str, w: str, target: str, horizon: str, seasons, m_live: list[str], prior: str,
            pfr_cols: list[str] | None, res: dict) -> list[str]:  # fmt: skip
    f0 = L.walk(g, [], y, w)
    out(
        "",
        f"## {target}, {horizon} (target `{y}`, weight `{w}`, test seasons {seasons[0]}-{seasons[-1]})",
        "",
    )
    out("Against the league average (rung 0):")
    for lab, cols in (("rung 1, the line's own live rate", m_live), *((("rung 1 with PFR's pressures", pfr_cols),) if pfr_cols else ()),
                      ("rung 2, + last season's retrospective rating", [*m_live, prior]),
                      ("rung 3, + the expected five's mean plus-minus and snaps together", [*m_live, prior, "five_pm", "l5"])):  # fmt: skip
        res[f"{horizon}|vs0|{lab}"] = L.compare(
            out, g, y, w, f0, L.walk(g, cols, y, w), lab, target, horizon, seasons
        )
    out("", "The ladder (each rung against the one below; a tie goes to the simpler):")
    cur = m_live
    if pfr_cols:
        s2 = tuple(s for s in seasons if s >= 2019)
        cur, gd = _ship(
            out,
            g,
            y,
            w,
            m_live,
            pfr_cols,
            "PFR's pressures beside sacks and hits (2019 on: PFR's fit needs a season)",
            target,
            horizon,
            s2,
            m_live,
        )
        res[f"{horizon}|pfr"] = gd
    cur2, gd = _ship(
        out, g, y, w, cur, [*cur, prior], "rung 2 against rung 1", target, horizon, seasons, cur
    )
    res[f"{horizon}|r2"] = gd
    wk = g.with_columns(**{w: pl.when(c("week") <= 4).then(c(w)).otherwise(0.0)})
    res[f"{horizon}|r2_w14"] = L.compare(
        out,
        wk,
        y,
        w,
        L.walk(g, cur, y, w),
        L.walk(g, [*cur, prior], y, w),
        "  rung 2 against rung 1, weeks 1-4 only (fit on all weeks)",
        target,
        horizon + "_w1-4",
        seasons,
    )
    r3 = [*cur2, "five_pm", "l5"]
    cur3, gd = _ship(
        out, g, y, w, cur2, r3, "rung 3 against the rung below it", target, horizon, seasons, cur2
    )
    res[f"{horizon}|r3"] = gd
    for lab, cols in (
        ("  the five's mean alone beside it", [*cur2, "five_pm"]),
        ("  snaps together alone beside it", [*cur2, "l5"]),
    ):
        L.compare(
            out,
            g,
            y,
            w,
            L.walk(g, cur2, y, w),
            L.walk(g, cols, y, w),
            lab,
            target,
            horizon,
            seasons,
        )
    if cur3 == r3:
        res[f"{horizon}|r4"] = _trees(out, g, y, w, r3, target, horizon, seasons)
    else:
        out("- rung 4 (trees): not run, rung 3 didn't beat rung 2 (the brief's rule)")
    out("", f"**Ships ({horizon}):** {' + '.join(cur3)}")
    return cur3


def _trees(out, g, y, w, cols, target, horizon, seasons) -> dict:
    from sklearn.ensemble import HistGradientBoostingRegressor

    X, yv, wv, tg = (
        L.arr(g, cols),
        g[y].to_numpy(),
        g[w].cast(pl.Float64).to_numpy(),
        g["season"].to_numpy(),
    )
    fc = np.full(len(yv), np.nan)
    ok = np.isfinite(X).all(1) & np.isfinite(yv) & (wv > 0)
    for t in np.unique(tg):
        tr, te = ok & (tg < t), (tg == t) & np.isfinite(X).all(1)
        if tr.sum() < K.MIN_FIT or not te.any():
            continue
        m = HistGradientBoostingRegressor(
            max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=100, random_state=0
        )
        fc[te] = m.fit(X[tr], yv[tr], sample_weight=wv[tr]).predict(X[te])
    return L.compare(
        out,
        g,
        y,
        w,
        L.walk(g, cols, y, w),
        fc,
        "rung 4, trees on rung 3's columns, against rung 3",
        target,
        horizon,
        seasons,
    )


def _forecast_table(g: pl.DataFrame, cols: list[str], y: str, w: str, name: str) -> pl.DataFrame:
    fc = L.walk(g, cols, y, w)
    sd = K.range_sd(
        g[y].to_numpy(),
        fc,
        g[w].cast(pl.Float64).to_numpy(),
        g[w].cast(pl.Float64).to_numpy(),
        g["season"].to_numpy(),
    )
    return g.select("game_id", "team").with_columns(
        pl.Series(f"{name}_mean", fc), pl.Series(f"{name}_sd", sd)
    )


def pass_protection() -> dict:
    out = K.Report("pass")
    out(
        "# line-play: pass protection (pressure over expected a dropback, poe)",
        "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.",
    )
    g = L.features().filter(c("season") >= 2016)
    res: dict = {}
    ship = _ladder(out, g, "poe", "pn", "pass", "next game", L.TEST, SH, "prior_p", PF, res)
    out(
        "",
        "### The expert's bar (19 copies shuffled among teams in the same week, refit through the walk)",
    )
    f0 = L.walk(g, [], "poe", "pn")
    res["copies_r1"] = L.copies(out, g, SH, "poe", "pn", f0, "rung 1 (sacks and hits)", L.TEST)
    if ship != SH:
        res["copies_ship"] = L.copies(
            out, g, ship, "poe", "pn", f0, f"the shipped rung ({' + '.join(ship)})", L.TEST
        )
    if "m_pf" not in ship:
        res["copies_pf"] = L.copies(
            out,
            g,
            PF,
            "poe",
            "pn",
            f0,
            "rung 1 with PFR (the live rating with both inputs)",
            tuple(s for s in L.TEST if s >= 2019),
        )
    ship_rest = _ladder(
        out, g, "poe_rest", "rpn", "pass", "rest of season", L.TEST, SH, "prior_p", PF, res
    )
    out("", "### The expert's bar, rest of season (copies shuffled within the week)")
    res["copies_rest"] = L.copies(
        out,
        g,
        ship_rest,
        "poe_rest",
        "rpn",
        L.walk(g, [], "poe_rest", "rpn"),
        f"the shipped rung ({' + '.join(ship_rest)})",
        L.TEST,
    )
    # the backlog
    out("", "## The backlog (odds in build/ODDS.md, written before these ran)", "")
    fb = L.walk(g, ship, "poe", "pn")
    res["I300"] = L.compare(
        out,
        g,
        "poe",
        "pn",
        fb,
        L.walk(g, [*ship, "qb_pm"], "poe", "pn"),
        "I300: the starter's own part of the pressure (last season's ridge) beside the shipped rung",
        "pass",
        "next game I300",
        L.TEST,
    )
    # I301: the half-life picked walk-forward by earlier seasons' walked error
    fcs = {h: L.walk(g, [f"e_sh_{int(h)}"], "poe", "pn") for h in L.HALF_LIVES}
    yv, wv, tg = g["poe"].to_numpy(), g["pn"].to_numpy(), g["season"].to_numpy()
    pick = np.full(len(yv), np.nan)
    chosen = {}
    for t in np.unique(tg):
        tr = (tg < t) & np.isfinite(yv)
        errs = {
            h: np.nansum(
                wv[tr & np.isfinite(f)] * (yv[tr & np.isfinite(f)] - f[tr & np.isfinite(f)]) ** 2
            )
            / max(np.sum(wv[tr & np.isfinite(f)]), 1)
            for h, f in fcs.items()
        }
        if all(np.sum(tr & np.isfinite(f)) >= K.MIN_FIT for f in fcs.values()):
            h = min(errs, key=errs.get)
            chosen[int(t)] = h
            pick[tg == t] = fcs[h][tg == t]
    out(f"  I301's half-life picked each season (games): {chosen}")
    res["I301"] = L.compare(
        out,
        g,
        "poe",
        "pn",
        L.walk(g, SH, "poe", "pn"),
        pick,
        "I301: a decaying weight on every earlier game against the previous-8 window (both alone)",
        "pass",
        "next game I301",
        L.TEST,
    )
    # save the shipped forecasts
    ft = _forecast_table(g, ship, "poe", "pn", "pass_next").join(
        _forecast_table(g, ship_rest, "poe_rest", "rpn", "pass_rest"), on=["game_id", "team"]
    )
    ft = ft.join(_forecast_table(g, SH, "poe", "pn", "pass_sh"), on=["game_id", "team"])
    ft.write_parquet(L.F.D.cache_dir() / "forecast_pass.parquet")
    out(
        "",
        f"Shipped: next game {' + '.join(ship)}; rest of season {' + '.join(ship_rest)}",
        f"Ended {datetime.now():%Y-%m-%d %H:%M} local.",
    )
    out.save()
    L.write_gains()
    K.save_verdicts(
        {
            "pass": {k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()},
            "pass_ship": {"next": ship, "rest": ship_rest},
        }
    )
    return res


def run_blocking() -> dict:
    out = K.Report("run")
    out(
        "# line-play: run blocking (yards before contact over expected a carry)",
        "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.",
    )
    g = L.features().filter(c("season") >= 2018, c("yb_oe").is_not_null())
    res: dict = {}
    ship = _ladder(
        out, g, "yb_oe", "car", "run", "next game", L.TEST_RUN, ["m_yb"], "prior_yb", None, res
    )
    out("", "### The expert's bar")
    res["copies_next"] = L.copies(
        out,
        g,
        ship,
        "yb_oe",
        "car",
        L.walk(g, [], "yb_oe", "car"),
        f"next game, the shipped rung ({' + '.join(ship)})",
        L.TEST_RUN,
    )
    ship_rest = _ladder(
        out,
        g,
        "yb_rest",
        "rcar",
        "run",
        "rest of season",
        L.TEST_RUN,
        ["m_yb"],
        "prior_yb",
        None,
        res,
    )
    res["copies_rest"] = L.copies(
        out,
        g,
        ship_rest,
        "yb_rest",
        "rcar",
        L.walk(g, [], "yb_rest", "rcar"),
        f"rest of season, the shipped rung ({' + '.join(ship_rest)})",
        L.TEST_RUN,
    )
    ft = _forecast_table(g, ship, "yb_oe", "car", "run_next").join(
        _forecast_table(g, ship_rest, "yb_rest", "rcar", "run_rest"), on=["game_id", "team"]
    )
    ft.write_parquet(L.F.D.cache_dir() / "forecast_run.parquet")
    out(
        "",
        f"Shipped: next game {' + '.join(ship)}; rest of season {' + '.join(ship_rest)}",
        f"Ended {datetime.now():%Y-%m-%d %H:%M} local.",
    )
    out.save()
    L.write_gains()
    K.save_verdicts(
        {
            "run": {k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()},
            "run_ship": {"next": ship, "rest": ship_rest},
        }
    )
    return res


def season_pairs() -> pl.DataFrame:
    """Team-season rows: this season's ratings (each pulled by the k known at its end) and next
    season's targets."""
    g = L.features()
    ks = eval((L.F.D.cache_dir() / "k.txt").read_text(encoding="utf-8"))  # noqa: S307 (our own repr of floats)
    s = g.group_by("team", "season").agg(
        sh=c("sh_adj").sum(), n=c("n").sum(), pf=c("pf_adj").sum(), pfn=c("pf_n").sum(), ps=c("poe_sum").sum(), pn=c("pn").sum(),
        ys=c("yb_adj").sum(), ysum=(c("yb_oe") * c("car")).sum(), car=c("car").sum(),
    )  # fmt: skip

    def kmap(r):
        return c("season").map_elements(
            lambda t: ks[r].get(int(t), np.nan), return_dtype=pl.Float64
        )  # noqa: E731

    s = s.with_columns(
        x_sh=c("sh") / (c("n") + kmap("sh")), x_pf=(c("pf") / (c("pfn") + kmap("pf"))).fill_nan(None),
        x_poe=pl.when(c("pn") > 0).then(c("ps") / (c("pn") + kmap("poe"))),
        x_yb=pl.when(c("car") > 0).then(c("ys") / (c("car") + kmap("yb"))),
        x_ybt=pl.when(c("car") > 0).then(c("ysum") / (c("car") + kmap("yb"))),
        y_poe=pl.when(c("pn") > 0).then(c("ps") / c("pn")), y_yb=pl.when(c("car") > 0).then(c("ysum") / c("car")),
    )  # fmt: skip
    nxt = s.select(
        "team", season=c("season") - 1, y_poe1="y_poe", pn1="pn", y_yb1="y_yb", car1="car"
    )
    p = s.join(nxt, on=["team", "season"], how="inner").with_columns(
        target=c("season") + 1, ts_id=c("team") + c("season").cast(pl.Utf8)
    )
    return p.sort("season", "team")


def next_season() -> dict:
    out = K.Report("next_season")
    out(
        "# line-play: next season (team-season pairs; walk by target season)",
        "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.",
    )
    p = season_pairs()
    res = {}
    for lab, y, w, sets, seasons, mr in (
        ("pass protection (next season's poe a dropback)", "y_poe1", "pn1",
         [("the live sacks-and-hits rating", ["x_sh"]), ("+ PFR's pressures", ["x_sh", "x_pf"]), ("the retrospective rating (participation's poe)", ["x_poe"]),
          ("both (retrospective + sacks and hits)", ["x_poe", "x_sh"])], tuple(range(2019, 2025)), 60),
        ("run blocking (next season's yards before contact over expected a carry)", "y_yb1", "car1",
         [("the run rating (opponent-adjusted, live)", ["x_yb"]), ("the run rating (the target's own measure)", ["x_ybt"])], tuple(range(2020, 2025)), 30),
    ):  # fmt: skip
        q = p.filter(c(y).is_not_null(), c(w) > 0).with_columns(
            season=c("target")
        )  # the walk's season is the target season
        q = q.with_columns(wk=c("season").cast(pl.Utf8))
        out("", f"## {lab}, target seasons {seasons[0]}-{seasons[-1]}")
        f0 = L.walk(q, [], y, w, mr)
        for name, cols in sets:
            res[f"{y}|{name}"] = L.copies(
                out, q, cols, y, w, f0, name, seasons, min_rows=mr, group="wk"
            )
            fc = L.walk(q, cols, y, w, mr)
            L.compare(
                out,
                q,
                y,
                w,
                f0,
                fc,
                f"  {name}, gain by season",
                "pass" if "poe" in y else "run",
                "next season",
                seasons,
            )
        if "poe" in y:
            res["pass_retro_vs_live"] = L.compare(out, q, y, w, L.walk(q, ["x_sh"], y, w, mr), L.walk(q, ["x_poe", "x_sh"], y, w, mr),
                                                  "the retrospective rating beside the live one", "pass", "next season retro", seasons)  # fmt: skip
            res["pass_pf_vs_sh"] = L.compare(out, q, y, w, L.walk(q, ["x_sh"], y, w, mr), L.walk(q, ["x_sh", "x_pf"], y, w, mr),
                                             "PFR's pressures beside sacks and hits", "pass", "next season pfr", tuple(s for s in seasons if s >= 2020))  # fmt: skip
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    L.write_gains()
    K.save_verdicts(
        {
            "next_season": {
                k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()
            }
        }
    )
    return res


def qb_sack_rate(g: pl.DataFrame) -> pl.Series:
    """The starter's plain sack rate before the game (every earlier dropback since 2006), pulled to
    last season's league rate by 200 dropbacks, over that rate."""
    d = (
        L.F.D.load("dropbacks")
        .filter(c("passer_player_id").is_not_null())
        .group_by("game_id", c("passer_player_id").alias("qb_id"))
        .agg(s=c("sack").sum(), n=pl.len().cast(pl.Float64), k=c("known_at").max())
    )
    tg = L.F.D.load("team_games").select("game_id", "kickoff").unique("game_id")
    d = (
        d.join(tg, on="game_id")
        .sort("kickoff")
        .with_columns(
            cs=c("s").cum_sum().over("qb_id") - c("s"), cn=c("n").cum_sum().over("qb_id") - c("n")
        )
    )
    lg = (
        L.F.D.load("dropbacks")
        .group_by("season")
        .agg(lr=c("sack").mean())
        .with_columns(season=c("season") + 1)
    )
    x = g.select("game_id", "qb_id", "season", "kickoff").join(lg, on="season", how="left")
    # his sums before this kickoff: his latest earlier game's running sums plus that game
    dd = d.select("qb_id", kk=c("kickoff"), cs=c("cs") + c("s"), cn=c("cn") + c("n")).sort("kk")
    x = x.sort("kickoff").join_asof(
        dd,
        left_on="kickoff",
        right_on="kk",
        by="qb_id",
        strategy="backward",
        allow_exact_matches=False,
    )
    x = x.with_columns(
        qsr=(c("cs").fill_null(0) + 200 * c("lr")) / (c("cn").fill_null(0) + 200) - c("lr")
    )
    return g.select("game_id", "qb_id").join(
        x.select("game_id", "qb_id", "qsr").unique(["game_id", "qb_id"]),
        on=["game_id", "qb_id"],
        how="left",
    )["qsr"]


def sacks() -> dict:
    out = K.Report("sacks")
    out(
        "# line-play: the line's part of the sack (H140's finding, B7): next game's sacks a dropback",
        "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.",
    )
    g = L.features().sort("kickoff", "team")
    g = g.with_columns(qsr=qb_sack_rate(g))
    fp = L.F.D.cache_dir() / "forecast_pass.parquet"
    if fp.exists():
        g = g.join(
            pl.read_parquet(fp).select("game_id", "team", "pass_next_mean"),
            on=["game_id", "team"],
            how="left",
        )
    res = {}
    base = L.walk(g, ["qsr"], "sack_rate", "n")
    res["sh_test"] = L.compare(
        out,
        g,
        "sack_rate",
        "n",
        base,
        L.walk(g, ["qsr", "m_sh"], "sack_rate", "n"),
        "the line's sacks-and-hits rating beside the QB's plain sack rate, 2018-2024",
        "sacks",
        "next game",
        L.TEST,
    )
    res["sh_earlier"] = L.compare(
        out,
        g,
        "sack_rate",
        "n",
        base,
        L.walk(g, ["qsr", "m_sh"], "sack_rate", "n"),
        "  the same, 2008-2015 (earlier seasons)",
        "sacks",
        "next game earlier",
        L.EARLIER,
    )
    if "pass_next_mean" in g.columns:
        gg = g.filter(c("pass_next_mean").is_not_null())
        res["ship_test"] = L.compare(out, gg, "sack_rate", "n", L.walk(gg, ["qsr"], "sack_rate", "n"), L.walk(gg, ["qsr", "pass_next_mean"], "sack_rate", "n"),
                                     "the shipped pass rating (its next-game poe forecast) beside the QB's plain sack rate, 2019-2024 (it starts in 2018)", "sacks", "next game shipped", tuple(range(2019, 2025)))  # fmt: skip
    res["qsr_vs0"] = L.compare(
        out,
        g,
        "sack_rate",
        "n",
        L.walk(g, [], "sack_rate", "n"),
        base,
        "  (the QB's plain sack rate itself against the league average, 2018-2024)",
        "sacks",
        "next game qb",
        L.TEST,
    )
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    L.write_gains()
    K.save_verdicts(
        {"sacks": {k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()}}
    )
    return res


def earlier() -> dict:
    out = K.Report("earlier")
    out("# line-play: the earlier-seasons check (W14): the sacks-and-hits rating on 2008-2015", "",
        "Participation's pressure doesn't exist before 2016, so the rating is scored on its own live target (next game's sacks and QB hits over expected), "
        "and on the rest of the season, beside the same scores on the test seasons.", f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "")  # fmt: skip
    g = L.features().filter(c("season") >= 2007)
    res = {}
    for y, w, hz in (("sh_oe", "n", "next game"), ("sh_rest", "rn", "rest of season")):
        f0, f1 = L.walk(g, [], y, w), L.walk(g, SH, y, w)
        for lab, seasons in (("2008-2015 (earlier)", L.EARLIER), ("2018-2024 (test)", L.TEST)):
            gd = L.compare(
                out,
                g,
                y,
                w,
                f0,
                f1,
                f"rung 1 against the league average, {hz}, {lab}",
                "sacks and hits",
                hz + (" earlier" if "earlier" in lab else ""),
                seasons,
            )
            res[f"{hz}|{lab}"] = gd
        res[f"copies|{hz}"] = L.copies(
            out, g, SH, y, w, f0, f"rung 1 against 19 copies, {hz}, 2008-2015", L.EARLIER
        )
    blocked = any(
        K.below(v) for k, v in res.items() if "earlier" in k and not k.startswith("copies")
    )
    out(
        "",
        f"**W14:** {'REVERSAL: blocks shipping' if blocked else 'no reversal on 2008-2015'}",
        f"Ended {datetime.now():%Y-%m-%d %H:%M} local.",
    )
    out.save()
    L.write_gains()
    K.save_verdicts(
        {
            "earlier": {
                k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()
            },
            "earlier_blocked": blocked,
        }
    )
    return res


def readings() -> dict:
    """Readings after the runs (not pre-registered; for the CEO, never shipped on their own): the
    room the build's targets leave (the hindsight oracle), rung 2's prior in weeks 1-4 only, and
    I300 on the rest of the season."""
    out = K.Report("readings")
    out(
        "# line-play: readings after the runs (not pre-registered)",
        "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.",
        "",
    )
    g = L.features().filter(c("season") >= 2016)
    res = {}
    out(
        "## The room: the hindsight oracle (the rest of the team's season, this game left out) against rung 0"
    )
    for y, w, seasons, sh in (
        ("poe", "pn", L.TEST, ["m_sh"]),
        ("yb_oe", "car", L.TEST_RUN, ["m_yb", "prior_yb"]),
    ):
        q = g.filter(c(y).is_not_null()).with_columns(
            loo=((c(y) * c(w)).sum().over("ts_id") - c(y) * c(w))
            / (c(w).sum().over("ts_id") - c(w))
        )
        f0 = L.walk(q, [], y, w)
        res[f"oracle|{y}"] = L.compare(
            out, q, y, w, f0, q["loo"].to_numpy(), f"oracle, {y}", "room", y, seasons
        )
        res[f"ship|{y}"] = L.compare(
            out,
            q,
            y,
            w,
            f0,
            L.walk(q, sh, y, w),
            f"  the shipped rung, {y}, for scale",
            "room",
            y + " ship",
            seasons,
        )
    out(
        "",
        "## Rung 2's prior in weeks 1-4 only (the prior times a weeks-1-4 flag), pass, next game",
    )
    g2 = g.with_columns(prior_early=pl.when(c("week") <= 4).then(c("prior_p")).otherwise(0.0))
    res["prior_early"] = L.compare(out, g2, "poe", "pn", L.walk(g2, SH, "poe", "pn"), L.walk(g2, [*SH, "prior_early"], "poe", "pn"),
                                   "rung 1 + the prior in weeks 1-4 only, against rung 1", "pass", "next game prior early", L.TEST)  # fmt: skip
    out("", "## I300 on the rest of the season and with rung 2")
    res["I300_rest"] = L.compare(out, g, "poe_rest", "rpn", L.walk(g, SH, "poe_rest", "rpn"), L.walk(g, [*SH, "qb_pm"], "poe_rest", "rpn"),
                                 "I300 beside rung 1, rest of season", "pass", "rest I300", L.TEST)  # fmt: skip
    res["I300_r2"] = L.compare(out, g, "poe", "pn", L.walk(g, [*SH, "prior_p"], "poe", "pn"), L.walk(g, [*SH, "prior_p", "qb_pm"], "poe", "pn"),
                               "I300 beside rung 2, next game", "pass", "next game I300 r2", L.TEST)  # fmt: skip
    f0 = L.walk(g, [], "poe", "pn")
    res["I300_copies"] = L.copies(
        out, g, [*SH, "qb_pm"], "poe", "pn", f0, "rung 1 + I300 against 19 copies", L.TEST
    )
    co = L.K.walk_coefs(
        np.column_stack([np.ones(g.height), L.arr(g, [*SH, "qb_pm"])]),
        g["poe"].to_numpy(),
        g["pn"].to_numpy(),
        g["season"].to_numpy(),
    )
    out(
        f"  the last fit's weights (target 2024): intercept {co[2024][0]:+.4f}, m_sh {co[2024][1]:+.3f}, qb_pm {co[2024][2]:+.4f} (qb_pm in points of pressure rate)"
    )
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    L.write_gains()
    K.save_verdicts(
        {"readings": {k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()}}
    )
    return res


def misses() -> dict:
    """Where the shipped next-game pass rating misses (actual - forecast, points of pressure rate),
    test seasons, by a few lenses known before the game; 90% intervals resample team-seasons."""
    out = K.Report("misses")
    out(
        "# line-play: where the shipped next-game pass rating misses (2018-2024; actual minus forecast, points of pressure rate)",
        "",
    )
    g = L.features().filter(c("season").is_in(L.TEST))
    fp = pl.read_parquet(L.F.D.cache_dir() / "forecast_pass.parquet")
    g = g.join(fp, on=["game_id", "team"]).filter(c("pass_next_mean").is_finite())
    prev_qb = g.sort("kickoff").with_columns(pq=c("qb_id").shift(1).over("team"))
    g = prev_qb.with_columns(
        weeks=pl.when(c("week") <= 4).then(pl.lit("weeks 1-4")).when(c("week") <= 12).then(pl.lit("weeks 5-12")).otherwise(pl.lit("weeks 13+")),
        new_qb=pl.when(c("qb_id") != c("pq")).then(pl.lit("a different starter from last game")).otherwise(pl.lit("the same starter")),
        five=pl.when(c("five_snaps") < 100).then(pl.lit("a new five (under 100 snaps together)")).otherwise(pl.lit("a five with 100+ snaps together")),
        miss=100 * (c("poe") - c("pass_next_mean")),
    )  # fmt: skip
    out("| Lens | Group | Rows | Average miss | 90% interval |", "|---|---|---|---|---|")
    res = {}
    rng = K.rng(21)
    for lens in ("weeks", "new_qb", "five"):
        for grp in sorted(g[lens].unique().to_list()):
            x = g.filter(c(lens) == grp)
            m, w, ids = x["miss"].to_numpy(), x["pn"].to_numpy(), x["ts_id"].to_numpy()
            _, inv = np.unique(ids, return_inverse=True)
            a, b = np.bincount(inv, m * w), np.bincount(inv, w)
            idx = rng.integers(0, len(a), (2000, len(a)))
            lo, hi = np.percentile(a[idx].sum(1) / b[idx].sum(1), [5, 95])
            avg = float(np.sum(m * w) / np.sum(w))
            res[f"{lens}|{grp}"] = (avg, lo, hi)
            out(f"| {lens} | {grp} | {x.height:,} | {avg:+.2f} | {lo:+.2f} to {hi:+.2f} |")
    out.save()
    return res


def i302() -> dict:
    """I302: a week-of-season term beside rung 1, tested on 2008-2015 only (sacks and hits over
    expected, next game): the misses table that suggested it read 2018-2024."""
    out = K.Report("i302")
    out(
        "# line-play: I302, a week-of-season term (odds in build/ODDS.md, written before this ran)",
        "",
    )
    g = (
        L.features()
        .filter(c("season") >= 2007)
        .with_columns(w14=(c("week") <= 4).cast(pl.Float64), w13=(c("week") >= 13).cast(pl.Float64))
    )
    res = {}
    for y, w, hz in (("sh_oe", "n", "next game"),):
        res[hz] = L.compare(out, g, y, w, L.walk(g, SH, y, w), L.walk(g, [*SH, "w14", "w13"], y, w),
                            f"I302 beside rung 1, {hz}, 2008-2015", "sacks and hits", hz + " I302", L.EARLIER)  # fmt: skip
        L.compare(out, g, y, w, L.walk(g, SH, y, w), L.walk(g, [*SH, "w14", "w13"], y, w),
                  "  (the same on 2018-2024, where the misses were seen: not a test)", "sacks and hits", hz + " I302 test", L.TEST)  # fmt: skip
    co = K.walk_coefs(
        np.column_stack([np.ones(g.height), L.arr(g, [*SH, "w14", "w13"])]),
        g["sh_oe"].to_numpy(),
        g["n"].to_numpy(),
        g["season"].to_numpy(),
    )
    out(
        f"  the fit for 2015: weeks 1-4 {100 * co[2015][2]:+.2f} points, weeks 13+ {100 * co[2015][3]:+.2f} points of sacks-and-hits rate"
    )
    out.save()
    L.write_gains()
    K.save_verdicts(
        {"I302": {k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()}}
    )
    return res


def run_plain() -> dict:
    """A reading for the CEO (decision 0064, call 14): the run ladder's shipped rung on the brief's
    plain target (yards before contact a carry less the season's league average, the defense's
    habit left in), beside the build's target (the defense's habit out)."""
    out = K.Report("run_plain")
    out(
        "# line-play: run blocking on the brief's plain target (the defense's habit left in), a reading",
        "",
    )
    g = L.features().filter(c("season") >= 2018, c("yb_oe").is_not_null())
    g = g.with_columns(yb_plain=c("ybc") / c("car") - c("yb_mu"))
    g = g.sort("kickoff", "team").with_columns(
        yp_rest=(c("yb_plain") * c("car")).reverse().cum_sum().reverse().over("team", "season")
        / c("rcar")
    )
    res = {}
    for y, w, hz in (
        ("yb_plain", "car", "next game"),
        ("yp_rest", "rcar", "rest of season"),
        ("yb_oe", "car", "next game, the build's target"),
    ):
        f0 = L.walk(g, [], y, w)
        res[f"r1|{hz}"] = L.compare(
            out,
            g,
            y,
            w,
            f0,
            L.walk(g, ["m_yb"], y, w),
            f"rung 1 against the league average, {hz}",
            "run plain",
            hz + " r1",
            L.TEST_RUN,
        )
        res[f"r2|{hz}"] = L.compare(
            out,
            g,
            y,
            w,
            f0,
            L.walk(g, ["m_yb", "prior_yb"], y, w),
            f"rung 2 against the league average, {hz}",
            "run plain",
            hz + " r2",
            L.TEST_RUN,
        )
    out.save()
    L.write_gains()
    K.save_verdicts(
        {
            "run_plain": {
                k: {a: b for a, b in v.items() if a != "per_season"} for k, v in res.items()
            }
        }
    )
    return res


def consistency() -> dict:
    """Test 2 for the build's new measures (CLAUDE.md, "Two tests for every new measure"): split
    halves (odd against even weeks) and season to season, per team-season, weighted by dropbacks
    (carries)."""
    out = K.Report("consistency")
    out(
        "# line-play: is each new measure consistent? (team-seasons)",
        "",
        "| Measure | Seasons | Split half (a full season) | Season to season | Pairs |",
        "|---|---|---|---|---|",
    )
    g = L.features().with_columns(
        pf_oe=c("pf_adj") / c("pf_n"), sh_live=c("sh_adj") / c("n"), yb_live=c("yb_adj") / c("car")
    )
    res = {}
    for lab, col, w, lo in (("sacks and hits over expected (the target's measure)", "sh_oe", "n", 2007), ("sacks and hits over expected, live (the rating's input)", "sh_live", "n", 2007),
                            ("PFR's pressures over expected, live", "pf_oe", "pf_n", 2018), ("yards before contact over expected, the defense out", "yb_oe", "car", 2018)):  # fmt: skip
        x = g.filter(c("season") >= lo, c(col).is_finite(), c(w) > 0).with_columns(h=c("week") % 2)
        hs = (
            x.group_by("team", "season", "h")
            .agg(v=(c(col) * c(w)).sum() / c(w).sum())
            .pivot(on="h", index=["team", "season"], values="v")
            .drop_nulls()
        )
        rh = _r(hs["0"], hs["1"])
        s = x.group_by("team", "season").agg(v=(c(col) * c(w)).sum() / c(w).sum())
        p = s.join(s.select("team", season=c("season") - 1, v1="v"), on=["team", "season"])
        rs = _r(p["v"], p["v1"])
        res[col] = {"split": rh, "season": rs}
        out(f"| {lab} | {lo}-2024 | {rh:.2f} ({2 * rh / (1 + rh):.2f}) | {rs:.2f} | {p.height} |")
    out.save()
    return res
