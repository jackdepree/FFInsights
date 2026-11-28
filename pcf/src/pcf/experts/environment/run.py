"""Environment's build (the agreed brief; decision 0057): the totals ladder and each team's
points, the play mix and yards a play, ranges, the earlier-seasons check (W14), the forecast
against the observed weather, the ideas (I194, I195, I210, I56, H128), the leakage checks, the
saved walk-forward history and the report. The 2025 vault stays closed.

    python -m pcf.experts.environment.run            # everything, logged to MLflow
    python -m pcf.experts.environment.run --no-log   # the report only
"""

# ruff: noqa: E501  (the report's sentences)
from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S

c = pl.col
REPORT = Path(__file__).resolve().parents[4] / "projects" / D.ID / "build" / "report.txt"
VERSION = "v1"


def totals(g: pl.DataFrame, out: S.Report, seed: int, copies: list[pl.DataFrame]) -> dict:
    x = S.totals_rows(g)
    bad = x.filter(D.bad_weather())["game_id"]
    out(
        f"\n== Totals: rows {x.height:,} games 1999-2024 with weather and a close; bad-weather "
        f"games {bad.len():,}; 15+ mph {x.filter(~c('dome') & (c('wind') >= 15)).height}"
    )
    xc = [S.totals_rows(k) for k in copies]

    def base(test):
        return S.fixed(x, "close_total", test, "total")

    tax = list(D.GAME_X)
    r = S.ladder(
        x, "total", base, D.GAME_X, S.GAME_BANDS, S.TEST, "close_total", bad, xc, seed, tax
    )
    S.say_ladder(out, "Totals beside the closing total, walk-forward 2016-2024", r, "total")
    icpt = L.walk(x, "total", [], S.TEST, offset="close_total")
    out(
        f"  check: an intercept alone beside the close {L.gain(icpt, base(S.TEST), seed=seed).fmt()}"
    )
    w15 = x.filter(~c("dome") & (c("wind") >= 15))["game_id"]
    ship = S.shipped(r)
    for name in ("linear", "bands"):
        out(
            f"  the {name} rung on 15+ mph games: {L.gain(r[name].walk, base(S.TEST), w15, seed).fmt()}"
        )
    # the earlier-seasons check (W14)
    e = S.ladder(x, "total", base, D.GAME_X, S.GAME_BANDS, S.EARLIER, "close_total", bad, [], seed)
    out(
        f"  earlier seasons 2008-2015 (W14): linear {e['linear'].gain.fmt()}; bands against linear "
        f"{e['bands'].gain.fmt()}; by season "
        + ", ".join(f"{s} {S.pct(v)}" for s, v in e["linear"].seasons.items())
    )
    out.metric("total_earlier_linear", e["linear"].gain.share)
    # ranges
    lin_cols = {"baseline": [], "linear": D.GAME_X, "bands": S.GAME_BANDS}.get(ship, D.GAME_X)
    const = L.walk(x, "total", lin_cols, S.TEST, offset="close_total")
    cond = L.walk(x, "total", lin_cols, S.TEST, offset="close_total", var_cols=D.GAME_X)
    rg = L.range_gain(cond, const, seed)
    what = "an intercept" if not lin_cols else "the tax"
    out(
        f"  ranges (a normal around the shipped rung, {ship}: the close plus {what}): constant spread, 80% coverage "
        + cover_by(const, x)
        + f"; range score {L.range_score(const):.3f} points"
    )
    out(
        "    a spread that moves with the conditions: coverage "
        + cover_by(cond, x)
        + f"; range score against constant {rg.fmt()}"
    )
    out.metric("total_range_cond_gain", rg.share)
    out.metric("total_coverage", L.coverage(const))
    keep_cond = rg.clear()
    # points per team
    return {
        "x": x,
        "rungs": r,
        "ship": ship,
        "ranges": cond if keep_cond else const,
        "cond_ranges": keep_cond,
        "earlier": e,
    }


def cover_by(w: pl.DataFrame, x: pl.DataFrame) -> str:
    j = w.join(x.select("game_id", "dome", "wind"), on="game_id", how="left")
    parts = [
        ("all", j),
        ("outdoors", j.filter(~c("dome"))),
        ("domes", j.filter(c("dome"))),
        ("15+ mph", j.filter(~c("dome") & (c("wind") >= 15))),
    ]
    return ", ".join(f"{n} {100 * L.coverage(d):.1f}% ({d.height})" for n, d in parts if d.height)


