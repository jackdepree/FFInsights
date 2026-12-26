# ruff: noqa: E501
"""The build's run (decision 0072): the ladder, the shuffled null, the earlier-seasons check, gains
per season, the CEO's hunches H179-H182 and the backlog's ideas, the walk-forward history, MLflow.

    python -m pcf.experts.voe.run            # everything, logged to MLflow
    python -m pcf.experts.voe.run --no-log   # the report only
"""

from __future__ import annotations

import argparse
import re
import warnings
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.voe import absence as A
from pcf.experts.voe import coverage as COV
from pcf.experts.voe import data as D
from pcf.experts.voe import ladder as L
from pcf.experts.voe import line as LN
from pcf.experts.voe import next_range as NR
from pcf.experts.voe import outcome as O
from pcf.experts.voe import rct
from pcf.experts.voe import values as V
from pcf.validation import owners

c = pl.col
PROJECT = "voe"
REPORT = Path(__file__).resolve().parents[4] / "projects" / PROJECT / "build" / "report.txt"
LIVE_RUN = "6f13a56965644245a9c06384f0959448"  # participation-live's pinned history (registry)


class Report:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.metrics: dict[str, float] = {}

    def __call__(self, *text: str) -> None:
        for t in text:
            self.lines.append(t)
            print(t, flush=True)

    def metric(self, name: str, value: float) -> None:
        if np.isfinite(value):
            clean = re.sub(r"[^A-Za-z0-9_.\- /]", "", name).replace(" ", "_")
            self.metrics[clean] = float(value)


def pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


def fmt(g: rct.Gain) -> str:
    return f"{pct(g.gain)} ({100 * g.lo:+.1f} to {100 * g.hi:+.1f})"


def per_season(g: rct.Gain) -> str:
    return ", ".join(f"{s}: {100 * v:+.1f}" for s, v in sorted(g.by_season.items()))


def both(inp: L.Inputs, sums: pl.DataFrame, cols: dict, **kw) -> dict[str, rct.Gain]:
    return {side: rct.gain(inp.tr, sums, side, cols[side], **kw) for side in ("offense", "defense")}


def mean_gain(g: dict[str, rct.Gain]) -> float:
    return (g["offense"].gain + g["defense"].gain) / 2


# ---------------------------------------------------------------- the ladder
def ladder(inp: L.Inputs, out: Report) -> dict:
    out(
        "\n== The ladder: the roster-change test, 2019-2024 (gain over last season's team rate, 90% from teams)"
    )
    res, sums = {}, {}
    for name, (near, grp, pooled, unit) in L.RUNGS.items():
        sums[name] = inp.sums(near, grp, pooled, unit)
        cols = L.cols_for(unit)
        res[name] = both(inp, sums[name], cols)
        e = both(inp, sums[name], cols, seasons=rct.EARLIER, others=True)
        for side in ("offense", "defense"):
            out(
                f"  {name}, {side}: {fmt(res[name][side])}; earlier seasons 2017-2018: {fmt(e[side])}"
            )
            out(f"      per season (test): {per_season(res[name][side])}")
            out.metric(f"{name}_{side}", res[name][side].gain)
            out.metric(f"{name}_{side}_earlier", e[side].gain)
        res[name + "|earlier"] = e
    base_name = "R1 jobs only"
    out(
        "\n  each addition against jobs only (the brief's tie rule: a tie goes to jobs only; points of last season's error, 90% from teams):"
    )
    for name in list(L.RUNGS)[1:]:
        for side in ("offense", "defense"):
            d, a, b = rct.versus(res[name][side], res[base_name][side])
            e, ea, eb = rct.versus(res[name + "|earlier"][side], res[base_name + "|earlier"][side])
            verdict = "beats" if a > 0 else "loses" if b < 0 else "ties"
            out(
                f"    {name} over {base_name}, {side}: {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f}) -> {verdict}; on 2017-2018 {100 * e:+.2f} ({100 * ea:+.2f} to {100 * eb:+.2f})"
            )
            out.metric(f"add_{name[:3].strip()}_{side}", d)
    return {"res": res, "sums": sums}


