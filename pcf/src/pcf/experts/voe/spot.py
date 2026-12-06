# ruff: noqa: E501
"""The CEO's spot-check of offense's unit term (2026-12-06): `python -m pcf.experts.voe.spot`.

The unit term is a player's ridge plus-minus (every offensive player on the field, one fit a
season, half of last season's value as the prior), summed over the roster by snap share.
Compared here with the same sum without it (pooled QB, back and receiver job values).
"""

from __future__ import annotations

import warnings

import numpy as np
import polars as pl

from pcf.experts.voe import data as D
from pcf.experts.voe import ladder as L
from pcf.experts.voe import rct
from pcf.experts.voe.n9 import null_added
from pcf.experts.voe.run import REPORT, Report, fmt, main_team, pairs_of, per_season
from pcf.validation import consistency as CON
from pcf.validation import owners

c = pl.col
OUT = REPORT.parent / "spot_unit.txt"
JOBS = L.OFF


def boot_per_season(
    a: rct.Gain, b: rct.Gain, draws: int = 1000
) -> dict[int, tuple[float, float, float]]:
    """a over b, per season, 90% from resampling teams within the season."""
    rng = np.random.default_rng(0)
    res = {}
    for s in sorted(set(a.seasons)):
        m = a.seasons == s
        t = a.teams[m]
        u = np.unique(t)
        idx = [np.flatnonzero(t == k) for k in u]
        a0, a1, b1 = a.se0[m], a.se1[m], b.se1[m]
        d = []
        for _ in range(draws):
            pk = np.concatenate([idx[k] for k in rng.integers(0, len(u), len(u))])
            d.append((b1[pk].sum() - a1[pk].sum()) / a0[pk].sum())
        lo, hi = np.percentile(d, [5, 95])
        res[int(s)] = (float((b1.sum() - a1.sum()) / a0.sum()), float(lo), float(hi))
    return res