def forecast_check(g: pl.DataFrame, out: S.Report, seed: int, ship_cols: Sequence[str]) -> None:
    out("\n== The forecast against the observed weather (totals, the shipped linear rung)")
    x = S.totals_rows(g)
    xo = S.observed_conditions(g).filter(c("total").is_not_null() & c("close_total").is_not_null())
    ids = x.filter(c("season").is_in(S.FORECAST) & c("obs_ok"))["game_id"]
    base = S.fixed(x, "close_total", S.FORECAST, "total")
    wf = L.walk(x, "total", ship_cols, S.FORECAST, offset="close_total")
    wo = L.walk(xo, "total", ship_cols, S.FORECAST, offset="close_total")
    gf, go = L.gain(wf, base, ids, seed), L.gain(wo, base, ids, seed)
    ratio = gf.share / go.share if go.share else float("nan")
    out(
        f"  2022-2024, the same {ids.len()} games: the forecast {gf.fmt()}; the observed weather "
        f"(trained on observed too) {go.fmt()}; ratio {ratio:.2f}"
    )
    out.metric("forecast_gain_2022", gf.share)
    out.metric("observed_gain_2022", go.share)
    err = S.error_draws(g)
    out(
        f"  the forecast's miss ({len(err)} games): wind mean {err[:, 0].mean():+.2f} mph (sd "
        f"{err[:, 0].std():.2f}); temperature {err[:, 1].mean():+.2f}°F (sd {err[:, 1].std():.2f}); "
        f"precipitation sd {err[:, 2].std():.3f} in/h"
    )
    b16 = S.fixed(x, "close_total", S.TEST, "total")
    clean = L.walk(x, "total", ship_cols, S.TEST, offset="close_total")
    shares = []
    for k in range(5):
        w = L.walk(
            x,
            "total",
            ship_cols,
            S.TEST,
            offset="close_total",
            transform=S.with_error(err, seed + k),
        )
        shares.append(L.gain(w, b16, seed=seed).share)
    g0 = L.gain(clean, b16, seed=seed).share
    out(
        f"  2016-2024 with the forecast's miss added to the stand-in rows (5 draws): "
        f"{S.pct(np.mean(shares))} ({S.pct(min(shares))} to {S.pct(max(shares))}) against "
        f"{S.pct(g0)} without; {np.mean(shares) / g0:.0%} kept"
    )
    out.metric("total_with_miss", float(np.mean(shares)))


def points(
    t: pl.DataFrame, g: pl.DataFrame, out: S.Report, seed: int, gcopies: list[pl.DataFrame]
) -> dict:
    x = L.with_bands(t.filter(c("has_weather") & c("implied").is_not_null()))
    bad = x.filter(D.bad_weather())["game_id"].unique()
    xc = [
        L.with_bands(
            S.team_copy(t, k).join(x.select("game_id", "team"), on=["game_id", "team"], how="semi")
        )
        for k in gcopies
    ]

    def base(test):
        return S.fixed(x, "implied", test, "points")

    r = S.ladder(
        x, "points", base, D.TEAM_X, S.TEAM_BANDS, S.TEST, "implied", bad, xc, seed, list(D.TEAM_X)
    )
    S.say_ladder(
        out, "Each team's points beside its implied points (the close), 2016-2024", r, "points"
    )
    e = S.ladder(x, "points", base, D.TEAM_X, S.TEAM_BANDS, S.EARLIER, "implied", bad, [], seed)
    out(f"  earlier seasons 2008-2015 (W14): linear {e['linear'].gain.fmt()}")
    out.metric("points_earlier_linear", e["linear"].gain.share)
    ship = S.shipped(r)
    cols = {"baseline": [], "linear": D.TEAM_X, "bands": S.TEAM_BANDS}.get(ship, D.TEAM_X)
    sw = L.walk(x, "points", cols, S.TEST, offset="implied")
    return {"x": x, "rungs": r, "ship": ship, "shipped_walk": sw}