def stage_two(inp: L.Inputs, base: dict, out: Report) -> dict:
    """The ladder's second step (decision 0072 call 4). R4 keeps what beat jobs only on its own:
    offense on pooled jobs, defense over the position group. Each remaining addition is then
    tried against R4 and kept only if it beats it (a tie goes to R4)."""
    out(
        "\n== The ladder, second step: R4 = what beat jobs only (offense pooled, defense over the group); the rest against R4"
    )
    off4, def4 = (False, False, True, False), (False, True, False, False)
    s4, cols4 = L.compose(inp, off4, def4)
    r4 = both(inp, s4, cols4)
    e4 = both(inp, s4, cols4, seasons=rct.EARLIER, others=True)
    trials = {
        "offense": {"+ unit term": ((False, False, True, True), def4), "+ nearer jobs": ((True, False, True, False), def4),
                    "+ unit term and nearer jobs": ((True, False, True, True), def4)},
        "defense": {"+ pooled": (off4, (False, True, True, False))},
    }  # fmt: skip
    for side in ("offense", "defense"):
        out(
            f"  R4, {side}: {fmt(r4[side])}; earlier seasons {fmt(e4[side])}; per season {per_season(r4[side])}"
        )
        out.metric(f"R4_{side}", r4[side].gain)
        out.metric(f"R4_{side}_earlier", e4[side].gain)
    r5 = {
        "offense": r4["offense"],
        "defense": rct.gain(inp.tr, s4, "defense", L.SHIP_COLS["defense"]),
    }
    e5 = {
        "offense": e4["offense"],
        "defense": rct.gain(
            inp.tr, s4, "defense", L.SHIP_COLS["defense"], seasons=rct.EARLIER, others=True
        ),
    }
    out(
        f"  shipped (R4 with defense's coverage column dropped, I482's tie): offense {fmt(r5['offense'])}, defense {fmt(r5['defense'])}; earlier seasons {fmt(e5['offense'])}, {fmt(e5['defense'])}"
    )
    for label, (go, gd) in {
        "2019-2024": (r5["offense"], r5["defense"]),
        "2017-2018 (earlier seasons)": (e5["offense"], e5["defense"]),
    }.items():
        m, lo, hi = rct.combined(go, gd)
        out(
            f"  shipped, both sides together, {label}: mean {pct(m)} (90% {100 * lo:+.1f} to {100 * hi:+.1f})"
        )
        out.metric(f"shipped_both_{label[:4]}", m)
    base["res"]["R4"], base["res"]["R4|earlier"] = r4, e4
    base["sums"][L.SHIPPED], base["res"][L.SHIPPED] = s4, r5
    base["res"][L.SHIPPED + "|earlier"] = e5
    ship = {
        "offense": (off4, r4["offense"], e4["offense"]),
        "defense": (def4, r4["defense"], e4["defense"]),
    }
    for side, ts in trials.items():
        for name, (o, d) in ts.items():
            s, cols = L.compose(inp, o, d)
            g = rct.gain(inp.tr, s, side, cols[side])
            e = rct.gain(inp.tr, s, side, cols[side], seasons=rct.EARLIER, others=True)
            dd, a, b = rct.versus(g, r4[side])
            de_, ea, eb = rct.versus(e, e4[side])
            win = a > 0
            out(
                f"  {side} R4 {name}: {fmt(g)}; over R4 {100 * dd:+.2f} ({100 * a:+.2f} to {100 * b:+.2f}) -> {'beats' if win else 'ties' if b > 0 else 'loses'}; earlier seasons {fmt(e)}, over R4 {100 * de_:+.2f} ({100 * ea:+.2f} to {100 * eb:+.2f})"
            )
            out.metric(f"R4_{side}_{name.replace(' ', '')}", dd)
            if win:
                ship[side] = (o if side == "offense" else d, g, e)
    return {"ship": ship, "r4": (r4, e4)}