def main() -> None:
    warnings.filterwarnings("ignore")
    out = Report()
    d = D.load()
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    inp = L.Inputs(p, d["on_field"])
    v0 = {k: v for k, v in L.ship_vals(inp).items() if k in JOBS}
    pm = inp.pm.select("gsis_id", "season", v="pm")
    s_with = inp.sums(*L.OFF_CFG[:3], True)
    s_without = rct.sums_of(inp.on, v0).join(inp.known, on=["team", "season", "side"], how="left")
    cols_with, cols_wo = [*JOBS, "pm"], list(JOBS)

    # ---- 1. what it carries
    out(
        "== 1. The offense gain with and without the unit term (roster-change test; points are of last season's error)"
    )
    g1 = rct.gain(inp.tr, s_with, "offense", cols_with)
    g0 = rct.gain(inp.tr, s_wo := s_without, "offense", cols_wo)
    gu = rct.gain(inp.tr, s_with, "offense", ["pm"])
    d_, lo, hi = rct.versus(g1, g0)
    out(
        f"  2019-2024: with the term {fmt(g1)}; players' terms only {fmt(g0)}; the term alone (no job values) {fmt(gu)}"
    )
    out(
        f"  the term added over players' terms only: {100 * d_:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f}); the term carries {100 * (g1.gain - g0.gain) / g1.gain:.0f}% of the with-term gain"
    )
    e1 = rct.gain(inp.tr, s_with, "offense", cols_with, seasons=rct.EARLIER, others=True)
    e0 = rct.gain(inp.tr, s_wo, "offense", cols_wo, seasons=rct.EARLIER, others=True)
    de, le, he = rct.versus(e1, e0)
    out(
        f"  2017-2018: with {fmt(e1)}; without {fmt(e0)}; added {100 * de:+.2f} ({100 * le:+.2f} to {100 * he:+.2f})"
    )
    out("  per season, with the term / without / added over without (90% from resampling teams):")
    ps = boot_per_season(g1, g0)
    for s in sorted(ps):
        a, lo_, hi_ = ps[s]
        out(
            f"    {s}: {100 * g1.by_season[s]:+.1f} / {100 * g0.by_season[s]:+.1f} / {100 * a:+.2f} ({100 * lo_:+.2f} to {100 * hi_:+.2f})"
        )
    out("  leaving one test season out (added points over players' terms only):")
    for s in sorted(ps):
        m = g1.seasons != s
        dd = (g0.se1[m].sum() - g1.se1[m].sum()) / g1.se0[m].sum()
        out(f"    without {s}: {100 * dd:+.2f}")
    nl = null_added(inp, v0, {"offense": g0}, "pm", pm, "offense")
    out(
        f"  20 shuffled copies of the term (dealt within season and group): added points max {100 * max(nl):+.2f}, mean {100 * np.mean(nl):+.2f}; the real {100 * d_:+.2f}"
    )
    # the earlier-season pattern for the three versions of the offense window
    out(f"  the earlier-seasons per season: with {per_season(e1)}; without {per_season(e0)}")

    sd_ = rct.table(inp.tr, inp.sums(*L.DEF_CFG[:3], False), "defense")  # noqa: F841
    gdef = rct.gain(inp.tr, inp.sums(*L.DEF_CFG[:3], False), "defense", L.SHIP_COLS["defense"])
    m_w, lo_w, hi_w = rct.combined(g1, gdef)
    m_o, lo_o, hi_o = rct.combined(g0, gdef)
    out(
        f"  both sides together: with the term {m_w * 100:+.2f}% ({100 * lo_w:+.1f} to {100 * hi_w:+.1f}); without {m_o * 100:+.2f}% ({100 * lo_o:+.1f} to {100 * hi_o:+.1f}); defense {fmt(gdef)}"
    )

    # ---- 2. the rows
    out(
        "\n== 2. The rows: team-seasons with the largest unit terms (the roster's sum of last season's term x snap share; per 100 plays)"
    )
    t = s_with.filter(c("side") == "offense").select("team", "season", "pm", "known")
    tr = inp.tr.filter(c("side") == "offense").select("team", "season", "rate", "n")
    last = tr.select("team", season=c("season") + 1, last=c("rate"))
    pg = p.group_by(team=c("posteam"), season=c("season")).agg(pl.len())
    t = (
        t.join(tr, on=["team", "season"])
        .join(last, on=["team", "season"], how="left")
        .filter(c("season") >= 2017)
    )
    t = t.with_columns(per100=100 * c("pm"), pts_game=c("pm") * c("n") / 17)
    top = t.sort("pm", descending=True).head(6)
    bot = t.sort("pm").head(6)
    for lab, x in (("largest", top), ("smallest", bot)):
        out(f"  {lab}:")
        for r in x.iter_rows(named=True):
            out(
                f"    {r['team']} {r['season']}: term {r['per100']:+.2f} points per 100 plays ({r['pts_game']:+.2f} a game); last season's EPA/play over expected {100 * (r['last'] or float('nan')):+.1f}, this season's {100 * r['rate']:+.1f}; known players on the field {r['known']:.1f} of 11"
            )
    out(
        f"  spread of the term across team-seasons: sd {100 * t['pm'].std():.2f} points per 100 plays; sd of last season's rate {100 * t['last'].drop_nulls().std():.2f}"
    )
    # the players behind the extremes
    play = inp.pm
    nmap = D.load()["known"] if False else None
    best = (
        inp.on.filter(c("side") == "offense")
        .group_by("gsis_id", "season", "team")
        .agg(n=pl.len())
        .join(play.select("gsis_id", "season", "pm"), on=["gsis_id", "season"])
        .filter(c("n") >= 400)
    )
    out("  players with the biggest terms in any season (400+ plays):")
    for r in best.sort("pm", descending=True).head(8).iter_rows(named=True):
        out(f"    {r['gsis_id']} {r['team']} {r['season']}: {100 * r['pm']:+.2f}")
    out("  and the smallest:")
    for r in best.sort("pm").head(8).iter_rows(named=True):
        out(f"    {r['gsis_id']} {r['team']} {r['season']}: {100 * r['pm']:+.2f}")

    # ---- 3. consistency
    out("\n== 3. Does it repeat? (pcf.validation.consistency)")
    pmv = inp.pm.select("gsis_id", "season", "pm")
    onp = inp.on.filter(c("side") == "offense").join(pmv, on=["gsis_id", "season"], how="left")
    wk = onp.group_by("game_id", "play_id", "team", "season", "week").agg(unit=c("pm").sum())
    wk = wk.group_by("team", "season", "week").agg(unit=c("unit").mean())
    rate = p.group_by(team=c("posteam"), season=c("season"), week=c("week")).agg(
        epa_rate=c("sresid").mean()
    )
    rows = wk.join(rate, on=["team", "season", "week"])
    cs = CON.consistency(rows, ["unit", "epa_rate"])
    for r in cs.iter_rows(named=True):
        out(
            f"  {r['measure']}: week to week r {r['week_r']:.2f} ({r['week_lo']:.2f} to {r['week_hi']:.2f}); season to season r {r['season_r']:.2f} ({r['season_lo']:.2f} to {r['season_hi']:.2f}); {r['unit_seasons']} unit-seasons; verdict {r['verdict']}"
        )
        out.metric(f"spot_cons_{r['measure']}_season", r["season_r"])
    out(
        "  (the weekly 'unit' is the on-field sum of this season's terms, so its week-to-week r is partly the roster staying the same: the season-to-season r and the player-level repeat below are the tests.)"
    )
    out("  The term's player-level repeat and share kept, by position group (200+ plays):")
    team = main_team(inp.on)
    info = inp.info.select("gsis_id", "season", "group")
    tt = inp.pm.select("gsis_id", "season", x=c("pm") * c("n"), n=c("n").cast(pl.Float64))
    for g in ("QB", "RB", "WR", "TE", "OL"):
        tg = tt.join(info.filter(c("group") == g), on=["gsis_id", "season"])
        pr = pairs_of(tg, team, 200)
        if pr.height < 40:
            continue
        k = owners.kept(pr, "rate", seed=0, draws=500)
        out(
            f"    {g}: {k['pairs']} pairs ({k['movers']} movers); repeat {k['repeat']:.2f} ({k['lo90']:.2f} to {k['hi90']:.2f}); stayers {k['stayers']:.2f}, movers {k['movers_r']:.2f}; share kept {100 * k['share_kept']:.0f}%"
        )
        out.metric(f"spot_unit_repeat_{g}", k["repeat"])

    # ---- 4. in disguise?
    out("\n== 4. Is it the team's own rating or volume in disguise?")
    d4 = rct.table(inp.tr, s_with, "offense").with_columns(c("season").cast(pl.Int32))
    nplays = inp.tr.filter(c("side") == "offense").select(
        "team", c("season").cast(pl.Int32), vol=c("n")
    )
    pas = (
        p.group_by(team=c("posteam"), season=c("season"))
        .agg(pass_rate=c("pass").mean())
        .with_columns((c("season") + 1).cast(pl.Int32))
    )
    d4 = d4.join(nplays.with_columns(c("season") + 1), on=["team", "season"], how="left").join(
        pas, on=["team", "season"], how="left"
    )
    ok = d4.drop_nulls(["vol", "pass_rate"])
    for col in ("last", "vol", "pass_rate", "qb", "back", "receiver"):
        r_ = float(np.corrcoef(ok["pm"].to_numpy(), ok[col].to_numpy())[0, 1])
        out(f"  correlation of the unit-term sum with {col}: {r_:+.2f} ({ok.height} team-seasons)")
    out.metric(
        "spot_pm_vs_last", float(np.corrcoef(ok["pm"].to_numpy(), ok["last"].to_numpy())[0, 1])
    )
    # alternatives to the term: two-seasons-ago team rate, last season's volume and pass rate
    tr2 = inp.tr.select("team", "side", season=c("season") + 2, last2=c("rate"))
    alt = s_with.with_columns(c("season").cast(pl.Int32)).join(
        tr2.with_columns(c("season").cast(pl.Int32)), on=["team", "season", "side"], how="left"
    )
    volp = (
        nplays.with_columns((c("season") + 1).cast(pl.Int32))
        .join(pas, on=["team", "season"], how="left")
        .with_columns(side=pl.lit("offense"))
    )
    alt = alt.join(volp, on=["team", "season", "side"], how="left").with_columns(
        c("last2", "vol", "pass_rate").fill_null(0.0)
    )
    base = rct.gain(inp.tr, alt, "offense", cols_wo)
    out(f"  against last season's rate alone, the job values add {fmt(base)}")
    for name, cols in (("jobs + the team's rate two seasons back", [*cols_wo, "last2"]), ("jobs + last season's volume and pass rate", [*cols_wo, "vol", "pass_rate"]),
                       ("jobs + the unit term", cols_with), ("jobs + the unit term + volume and pass rate + rate two back", [*cols_with, "vol", "pass_rate", "last2"])):  # fmt: skip
        g = rct.gain(inp.tr, alt, "offense", cols)
        dd, aa, bb = rct.versus(g, g0)
        out(
            f"  {name}: {fmt(g)}; over jobs only {100 * dd:+.2f} ({100 * aa:+.2f} to {100 * bb:+.2f})"
        )
    # the term's value beyond the rest, in the same fit
    g_all = rct.gain(inp.tr, alt, "offense", [*cols_with, "vol", "pass_rate", "last2"])
    g_no = rct.gain(inp.tr, alt, "offense", [*cols_wo, "vol", "pass_rate", "last2"])
    dd, aa, bb = rct.versus(g_all, g_no)
    out(
        f"  the term added to jobs + volume + pass rate + rate two back: {100 * dd:+.2f} ({100 * aa:+.2f} to {100 * bb:+.2f})"
    )
    out.metric("spot_term_beyond_disguise", dd)

    # ---- 5. double counting
    out("\n== 5. Does it count the same plays twice?")
    dd5 = rct.table(inp.tr, s_with, "offense").filter(
        c("season").cast(pl.Int64).is_in(list(rct.TEST))
    )
    y = dd5["rate"].to_numpy()

    def ols(cols):
        X = np.column_stack([np.ones(dd5.height), *[dd5[k].to_numpy() for k in cols]])
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        res = y - X @ b
        return b, 1 - (res**2).sum() / ((y - y.mean()) ** 2).sum()

    for lab, cols in (
        ("without the term", ["last", *JOBS]),
        ("with the term", ["last", *JOBS, "pm"]),
    ):
        b, r2 = ols(cols)
        out(
            f"  pooled fit 2019-2024, {lab}: "
            + ", ".join(f"{k} {v:+.2f}" for k, v in zip(["const", *cols], b, strict=True))
            + f"; R2 {r2:.3f}"
        )
    corr = {
        k: float(np.corrcoef(dd5["pm"].to_numpy(), dd5[k].to_numpy())[0, 1])
        for k in ("last", *JOBS)
    }
    out(
        "  correlations of the term's sum with: "
        + ", ".join(f"{k} {v:+.2f}" for k, v in corr.items())
    )
    # player level: the term of the people who also have a job value
    out("  player level: the term against the same player's job value (same season, both known):")
    for job, grp in (("qb", "QB"), ("back", "RB"), ("receiver", "WR")):
        j = (
            v0[job]
            .select("gsis_id", "season", jv=c("v"))
            .join(inp.pm.select("gsis_id", "season", "pm", "n"), on=["gsis_id", "season"])
            .join(info.filter(c("group") == grp), on=["gsis_id", "season"])
            .filter(c("n") >= 200)
        )
        out(
            f"    {job} ({grp}): {j.height} player-seasons; correlation {float(np.corrcoef(j['jv'].to_numpy(), j['pm'].to_numpy())[0, 1]):+.2f}"
        )
    # the part of the term the jobs do not carry: residualise the team sum on the jobs, gain of that part
    X = np.column_stack([np.ones(dd5.height), *[dd5[k].to_numpy() for k in JOBS]])
    bb_ = np.linalg.lstsq(X, dd5["pm"].to_numpy(), rcond=None)[0]
    out(
        f"  share of the term's team-level variance the three job sums explain (2019-2024): {1 - (dd5['pm'].to_numpy() - X @ bb_).var() / dd5['pm'].to_numpy().var():.2f}"
    )
    # the term fit without the on-field plays of the QB/back/receiver credit: not rebuilt here (named as the check)
    OUT.write_text("\n".join(out.lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