def mix(t: pl.DataFrame, out: S.Report, seed: int, gcopies: list[pl.DataFrame]) -> dict:
    res = {}
    for o in D.MIX:
        basec = [f"{o}_prior", f"{o}_opp", "spread", "total_line"]
        x = L.with_bands(
            t.filter(c("has_weather") & c(o).is_not_null() & c(o).is_finite()).drop_nulls(basec)
        )
        bad = x.filter(D.bad_weather())["game_id"].unique()
        xc = [
            L.with_bands(
                S.team_copy(t, k).join(
                    x.select("game_id", "team"), on=["game_id", "team"], how="semi"
                )
            )
            for k in gcopies
        ]

        def base(test, x=x, basec=basec, o=o):
            return L.walk(x, o, basec, test)

        lin = [*basec, *D.TEAM_X]
        bands = [*basec, *S.TEAM_BANDS]
        r = S.ladder(x, o, base, lin, bands, S.TEST, None, bad, xc, seed, list(D.TEAM_X))
        S.say_ladder(
            out,
            f"The play mix: {D.LABEL[o]} beside the previous-8 means and the lines, 2016-2024 "
            f"({x.height:,} team-games)",
            r,
            o,
        )
        e = S.ladder(x, o, base, lin, bands, S.EARLIER, None, bad, [], seed)
        out(
            f"  earlier seasons 2008-2015 (W14): linear {e['linear'].gain.fmt()}; bad weather {e['linear'].bad.fmt()}"
        )
        out.metric(f"{o}_earlier_linear", e["linear"].gain.share)
        ship = S.shipped(r)
        w = r[ship if ship != "trees" else "linear"].walk
        out("  ranges (shipped rung, constant spread): 80% coverage " + cover_team(w, x))
        out.metric(f"{o}_coverage", L.coverage(w))
        res[o] = {
            "x": x,
            "rungs": r,
            "ship": ship,
            "base": basec,
            "shipped_walk": r[ship if ship in ("baseline", "linear", "bands") else "linear"].walk,
        }
    return res


def cover_team(w: pl.DataFrame, x: pl.DataFrame) -> str:
    j = w.join(
        x.select("game_id", "team", "dome", "wind", "precip", "cold"),
        on=["game_id", "team"],
        how="left",
    )
    parts = [
        ("all", j),
        ("outdoors", j.filter(~c("dome"))),
        ("bad weather", j.filter(D.bad_weather())),
    ]
    return ", ".join(f"{n} {100 * L.coverage(d):.1f}% ({d.height:,})" for n, d in parts if d.height)


def i56(mx: dict, out: S.Report, seed: int) -> None:
    out(
        "\n== I56 (teams run more after a bye): long rest (13+ days) beside the previous-8 means and the lines"
    )
    for o in ("runs", "dropbacks"):
        x, basec = mx[o]["x"], mx[o]["base"]
        r = S.terms_gain(
            x,
            o,
            ["long_rest"],
            S.TEST,
            c("long_rest"),
            seed,
            base_cols=basec,
            shuffle=["long_rest"],
        )
        f = L.fit(x.filter(c("season") <= 2024), x[o].to_numpy(), [*basec, "long_rest"])
        se = np.sqrt(np.diag(f.cov))
        out(
            f"  {o}: on the off-bye rows {r['gain'].fmt()} (copies' best {S.pct(r['copies_max'])}; counts {r['counts']}); "
            f"all rows {r['all'].fmt()}; long rest {f.beta[-1]:+.2f} a game (se {se[-1]:.2f}), 2000-2024"
        )
        out.metric(f"i56_{o}", r["gain"].share)