def new_player_check(inp: L.Inputs, base: dict, out: Report) -> None:
    """L6 / F14: the test knows who actually played, so counting new players alone scores. The
    shipped rung's gain beyond a baseline that already holds the share of plays by returning players."""
    s = base["sums"][L.SHIPPED]
    cols = L.SHIP_COLS
    out(
        "\n== The new-player check: the shipped rung beyond last season's rate plus the share of plays by returning players"
    )
    for side in ("offense", "defense"):
        g0 = rct.gain(inp.tr, s, side, ["known"])
        g1 = rct.gain(inp.tr, s, side, cols[side], base=("known",))
        out(
            f"  {side}: the share of returning players alone {fmt(g0)}; the shipped columns beyond it {fmt(g1)}"
        )
        out.metric(f"newshare_alone_{side}", g0.gain)
        out.metric(f"beyond_newshare_{side}", g1.gain)


def rung_variants(inp: L.Inputs, base: dict, out: Report) -> None:
    """I480 (lasso), the trees rung, I482 (drop coverage), I481 (offense's plus-minus pooled)."""
    s = base["sums"][L.SHIPPED]
    ref = base["res"][L.SHIPPED]
    cols = L.SHIP_COLS
    out("\n== Rung variants on R4 (the shipped rung)")
    for label, kind in (
        ("I480: the lasso (standardized inside each fold)", "lasso"),
        ("trees rung: boosted trees, depth 2", "trees"),
    ):
        g = {
            side: rct.gain(inp.tr, s, side, cols[side], kind=kind)
            for side in ("offense", "defense")
        }
        for side in g:
            d, a, b = rct.versus(g[side], ref[side])
            out(
                f"  {label}, {side}: {fmt(g[side])}; against least squares {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f})"
            )
            out.metric(f"{kind}_{side}", g[side].gain)
    g = rct.gain(inp.tr, s, "defense", ["rush", "run_d"])
    d, a, b = rct.versus(g, base["res"]["R4"]["defense"])
    out(
        f"  I482: defense without the coverage column: {fmt(g)}; against three columns {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f})"
    )
    out.metric("I482_gain", g.gain)
    pm3 = V.plus_minus(inp.on, pooled=True).select("gsis_id", "season", v="pm")
    v = L.ship_vals(inp)
    v["pm"] = pm3
    s3 = rct.sums_of(inp.on, v)
    g = rct.gain(inp.tr, s3, "offense", [*cols["offense"], "pm"])
    d, a, b = rct.versus(g, ref["offense"])
    out(
        f"  I481: offense's plus-minus pooled over three seasons: {fmt(g)}; the unit term added to R4's offense, pooled; against R4 without it {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f})"
    )
    out.metric("I481_gain", g.gain)


def drop_one(inp: L.Inputs, base: dict, out: Report) -> None:
    """Gains per season: each shipped input's gain, the rung with it less the rung without it."""
    s = base["sums"][L.SHIPPED]
    cols = L.SHIP_COLS
    ref = base["res"][L.SHIPPED]
    out(
        "\n== Gains per season: each input's gain (the shipped rung with it less without it, points of last season's error)"
    )
    rows = []
    for side in ("offense", "defense"):
        for col in cols[side]:
            g = rct.gain(inp.tr, s, side, [x for x in cols[side] if x != col])
            tot, a, b = rct.versus(ref[side], g)
            by = {
                t: ref[side].by_season.get(t, np.nan) - g.by_season.get(t, np.nan) for t in rct.TEST
            }
            out(
                f"  {side} / {col}: pooled {100 * tot:+.2f} ({100 * a:+.2f} to {100 * b:+.2f}); by season "
                + ", ".join(f"{t} {100 * v:+.1f}" for t, v in by.items())
            )
            rows.append(
                {
                    "side": side,
                    "input": col,
                    "pooled": tot,
                    "lo": a,
                    "hi": b,
                    **{str(t): v for t, v in by.items()},
                }
            )
    pl.DataFrame(rows).write_csv(REPORT.with_name("gains_per_season.csv"))


