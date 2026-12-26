# ruff: noqa: E501, B023, SIM401  (the closures run inside their own loop pass)
"""Night batch N9 folded into the VOE build (the CEO's call, 2026-12-06): I77, I78, I82.

Run: `python -m pcf.experts.voe.n9`. Odds are in `projects/voe/BUILD_BETS.md`, written first.
Everything is point-in-time: a value for season s uses plays up to s only (the events and
residual fits are walk-forward). The 2025 vault stays closed (`data.build` asserts it).

- I77: a cross-fitted on/off comparison per rotating player (cells by team-season, pass or run, down, distance band;
  folds by game), against the plain on-off difference (no cells, no cross-fit).
- I78: starters who miss 4+ straight games sized by synthetic control against their earlier rating.
- I82: the signed snap miss, beside his own value, and as a column in the shipped sum.
"""

from __future__ import annotations

import argparse
import warnings

import numpy as np
import polars as pl
from scipy.optimize import nnls

from pcf.experts.voe import data as D
from pcf.experts.voe import ladder as L
from pcf.experts.voe import outcome as O
from pcf.experts.voe import rct
from pcf.experts.voe.run import REPORT, Report, fmt, main_team, pairs_of, per_season
from pcf.validation import owners

c = pl.col
REPORT_N9 = REPORT.parent / "n9_report.txt"
ROT = ["RB", "WR", "TE", "DL", "LB"]  # the groups that come on and off
K_DML = 300.0  # the shrink constant, the defenders' (decision 0074)
FOLDS = 4
NSHUF = 20
JOB = {
    "QB": "qb",
    "RB": "back",
    "WR": "receiver",
    "TE": "receiver",
    "DL": "rush",
    "LB": "run_d",
    "DB": "cover",
}


# ------------------------------------------------------------------ the shipped reference
def references(inp: L.Inputs, v0: dict) -> dict:
    s = rct.sums_of(inp.on, v0).join(inp.known, on=["team", "season", "side"], how="left")
    out = {"sums": s}
    for side in ("offense", "defense"):
        cols = L.SHIP_COLS[side]
        out[side] = rct.gain(inp.tr, s, side, cols)
        out[side, "earlier"] = rct.gain(inp.tr, s, side, cols, seasons=rct.EARLIER, others=True)
    return out


def added(inp: L.Inputs, v0: dict, ref: dict, name: str, v: pl.DataFrame, out: Report, label: str,
          sides=("offense", "defense")) -> dict:  # fmt: skip
    """The column's value added to the shipped columns, per side: points, 90% interval, earlier seasons."""
    s = rct.sums_of(inp.on, {**v0, name: v})
    res = {}
    for side in sides:
        cols = [*L.SHIP_COLS[side], name]
        g = rct.gain(inp.tr, s, side, cols)
        d, a, b = rct.versus(g, ref[side])
        e = rct.gain(inp.tr, s, side, cols, seasons=rct.EARLIER, others=True)
        de, ae, be = rct.versus(e, ref[side, "earlier"])
        out(
            f"  {label} {side}: with the column {fmt(g)}; added over the shipped columns {100 * d:+.2f} ({100 * a:+.2f} to {100 * b:+.2f}); earlier seasons {100 * de:+.2f} ({100 * ae:+.2f} to {100 * be:+.2f}); per season {per_season(g)}"
        )
        res[side] = (d, a, b, de)
        out.metric(f"n9_{label}_{side}_added", d)
    return res


def null_added(inp, v0, ref, name, v, side, seeds=NSHUF) -> list[float]:
    out = []
    for sd in range(seeds):
        sh = rct.shuffled({name: v}, inp.info, sd)[name]
        s = rct.sums_of(inp.on, {**v0, name: sh})
        g = rct.gain(inp.tr, s, side, [*L.SHIP_COLS[side], name])
        out.append(rct.versus(g, ref[side])[0])
    return out