def wind_bet(tot: dict, g: pl.DataFrame, out: S.Report, seed: int) -> None:
    x = tot["x"]
    w = tot["rungs"]["linear"].walk.join(
        x.select("game_id", "close_total", "open_total", "wind", "dome"), on="game_id"
    )
    w = w.with_columns(line=c("close_total"))
    rec = S.under_record(w, "line")
    out(
        "\n== I194, the wind bet: the under where the linear tax's total sits 1.5+ points under the close, "
        "2016-2024 (the linear rung, shipped or not: discovery)"
    )
    out(
        f"  {rec['wins']} of {rec['bets']} won ({100 * rec['rate']:.1f}%; 90% {100 * rec['lo']:.1f}% to "
        f"{100 * rec['hi']:.1f}%; {rec['pushes']} pushes); break-even at -110 is 52.4%"
    )
    for edge in (1.0, 2.0):
        r2 = S.under_record(w, "line", edge)
        out(f"  at {edge:.1f}+ points: {r2['wins']} of {r2['bets']} ({100 * r2['rate']:.1f}%)")
    out.metric("i194_bets", rec["bets"])
    out.metric("i194_rate", rec["rate"])
    by = (
        w.filter(c("mean") <= c("line") - 1.5)
        .group_by("season")
        .agg(bets=pl.len(), won=(c("y") < c("line")).sum())
        .sort("season")
    )
    out("  by season: " + ", ".join(f"{s} {wn}/{b}" for s, b, wn in by.iter_rows()))
    # beside the close, and beside the opener (I210), on the same games 2022-2024
    o = x.filter(c("season").is_in(S.FORECAST) & c("open_total").is_not_null())
    bc, tc = S.leftover(o, "total", "close_total", D.GAME_X)
    bo, to = S.leftover(o, "total", "open_total", D.GAME_X)
    out(
        f"\n== I210: the market and the wind between the open and the close (2022-2024, {o.height} games with ESPN's opener)"
    )
    out(
        f"  wind's leftover beside the close {bc[1]:+.3f} a mph (t {tc[1]:+.1f}); beside the opener {bo[1]:+.3f} (t {to[1]:+.1f})"
    )
    move = o.with_columns(move=c("close_total") - c("open_total"))
    bm, tm = S.leftover(move.with_columns(z=pl.lit(0.0)), "move", "z", D.GAME_X)
    out(
        f"  the total's move from open to close on wind: {bm[1]:+.3f} points a mph (t {tm[1]:+.1f}); "
        f"mean move {move['move'].mean():+.2f}"
    )
    wo = w.filter(c("open_total").is_not_null()).with_columns(lean=c("mean") - c("close_total"))
    bets = wo.filter(c("open_total") + c("lean") <= c("open_total") - 1.5)
    down = int((bets["close_total"] < bets["open_total"]).sum())
    same = int((bets["close_total"] == bets["open_total"]).sum())
    won = int((bets["y"] < bets["open_total"]).sum())
    lost = int((bets["y"] > bets["open_total"]).sum())
    out(
        f"  the model's under bets at the open (its lean beyond the close 1.5+ under): {bets.height}; the total fell "
        f"to the close in {down}, stayed in {same}, rose in {bets.height - down - same}; the under at the open won "
        f"{won} of {won + lost}"
    )
    out.metric("i210_close_wind", bc[1])
    out.metric("i210_open_wind", bo[1])
    out.metric("i210_bets", bets.height)
    out.metric("i210_fell", down)
    w15 = w.filter(~c("dome") & (c("wind") >= 15) & c("season").is_in(S.FORECAST))
    out(
        f"  15+ mph forecast games 2022-2024: {w15.height}; total less the close {(w15['y'] - w15['line']).mean():+.2f}"
    )


def i195(g: pl.DataFrame, elo: pl.DataFrame, out: S.Report, seed: int) -> None:
    out(
        "\n== I195: the cold mix beside Elo's margin and the closing spread (walk-forward; copies shuffle the flag)"
    )
    x = S.cold_mix(g).filter(c("has_weather") & c("margin").is_not_null())
    x = x.with_columns(r_close=c("margin") - c("close_spread"))
    r = S.terms_gain(
        x.drop_nulls("r_close"),
        "r_close",
        ["cold_mix"],
        S.TEST,
        c("cold_mix") >= 0,
        seed,
        shuffle=["cold_mix"],
    )
    n = int(x.filter(c("season").is_in(S.TEST))["cold_mix"].sum())
    out(
        f"  beside the closing spread, 2016-2024 (all games; {n} cold-mix games): {r['gain'].fmt()}; copies' best "
        f"{S.pct(r['copies_max'])}; counts {r['counts']}"
    )
    xe = x.join(elo, on="game_id", how="inner").with_columns(r_elo=c("margin") - c("elo"))
    re = S.terms_gain(
        xe, "r_elo", ["cold_mix"], range(2017, 2025), c("cold_mix") >= 0, seed, shuffle=["cold_mix"]
    )
    out(
        f"  beside Elo, 2017-2024 (trained from 2016): {re['gain'].fmt()}; copies' best {S.pct(re['copies_max'])}; "
        f"counts {re['counts']}"
    )
    cm = x.filter((c("cold_mix") > 0) & c("season").is_in(S.TEST))
    out(
        f"  in sample, 2016-2024: cold-mix games beat the close by {cm['r_close'].mean():+.2f} ({cm.height} games)"
    )
    out.metric("i195_close", r["gain"].share)
    out.metric("i195_elo", re["gain"].share)