def null_test(inp: L.Inputs, base: dict, out: Report, draws: int = 20) -> None:
    """I483 and the signal test: the shipped rung's values dealt at random within season and group."""
    real = base["res"][L.SHIPPED]
    v = L.ship_vals(inp)
    cols = L.SHIP_COLS
    got = {"offense": [], "defense": []}
    for i in range(draws):
        s = rct.sums_of(inp.on, rct.shuffled(v, inp.info, 1000 + i))
        for side in got:
            got[side].append(rct.gain(inp.tr, s, side, cols[side], seed=i).gain)
    out(f"\n== The shuffled null ({draws} shuffles; values dealt within season and position group)")
    for side in got:
        q95, mx = np.quantile(got[side], 0.95), max(got[side])
        out(
            f"  {side}: real {pct(real[side].gain)}; null mean {pct(np.mean(got[side]))}, 95th percentile {pct(q95)}, max {pct(mx)} -> {'beats' if real[side].gain > mx else 'does not beat'} every shuffle"
        )
        out.metric(f"null_{side}_p95", q95)
        out.metric(f"null_{side}_beats", float(real[side].gain > mx))


# ---------------------------------------------------------------- repeat and kept, per job
def main_team(on: pl.DataFrame) -> pl.DataFrame:
    return (
        on.group_by("gsis_id", "season", "team")
        .agg(n=pl.len())
        .sort(["n", "team"], descending=[True, False])  # a tie goes to the first team id, every run
        .group_by("gsis_id", "season", maintain_order=True)
        .first()
        .select("gsis_id", "season", "team")
    )


def pairs_of(t: pl.DataFrame, team: pl.DataFrame, floor: float) -> pl.DataFrame:
    t = (
        t.filter(c("n") >= floor)
        .with_columns(rate=c("x") / c("n"))
        .join(team, on=["gsis_id", "season"])
    )
    nxt = t.select("gsis_id", season=c("season") - 1, rate_n=c("rate"), team_n=c("team"))
    p = t.join(nxt, on=["gsis_id", "season"])
    return p.select(
        pid="gsis_id", season="season", rate="rate", rate_n="rate_n", moved=c("team") != c("team_n")
    )


FLOOR = V.FLOOR


def consistency(inp: L.Inputs, out: Report, extra: dict) -> None:
    out(
        "\n== Do the job values repeat, and follow the player to a new team? (season to season; share kept = movers' repeat / stayers')"
    )
    team = main_team(inp.on)
    tabs = {**inp.raw[(True, True)], **extra}
    for job, t in tabs.items():
        p = pairs_of(t, team, FLOOR.get(job, 100))
        k = owners.kept(p, "rate", seed=0, draws=500)
        out(
            f"  {job}: {k['pairs']} pairs ({k['movers']} movers); repeat {k['repeat']:.2f} ({k['lo90']:.2f} to {k['hi90']:.2f}); stayers {k['stayers']:.2f}, movers {k['movers_r']:.2f}; share kept {100 * k['share_kept']:.0f}%"
        )
        out.metric(f"repeat_{job}", k["repeat"])
        out.metric(f"kept_{job}", k["share_kept"])


# ---------------------------------------------------------------- the CEO's hunches
def hunches(inp: L.Inputs, base: dict, out: Report) -> dict:
    ref = base["res"][L.SHIPPED]
    cols = L.SHIP_COLS
    v0 = L.ship_vals(inp)
    verdict = {}
    # H179 and H181
    tp = COV.target_plays(inp.p)
    tabs = COV.defender_tables(tp, inp.on, inp.info)
    vals = COV.values(tabs)
    out(
        "\n== H179 and H181 (stand-ins: free data names no covering defender; decision 0072 call 11)"
    )
    out("  H179 in two forms and H181 beside the shipped defense columns, each added alone:")
    for name in ("tgt_share", "tgt_depth", "tgt_zone"):
        s = rct.sums_of(inp.on, {**v0, name: vals[name]})
        g = rct.gain(inp.tr, s, "defense", [*cols["defense"], name])
        d, a, b = rct.versus(g, ref["defense"])
        e = rct.gain(
            inp.tr, s, "defense", [*cols["defense"], name], seasons=rct.EARLIER, others=True
        )
        out(
            f"    {name}: defense {fmt(g)}; over the shipped three {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f}); earlier seasons {fmt(e)}"
        )
        verdict[name] = (d, a, b)
        out.metric(f"{name}_added", d)
    return {"tabs": tabs, "vals": vals, "verdict": verdict, "tp": tp}