# ------------------------------------------------------------------ I77
def side_plays(p: pl.DataFrame) -> pl.DataFrame:
    """One row per play and side: signed outcomes (positive is good for the side) and the cell."""
    base = [c("game_id"), c("play_id"), c("season"), c("pass").cast(pl.Int32).alias("ps"),
            c("down").fill_null(0).clip(0, 4).alias("dn"), (c("ydstogo").fill_null(10).clip(1, 12) // 4).alias("db"),
            c("first_down").cast(pl.Float64).fill_null(0.0).alias("fd")]  # fmt: skip
    o = p.select(
        *base,
        team=c("posteam"),
        side=pl.lit("offense"),
        y=c("sresid"),
        sign=pl.lit(1.0),
        f=c("first_down").cast(pl.Float64).fill_null(0.0),
    )
    d = p.select(
        *base,
        team=c("defteam"),
        side=pl.lit("defense"),
        y=-c("sresid"),
        sign=pl.lit(-1.0),
        f=-c("first_down").cast(pl.Float64).fill_null(0.0),
    )
    x = pl.concat([o, d]).with_columns(
        cell=c("ps") * 100 + c("dn") * 10 + c("db"), fold=c("game_id").hash(seed=0) % FOLDS
    )
    return x.select("game_id", "play_id", "season", "team", "side", "cell", "fold", "y", "f")  # fmt: skip


def dml(
    x: pl.DataFrame, on: pl.DataFrame, rot: pl.DataFrame, ycol: str, *, cross: bool, cells: bool
) -> pl.DataFrame:
    """Per player-season: A (his on-field effect, summed) and B (the squared residual on-field chance), so the
    effect is A/B and the shrunk value A/(B+K). `rot`: (team, season, side, gsis_id) players to size."""
    if not cells:
        x = x.with_columns(cell=pl.lit(0))
    if not cross:
        x = x.with_columns(fold=pl.lit(0))
    ts = ["team", "season", "side"]
    cf = x.group_by(*ts, "cell", "fold").agg(N=pl.len().cast(pl.Float64), Sy=c(ycol).sum())
    cc = cf.group_by(*ts, "cell").agg(Nc=c("N").sum(), Syc=c("Sy").sum())
    cf = cf.join(cc, on=[*ts, "cell"])
    if cross:  # the nuisance for the outcome: the cell's mean over the other folds
        den = c("Nc") - c("N")
        cf = cf.with_columns(m=pl.when(den > 0).then((c("Syc") - c("Sy")) / den).otherwise(0.0))
        cf = cf.with_columns(Sr=c("Sy") - c("N") * c("m"), den=den)
    else:  # in-sample: the plain difference
        cf = cf.with_columns(m=c("Syc") / c("Nc"), den=c("Nc"))
        cf = cf.with_columns(Sr=c("Sy") - c("N") * c("m"))
    onx = on.join(x.select("game_id", "play_id", "side", "cell", "fold", ycol), on=["game_id", "play_id", "side"]).join(
        rot, on=[*ts, "gsis_id"]).group_by(*ts, "gsis_id", "cell", "fold").agg(on_n=pl.len().cast(pl.Float64), on_y=c(ycol).sum())  # fmt: skip
    if not cells:
        onx = onx.with_columns(cell=pl.lit(0))
    if not cross:
        onx = onx.with_columns(fold=pl.lit(0))
    onx = onx.group_by(*ts, "gsis_id", "cell", "fold").agg(c("on_n").sum(), c("on_y").sum())
    grid = rot.join(cf, on=ts).join(onx, on=[*ts, "gsis_id", "cell", "fold"], how="left").with_columns(
        c("on_n").fill_null(0.0), c("on_y").fill_null(0.0))  # fmt: skip
    grid = grid.with_columns(Oc=c("on_n").sum().over(*ts, "gsis_id", "cell"))
    if cross:
        ph = pl.when(c("den") > 0).then((c("Oc") - c("on_n")) / c("den")).otherwise(0.0)
    else:
        ph = c("Oc") / c("Nc")
    grid = grid.with_columns(ph=ph).with_columns(
        A=c("on_y") - c("on_n") * c("m") - c("ph") * c("Sr"),
        B=c("on_n") * (1 - c("ph")) ** 2 + (c("N") - c("on_n")) * c("ph") ** 2)  # fmt: skip
    return grid.group_by("gsis_id", "season").agg(x=c("A").sum(), n=c("B").sum())


def rotating(inp: L.Inputs) -> pl.DataFrame:
    """Players 10-70% of their side's plays in a team-season, in the groups that come on and off."""
    ts = ["team", "season", "side"]
    tot = inp.on.group_by(*ts).agg(Nt=pl.struct("game_id", "play_id").n_unique().cast(pl.Float64))
    g = (
        inp.on.filter(c("group").is_in(ROT))
        .group_by(*ts, "gsis_id")
        .agg(n=pl.len().cast(pl.Float64), grp=c("group").mode().first())
    )
    g = g.join(tot, on=ts).with_columns(share=c("n") / c("Nt"))
    return g.filter((c("share") >= 0.10) & (c("share") <= 0.70)).select(
        *ts, "gsis_id", "grp", "share"
    )


def i77(inp, v0, ref, p, out: Report) -> dict:
    out(
        "\n== I77: what a rotating player adds while on the field (cross-fitted on/off against the plain difference)"
    )
    x = side_plays(p)
    rot = rotating(inp)
    out(
        f"  rotating player-stints: {rot.height:,}; by group: "
        + ", ".join(f"{g} {n}" for g, n in rot.group_by("grp").len().sort("grp").iter_rows())
    )
    grp = rot.select("gsis_id", "season", group="grp").unique(["gsis_id", "season"])
    team = main_team(inp.on)
    vals = {}
    for outcome, ycol in (("EPA", "y"), ("first downs", "f")):
        for kind, kw in (
            ("dml", dict(cross=True, cells=True)),
            ("plain", dict(cross=False, cells=False)),
        ):
            t = dml(x, inp.on, rot.select("team", "season", "side", "gsis_id"), ycol, **kw)
            name = f"{kind}_{'epa' if ycol == 'y' else 'fd'}"
            vals[name] = t.select("gsis_id", "season", v=c("x") / (c("n") + K_DML))
            out(f"\n  {kind} on {outcome}: repeat and share kept by group (chances 100+):")
            best = []
            for g in ROT:
                tg = t.join(grp.filter(c("group") == g), on=["gsis_id", "season"])
                pr = pairs_of(tg, team, 100)
                if pr.height < 40:
                    continue
                k = owners.kept(pr, "rate", seed=0, draws=500)
                out(
                    f"    {g}: {k['pairs']} pairs ({k['movers']} movers); repeat {k['repeat']:.2f} ({k['lo90']:.2f} to {k['hi90']:.2f}); stayers {k['stayers']:.2f}, movers {k['movers_r']:.2f}; share kept {100 * k['share_kept']:.0f}%"
                )
                out.metric(f"n9_{name}_repeat_{g}", k["repeat"])
                best.append(k["repeat"])
            out.metric(f"n9_{name}_best_repeat", max(best) if best else float("nan"))
    out(
        "\n  Added to the shipped columns (roster-change test; offense's rotating groups are RB/WR/TE, defense's DL/LB):"
    )
    res = {}
    for name, v in vals.items():
        res[name] = added(inp, v0, ref, name, v, out, name)
    for name in ("dml_epa", "dml_fd"):
        for side in ("offense", "defense"):
            nl = null_added(inp, v0, ref, name, vals[name], side)
            out(
                f"  {name} {side}: the shuffled copies' added points: max {100 * max(nl):+.2f}, mean {100 * np.mean(nl):+.2f} (real {100 * res[name][side][0]:+.2f})"
            )
            out.metric(f"n9_{name}_{side}_null_max", max(nl))
    for side in ("offense", "defense"):
        d_, a_, b_ = rct.versus(
            rct.gain(inp.tr, rct.sums_of(inp.on, {**v0, "dml_epa": vals["dml_epa"]}), side, [*L.SHIP_COLS[side], "dml_epa"]),
            rct.gain(inp.tr, rct.sums_of(inp.on, {**v0, "plain_epa": vals["plain_epa"]}), side, [*L.SHIP_COLS[side], "plain_epa"]))  # fmt: skip
        out(
            f"  {side}: cross-fitted over plain on-off, EPA, in the sum: {100 * d_:+.2f} ({100 * a_:+.2f} to {100 * b_:+.2f})"
        )
        out.metric(f"n9_dml_over_plain_{side}", d_)
    return vals


# ------------------------------------------------------------------ I78
def game_rates(p: pl.DataFrame) -> pl.DataFrame:
    o = (
        p.group_by(team=c("posteam"), season=c("season"), week=c("week"))
        .agg(r=c("sresid").mean(), n=pl.len())
        .with_columns(side=pl.lit("offense"))
    )
    d = (
        p.group_by(team=c("defteam"), season=c("season"), week=c("week"))
        .agg(r=-c("sresid").mean(), n=pl.len())
        .with_columns(side=pl.lit("defense"))
    )
    return pl.concat([o, d]).with_columns(t=c("season") * 100 + c("week"))


def events_vec(inp: L.Inputs, p: pl.DataFrame) -> pl.DataFrame:
    gp = p.group_by("game_id", "season", "week", team=c("posteam")).agg(Np=pl.len())
    gd = p.group_by("game_id", "season", "week", team=c("defteam")).agg(Nd=pl.len())
    tg = gp.join(gd, on=["game_id", "season", "week", "team"], how="full", coalesce=True).sort(
        "team", "season", "week"
    )
    tg = tg.with_columns(gi=pl.int_range(pl.len()).over("team"))
    onc = (
        inp.on.filter(c("group").is_in(list(JOB)))
        .group_by("gsis_id", "game_id", "team", "side", "group")
        .agg(n=pl.len().cast(pl.Float64))
    )
    onc = onc.join(
        tg.select("game_id", "team", "season", "week", "Np", "Nd", "gi"), on=["game_id", "team"]
    )
    onc = onc.with_columns(
        share=c("n") / pl.when(c("side") == "offense").then(c("Np")).otherwise(c("Nd"))
    )
    # a player's share by team game index, zeros where he did not appear
    pl_t = (
        onc.group_by("gsis_id", "team", "side", "group")
        .agg(c("gi").min().alias("g0"), c("gi").max().alias("g1"), n=pl.len())
        .filter(c("n") >= 8)
    )
    gi_all = tg.select("team", "gi", "season", "week")
    rows = []
    sh = {
        (r[0], r[1], r[2]): r[3]
        for r in onc.group_by("gsis_id", "team", "gi").agg(c("share").sum()).iter_rows()
    }
    tgi = {(t[0] if isinstance(t, tuple) else t): g for t, g in gi_all.group_by("team")}
    for gsis, team, side, grp, g0, g1, _n in pl_t.iter_rows():
        tgdf = tgi[team]
        T = tgdf.height
        s = np.zeros(T)
        for gi in range(max(0, g0 - 0), min(T, g1 + 20)):
            v = sh.get((gsis, team, gi))
            if v:
                s[gi] = v
        seas = tgdf.sort("gi")["season"].to_numpy()
        wk = tgdf.sort("gi")["week"].to_numpy()
        j = 6
        while j < T - 4:
            pre = s[max(0, j - 8) : j]
            if (
                len(pre) >= 6
                and pre.mean() >= 0.5
                and seas[j - 1] == seas[j]
                and (pre >= 0.1).sum() >= len(pre) - 1
            ):
                m = 0
                while j + m < T and s[j + m] < 0.05 and seas[j + m] == seas[j] and m < 8:
                    m += 1
                if m >= 4:
                    rows.append(
                        (
                            gsis,
                            team,
                            side,
                            grp,
                            int(seas[j]),
                            j,
                            m,
                            [int(seas[k] * 100 + wk[k]) for k in range(max(0, j - 16), j)],
                            [int(seas[k] * 100 + wk[k]) for k in range(j, j + m)],
                        )
                    )
                    j += m
                    continue
            j += 1
    return pl.DataFrame(
        rows,
        schema=["gsis_id", "team", "side", "group", "season", "j", "m", "pre_t", "post_t"],
        orient="row",
    )


def synth(ev: pl.DataFrame, gr: pl.DataFrame) -> pl.DataFrame:
    """Each event's effect by synthetic control: other teams' same-side games on the same weeks, weights (nonnegative, summing to one) fit on the 16 games before."""
    piv = {side: gr.filter(c("side") == side) for side in ("offense", "defense")}
    out = []
    for r in ev.iter_rows(named=True):
        g = piv[r["side"]]
        pre_t, post_t = r["pre_t"], r["post_t"]
        keys = [*pre_t, *post_t]
        sub = g.filter(c("t").is_in(keys)).select("team", "t", "r")
        wide = sub.pivot(on="t", index="team", values="r")
        tm = wide["team"].to_list()
        mat = np.full((len(tm), len(keys)), np.nan)
        for ci, k in enumerate(keys):
            if str(k) in wide.columns:
                mat[:, ci] = wide[str(k)].to_numpy()
        own_i = tm.index(r["team"]) if r["team"] in tm else None
        if own_i is None:
            continue
        own = mat[own_i]
        don = np.delete(mat, own_i, axis=0)
        rowmean = np.nanmean(don, axis=1)
        don = np.where(np.isnan(don), rowmean[:, None], don)
        np_ = len(pre_t)
        if np.isnan(own[:np_]).sum() > 4:
            continue
        ok_pre = ~np.isnan(own[:np_])
        post_ok = ~np.isnan(own[np_:])
        if post_ok.sum() < 3:
            continue
        Xp = don[:, :np_][:, ok_pre].T  # pre-games x donors
        yp = own[:np_][ok_pre]
        # nonnegative weights summing to about one: add a heavy row for the sum
        lam = 10.0
        A = np.vstack([Xp, lam * np.ones(Xp.shape[1])])
        b = np.concatenate([yp, [lam]])
        w, _ = nnls(A, b, maxiter=2000)
        synth_post = don[:, np_:].T @ w
        eff = float(np.nanmean(own[np_:][post_ok] - synth_post[post_ok]))
        plain = float(np.nanmean(own[np_:][post_ok]) - np.nanmean(own[max(0, np_ - 8) : np_]))
        out.append(
            {
                **{k: r[k] for k in ("gsis_id", "team", "side", "group", "season", "m")},
                "effect": eff,
                "plain": plain,
            }
        )
    return pl.DataFrame(out)


def i78(inp, v0, p, out: Report) -> pl.DataFrame:
    out(
        "\n== I78: each long absence sized on its own by synthetic control, against the player's earlier rating"
    )
    ev = events_vec(inp, p)
    out(
        f"  events found (a starter with 0.5+ of his side's plays over the 6-8 games before, then under 5% for 4+ straight games): {ev.height}; by group: "
        + ", ".join(f"{g} {n}" for g, n in ev.group_by("group").len().sort("group").iter_rows())
    )
    se = synth(ev, game_rates(p))
    # earlier rating: his shipped job value from the season before (point-in-time)
    rows = []
    for r in se.iter_rows(named=True):
        job = JOB[r["group"]]
        v = v0[job] if job in v0 else None
        if v is None:
            continue
        rating = v.filter((c("gsis_id") == r["gsis_id"]) & (c("season") == r["season"] - 1))["v"]
        if rating.len():
            rows.append({**r, "rating": float(rating[0])})
    se = pl.DataFrame(rows)
    out(f"  events with an earlier rating: {se.height}")
    rng = np.random.default_rng(0)
    res = {}
    for g in (None, "QB", "RB", "WR", "TE", "DL", "LB", "DB"):
        d = se if g is None else se.filter(c("group") == g)
        if d.height < 8:
            continue
        loss, plain, rating = (
            -d["effect"].to_numpy(),
            -d["plain"].to_numpy(),
            d["rating"].to_numpy(),
        )
        z = (rating - rating.mean()) / (rating.std() + 1e-9)
        if g is None:  # pool by within-group z of the rating
            z = np.concatenate(
                [
                    (x - x.mean()) / (x.std() + 1e-9)
                    for x in [
                        d.filter(c("group") == k)["rating"].to_numpy()
                        for k in d["group"].unique().sort()
                    ]
                ]
            )
            order = np.concatenate(
                [np.flatnonzero(d["group"].to_numpy() == k) for k in d["group"].unique().sort()]
            )
            loss, plain = loss[order], plain[order]
        r1 = float(np.corrcoef(loss, z)[0, 1])
        r2 = float(np.corrcoef(plain, z)[0, 1])
        bs1, bs2 = [], []
        for _ in range(1000):
            i = rng.integers(0, len(z), len(z))
            if np.std(z[i]) > 0:
                bs1.append(np.corrcoef(loss[i], z[i])[0, 1])
                bs2.append(np.corrcoef(plain[i], z[i])[0, 1])
        nl = [np.corrcoef(loss, rng.permutation(z))[0, 1] for _ in range(1000)]
        lo, hi = np.nanpercentile(bs1, [5, 95])
        lo2, hi2 = np.nanpercentile(bs2, [5, 95])
        name = g or "all (rating z within group)"
        out(
            f"  {name}: {d.height} events; synthetic-control loss against his earlier rating r {r1:+.2f} ({lo:+.2f} to {hi:+.2f}); plain before-and-after r {r2:+.2f} ({lo2:+.2f} to {hi2:+.2f}); the shuffled ratings' 95th percentile {np.percentile(nl, 95):+.2f}"
        )
        res[name] = (r1, lo, hi, r2)
        out.metric(f"n9_i78_r_{name[:3]}", r1)
        out.metric(f"n9_i78_plain_r_{name[:3]}", r2)
    out("  Held-out halves (events 2017-2020 against 2021-2024), pooled:")
    for lab, ss in (("2017-2020", range(2017, 2021)), ("2021-2024", range(2021, 2025))):
        d = se.filter(c("season").is_in(list(ss)))
        if d.height >= 8:
            zz = np.concatenate(
                [
                    (x - x.mean()) / (x.std() + 1e-9)
                    for x in [
                        d.filter(c("group") == k)["rating"].to_numpy()
                        for k in d["group"].unique().sort()
                    ]
                ]
            )
            order = np.concatenate(
                [np.flatnonzero(d["group"].to_numpy() == k) for k in d["group"].unique().sort()]
            )
            out(
                f"    {lab}: {d.height} events, r {np.corrcoef(-d['effect'].to_numpy()[order], zz)[0, 1]:+.2f}"
            )
    return se


# ------------------------------------------------------------------ I82
def snap_table(inp: L.Inputs, v0: dict) -> pl.DataFrame:
    ts = ["team", "season", "side"]
    tot = inp.on.group_by(*ts).agg(
        Nt=pl.struct("game_id", "play_id").n_unique().cast(pl.Float64), G=c("game_id").n_unique().cast(pl.Float64)
    )
    x = (
        inp.on.filter(c("group").is_in(list(JOB)))
        .group_by(*ts, "gsis_id", "group")
        .agg(n=pl.len().cast(pl.Float64), gp=c("game_id").n_unique().cast(pl.Float64))
    )
    x = x.join(tot, on=ts).with_columns(share=c("n") / c("Nt"), gpf=c("gp") / c("G"))
    # the main stint per player-season
    x = (
        x.sort("n", descending=True)
        .group_by("gsis_id", "season", maintain_order=True)
        .agg(
            c("team").first(),
            c("side").first(),
            c("group").first(),
            n=c("n").sum(),
            share=c("share").sum().clip(0, 1),
            gpf=c("gpf").max(),
        )
    )
    # his own value for the job he plays
    allv = pl.concat([v0[j].with_columns(job=pl.lit(j)) for j in v0])
    x = x.with_columns(job=c("group").replace_strict(JOB, default=None))
    x = x.join(
        allv.select("gsis_id", "season", "job", own=c("v")),
        on=["gsis_id", "season", "job"],
        how="left",
    )
    return x.with_columns(c("own").fill_null(0.0))


def miss(sn: pl.DataFrame, mode: str) -> pl.DataFrame:
    """The signed snap miss: share this season less the walk-forward least-squares prediction from last season's share, his
    earlier value, games played (last season and this), and a team change. `mode`: 'walk' (fit on earlier seasons) or 'others' (all other seasons; the earlier-seasons check only)."""
    prev = sn.select(
        "gsis_id",
        season=c("season") + 1,
        share1=c("share"),
        own1=c("own"),
        gpf1=c("gpf"),
        team1=c("team"),
    )
    d = sn.join(prev, on=["gsis_id", "season"]).with_columns(
        moved=(c("team") != c("team1")).cast(pl.Float64)
    )
    d = d.filter(c("share1") >= 0.05)
    outp = []
    for g in d["group"].unique().to_list():
        dg = d.filter(c("group") == g)
        for s in sorted(dg["season"].unique().to_list()):
            tr = dg.filter(c("season") < s) if mode == "walk" else dg.filter(c("season") != s)
            te = dg.filter(c("season") == s)
            if tr.height < 60 or te.height == 0:
                continue
            cols = ["share1", "own1", "gpf1", "gpf", "moved"]
            X = np.column_stack([np.ones(tr.height), tr.select(cols).to_numpy()])
            b = np.linalg.lstsq(X, tr["share"].to_numpy(), rcond=None)[0]
            Xt = np.column_stack([np.ones(te.height), te.select(cols).to_numpy()])
            outp.append(
                te.select("gsis_id", "season", "group").with_columns(
                    r=pl.Series(te["share"].to_numpy() - Xt @ b)
                )
            )
    return pl.concat(outp)


def i82(inp, v0, ref, out: Report) -> None:
    out("\n== I82: playing time as the coaches' read of skill (the signed snap miss)")
    sn = snap_table(inp, v0)
    ms = miss(sn, "walk")
    nxt = sn.select(
        "gsis_id", season=c("season") - 1, tgt=c("own")
    )  # next season's value on this row's season
    d = (
        ms.join(sn.select("gsis_id", "season", "own", "n"), on=["gsis_id", "season"])
        .join(nxt, on=["gsis_id", "season"])
        .filter(c("n") >= 100)
    )
    out(
        f"  player-seasons with a miss and a next-season value (100+ plays): {d.height}; seasons {d['season'].min()}-{d['season'].max()}"
    )
    out(
        "  Next season's value from his own value, with and without the snap miss (walk-forward across seasons, 90% intervals from resampling players; the shuffled copies deal the miss within season and group):"
    )
    rng = np.random.default_rng(0)
    res = {}
    for g in ["QB", "RB", "WR", "TE", "DL", "LB", "DB"]:
        dg = d.filter(c("group") == g)
        se0, se1, pid = [], [], []
        for s in sorted(dg["season"].unique().to_list()):
            tr, te = dg.filter(c("season") < s), dg.filter(c("season") == s)
            if tr.height < 60 or te.height < 10:
                continue

            def fit(cols):
                X = np.column_stack([np.ones(tr.height), tr.select(cols).to_numpy()])
                b = np.linalg.lstsq(X, tr["tgt"].to_numpy(), rcond=None)[0]
                return np.column_stack([np.ones(te.height), te.select(cols).to_numpy()]) @ b

            y = te["tgt"].to_numpy()
            se0.append((y - fit(["own"])) ** 2)
            se1.append((y - fit(["own", "r"])) ** 2)
            pid.append(te["gsis_id"].to_numpy())
        if not se0:
            continue
        se0, se1, pid = np.concatenate(se0), np.concatenate(se1), np.concatenate(pid)
        gain_ = 1 - se1.sum() / se0.sum()
        u = np.unique(pid)
        idx = [np.flatnonzero(pid == k) for k in u]
        bs = []
        for _ in range(500):
            pk = np.concatenate([idx[k] for k in rng.integers(0, len(u), len(u))])
            bs.append(1 - se1[pk].sum() / se0[pk].sum())
        lo, hi = np.percentile(bs, [5, 95])
        # shuffled copies
        nl = []
        for sd in range(NSHUF):
            rr = np.random.default_rng(sd)
            dsh = dg.with_columns(r=pl.col("r").shuffle(seed=sd).over("season")) if False else dg
            parts = []
            for s in sorted(dg["season"].unique().to_list()):
                q = dg.filter(c("season") == s)
                parts.append(q.with_columns(r=pl.Series(rr.permutation(q["r"].to_numpy()))))
            dsh = pl.concat(parts)
            a0, a1 = [], []
            for s in sorted(dsh["season"].unique().to_list()):
                tr, te = dsh.filter(c("season") < s), dsh.filter(c("season") == s)
                if tr.height < 60 or te.height < 10:
                    continue

                def fit2(cols):
                    X = np.column_stack([np.ones(tr.height), tr.select(cols).to_numpy()])
                    b = np.linalg.lstsq(X, tr["tgt"].to_numpy(), rcond=None)[0]
                    return np.column_stack([np.ones(te.height), te.select(cols).to_numpy()]) @ b

                yy = te["tgt"].to_numpy()
                a0.append(((yy - fit2(["own"])) ** 2).sum())
                a1.append(((yy - fit2(["own", "r"])) ** 2).sum())
            nl.append(1 - sum(a1) / sum(a0))
        out(
            f"    {g}: {len(pid)} rows; gain over his own value alone {100 * gain_:+.2f}% ({100 * lo:+.2f} to {100 * hi:+.2f}); the shuffled copies' max {100 * max(nl):+.2f}%"
        )
        out.metric(f"n9_i82_gain_{g}", gain_)
        res[g] = (gain_, lo, hi)
    out(
        "  The miss as a column in the shipped sum (value = his miss that season, weighted by his chance share next season):"
    )
    v = ms.select("gsis_id", "season", v=c("r"))
    ref_ = ref
    added(inp, v0, ref_, "snapread", v, out, "i82_snapread")
    # the earlier-seasons look for this column used look-ahead fits of the miss (others mode)
    ms2 = miss(sn, "others")
    v2 = ms2.select("gsis_id", "season", v=c("r"))
    s2 = rct.sums_of(inp.on, {**v0, "snapread": v2})
    for side in ("offense", "defense"):
        e = rct.gain(
            inp.tr, s2, side, [*L.SHIP_COLS[side], "snapread"], seasons=rct.EARLIER, others=True
        )
        de, ae, be = rct.versus(e, ref[side, "earlier"])
        out(
            f"  {side} 2017-2018 with the miss fit on the other seasons: added {100 * de:+.2f} ({100 * ae:+.2f} to {100 * be:+.2f})"
        )
    for side in ("offense", "defense"):
        nl = null_added(inp, v0, ref, "snapread", v, side)
        out(
            f"  {side}: shuffled copies' added points: max {100 * max(nl):+.2f}, mean {100 * np.mean(nl):+.2f}"
        )
        out.metric(f"n9_i82_{side}_null_max", max(nl))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="77,78,82")
    args = ap.parse_args(argv)
    warnings.filterwarnings("ignore")
    out = Report()
    d = D.load()
    path = D.cache_dir() / "outcomes.parquet"
    p = pl.read_parquet(path) if path.exists() else O.build(d["plays"])
    inp = L.Inputs(p, d["on_field"])
    v0 = L.ship_vals(inp)
    ref = references(inp, v0)
    out("N9 folded into the VOE build: I77, I78, I82 (point-in-time; vault closed)")
    for side in ("offense", "defense"):
        out(
            f"  shipped reference {side}: {fmt(ref[side])}; earlier seasons {fmt(ref[side, 'earlier'])}"
        )
    only = set(args.only.split(","))
    if "77" in only:
        i77(inp, v0, ref, p, out)
    if "78" in only:
        i78(inp, v0, p, out)
    if "82" in only:
        i82(inp, v0, ref, out)
    REPORT_N9.write_text("\n".join(out.lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