def h128(
    g: pl.DataFrame,
    t: pl.DataFrame,
    tend: pl.DataFrame,
    mixr: pl.DataFrame,
    mx: dict,
    out: S.Report,
    seed: int,
) -> None:
    out("\n== H128 (the CEO's, 30%): roles and schemes as a matchup in the weather")
    z = [f"mix_z{i}" for i in range(6)]
    side = tend.join(mixr.drop("as_of"), on=["team", "season"], how="inner")
    home = side.rename({k: f"h_{k}" for k in ["proe_last", *z]}).rename({"team": "home_team"})
    away = side.rename({k: f"a_{k}" for k in ["proe_last", *z]}).rename({"team": "away_team"})
    x = (
        g.filter(c("has_weather") & c("margin").is_not_null() & (c("season") >= 2017))
        .join(home, on=["home_team", "season"], how="inner")
        .join(away, on=["away_team", "season"], how="inner")
    )
    d = ["proe_last", *z]
    x = x.with_columns([(c(f"h_{k}") - c(f"a_{k}")).alias(f"d_{k}") for k in d])
    x = x.with_columns(
        [(c(f"d_{k}") * c("wind")).alias(f"dw_{k}") for k in d]
        + [(c(f"d_{k}") * c("precip")).alias(f"dp_{k}") for k in d]
        + [(c("margin") - c("close_spread")).alias("r")]
    )
    rough = ~c("dome") & ((c("wind") >= 15) | (c("precip") >= 0.02))
    terms = [f"d{p}_{k}" for p in ("w", "p") for k in d]
    test = range(2018, 2025)
    full = S.terms_gain(
        x,
        "r",
        [f"d_{k}" for k in d] + terms,
        test,
        rough,
        seed,
        shuffle=[f"d_{k}" for k in d] + terms,
    )
    wx = S.terms_gain(
        x, "r", terms, test, rough, seed, base_cols=[f"d_{k}" for k in d], shuffle=terms
    )
    nr = x.filter(rough & c("season").is_in(list(test))).height
    out(
        f"  the margin beside the closing spread, 2018-2024 (trained from 2017; {nr} games in 15+ mph or rain):"
    )
    out(
        f"    the matchup and its weather terms against the spread alone: {full['gain'].fmt()}; copies' best "
        f"{S.pct(full['copies_max'])}; counts {full['counts']}"
    )
    out(
        f"    the weather terms beside the matchup alone: {wx['gain'].fmt()}; copies' best {S.pct(wx['copies_max'])}"
    )
    out.metric("h128_margin", full["gain"].share)
    # the scheme alone (last season's neutral pass rate over expected), trained from 2001
    xs1 = (
        g.filter(c("has_weather") & c("margin").is_not_null())
        .join(
            tend.rename({"team": "home_team", "proe_last": "h_p"}),
            on=["home_team", "season"],
            how="inner",
        )
        .join(
            tend.rename({"team": "away_team", "proe_last": "a_p"}),
            on=["away_team", "season"],
            how="inner",
        )
        .with_columns(d=c("h_p") - c("a_p"))
        .with_columns(
            dw=c("d") * c("wind"), dp=c("d") * c("precip"), r=c("margin") - c("close_spread")
        )
        .drop_nulls("r")
    )
    sch = S.terms_gain(xs1, "r", ["d", "dw", "dp"], S.TEST, rough, seed, shuffle=["d", "dw", "dp"])
    sw = S.terms_gain(
        xs1, "r", ["dw", "dp"], S.TEST, rough, seed, base_cols=["d"], shuffle=["dw", "dp"]
    )
    n1 = xs1.filter(rough & c("season").is_in(S.TEST)).height
    out(
        f"    the scheme alone (the pass-rate gap and its wind and rain terms), 2016-2024, trained from 2001 "
        f"({n1} games): {sch['gain'].fmt()}; copies' best {S.pct(sch['copies_max'])}; counts {sch['counts']}; "
        f"its weather terms beside the gap {sw['gain'].fmt()}"
    )
    out.metric("h128_scheme", sch["gain"].share)
    out.metric("h128_weather_terms", wx["gain"].share)
    # the side bet, in sample: the more run-heavy side in 15+ mph wind or rain
    xs = x.filter(rough)
    run_home = xs["d_proe_last"] < 0
    edge = np.where(run_home.to_numpy(), xs["r"].to_numpy(), -xs["r"].to_numpy())
    out(
        f"  side (in sample, 2017-2024, {xs.height} games): the more run-heavy side beats the spread by "
        f"{edge.mean():+.2f} points (se {edge.std(ddof=1) / np.sqrt(len(edge)):.2f})"
    )
    out.metric("h128_side", float(edge.mean()))
    # each side's dropbacks beside the shipped play-mix rung
    o = "dropbacks"
    r = mx[o]["rungs"][mx[o]["ship"] if mx[o]["ship"] != "trees" else "linear"]
    res = r.walk.select("game_id", "team", res=c("y") - c("mean"))
    own = side.select("team", "season", own_proe="proe_last", **{f"own_{k}": k for k in z})
    tt = (
        t.join(res, on=["game_id", "team"], how="inner")
        .join(own, on=["team", "season"], how="inner")
        .join(
            own.rename(
                {
                    "team": "opponent",
                    **{k: k.replace("own_", "opp_") for k in own.columns if k.startswith("own_")},
                }
            ),
            on=["opponent", "season"],
            how="inner",
        )
    )
    dd = ["proe", *z]
    tt = tt.with_columns([(c(f"own_{k}") - c(f"opp_{k}")).alias(f"d_{k}") for k in dd])
    tt = tt.with_columns(
        [(c(f"d_{k}") * c("wind")).alias(f"dw_{k}") for k in dd]
        + [(c(f"d_{k}") * c("precip")).alias(f"dp_{k}") for k in dd]
    )
    tterms = [f"d{p}_{k}" for p in ("w", "p") for k in dd]
    rough_t = ~c("dome") & ((c("wind") >= 15) | (c("precip") >= 0.02))
    dm = S.terms_gain(
        tt,
        "res",
        tterms,
        range(2018, 2025),
        rough_t,
        seed,
        base_cols=[f"d_{k}" for k in dd],
        shuffle=tterms,
    )
    out(
        f"  each side's dropbacks, the weather terms beside the matchup, 2018-2024 (on the shipped rung's misses): "
        f"{dm['gain'].fmt()}; copies' best {S.pct(dm['copies_max'])}"
    )
    out.metric("h128_dropbacks", dm["gain"].share)