def line_tests(inp: L.Inputs, base: dict, out: Report) -> dict:
    ref = base["res"][L.SHIPPED]
    cols = L.SHIP_COLS
    v0 = L.ship_vals(inp)
    lm = LN.linemen(inp.p, inp.on)
    out("\n== H182 and I456: each lineman (run credit by gap and direction; passes evenly)")
    out(
        "  Run credit alone, a lineman's season-to-season repeat and the share movers keep, by allocation (credited plays 40+):"
    )
    res = {}
    for scheme in LN.SCHEMES:
        p = LN.kept_pairs(lm, scheme, floor_plays=200)
        k = owners.kept(p, "rate", seed=0, draws=500)
        lo, hi = owners.kept_interval(p, "rate", seed=0, draws=500)
        out(
            f"    {scheme}: {k['pairs']} pairs ({k['movers']} movers); repeat {k['repeat']:.2f}; stayers {k['stayers']:.2f}, movers {k['movers_r']:.2f}; share kept {100 * k['share_kept']:.0f}% (90% {100 * lo:.0f}% to {100 * hi:.0f}%)"
        )
        res[scheme] = (k["share_kept"], lo, hi)
        out.metric(f"line_kept_{scheme}", k["share_kept"])
        out.metric(f"line_repeat_{scheme}", k["repeat"])
    out(
        "  The line's values added to offense's shipped columns (all plays: run credit by scheme, passes evenly):"
    )
    lines = {}
    for scheme in LN.SCHEMES:
        v = LN.value(LN.credited(lm, scheme))
        lines[scheme] = v
        s = rct.sums_of(inp.on, {**v0, "line": v})
        g = rct.gain(inp.tr, s, "offense", [*cols["offense"], "line"])
        d, a, b = rct.versus(g, ref["offense"])
        e = rct.gain(
            inp.tr, s, "offense", [*cols["offense"], "line"], seasons=rct.EARLIER, others=True
        )
        out(
            f"    {scheme}: offense {fmt(g)}; over the shipped columns {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f}); earlier seasons {fmt(e)}; per season {per_season(g)}"
        )
        out.metric(f"line_{scheme}_added", d)
    ko = LN.knockout(inp.on, inp.pm.rename({"pm": "pm"}))
    ol = inp.info.filter(c("group") == "OL").select("gsis_id", "season")
    for cell in ("ko_exp", "ko_real"):
        v = ko.join(ol, on=["gsis_id", "season"]).select("gsis_id", "season", v=c(cell))
        s = rct.sums_of(inp.on, {**v0, "line": v})
        g = rct.gain(inp.tr, s, "offense", [*cols["offense"], "line"])
        d, a, b = rct.versus(g, ref["offense"])
        out(
            f"  H180's {cell} (the ridge play model's cell, linemen only): offense {fmt(g)}; over the shipped columns {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f})"
        )
        out.metric(f"line_{cell}_added", d)
        t = pl.DataFrame(
            {
                "gsis_id": v["gsis_id"],
                "season": v["season"],
                "x": v["v"],
                "n": pl.Series([100.0] * v.height),
            }
        )
        out.metric(
            f"line_{cell}_repeat",
            owners.kept(pairs_of(t, main_team(inp.on), 0), "rate", draws=200)["repeat"],
        )
    return {"lines": lines, "ko": ko, "res": res}


def backlog(inp: L.Inputs, base: dict, out: Report) -> None:
    ref = base["res"][L.SHIPPED]
    cols = L.SHIP_COLS
    v = L.ship_vals(inp)
    out("\n== The backlog: I455-I461")
    # I458 replacement level: a player with no value last season starts at his group's 25th percentile
    s = rct.sums_of(inp.on, v, replacement=0.25)
    for side in ("offense", "defense"):
        g = rct.gain(inp.tr, s, side, cols[side])
        d, a, b = rct.versus(g, ref[side])
        out(
            f"  I458 replacement level (25th percentile), {side}: {fmt(g)}; over the shipped {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f})"
        )
        out.metric(f"I458_{side}", d)
    for side in (
        "offense",
        "defense",
    ):  # the same, beyond the share of returning players (F14's confound)
        s2 = s.join(inp.known, on=["team", "season", "side"], how="left")
        r2 = rct.sums_of(inp.on, v).join(inp.known, on=["team", "season", "side"], how="left")
        g = rct.gain(inp.tr, s2, side, cols[side], base=("known",))
        g0 = rct.gain(inp.tr, r2, side, cols[side], base=("known",))
        d, a, b = rct.versus(g, g0)
        out(
            f"  I458 beyond the share of returning players, {side}: {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f})"
        )
        out.metric(f"I458_{side}_beyond_known", d)
    # I457: skill-over-expected's trait table as the defense's rush and coverage values (rule j)
    path = (
        get_config().zone("outputs")
        / "skill-over-expected"
        / "6ecfce2ac8c341c5a505a71c0c9365fd"
        / "history.parquet"
    )
    if path.exists():
        h = pl.read_parquet(path)
        pr = h.filter((c("trait") == "press_rate") & c("group").is_in(["DL", "OLB", "ILB"])).select(
            "gsis_id", "season", v="shrunk_c"
        )
        cv = h.filter((c("trait") == "catch_allowed") & (c("group") == "DB")).select(
            "gsis_id", "season", v=-c("shrunk_c")
        )
        s3 = rct.sums_of(inp.on, {**v, "rush": pr, "cover": cv})
        g = rct.gain(inp.tr, s3, "defense", cols["defense"])
        d, a, b = rct.versus(g, ref["defense"])
        out(
            f"  I457 skill-over-expected's pressure rate and catch rate allowed as the rush and coverage values (2018 on): defense {fmt(g)}; against VOE's own {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f}) -> {'ties or beats: ships as the simpler path' if b > 0 else 'loses'}"
        )
        out.metric("I457_defense", d)
    # I461: proportional credit among the roles on the field by each group's kept share (run stops)
    out(
        "  I461 proportional credit: a run stop (a tackle for loss) split by each position group's kept share, on the three groups that can make it:"
    )
    team = main_team(inp.on)
    shares = {}
    for g_ in ("DL", "LB", "DB"):
        t = (
            inp.raw[(True, True)]["run_d"]
            .join(inp.info.select("gsis_id", "season", "group"), on=["gsis_id", "season"])
            .filter(c("group") == g_)
        )
        p = pairs_of(t, team, 300)
        k = owners.kept(p, "rate", seed=0, draws=200)
        shares[g_] = max(k["share_kept"], 0.0) if np.isfinite(k["share_kept"]) else 0.0
        out(f"    {g_}: share kept {100 * k['share_kept']:.0f}% on {k['movers']} movers")
    tot = sum(shares.values()) or 1.0
    cr = V.run_d_credit(inp.p)
    ip = inp.info.select("gsis_id", "season", "group")
    wgt = pl.DataFrame({"group": list(shares), "w": [shares[k] / tot for k in shares]})
    cr_w = (
        cr.join(ip, on=["gsis_id", "season"])
        .join(wgt, on="group")
        .with_columns(cr=c("cr") * c("w") * len(shares))
    )
    t = V.rate_xn(inp.on, inp.info, cr_w.select("gsis_id", "season", "cr"), "run", True)
    vd = V.value(t, V.K["run_d"], True).select("gsis_id", "season", "v")
    s = rct.sums_of(inp.on, {**v, "run_d": vd})
    g = rct.gain(inp.tr, s, "defense", cols["defense"])
    d, a, b = rct.versus(g, ref["defense"])
    out(
        f"    run defense credited in proportion: defense {fmt(g)}; over equal credit {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f})"
    )
    out.metric("I461_defense", d)