def sanity(tot: dict, pts: dict, mx: dict, out: S.Report) -> None:
    out("\n== Football sanity: the tax in plain units (each linear rung fit on 1999/2000-2024)")
    x = tot["x"]
    f = L.fit(x, (x["total"] - x["close_total"]).to_numpy(), D.GAME_X)
    fr = L.fit(x, x["total"].to_numpy(), D.GAME_X)
    co = dict(zip(D.GAME_X, f.beta[1:], strict=True))
    cr = dict(zip(D.GAME_X, fr.beta[1:], strict=True))
    out(
        f"  the total, raw: 20 mph wind {20 * cr['wind']:+.1f} points; 0.05 in/h rain {0.05 * cr['precip']:+.1f}; "
        f"20°F {30 * cr['cold']:+.1f}; dome {cr['dome']:+.1f}; altitude {cr['altitude']:+.1f}; prime time {cr['primetime']:+.1f}"
    )
    out(
        f"  the total beyond the close: 20 mph {20 * co['wind']:+.1f}; 0.05 in/h {0.05 * co['precip']:+.1f}; "
        f"20°F {30 * co['cold']:+.1f}; dome {co['dome']:+.1f}; altitude {co['altitude']:+.1f}"
    )
    for o in D.MIX:
        xm, basec = mx[o]["x"], mx[o]["base"]
        fm = L.fit(xm, xm[o].to_numpy(), [*basec, *D.TEAM_X])
        cm = dict(zip([*basec, *D.TEAM_X], fm.beta[1:], strict=True))
        out(
            f"  {D.LABEL[o]} a team, beside its means and the lines: 20 mph {20 * cm['wind']:+.3g}; 0.05 in/h "
            f"{0.05 * cm['precip']:+.3g}; 20°F {30 * cm['cold']:+.3g}; dome {cm['dome']:+.3g}; long rest {cm['long_rest']:+.3g}; "
            f"short rest {cm['short_rest']:+.3g}"
        )
    xp = pts["x"]
    fp = L.fit(xp, (xp["points"] - xp["implied"]).to_numpy(), D.TEAM_X)
    cp = dict(zip(D.TEAM_X, fp.beta[1:], strict=True))
    out(
        f"  a team's points beyond its implied points: 20 mph {20 * cp['wind']:+.2f}; 0.05 in/h {0.05 * cp['precip']:+.2f}"
    )