def live_edition(inp: L.Inputs, base: dict, out: Report) -> None:
    """The in-season edition: last season's values as priors, spread over each player's on-field chance
    from participation-live (2019-2024), against the retrospective sum."""
    path = get_config().zone("outputs") / "participation-live" / LIVE_RUN / "history.parquet"
    h = (
        pl.scan_parquet(path)
        .select("game_id", "play_id", "gsis_id", "side", "team", "season", "mean")
        .collect()
    )
    g = inp.on.select("gsis_id", "season", "group").unique(["gsis_id", "season"])
    w = h.group_by("team", "season", "side", "gsis_id").agg(n_on=c("mean").sum())
    tot = h.group_by("team", "season", "side").agg(n_team=pl.struct("game_id", "play_id").n_unique().cast(pl.Float64))
    w = w.join(tot, on=["team", "season", "side"]).join(g, on=["gsis_id", "season"], how="left")
    v = L.ship_vals(inp)
    s = rct.sums_of(inp.on, v, weights=w)
    cols = L.SHIP_COLS
    out(
        "\n== The in-season edition: the same values spread over participation-live's on-field chances (2019-2024)"
    )
    for side in ("offense", "defense"):
        gl = rct.gain(inp.tr, s, side, cols[side])
        ref = base["res"][L.SHIPPED][side]
        d, a, b = rct.versus(gl, ref)
        out(
            f"  {side}: live weights {fmt(gl)}; against the true on-field map {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f})"
        )
        out.metric(f"live_{side}", gl.gain)


def points_conversion(inp: L.Inputs, base: dict, out: Report) -> None:
    """Call 5: each job in expected points. The roster-change test is scale-free, so it must not change."""
    ppu = V.points_per_unit(inp.p)
    out(
        "\n== Expected-points conversion (points per unit of each job's outcome, from earlier seasons; scale only)"
    )
    for job, t in ppu.items():
        out(
            f"  {job}: "
            + ", ".join(
                f"{r['season']} {r['pts']:+.3f}"
                for r in t.iter_rows(named=True)
                if r["season"] in (2016, 2020, 2024)
            )
        )
    out(
        "  (the roster-change test fits each column's weight, so a rescale leaves its gain unchanged; checked by construction)"
    )


# ---------------------------------------------------------------- the history table
def history(inp: L.Inputs, ln: dict, known: pl.DataFrame) -> pl.DataFrame:
    """The player-season table downstream models read: each job's shrunk value in expected points per
    chance with a 90%-wide range (q10, q90 = an 80% range), made from seasons up to `season` only."""
    ppu = V.points_per_unit(inp.p)
    team = main_team(inp.on)
    grp = inp.info.select("gsis_id", "season", "group")
    rows = []
    cfg = {j: L.OFF_CFG for j in L.OFF} | {j: L.DEF_CFG for j in L.DEF}
    for job, (near, g_, pooled, _) in cfg.items():
        t = inp.raw[(near, g_)][job]
        k = V.K[job]
        if pooled:
            t = (
                pl.concat(
                    [
                        t.with_columns(season=c("season") + b, x=c("x") * w, n=c("n") * w)
                        for b, w in V.W3.items()
                    ]
                )
                .group_by("gsis_id", "season")
                .agg(c("x").sum(), c("n").sum())
            )
        sig2 = t.group_by("season").agg(
            s2=(c("x") ** 2).sum() / c("n").sum()
        )  # conservative: includes the players' own spread
        d = t.join(sig2, on="season").with_columns(
            v=c("x") / (c("n") + k), sd=(c("n") * c("s2")).sqrt() / (c("n") + k)
        )
        if (
            job in L.DEF
        ):  # events over expected -> expected points saved (the event's EPA slope is negative for the offense)
            d = d.join(ppu[job], on="season", how="left").with_columns(
                points=-c("pts") * c("v"), sd=c("sd") * c("pts").abs()
            )
        else:
            d = d.with_columns(points=c("v"))
        d = d.join(team, on=["gsis_id", "season"], how="left").join(
            grp, on=["gsis_id", "season"], how="left"
        )
        rows.append(
            d.select(
                "gsis_id",
                "season",
                "team",
                "group",
                job=pl.lit(job),
                chances=c("n"),
                value=c("v"),
                points="points",
                sd="sd",
                shipped=pl.lit(job != "cover"),
            )
        )
    pm = inp.pm.join(team, on=["gsis_id", "season"], how="left").join(
        grp, on=["gsis_id", "season"], how="left"
    )
    rows.append(
        pm.select(
            "gsis_id",
            "season",
            "team",
            "group",
            job=pl.lit("unit"),
            chances=c("n").cast(pl.Float64),
            value="pm",
            points="pm",
            sd=pl.lit(None, dtype=pl.Float64),
            shipped=pl.lit(L.UNIT_SHIPS),
        )
    )
    lv = (
        ln["lines"]["even"]
        .join(team, on=["gsis_id", "season"], how="left")
        .join(grp, on=["gsis_id", "season"], how="left")
    )
    rows.append(
        lv.select(
            "gsis_id",
            "season",
            "team",
            "group",
            job=pl.lit("line"),
            chances=pl.lit(None, dtype=pl.Float64),
            value="v",
            points="v",
            sd=pl.lit(None, dtype=pl.Float64),
            shipped=pl.lit(False),
        )
    )
    h = (
        pl.concat(rows, how="vertical_relaxed")
        .filter(c("season") <= 2024)
        .with_columns(c("season").cast(pl.Int32))
    )  # pooling pads later seasons: the vault stays closed
    h = h.join(known.select("season", as_of="known_at"), on="season", how="left")
    z = 1.2815515655446004
    h = h.with_columns(
        q10=c("points") - z * c("sd"),
        q90=c("points") + z * c("sd"),
        train_end=c("as_of"),
        cadence=pl.lit("retrospective"),
        use_in=c("season") + 1,
    )
    return NR.add(h, NR.next_rates(inp.raw, ppu))  # next season's ranges, beside q10/q90 (0103)


# ---------------------------------------------------------------- main
def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument(
        "--quick", action="store_true", help="skip the slow sections (null, per-season gains)"
    )
    args = ap.parse_args(argv)
    warnings.filterwarnings("ignore")
    out = Report()
    d = D.load()
    path = D.cache_dir() / "outcomes.parquet"
    p = pl.read_parquet(path) if path.exists() else O.build(d["plays"])
    out(
        f"voe build: {p.height:,} plays, seasons 2016-2024; the 2025 vault closed; outcomes point-in-time (situation fit on the six seasons before; smoothing on earlier seasons only)"
    )
    inp = L.Inputs(p, d["on_field"])
    base = ladder(inp, out)
    stage_two(inp, base, out)
    new_player_check(inp, base, out)
    rung_variants(inp, base, out)
    if not args.quick:
        drop_one(inp, base, out)
        null_test(inp, base, out)
    hc = hunches(inp, base, out)
    ln = line_tests(inp, base, out)
    consistency(inp, out, hc["tabs"])
    backlog(inp, base, out)
    live_edition(inp, base, out)
    points_conversion(inp, base, out)
    table = history(inp, ln, d["known"])
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(out.lines) + "\n", encoding="utf-8")
    if args.no_log:
        table.write_parquet(D.cache_dir() / "history_preview.parquet")
        return
    from pcf.core import tracking

    with tracking.attempt(PROJECT, train_end=table["train_end"].max(), name="voe-retro v3",
                          params={"rungs": len(L.RUNGS), "seasons": "2016-2024"}) as run:  # fmt: skip
        folder = get_config().zone("outputs") / PROJECT / run.info.run_id
        folder.mkdir(parents=True, exist_ok=True)
        table.write_parquet(folder / "history.parquet")
        A.table(d["known"]).write_parquet(folder / "team_absence_retro.parquet")  # retrospective only (I510a)
        tracking.log_metrics(out.metrics)
        tracking.log_text("\n".join(out.lines), "report.txt")
        print(
            f"\nhistory: {folder / 'history.parquet'} ({table.height:,} rows); run {run.info.run_id}"
        )


if __name__ == "__main__":
    main()