def history(tot: dict, pts: dict, mx: dict, run_id: str) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The walk-forward history in the standard schema: game rows (total, total_tax,
    total_beyond_close) and team-game rows (each outcome and its tax)."""
    std = dict(
        model=pl.lit(D.ID),
        model_version=pl.lit(VERSION),
        run_id=pl.lit(run_id),
        cadence=pl.lit(D.CADENCE),
    )
    x = tot["x"]
    lin = L.normal_ranges(tot["rungs"]["bands" if tot["ship"] == "bands" else "linear"].walk)
    kick = x.select("game_id", "kickoff", "close_total")
    gw = lin.join(kick, on="game_id")
    shp = L.normal_ranges(tot["ranges"]).join(kick, on="game_id")
    z = L.Z90
    rows = [
        shp.select(
            "game_id",
            "season",
            "week",
            as_of="kickoff",
            train_end="train_end",
            quantity=pl.lit("total"),
            mean="mean",
            q10="q10",
            q50="q50",
            q90="q90",
        ),
        gw.select(
            "game_id",
            "season",
            "week",
            as_of="kickoff",
            train_end="train_end",
            quantity=pl.lit("total_beyond_close"),
            mean=c("mean") - c("close_total"),
            q10=c("q10") - c("close_total"),
            q50=c("mean") - c("close_total"),
            q90=c("q90") - c("close_total"),
        ),
        gw.select(
            "game_id",
            "season",
            "week",
            as_of="kickoff",
            train_end="train_end",
            quantity=pl.lit("total_tax"),
            mean="tax",
            q10=c("tax") - z * c("tax_se"),
            q50="tax",
            q90=c("tax") + z * c("tax_se"),
        ),
    ]
    game = pl.concat(rows).with_columns(**std)
    trows = []
    for name, res in [("points", pts), *[(o, mx[o]) for o in D.MIX]]:
        lin_r = res["rungs"]["bands" if res["ship"] == "bands" else "linear"].walk
        xx = res["x"].select("game_id", "team", "kickoff")
        shipped_w = L.normal_ranges(res["shipped_walk"].join(xx, on=["game_id", "team"]))
        w = lin_r.join(xx, on=["game_id", "team"])
        trows.append(
            shipped_w.select(
                "game_id",
                "team",
                "season",
                "week",
                as_of="kickoff",
                train_end="train_end",
                quantity=pl.lit(name),
                mean="mean",
                q10="q10",
                q50="q50",
                q90="q90",
            )
        )
        trows.append(
            w.select(
                "game_id",
                "team",
                "season",
                "week",
                as_of="kickoff",
                train_end="train_end",
                quantity=pl.lit(f"{name}_tax"),
                mean="tax",
                q10=c("tax") - z * c("tax_se"),
                q50="tax",
                q90=c("tax") + z * c("tax_se"),
            )
        )
    team = pl.concat(trows).with_columns(**std)
    return game, team


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-log", action="store_true", help="the report only: no MLflow run")
    ap.add_argument("--skip-checks", action="store_true")
    ap.add_argument(
        "--yardstick", action="store_true", help="also score the play mix on the team yards board"
    )
    args = ap.parse_args(argv)
    seed = get_config().seed
    out = S.Report()
    v = D.view()
    g = D.games(v)
    t = D.team_games(v, g)
    out(
        f"environment build {VERSION}: {g.height:,} regular-season games 1999-2024 ({g['wx_source'].value_counts().sort('wx_source').rows()}), "
        f"{t.height:,} team-games 2000-2024; the 2025 vault closed; {S.COPIES} shuffled-weather copies a rung"
    )
    copies = S.game_copies(g, seed)
    tot = totals(g, out, seed, copies)
    forecast_check(g, out, seed, D.GAME_X if tot["ship"] != "bands" else S.GAME_BANDS)
    pts = points(t, g, out, seed, copies)
    mx = mix(t, out, seed, copies)
    i56(mx, out, seed)
    wind_bet(tot, g, out, seed)
    i195(g, D.elo_margin(v), out, seed)
    h128(g, t, D.last_season_tendencies(v), D.role_mix(v), mx, out, seed)
    sanity(tot, pts, mx, out)
    if args.yardstick:
        yardstick(mx, out, seed)
    checks = {}
    if not args.skip_checks:
        from pcf.experts.environment import checks as K

        walks = [
            tot["rungs"]["linear"].walk,
            pts["rungs"]["linear"].walk,
            *[mx[o]["rungs"]["linear"].walk for o in D.MIX],
        ]
        checks = K.run_all(out, seed, walks)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(out.lines) + "\n", encoding="utf-8")
    season_table(tot, pts, mx).write_csv(REPORT.with_name("gains_by_season.csv"))
    if args.no_log:
        return
    from pcf.core import tracking

    game, team = history(tot, pts, mx, "pending")
    train_end = team["train_end"].max()
    with tracking.attempt(
        D.ID,
        train_end=train_end,
        name=f"environment {VERSION}",
        params={
            "copies": S.COPIES,
            "test": "2016-2024",
            "earlier": "2008-2015",
            "shipped_total": tot["ship"],
        },
    ) as run:
        rid = run.info.run_id
        game, team = history(tot, pts, mx, rid)
        folder = get_config().zone("outputs") / D.ID / rid
        folder.mkdir(parents=True, exist_ok=True)
        team.write_parquet(folder / "history.parquet")
        game.write_parquet(folder / "game.parquet")
        for name in ("linear", "bands", "trees"):
            with tracking.rung(f"total_{name}") as r:
                g_ = tot["rungs"][name].gain
                tracking.log_metrics({"gain": g_.share, "lo": g_.lo, "hi": g_.hi})
                r.takeaways(
                    f"totals {name} against {tot['rungs'][name].vs}: {g_.fmt()}; kept {tot['rungs'][name].kept}"
                )
        tracking.log_metrics(out.metrics)
        tracking.log_text("\n".join(out.lines), "report.txt")
        from sklearn.linear_model import LinearRegression

        x = tot["x"]
        cols = D.GAME_X if tot["ship"] != "bands" else S.GAME_BANDS
        model = LinearRegression().fit(
            D.design(x, cols), (x["total"] - x["close_total"]).to_numpy()
        )
        tracking.log_model(model)
        if checks:
            ok = tracking.log_checks(checks)
            if ok:
                ver = tracking.register(D.ID)
                print(f"registered pcf.{D.ID} version {ver}")
        print(
            f"\nhistory: {folder} ({team.height:,} team-game rows, {game.height:,} game rows); run {rid}"
        )


def yardstick(mx: dict, out: S.Report, seed: int) -> None:
    """The play mix's tax (the linear rungs' walk-forward, made before each game) as an input to the
    yardstick's team yards board (next game), with 19 shuffled copies (the yardstick's rule)."""
    from pcf.baselines.crude import yardstick as Y

    out(
        "\n== Downstream: the play mix's tax on the yardstick's team yards board (next game, 2019-2024)"
    )
    frame = None
    for o in D.MIX:
        w = mx[o]["rungs"]["linear"].walk.select("game_id", "team", c("tax").alias(f"env_{o}_tax"))
        frame = (
            w if frame is None else frame.join(w, on=["game_id", "team"], how="full", coalesce=True)
        )
    board = Y.load_board("team", "next")
    frame = frame.join(board.features.select("game_id", "team"), on=["game_id", "team"], how="semi")
    r = Y.score_input(
        board, frame, "environment play-mix tax", fill=0.0, copies=S.COPIES, seed=seed
    )
    out(
        f"  all rows: {S.pct(r['alone'])} (90%: {S.pct(r['alone_lo'])} to {S.pct(r['alone_hi'])}); range score "
        f"{S.pct(r['range_alone'])}; copies' best {S.pct(r['copies_max'])}; counts {r['counts']} "
        f"({r['rows']:,} rows)"
    )
    out.metric("yardstick_team_next", r["alone"])


def season_table(tot: dict, pts: dict, mx: dict) -> pl.DataFrame:
    rows = []
    for what, res in [("total", tot), ("points", pts), *[(o, mx[o]) for o in D.MIX]]:
        for name in ("linear", "bands", "trees"):
            r = res["rungs"][name]
            for s, val in r.seasons.items():
                rows.append(
                    {"outcome": what, "rung": name, "against": r.vs, "season": s, "gain": val}
                )
            rows.append(
                {"outcome": what, "rung": name, "against": r.vs, "season": 0, "gain": r.gain.share}
            )
    return pl.DataFrame(rows)


if __name__ == "__main__":
    main()
